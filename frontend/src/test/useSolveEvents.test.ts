import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useSolveEvents } from '../hooks/useSolveEvents'

// Real class for MockEventSource so `new EventSource()` works as a proper constructor
class MockEventSource {
  static instances: MockEventSource[] = []
  url: string
  onopen: (() => void) | null = null
  onmessage: ((e: { data: string }) => void) | null = null
  onerror: (() => void) | null = null
  closed = false

  constructor(url: string) {
    this.url = url
    MockEventSource.instances.push(this)
  }

  close() {
    this.closed = true
  }

  emitMessage(data: Record<string, unknown>) {
    if (this.onmessage) {
      this.onmessage({ data: JSON.stringify(data) })
    }
  }

  emitOpen() {
    if (this.onopen) {
      this.onopen()
    }
  }
}

describe('useSolveEvents Hook', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    MockEventSource.instances = []
    // @ts-ignore
    globalThis.EventSource = MockEventSource
  })

  it('connects to EventSource when valid jobId is provided', () => {
    const { result } = renderHook(() => useSolveEvents('job-abc-123'))
    const instance = MockEventSource.instances[0]

    expect(instance).toBeDefined()
    expect(instance.url).toContain('/api/v1/solves/job-abc-123/events')

    act(() => {
      instance.emitOpen()
    })

    expect(result.current.isConnected).toBe(true)
  })

  it('deduplicates replayed SSE events with identical composite keys', () => {
    const { result } = renderHook(() => useSolveEvents('job-abc-123'))
    const instance = MockEventSource.instances[0]

    const testEvent = {
      job_id: 'job-abc-123',
      stage: 'generate_solutions',
      event: 'stage_started',
      message: 'Synthesizing C++ candidates...',
      timestamp: '2026-10-27T00:00:00Z',
    }

    // Emit event first time
    act(() => {
      instance.emitMessage(testEvent)
    })
    expect(result.current.events).toHaveLength(1)

    // Emit duplicate event (simulating SSE reconnection replay)
    act(() => {
      instance.emitMessage(testEvent)
    })
    // Must remain 1 due to deduplication!
    expect(result.current.events).toHaveLength(1)

    // Emit distinct event
    act(() => {
      instance.emitMessage({
        ...testEvent,
        event: 'stage_completed',
        message: 'Candidates synthesized',
      })
    })
    expect(result.current.events).toHaveLength(2)
  })

  it('closes connection and fires onJobFinished on terminal event job_completed', () => {
    const onJobFinished = vi.fn()
    const { result } = renderHook(() =>
      useSolveEvents('job-abc-123', { onJobFinished })
    )
    const instance = MockEventSource.instances[0]

    act(() => {
      instance.emitMessage({
        job_id: 'job-abc-123',
        stage: 'finalize_result',
        event: 'job_completed',
        message: 'Workflow successfully finalized.',
        timestamp: '2026-10-27T00:00:10Z',
      })
    })

    expect(result.current.isCompleted).toBe(true)
    expect(onJobFinished).toHaveBeenCalledTimes(1)
    expect(instance.closed).toBe(true)
  })
})
