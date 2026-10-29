import type { ApiError } from './types'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export class LeetForgeApiError extends Error implements ApiError {
  status: number
  detail?: unknown
  isExecutionDisabled: boolean
  isRateLimited: boolean
  isNotFound: boolean

  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'LeetForgeApiError'
    this.status = status
    this.detail = detail
    this.isExecutionDisabled = status === 403
    this.isRateLimited = status === 429
    this.isNotFound = status === 404
  }
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${BASE_URL}${endpoint}`
  const headers = new Headers(options.headers || {})
  
  if (!headers.has('Content-Type') && options.body && typeof options.body === 'string') {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(url, {
      ...options,
      headers,
    })
  } catch (err) {
    throw new LeetForgeApiError(
      0,
      `Network connection failed when requesting ${endpoint}. Ensure the LeetForge backend is running on 127.0.0.1:8000.`,
      err
    )
  }

  if (!response.ok) {
    let errorDetail: unknown = null
    let message = `API request failed with status ${response.status} (${response.statusText})`

    try {
      const data = await response.json()
      errorDetail = data?.detail ?? data
      if (typeof data?.detail === 'string') {
        message = data.detail
      } else if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
        message = data.detail.map((d: { msg?: string; loc?: string[] }) => d.msg).join('; ')
      } else if (data?.message) {
        message = data.message
      }
    } catch {
      // response was not JSON
    }

    const hasSpecificMessage =
      typeof errorDetail === 'string' && errorDetail.trim().length > 0

    if (response.status === 403) {
      if (!endpoint.includes('/problems/')) {
        message =
          'Local code execution is currently disabled on the backend (ENABLE_CODE_EXECUTION=false). Solve jobs cannot compile or run C++ until enabled.'
      } else if (!hasSpecificMessage) {
        message = 'This problem is restricted or requires LeetCode Premium.'
      }
    } else if (response.status === 429) {
      if (!hasSpecificMessage) {
        message =
          'Concurrency capacity reached or Gemini API rate limit encountered. Please wait a moment before starting another solve.'
      }
    } else if (response.status === 404) {
      if (!hasSpecificMessage) {
        message = `Requested resource was not found (${endpoint}).`
      }
    } else if (response.status >= 500 && !hasSpecificMessage) {
      message = `Upstream service error (HTTP ${response.status}). Please check your connection or retry later.`
    }

    throw new LeetForgeApiError(response.status, message, errorDetail)
  }

  if (response.status === 204) {
    return {} as T
  }

  return response.json() as Promise<T>
}
