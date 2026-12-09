import {
  APIErrorResponse,
  APIResponse,
  AuthResponseData,
  LoginRequest,
  RegisterRequest,
  User,
} from '../types/auth'

const getApiBaseUrl = (): string => {
  const meta = import.meta as unknown as { env?: { VITE_API_URL?: string; PROD?: boolean } }
  const envUrl = meta.env?.VITE_API_URL
  if (typeof envUrl === 'string' && envUrl.trim() !== '') {
    let clean = envUrl.trim().replace(/\/+$/, '')
    if (!clean.startsWith('http://') && !clean.startsWith('https://')) {
      clean = `https://${clean}`
    }
    return clean
  }
  return meta.env?.PROD ? '' : 'http://localhost:8000'
}

export const API_BASE_URL = getApiBaseUrl()

const TOKEN_KEY = 'ai_interview_jwt_access_token'

export const getStoredToken = (): string | null => {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export const setStoredToken = (token: string): void => {
  try {
    localStorage.setItem(TOKEN_KEY, token)
  } catch {
    // Ignore localStorage errors in restricted environments
  }
}

export const removeStoredToken = (): void => {
  try {
    localStorage.removeItem(TOKEN_KEY)
  } catch {
    // Ignore localStorage errors
  }
}

async function handleResponse<T>(response: Response): Promise<APIResponse<T>> {
  const json = await response.json()
  if (!response.ok || json.success === false) {
    const errorResponse = json as APIErrorResponse
    const message =
      errorResponse.error?.message ||
      `Request failed with HTTP status ${response.status}`
    throw new Error(message)
  }
  return json as APIResponse<T>
}

export async function register(
  payload: RegisterRequest
): Promise<APIResponse<AuthResponseData>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })
  const data = await handleResponse<AuthResponseData>(response)
  if (data.data.access_token) {
    setStoredToken(data.data.access_token)
  }
  return data
}

export async function login(
  payload: LoginRequest
): Promise<APIResponse<AuthResponseData>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })
  const data = await handleResponse<AuthResponseData>(response)
  if (data.data.access_token) {
    setStoredToken(data.data.access_token)
  }
  return data
}

export async function getCurrentUser(token: string): Promise<APIResponse<User>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  })
  return handleResponse<User>(response)
}

export async function logout(): Promise<void> {
  try {
    await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    })
  } finally {
    removeStoredToken()
  }
}
