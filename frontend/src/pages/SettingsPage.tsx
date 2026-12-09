import React, { useState } from 'react'
import {
  KeyRound,
  LogOut,
  Moon,
  Sun,
} from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Avatar, Badge, Button, Card, Input, Toggle } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { NavRouteId } from '../types/ui'

export const SettingsPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const { user, logout, isDemoMode } = useAuth()
  const { theme, toggleTheme } = useTheme()

  const [notificationsEnabled, setNotificationsEnabled] = useState(true)
  const [voiceFeedbackEnabled, setVoiceFeedbackEnabled] = useState(true)

  return (
    <PageContainer>
      <PageHeader
        title="Settings & Account Configuration"
        subtitle="Manage your platform profile, security credentials, appearance themes, and coaching preferences."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Settings' }]}
        onNavigate={onNavigate}
      />

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)', maxWidth: '800px' }}>
        {/* User Identity Card */}
        <Card title="Candidate Profile Information" subtitle="Manage your verified account identity and profile details">
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-5)', paddingBottom: 'var(--space-4)', borderBottom: '1px solid var(--border-subtle)', marginBottom: 'var(--space-4)' }}>
            <Avatar name={user?.full_name || user?.email} size="lg" status="online" />
            <div style={{ flex: 1 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <h3 style={{ fontSize: '1.2rem', color: 'var(--text-primary)' }}>
                  {user?.full_name || 'Candidate Account'}
                </h3>
                <Badge variant="primary">{user?.role.toUpperCase()}</Badge>
                {isDemoMode && <Badge variant="warning">Demo Session</Badge>}
              </div>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{user?.email}</p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-4)' }}>
            <Input label="Full Name" value={user?.full_name || ''} readOnly />
            <Input label="Registered Email" value={user?.email || ''} readOnly />
            <Input label="Account Identifier" value={user?.id || ''} readOnly />
            <Input
              label="Account Verification Status"
              value={user?.is_verified ? 'Verified Candidate' : 'Active Account'}
              readOnly
            />
          </div>
        </Card>

        {/* Appearance & Theme System */}
        <Card title="Appearance & Theme System" subtitle="Full support for Dark and Light modes with token persistence">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: 'var(--space-3) 0' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              {theme === 'dark' ? (
                <Moon size={22} style={{ color: 'var(--primary)' }} />
              ) : (
                <Sun size={22} style={{ color: 'var(--accent-amber)' }} />
              )}
              <div>
                <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>
                  {theme === 'dark' ? 'Dark Mode (Active)' : 'Light Mode (Active)'}
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  {theme === 'dark'
                    ? 'Deep navy backgrounds with indigo accents and soft shadows.'
                    : 'Clean white surfaces with high contrast and readable typography.'}
                </div>
              </div>
            </div>

            <Button variant="secondary" size="sm" onClick={toggleTheme}>
              Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
            </Button>
          </div>
        </Card>

        {/* Preferences Toggles */}
        <Card title="AI Coaching & Notification Preferences" subtitle="Customize session telemetry">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)', padding: 'var(--space-2) 0' }}>
            <Toggle
              label="Real-Time Audio Coaching Feedback"
              description="Receive subtle live cues on speech pace and answer structure during mock interviews."
              checked={voiceFeedbackEnabled}
              onChange={setVoiceFeedbackEnabled}
            />

            <div style={{ height: '1px', backgroundColor: 'var(--border-subtle)' }} />

            <Toggle
              label="Practice & Milestone Email Notifications"
              description="Daily streak reminders and weekly competency progress digest."
              checked={notificationsEnabled}
              onChange={setNotificationsEnabled}
            />
          </div>
        </Card>

        {/* Security & Authentication */}
        <Card title="Authentication & Security Credentials" subtitle="Enterprise-grade token encryption & access controls">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: 'var(--space-3) var(--space-4)',
                backgroundColor: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
                <KeyRound size={18} style={{ color: 'var(--primary)' }} />
                <span style={{ fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                  Protected with industry-standard salted hash encryption
                </span>
              </div>
              <Badge variant="success">Protected</Badge>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 'var(--space-2)' }}>
              <Button variant="danger" onClick={logout} leftIcon={<LogOut size={16} />}>
                Sign Out of Platform
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </PageContainer>
  )
}
