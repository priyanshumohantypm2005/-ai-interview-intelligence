export type UserRole = 'candidate' | 'interviewer' | 'admin'

export interface User {
  id: string
  email: string
  role: UserRole
  is_active: boolean
  is_verified: boolean
  full_name: string | null
  created_at: string
  last_login_at: string | null
}

export interface AuthResponseData {
  user: User
  access_token: string
  token_type: string
  expires_in: number
}

export interface APIResponse<T> {
  success: boolean
  data: T
  message: string
}

export interface APIErrorDetail {
  code: string
  message: string
  details?: Record<string, unknown> | null
  timestamp?: string
}

export interface APIErrorResponse {
  success: false
  error: APIErrorDetail
}

export interface RegisterRequest {
  email: string
  password: string
  full_name: string
  role?: UserRole
}

export interface LoginRequest {
  email: string
  password: string
}
