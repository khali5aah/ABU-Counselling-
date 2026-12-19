export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(
    status: number,
    code: string,
    message: string,
  ) {
    super(message)
    this.status = status
    this.code = code
    this.name = 'ApiError'
  }
}

function csrfToken() {
  const entry = document.cookie
    .split('; ')
    .find((cookie) => cookie.startsWith('officer_csrf='))
  return entry ? decodeURIComponent(entry.slice('officer_csrf='.length)) : ''
}

export async function request<T>(
  method: 'GET' | 'POST' | 'PATCH',
  path: string,
  body?: unknown,
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
  }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (method !== 'GET') {
    const csrf = csrfToken()
    if (csrf) headers['X-CSRF-Token'] = csrf
  }

  let response: Response
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: 'same-origin',
      cache: 'no-store',
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'network_error', 'Can’t reach the server. Check your connection and try again.')
  }

  if (response.status === 204) return undefined as T
  if (response.ok) return await response.json() as T

  try {
    const payload = await response.json() as {
      error?: { code?: string; message?: string }
    }
    throw new ApiError(
      response.status,
      payload.error?.code ?? 'server_error',
      payload.error?.message ?? 'Something went wrong. Please try again.',
    )
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError(response.status, 'server_error', 'Something went wrong. Please try again.')
  }
}
