import React, { useEffect, useId, useRef } from 'react'
import {
  BarChart3,
  Bot,
  BrainCircuit,
  LayoutDashboard,
  Mic,
  MoreHorizontal,
} from 'lucide-react'
import { NavRouteId } from '../../types/ui'

interface MobileBottomNavigationProps {
  currentRoute: NavRouteId
  onNavigate: (route: NavRouteId) => void
  onOpenMore: () => void
}

export const MobileBottomNavigation: React.FC<MobileBottomNavigationProps> = ({
  currentRoute,
  onNavigate,
  onOpenMore,
}) => {
  const tabs: { id: NavRouteId; label: string; icon: React.ReactNode }[] = [
    { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard size={20} /> },
    { id: 'practice', label: 'Practice', icon: <BrainCircuit size={20} /> },
    { id: 'mock-interview', label: 'Interview', icon: <Mic size={20} /> },
    { id: 'ai-coach', label: 'Coach', icon: <Bot size={20} /> },
    { id: 'analytics', label: 'Analytics', icon: <BarChart3 size={20} /> },
  ]

  return (
    <nav className="mobile-bottom-nav" aria-label="Mobile navigation">
      {tabs.map((tab) => {
        const isActive = currentRoute === tab.id
        return (
          <button
            key={tab.id}
            className={`mobile-nav-item ${isActive ? 'active' : ''}`}
            onClick={() => onNavigate(tab.id)}
            aria-label={tab.label}
            aria-current={isActive ? 'page' : undefined}
          >
            {tab.icon}
            <span>{tab.label}</span>
          </button>
        )
      })}
      <button
        className="mobile-nav-item"
        onClick={onOpenMore}
        aria-label="More navigation options"
      >
        <MoreHorizontal size={20} />
        <span>More</span>
      </button>
    </nav>
  )
}

interface MobileDrawerProps {
  isOpen: boolean
  onClose: () => void
  currentRoute: NavRouteId
  onNavigate: (route: NavRouteId) => void
}

const FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'

export const MobileDrawer: React.FC<MobileDrawerProps> = ({
  isOpen,
  onClose,
  currentRoute,
  onNavigate,
}) => {
  const drawerRef = useRef<HTMLDivElement>(null)
  const previousActiveElement = useRef<HTMLElement | null>(null)
  const uniqueId = useId()
  const titleId = `mobile-drawer-title-${uniqueId}`

  useEffect(() => {
    if (!isOpen) return

    previousActiveElement.current = document.activeElement as HTMLElement
    document.body.style.overflow = 'hidden'

    const focusTimeout = setTimeout(() => {
      if (drawerRef.current) {
        const focusable = drawerRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
        if (focusable.length > 0) focusable[0].focus()
      }
    }, 50)

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.stopPropagation()
        onClose()
        return
      }

      if (e.key === 'Tab' && drawerRef.current) {
        const focusables = Array.from(
          drawerRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
        ).filter((el) => el.offsetParent !== null)

        if (focusables.length === 0) {
          e.preventDefault()
          return
        }

        const first = focusables[0]
        const last = focusables[focusables.length - 1]

        if (e.shiftKey) {
          if (document.activeElement === first || !drawerRef.current.contains(document.activeElement)) {
            e.preventDefault()
            last.focus()
          }
        } else {
          if (document.activeElement === last) {
            e.preventDefault()
            first.focus()
          }
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      clearTimeout(focusTimeout)
      document.body.style.overflow = ''
      window.removeEventListener('keydown', handleKeyDown)
      if (previousActiveElement.current && typeof previousActiveElement.current.focus === 'function') {
        previousActiveElement.current.focus()
      }
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  const extraLinks: { id: NavRouteId; label: string }[] = [
    { id: 'question-bank', label: 'Question Bank' },
    { id: 'resume', label: 'Resume Builder' },
    { id: 'progress', label: 'Milestones & Progress' },
    { id: 'bookmarks', label: 'Saved Bookmarks' },
    { id: 'settings', label: 'Settings & Account' },
  ]

  return (
    <div
      className="modal-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
      role="presentation"
      style={{ padding: 0, justifyContent: 'flex-start' }}
    >
      <div
        ref={drawerRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        style={{
          width: '80%',
          maxWidth: '320px',
          height: '100%',
          backgroundColor: 'var(--bg-surface)',
          padding: 'var(--space-6)',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: 'var(--shadow-xl)',
          animation: 'slideInLeft 200ms ease-out',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexShrink: 0 }}>
          <h3 id={titleId} style={{ fontSize: '1.2rem', color: 'var(--text-primary)' }}>
            Navigation
          </h3>
          <button
            onClick={onClose}
            className="icon-btn icon-btn-ghost icon-btn-sm"
            aria-label="Close navigation menu"
            style={{ minWidth: '36px', minHeight: '36px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
          >
            ✕
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: 1, overflowY: 'auto' }}>
          {extraLinks.map((link) => (
            <button
              key={link.id}
              className={`nav-item ${currentRoute === link.id ? 'active' : ''}`}
              onClick={() => {
                onNavigate(link.id)
                onClose()
              }}
              style={{ width: '100%', background: 'none', textAlign: 'left', minHeight: '44px' }}
            >
              {link.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
