import React, { createContext, useContext, useEffect, useState } from 'react'
import {
  getCurrentUser,
  getStoredToken,
  login as apiLogin,
  logout as apiLogout,
  register as apiRegister,
  removeStoredToken,
  setStoredToken,
} from '../services/authApi'
import { DEMO_USER_PROFILE } from '../services/mockData'
import { LoginRequest, RegisterRequest, User } from '../types/auth'

interface AuthContextType {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  isDemoMode: boolean
  login: (credentials: LoginRequest) => Promise<void>
  register: (payload: RegisterRequest) => Promise<void>
  logout: () => Promise<void>
  enterDemoMode: () => void
  exitDemoMode: () => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [user, setUser] = useState<User | null>(null)
  const [token, setTokenState] = useState<string | null>(getStoredToken)
  const [isLoading, setIsLoading] = useState(true)
  const [isDemoMode, setIsDemoMode] = useState(false)

  useEffect(() => {
    const currentToken = getStoredToken()
    if (!currentToken) {
      setIsLoading(false)
      return
    }

    getCurrentUser(currentToken)
      .then((res) => {
        if (res.success && res.data) {
          setUser(res.data)
          setTokenState(currentToken)
        }
      })
      .catch(() => {
        removeStoredToken()
        setUser(null)
        setTokenState(null)
      })
      .finally(() => {
        setIsLoading(false)
      })
  }, [])

  const login = async (credentials: LoginRequest) => {
    setIsLoading(true)
    try {
      const res = await apiLogin(credentials)
      if (res.success && res.data) {
        setUser(res.data.user)
        setTokenState(res.data.access_token)
        setStoredToken(res.data.access_token)
        setIsDemoMode(false)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const register = async (payload: RegisterRequest) => {
    setIsLoading(true)
    try {
      const res = await apiRegister(payload)
      if (res.success && res.data) {
        setUser(res.data.user)
        setTokenState(res.data.access_token)
        setStoredToken(res.data.access_token)
        setIsDemoMode(false)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const logout = async () => {
    setIsLoading(true)
    try {
      if (!isDemoMode) {
        await apiLogout()
      }
    } finally {
      removeStoredToken()
      setUser(null)
      setTokenState(null)
      setIsDemoMode(false)
      setIsLoading(false)
    }
  }

  const enterDemoMode = () => {
    setIsDemoMode(true)
    setUser(DEMO_USER_PROFILE as User)
    setTokenState('demo-preview-jwt-token')
  }

  const exitDemoMode = () => {
    setIsDemoMode(false)
    setUser(null)
    setTokenState(null)
    removeStoredToken()
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user,
        isLoading,
        isDemoMode,
        login,
        register,
        logout,
        enterDemoMode,
        exitDemoMode,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
