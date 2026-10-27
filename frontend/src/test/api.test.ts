import { describe, it, expect, vi, beforeEach } from 'vitest'
import { apiClient, LeetForgeApiError } from '../api/client'
import { fetchProblem } from '../api/problems'
import { createSolveJob } from '../api/solves'

describe('API Client & Services', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('fetches successfully and parses JSON', async () => {
    const mockData = { status: 'healthy', version: '0.1.0' }
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => mockData,
    } as Response)

    const result = await apiClient('/api/v1/health')
    expect(result).toEqual(mockData)
  })

  it('identifies HTTP 403 as execution disabled error', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 403,
      statusText: 'Forbidden',
      json: async () => ({ detail: 'Execution disabled' }),
    } as Response)

    let caughtError: any = null
    try {
      await apiClient('/api/v1/solves')
    } catch (err: any) {
      caughtError = err
    }

    expect(caughtError).toBeInstanceOf(LeetForgeApiError)
    expect(caughtError.isExecutionDisabled).toBe(true)
    expect(caughtError.status).toBe(403)
    expect(caughtError.message).toContain('ENABLE_CODE_EXECUTION=false')
  })

  it('identifies HTTP 429 as concurrency limit / rate limit error', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 429,
      statusText: 'Too Many Requests',
      json: async () => ({ detail: 'Concurrency capacity reached' }),
    } as Response)

    let caughtError: any = null
    try {
      await apiClient('/api/v1/solves')
    } catch (err: any) {
      caughtError = err
    }

    expect(caughtError).toBeInstanceOf(LeetForgeApiError)
    expect(caughtError.isRateLimited).toBe(true)
    expect(caughtError.status).toBe(429)
  })

  it('rejects invalid problem IDs in fetchProblem', async () => {
    await expect(fetchProblem(0)).rejects.toThrow('Problem ID must be a positive integer.')
    await expect(fetchProblem(-5)).rejects.toThrow('Problem ID must be a positive integer.')
  })

  it('clamps max_repairs within [0, 3] in createSolveJob', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 202,
      json: async () => ({
        job_id: 'test-uuid-123',
        problem_id: 1,
        status: 'pending',
        created_at: new Date().toISOString(),
      }),
    } as Response)

    await createSolveJob(1, 5) // Should be clamped to 3
    expect(fetchSpy).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/solves'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ problem_id: 1, max_repairs: 3 }),
      })
    )
  })
})
