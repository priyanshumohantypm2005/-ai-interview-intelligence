import React, { useState } from 'react'
import {
  Bell,
  ChevronDown,
  LogOut,
  Menu,
  Search,
  Settings,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { NavRouteId } from '../../types/ui'
import { Avatar } from '../ui/Badge'
import { ThemeToggle } from './ThemeToggle'

export interface TopbarProps {
  onToggleMobileSidebar?: () => void
  onOpenMobileDrawer?: () => void
  onNavigate: (route: NavRouteId) => void
}

export const Topbar: React.FC<TopbarProps> = ({
  onToggleMobileSidebar,
  onOpenMobileDrawer,
  onNavigate,
}) => {
  const { user, logout } = useAuth()
  const [profileOpen, setProfileOpen] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)

  const handleMobileMenu = () => {
    if (onOpenMobileDrawer) {
      onOpenMobileDrawer()
    } else if (onToggleMobileSidebar) {
      onToggleMobileSidebar()
    }
  }

  const notifications = [
    {
      id: 'n-1',
      title: 'Interview Diagnostic Ready',
      desc: 'System Design simulation scoring +84% ready for review.',
      time: '12m ago',
      unread: true,
    },
    {
      id: 'n-2',
      title: 'AI Coach Milestone Unlocked',
      desc: 'Concurrency and Deadlock Prevention module completed.',
      time: '2h ago',
      unread: false,
    },
  ]

  const candidateDisplayName =
    user?.full_name?.trim() ||
    (user?.email ? user.email.split('@')[0].charAt(0).toUpperCase() + user.email.split('@')[0].slice(1) : 'Candidate')

  return (
    <header className="topbar">
      {/* Left: Mobile Toggle & Command Search Bar */}
      <div className="topbar-left">
        <button
          onClick={handleMobileMenu}
          className="icon-btn mobile-menu-toggle"
          title="Open Navigation"
          aria-label="Open Navigation"
        >
          <Menu size={18} />
        </button>

        {/* Command Palette Style Search */}
        <div
          className="command-bar-search"
          onClick={() => onNavigate('practice')}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault()
              onNavigate('practice')
            }
          }}
          role="button"
          tabIndex={0}
          aria-label="Search questions, skills, and interviews"
        >
          <Search size={15} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
          <span className="command-bar-text">Search questions, skills, interviews...</span>
          <span className="kbd-shortcut">⌘K</span>
        </div>
      </div>

      {/* Right: AI Status, Notifications, Theme Switch & Profile */}
      <div className="topbar-right">
        {/* Neural Engine Active Pill */}
        <div
          className="topbar-neural-pill"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            padding: '3px 10px',
            borderRadius: 'var(--radius-full)',
            backgroundColor: 'rgba(91, 91, 247, 0.08)',
            border: '1px solid rgba(91, 91, 247, 0.22)',
            fontSize: '0.74rem',
            fontWeight: 600,
            color: 'var(--primary)',
          }}
        >
          <span style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: 'var(--color-success)', display: 'inline-block' }} />
          <span>Neural Engine v2.4</span>
        </div>

        {/* Theme Switcher */}
        <ThemeToggle />

        {/* Notification Bell */}
        <div style={{ position: 'relative' }}>
          <button
            className="icon-btn"
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            title="Notifications"
            aria-label="Notifications"
            aria-expanded={notificationsOpen}
          >
            <Bell size={17} />
            <span
              style={{
                position: 'absolute',
                top: '6px',
                right: '6px',
                width: '7px',
                height: '7px',
                borderRadius: '50%',
                backgroundColor: 'var(--ai-indigo)',
              }}
            />
          </button>

          {notificationsOpen && (
            <div
              style={{
                position: 'absolute',
                top: '100%',
                right: 0,
                marginTop: '8px',
                width: '320px',
                backgroundColor: 'var(--bg-surface)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-lg)',
                boxShadow: 'var(--shadow-xl)',
                padding: 'var(--space-4)',
                zIndex: 60,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontWeight: 600, fontSize: '0.9rem' }}>Activity & Alerts</span>
                <span style={{ fontSize: '0.75rem', color: 'var(--primary)', cursor: 'pointer' }}>Mark all read</span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    style={{
                      padding: '8px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                    }}
                  >
                    <div style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>{n.title}</div>
                    <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>{n.desc}</div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: '2px' }}>{n.time}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Profile Avatar Dropdown */}
        <div style={{ position: 'relative' }}>
          <button
            onClick={() => setProfileOpen(!profileOpen)}
            aria-label="User account menu"
            aria-expanded={profileOpen}
            aria-haspopup="true"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              padding: '2px',
              borderRadius: 'var(--radius-full)',
              minHeight: '36px',
            }}
          >
            <Avatar name={candidateDisplayName} size="sm" />
            <ChevronDown size={14} style={{ color: 'var(--text-muted)' }} />
          </button>

          {profileOpen && (
            <div
              style={{
                position: 'absolute',
                top: '100%',
                right: 0,
                marginTop: '8px',
                width: '210px',
                backgroundColor: 'var(--bg-surface)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-lg)',
                boxShadow: 'var(--shadow-xl)',
                padding: 'var(--space-2)',
                zIndex: 60,
              }}
            >
              <div style={{ padding: '8px 10px', borderBottom: '1px solid var(--border-subtle)', marginBottom: '4px' }}>
                <div style={{ fontWeight: 600, fontSize: '0.86rem', color: 'var(--text-primary)' }}>
                  {candidateDisplayName}
                </div>
                <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {user?.email || 'candidate@example.com'}
                </div>
              </div>

              <button
                onClick={() => {
                  setProfileOpen(false)
                  onNavigate('settings')
                }}
                className="btn btn-ghost btn-sm"
                style={{ width: '100%', justifyContent: 'flex-start', padding: '6px 10px' }}
              >
                <Settings size={14} /> Profile & Settings
              </button>

              <button
                onClick={() => {
                  setProfileOpen(false)
                  logout()
                }}
                className="btn btn-ghost btn-sm"
                style={{ width: '100%', justifyContent: 'flex-start', padding: '6px 10px', color: 'var(--color-danger)' }}
              >
                <LogOut size={14} /> Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
