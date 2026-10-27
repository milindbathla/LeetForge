import { useEffect, useRef, useState, useCallback } from 'react'
import type { StageEvent } from '../api/types'
import { getSolveEventsUrl } from '../api/solves'

export interface UseSolveEventsOptions {
  onEvent?: (event: StageEvent) => void
  onJobFinished?: () => void
  enabled?: boolean
}

export function useSolveEvents(
  jobId: string | null | undefined,
  options: UseSolveEventsOptions = {}
) {
  const { onEvent, onJobFinished, enabled = true } = options
  const [events, setEvents] = useState<StageEvent[]>([])
  const [isConnected, setIsConnected] = useState<boolean>(false)
  const [isCompleted, setIsCompleted] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)

  // Deduplication set using composite key
  const seenEventKeysRef = useRef<Set<string>>(new Set())
  const eventSourceRef = useRef<EventSource | null>(null)
  const terminalTriggeredRef = useRef<boolean>(false)

  const clearEvents = useCallback(() => {
    seenEventKeysRef.current.clear()
    setEvents([])
    setIsCompleted(false)
    terminalTriggeredRef.current = false
    setError(null)
  }, [])

  useEffect(() => {
    if (!jobId || !enabled || isCompleted) {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
        eventSourceRef.current = null
        setIsConnected(false)
      }
      return
    }

    const url = getSolveEventsUrl(jobId)
    const es = new EventSource(url)
    eventSourceRef.current = es

    es.onopen = () => {
      setIsConnected(true)
      setError(null)
    }

    es.onmessage = (messageEvent) => {
      try {
        const raw = JSON.parse(messageEvent.data)
        const parsedEvent: StageEvent = {
          job_id: raw.job_id || jobId,
          stage: raw.stage || 'unknown',
          event: raw.event || 'message',
          message: raw.message || '',
          timestamp: raw.timestamp || new Date().toISOString(),
          data: raw.data ?? null,
        }

        // Deduplication key: backend replaying buffered events will produce matching keys
        const dedupKey = `${parsedEvent.job_id}:${parsedEvent.stage}:${parsedEvent.event}:${parsedEvent.timestamp}:${parsedEvent.message}`
        if (seenEventKeysRef.current.has(dedupKey)) {
          return
        }
        seenEventKeysRef.current.add(dedupKey)

        setEvents((prev) => [...prev, parsedEvent])
        onEvent?.(parsedEvent)

        // Check for terminal events
        if (
          parsedEvent.event === 'job_completed' ||
          parsedEvent.event === 'job_failed' ||
          parsedEvent.stage === 'finalize_result' && parsedEvent.event === 'stage_completed'
        ) {
          setIsCompleted(true)
          if (!terminalTriggeredRef.current) {
            terminalTriggeredRef.current = true
            onJobFinished?.()
          }
          es.close()
          eventSourceRef.current = null
          setIsConnected(false)
        }
      } catch (err) {
        console.warn('Failed to parse SSE payload:', err, messageEvent.data)
      }
    }

    es.onerror = () => {
      // EventSource automatically retries unless closed
      setIsConnected(false)
      // If we already finished, don't flag as error
      if (!terminalTriggeredRef.current) {
        setError('Real-time connection interrupted. Polling status in background...')
      }
    }

    return () => {
      es.close()
      eventSourceRef.current = null
      setIsConnected(false)
    }
  }, [jobId, enabled, isCompleted, onEvent, onJobFinished])

  return {
    events,
    isConnected,
    isCompleted,
    error,
    clearEvents,
  }
}
