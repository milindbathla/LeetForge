import { useEffect, useRef, useState, useCallback } from 'react'
import type { StageEvent } from '../api/types'
import { getSolveEventsUrl } from '../api/solves'

export interface UseSolveEventsOptions {
  onEvent?: (event: StageEvent) => void
  onJobFinished?: () => void
  enabled?: boolean
  terminalStatus?: string | null
}

export function useSolveEvents(
  jobId: string | null | undefined,
  options: UseSolveEventsOptions = {}
) {
  const { enabled = true, terminalStatus } = options
  const [events, setEvents] = useState<StageEvent[]>([])
  const [isConnected, setIsConnected] = useState<boolean>(false)
  const [sseCompleted, setSseCompleted] = useState<boolean>(false)
  const [connectionWarning, setConnectionWarning] = useState<string | null>(null)

  // Keep stable callback refs to avoid recreating EventSource on parent rerenders
  const onEventRef = useRef(options.onEvent)
  const onJobFinishedRef = useRef(options.onJobFinished)

  useEffect(() => {
    onEventRef.current = options.onEvent
    onJobFinishedRef.current = options.onJobFinished
  })

  // Deduplication set using composite key
  const seenEventKeysRef = useRef<Set<string>>(new Set())
  const eventSourceRef = useRef<EventSource | null>(null)
  const terminalTriggeredRef = useRef<boolean>(false)

  const isTerminalStatus = Boolean(
    terminalStatus &&
      ['completed', 'failed', 'unsupported', 'inconclusive'].includes(terminalStatus)
  )

  const isCompleted = sseCompleted || isTerminalStatus

  const clearEvents = useCallback(() => {
    seenEventKeysRef.current.clear()
    setEvents([])
    setSseCompleted(false)
    terminalTriggeredRef.current = false
    setConnectionWarning(null)
  }, [])

  // Handle external terminal status (e.g., from polling updates or props)
  useEffect(() => {
    if (isTerminalStatus) {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
        eventSourceRef.current = null
      }
      setIsConnected(false)
      setConnectionWarning(null)
      if (!terminalTriggeredRef.current) {
        terminalTriggeredRef.current = true
        onJobFinishedRef.current?.()
      }
    }
  }, [isTerminalStatus])

  useEffect(() => {
    // Reset state for new jobId
    seenEventKeysRef.current.clear()
    terminalTriggeredRef.current = false
    setEvents([])
    setSseCompleted(false)
    setConnectionWarning(null)

    if (!jobId || !enabled || isTerminalStatus) {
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
      setConnectionWarning(null)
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
        onEventRef.current?.(parsedEvent)

        // Check for terminal events
        if (
          parsedEvent.event === 'job_completed' ||
          parsedEvent.event === 'job_failed' ||
          (parsedEvent.stage === 'finalize_result' && parsedEvent.event === 'stage_completed')
        ) {
          setSseCompleted(true)
          setConnectionWarning(null)
          if (!terminalTriggeredRef.current) {
            terminalTriggeredRef.current = true
            onJobFinishedRef.current?.()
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
      if (!terminalTriggeredRef.current && !isTerminalStatus) {
        setConnectionWarning('Live updates interrupted; status polling continues')
      } else {
        es.close()
        eventSourceRef.current = null
      }
    }

    return () => {
      es.close()
      eventSourceRef.current = null
      setIsConnected(false)
    }
  }, [jobId, enabled, isTerminalStatus])

  return {
    events,
    isConnected,
    isCompleted,
    error: connectionWarning,
    connectionWarning,
    clearEvents,
  }
}
