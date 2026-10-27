import { apiClient } from './client'
import type {
  SolveJobCreateRequest,
  SolveJobCreateResponse,
  SolveJobStatusResponse,
} from './types'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export async function createSolveJob(
  problemId: number,
  maxRepairs: number = 3
): Promise<SolveJobCreateResponse> {
  const payload: SolveJobCreateRequest = {
    problem_id: problemId,
    max_repairs: Math.max(0, Math.min(3, maxRepairs)),
  }
  return apiClient<SolveJobCreateResponse>('/api/v1/solves', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getSolveJobStatus(jobId: string): Promise<SolveJobStatusResponse> {
  if (!jobId || !jobId.trim()) {
    throw new Error('Valid Job ID is required.')
  }
  return apiClient<SolveJobStatusResponse>(`/api/v1/solves/${jobId.trim()}`)
}

export function getSolveEventsUrl(jobId: string): string {
  return `${BASE_URL}/api/v1/solves/${jobId.trim()}/events`
}
