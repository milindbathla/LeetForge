import { apiClient } from './client'
import type { LeetCodeProblem } from './types'

export async function fetchProblem(problemId: number): Promise<LeetCodeProblem> {
  if (!Number.isInteger(problemId) || problemId <= 0) {
    throw new Error('Problem ID must be a positive integer.')
  }
  return apiClient<LeetCodeProblem>(`/api/v1/problems/${problemId}`)
}

export async function fetchBackendHealth(): Promise<{
  status: string
  service: string
  version: string
}> {
  return apiClient<{ status: string; service: string; version: string }>('/api/v1/health')
}
