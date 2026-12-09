import React, { useState } from 'react'
import { ArrowRight, Lock, Mail, ShieldCheck, Sparkles, User as UserIcon } from 'lucide-react'
import { ThemeToggle } from '../components/layout/ThemeToggle'
import { Alert, Button, Card, Input } from '../components/ui'
import { useAuth } from '../context/AuthContext'

export const AuthPage: React.FC = () => {
  const { login, register, enterDemoMode } = useAuth()
  const [activeTab, setActiveTab] = useState<'login' | 'register'>('login')

  // Form states
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login({ email, password })
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('Login failed. Please check your credentials.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await register({ full_name: fullName, email, password })
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('Registration failed. Ensure password meets strength requirements.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 'var(--space-6)',
        backgroundColor: 'var(--bg-base)',
        position: 'relative',
      }}
    >
      {/* Floating Theme Toggle in Top Right */}
      <div style={{ position: 'absolute', top: '1.5rem', right: '1.5rem' }}>
        <ThemeToggle />
      </div>

      <div style={{ width: '100%', maxWidth: '440px', display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
        {/* Brand Header */}
        <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <div
            style={{
              width: '52px',
              height: '52px',
              borderRadius: 'var(--radius-xl)',
              background: 'linear-gradient(135deg, var(--primary-500), var(--accent-purple))',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#ffffff',
              boxShadow: '0 8px 24px var(--primary-glow)',
              marginBottom: 'var(--space-4)',
            }}
          >
            <Sparkles size={28} />
          </div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700, letterSpacing: '-0.02em', color: 'var(--text-primary)' }}>
            AI Interview Intelligence
          </h1>
          <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Production-grade candidate coaching & evaluation platform
          </p>
        </div>

        {/* Auth Card with Tabs */}
        <Card padding="lg">
          {/* Tab Switcher */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '4px',
              backgroundColor: 'var(--bg-surface-elevated)',
              padding: '4px',
              borderRadius: 'var(--radius-md)',
              marginBottom: 'var(--space-5)',
            }}
          >
            <button
              onClick={() => {
                setActiveTab('login')
                setError(null)
              }}
              style={{
                padding: '8px 0',
                border: 'none',
                borderRadius: 'var(--radius-sm)',
                backgroundColor: activeTab === 'login' ? 'var(--bg-surface)' : 'transparent',
                color: activeTab === 'login' ? 'var(--text-primary)' : 'var(--text-muted)',
                fontWeight: activeTab === 'login' ? 600 : 500,
                fontSize: '0.88rem',
                cursor: 'pointer',
                transition: 'all var(--transition-fast)',
                boxShadow: activeTab === 'login' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              Sign In
            </button>
            <button
              onClick={() => {
                setActiveTab('register')
                setError(null)
              }}
              style={{
                padding: '8px 0',
                border: 'none',
                borderRadius: 'var(--radius-sm)',
                backgroundColor: activeTab === 'register' ? 'var(--bg-surface)' : 'transparent',
                color: activeTab === 'register' ? 'var(--text-primary)' : 'var(--text-muted)',
                fontWeight: activeTab === 'register' ? 600 : 500,
                fontSize: '0.88rem',
                cursor: 'pointer',
                transition: 'all var(--transition-fast)',
                boxShadow: activeTab === 'register' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div style={{ marginBottom: 'var(--space-4)' }}>
              <Alert variant="danger" onClose={() => setError(null)}>
                {error}
              </Alert>
            </div>
          )}

          {activeTab === 'login' ? (
            <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              <Input
                label="Email Address"
                type="email"
                required
                value={email}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setEmail(e.target.value)}
                placeholder="candidate@example.com"
                leftIcon={<Mail size={16} />}
                disabled={loading}
              />
              <Input
                label="Password"
                type="password"
                required
                value={password}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setPassword(e.target.value)}
                placeholder="••••••••"
                leftIcon={<Lock size={16} />}
                disabled={loading}
              />
              <Button
                type="submit"
                variant="primary"
                isLoading={loading}
                disabled={loading || !email || !password}
                style={{ width: '100%', marginTop: 'var(--space-2)' }}
              >
                Sign In to Platform
              </Button>
            </form>
          ) : (
            <form onSubmit={handleRegister} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              <Input
                label="Full Legal Name"
                type="text"
                required
                value={fullName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFullName(e.target.value)}
                placeholder="Alex Mercer"
                leftIcon={<UserIcon size={16} />}
                disabled={loading}
              />
              <Input
                label="Email Address"
                type="email"
                required
                value={email}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setEmail(e.target.value)}
                placeholder="candidate@example.com"
                leftIcon={<Mail size={16} />}
                disabled={loading}
              />
              <Input
                label="Password"
                type="password"
                required
                value={password}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setPassword(e.target.value)}
                placeholder="Min 8 chars, 1 upper, 1 digit, 1 symbol"
                helperText="Must include 8+ chars, uppercase, digit, and symbol"
                leftIcon={<Lock size={16} />}
                disabled={loading}
              />
              <Button
                type="submit"
                variant="primary"
                isLoading={loading}
                disabled={loading || !fullName || !email || !password}
                style={{ width: '100%', marginTop: 'var(--space-2)' }}
              >
                Register Candidate Account
              </Button>
            </form>
          )}

          {/* Quick Demo Preview Access Divider */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              margin: 'var(--space-5) 0 var(--space-4) 0',
              gap: 'var(--space-3)',
            }}
          >
            <div style={{ flex: 1, height: '1px', backgroundColor: 'var(--border-subtle)' }} />
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Instant Preview
            </span>
            <div style={{ flex: 1, height: '1px', backgroundColor: 'var(--border-subtle)' }} />
          </div>

          <Button
            type="button"
            variant="outline"
            onClick={enterDemoMode}
            style={{ width: '100%' }}
            leftIcon={<Sparkles size={16} style={{ color: 'var(--accent-purple)' }} />}
            rightIcon={<ArrowRight size={16} />}
          >
            Explore Demo Platform
          </Button>
        </Card>

        {/* Security Trust Footnote */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', fontSize: '0.78rem', color: 'var(--text-muted)' }}>
          <ShieldCheck size={16} style={{ color: 'var(--accent-emerald)' }} />
          <span>Protected with enterprise-grade session encryption</span>
        </div>
      </div>
    </div>
  )
}
