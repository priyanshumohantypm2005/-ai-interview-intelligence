import React, { useState } from 'react'
import { register } from '../services/authApi'
import { User } from '../types/auth'

interface RegisterFormProps {
  onSuccess: (user: User, token: string) => void
  onSwitchToLogin: () => void
}

export const RegisterForm: React.FC<RegisterFormProps> = ({
  onSuccess,
  onSwitchToLogin,
}) => {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      const response = await register({
        full_name: fullName,
        email,
        password,
      })
      onSuccess(response.data.user, response.data.access_token)
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('Registration failed. Please check your inputs.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-card">
      <div className="auth-header">
        <h2>Create Candidate Account</h2>
        <p>Start your AI-powered interview coaching journey</p>
      </div>

      {error && <div className="alert-box error">{error}</div>}

      <form onSubmit={handleSubmit} className="auth-form">
        <div className="form-group">
          <label htmlFor="reg-fullname">Full Legal Name</label>
          <input
            id="reg-fullname"
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Alex Mercer"
            disabled={loading}
          />
        </div>

        <div className="form-group">
          <label htmlFor="reg-email">Email Address</label>
          <input
            id="reg-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="candidate@example.com"
            disabled={loading}
          />
        </div>

        <div className="form-group">
          <label htmlFor="reg-password">Password</label>
          <input
            id="reg-password"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Min 8 chars, 1 upper, 1 digit, 1 symbol"
            disabled={loading}
          />
          <small className="form-hint">
            Must contain 8+ characters, uppercase, lowercase, digit, and symbol.
          </small>
        </div>

        <button
          type="submit"
          className="btn-primary"
          disabled={loading || !fullName || !email || !password}
        >
          {loading ? 'Creating Account...' : 'Register Candidate Account'}
        </button>
      </form>

      <div className="auth-footer">
        <span>Already have an account?</span>
        <button
          type="button"
          className="btn-link"
          onClick={onSwitchToLogin}
          disabled={loading}
        >
          Sign In Instead
        </button>
      </div>
    </div>
  )
}
