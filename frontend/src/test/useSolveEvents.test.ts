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

  emitError() {
    if (this.onerror) {
      this.onerror()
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

  it('does not recreate EventSource when callbacks change identity across rerenders', () => {
    let callbackA = vi.fn()
    const { rerender } = renderHook(
      ({ onJobFinished }) => useSolveEvents('job-abc-123', { onJobFinished }),
      { initialProps: { onJobFinished: callbackA } }
    )

    expect(MockEventSource.instances).toHaveLength(1)
    const initialInstance = MockEventSource.instances[0]

    // Simulate parent rerender creating a new function reference
    let callbackB = vi.fn()
    rerender({ onJobFinished: callbackB })

    // EventSource must NOT be closed or recreated
    expect(MockEventSource.instances).toHaveLength(1)
    expect(initialInstance.closed).toBe(false)

    // Firing a terminal event invokes the latest callback reference (callbackB)
    act(() => {
      initialInstance.emitMessage({
        job_id: 'job-abc-123',
        stage: 'finalize_result',
        event: 'job_completed',
        message: 'Done',
        timestamp: '2026-10-27T00:00:10Z',
      })
    })

    expect(callbackA).not.toHaveBeenCalled()
    expect(callbackB).toHaveBeenCalledTimes(1)
  })

  it('reconnection deduplicates replayed events and receives new events', () => {
    const { result } = renderHook(() => useSolveEvents('job-abc-123'))
    const instance1 = MockEventSource.instances[0]

    const event1 = {
      job_id: 'job-abc-123',
      stage: 'generate_solutions',
      event: 'stage_started',
      message: 'Synthesizing C++ candidates...',
      timestamp: '2026-10-27T00:00:01Z',
    }
    const event2 = {
      job_id: 'job-abc-123',
      stage: 'generate_solutions',
      event: 'stage_completed',
      message: 'Generated baseline and optimized',
      timestamp: '2026-10-27T00:00:03Z',
    }

    act(() => {
      instance1.emitMessage(event1)
    })
    expect(result.current.events).toHaveLength(1)

    // Simulate transient error and browser EventSource reconnecting
    act(() => {
      instance1.emitError()
    })
    expect(result.current.isConnected).toBe(false)
    expect(result.current.connectionWarning).toBe('Live updates interrupted; status polling continues')

    // On reconnect, backend replays event1 and delivers new event2
    act(() => {
      instance1.emitOpen()
      instance1.emitMessage(event1) // replayed duplicate
      instance1.emitMessage(event2) // new event
    })

    expect(result.current.isConnected).toBe(true)
    expect(result.current.connectionWarning).toBeNull()
    expect(result.current.events).toHaveLength(2)
    expect(result.current.events[0].event).toBe('stage_started')
    expect(result.current.events[1].event).toBe('stage_completed')
  })

  it('closes SSE on terminal status from polling even when terminal SSE event is missed', () => {
    const onJobFinished = vi.fn()
    const { result, rerender } = renderHook(
      ({ terminalStatus }) =>
        useSolveEvents('job-abc-123', { onJobFinished, terminalStatus }),
      { initialProps: { terminalStatus: 'running' as string | null } }
    )

    const instance = MockEventSource.instances[0]
    expect(instance.closed).toBe(false)
    expect(result.current.isCompleted).toBe(false)

    // Background polling detects terminal status 'completed'
    rerender({ terminalStatus: 'completed' })

    expect(instance.closed).toBe(true)
    expect(result.current.isCompleted).toBe(true)
    expect(result.current.isConnected).toBe(false)
    expect(onJobFinished).toHaveBeenCalledTimes(1)
  })

  it('transient SSE disconnection sets connectionWarning without claiming execution error', () => {
    const { result } = renderHook(() => useSolveEvents('job-abc-123'))
    const instance = MockEventSource.instances[0]

    act(() => {
      instance.emitOpen()
    })
    expect(result.current.isConnected).toBe(true)
    expect(result.current.connectionWarning).toBeNull()

    // Trigger error on active stream
    act(() => {
      instance.emitError()
    })

    expect(result.current.isConnected).toBe(false)
    expect(result.current.connectionWarning).toBe('Live updates interrupted; status polling continues')
    expect(result.current.isCompleted).toBe(false)

    // Reconnection clears warning
    act(() => {
      instance.emitOpen()
    })
    expect(result.current.isConnected).toBe(true)
    expect(result.current.connectionWarning).toBeNull()
  })

  it('resets events and deduplication when jobId changes', () => {
    const { result, rerender } = renderHook(
      ({ id }) => useSolveEvents(id),
      { initialProps: { id: 'job-1' as string | null } }
    )

    const instance1 = MockEventSource.instances[0]
    act(() => {
      instance1.emitMessage({
        job_id: 'job-1',
        stage: 'fetch_problem',
        event: 'stage_completed',
        message: 'Fetched',
        timestamp: '2026-10-27T00:00:00Z',
      })
    })
    expect(result.current.events).toHaveLength(1)

    // Switch to job-2
    rerender({ id: 'job-2' })

    expect(instance1.closed).toBe(true)
    expect(MockEventSource.instances).toHaveLength(2)
    const instance2 = MockEventSource.instances[1]
    expect(instance2.url).toContain('/api/v1/solves/job-2/events')
    expect(result.current.events).toHaveLength(0)
  })
})
