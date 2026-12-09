import React from 'react'
import {
  Award,
  BookOpen,
  Bookmark,
  Bot,
  Building2,
  ChevronLeft,
  ChevronRight,
  Code2,
  FileText,
  HelpCircle,
  LayoutDashboard,
  LineChart,
  MessageSquareQuote,
  Mic,
  Radio,
  Settings,
  Sparkles,
  Target,
} from 'lucide-react'
import { DEMO_STATS } from '../../services/mockData'
import { useAuth } from '../../context/AuthContext'
import { NavItemConfig, NavRouteId } from '../../types/ui'
import { ProgressBar } from '../ui/Card'

export interface SidebarProps {
  currentRoute: NavRouteId
  onNavigate: (route: NavRouteId) => void
  isCollapsed?: boolean
  collapsed?: boolean
  onToggleCollapse: () => void
  mobileOpen?: boolean
  onCloseMobile?: () => void
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentRoute,
  onNavigate,
  isCollapsed,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) => {
  const { isDemoMode } = useAuth()
  const isCol = isCollapsed ?? collapsed ?? false

  const intelligenceNavItems: NavItemConfig[] = [
    { id: 'dashboard', label: 'Command Center', iconName: 'LayoutDashboard' },
    { id: 'mock-interview', label: 'Mock Interview', iconName: 'Mic', badge: 'AI', badgeVariant: 'primary' },
    { id: 'voice-interview', label: 'Voice Interview', iconName: 'Radio', badge: 'VOICE', badgeVariant: 'accent' },
    { id: 'coding-interview', label: 'Coding Interview', iconName: 'Code2', badge: 'CODE', badgeVariant: 'primary' },
    { id: 'company-prep', label: 'Company & Job Prep', iconName: 'Building2', badge: 'RAG', badgeVariant: 'accent' },
    { id: 'ai-coach', label: 'AI Coach', iconName: 'Bot', badge: '2.4', badgeVariant: 'accent' },
    { id: 'communication-coaching', label: 'Communication Coach', iconName: 'MessageSquareQuote', badge: 'ADAPTIVE', badgeVariant: 'accent' },
    { id: 'practice', label: 'Practice Drills', iconName: 'BookOpen' },
    { id: 'question-bank', label: 'Question Bank', iconName: 'HelpCircle' },
    { id: 'analytics', label: 'Intelligence Analytics', iconName: 'LineChart' },
    { id: 'resume', label: 'Resume Intelligence', iconName: 'FileText', badge: '86%', badgeVariant: 'success' },
    { id: 'progress', label: 'Milestones', iconName: 'Target' },
  ]

  const workspaceNavItems: NavItemConfig[] = [
    { id: 'bookmarks', label: 'Bookmarks', iconName: 'Bookmark' },
    { id: 'settings', label: 'Settings', iconName: 'Settings' },
  ]

  const renderIcon = (name: string, size = 18) => {
    switch (name) {
      case 'LayoutDashboard': return <LayoutDashboard size={size} />
      case 'Mic': return <Mic size={size} />
      case 'Radio': return <Radio size={size} />
      case 'Code2': return <Code2 size={size} />
      case 'Building2': return <Building2 size={size} />
      case 'Bot': return <Bot size={size} />
      case 'MessageSquareQuote': return <MessageSquareQuote size={size} />
      case 'BookOpen': return <BookOpen size={size} />
      case 'HelpCircle': return <HelpCircle size={size} />
      case 'LineChart': return <LineChart size={size} />
      case 'FileText': return <FileText size={size} />
      case 'Target': return <Target size={size} />
      case 'Bookmark': return <Bookmark size={size} />
      case 'Settings': return <Settings size={size} />
      default: return <Award size={size} />
    }
  }

  const handleItemClick = (id: NavRouteId) => {
    onNavigate(id)
    if (mobileOpen && onCloseMobile) {
      onCloseMobile()
    }
  }

  return (
    <aside className={`sidebar ${isCol ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
      {/* Brand Header */}
      <div className="sidebar-header">
        <a
          href="#dashboard"
          className="sidebar-brand"
          onClick={(e) => {
            e.preventDefault()
            handleItemClick('dashboard')
          }}
          style={{ gap: '10px' }}
        >
          <div className="sidebar-brand-icon">
            <Sparkles size={16} />
          </div>
          {!isCol && (
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <span style={{ fontSize: '0.98rem', fontWeight: 700, lineHeight: 1.15, color: 'var(--text-primary)' }}>
                InterviewOS
              </span>
              <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 500, letterSpacing: '-0.01em' }}>
                AI Interview Intelligence
              </span>
            </div>
          )}
        </a>

        <button
          onClick={onToggleCollapse}
          className="icon-btn"
          style={{ width: '26px', height: '26px', minHeight: '26px', padding: 0 }}
          title={isCol ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-label={isCol ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCol ? <ChevronRight size={13} /> : <ChevronLeft size={13} />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="sidebar-nav">
        {!isCol && <div className="nav-section-title">INTELLIGENCE</div>}
        {intelligenceNavItems.map((item) => {
          const isActive = currentRoute === item.id
          return (
            <button
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => handleItemClick(item.id)}
              title={isCol ? item.label : undefined}
            >
              <div className="nav-item-icon">{renderIcon(item.iconName)}</div>
              {!isCol && <span>{item.label}</span>}
              {!isCol && item.badge && (
                <span
                  className="nav-item-badge"
                  style={{
                    backgroundColor:
                      item.badge === 'AI'
                        ? 'rgba(91, 91, 247, 0.08)'
                        : item.badge === '2.4'
                        ? 'rgba(124, 58, 237, 0.08)'
                        : 'rgba(16, 185, 129, 0.08)',
                    color:
                      item.badge === 'AI'
                        ? 'var(--primary)'
                        : item.badge === '2.4'
                        ? 'var(--ai-violet)'
                        : 'var(--color-success)',
                  }}
                >
                  {item.badge}
                </span>
              )}
            </button>
          )
        })}

        {!isCol && <div className="nav-section-title">WORKSPACE</div>}
        {workspaceNavItems.map((item) => {
          const isActive = currentRoute === item.id
          return (
            <button
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => handleItemClick(item.id)}
              title={isCol ? item.label : undefined}
            >
              <div className="nav-item-icon">{renderIcon(item.iconName)}</div>
              {!isCol && <span>{item.label}</span>}
            </button>
          )
        })}
      </nav>

      {/* Candidate Readiness Footer Card */}
      {!isCol && (
        <div className="sidebar-footer">
          <div
            style={{
              padding: '12px 14px',
              backgroundColor: 'var(--bg-surface-elevated)',
              borderRadius: '10px',
              border: '1px solid var(--border-default)',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Sparkles size={13} style={{ color: 'var(--primary)' }} />
              <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                {isDemoMode ? 'Candidate Readiness' : 'Telemetry Mode'}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
              <span className="tabular-nums" style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--text-primary)', lineHeight: 1 }}>
                {isDemoMode ? `${DEMO_STATS.readinessScore}%` : 'Active'}
              </span>
              <span style={{ fontSize: '0.74rem', fontWeight: 700, color: isDemoMode ? 'var(--color-success)' : 'var(--primary)' }}>
                {isDemoMode ? '+6.2%' : 'Neural OS'}
              </span>
            </div>

            <ProgressBar value={isDemoMode ? DEMO_STATS.readinessScore : 100} showValue={false} height={5} color="var(--primary)" />

            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 500 }}>
              {isDemoMode ? 'Senior Tier' : 'Continuous Calibration'}
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}
