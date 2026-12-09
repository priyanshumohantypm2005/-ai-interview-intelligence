import React from 'react'

export interface BadgeProps {
  children: React.ReactNode
  variant?: 'primary' | 'success' | 'warning' | 'danger' | 'info' | 'purple' | 'cyan'
  size?: 'sm' | 'md'
  dot?: boolean
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  dot = false,
  className = '',
}) => {
  return (
    <span className={`badge badge-${variant} badge-${size} ${className}`}>
      {dot && (
        <span
          style={{
            width: '6px',
            height: '6px',
            borderRadius: '50%',
            backgroundColor: 'currentColor',
          }}
        />
      )}
      {children}
    </span>
  )
}

export interface AvatarProps {
  src?: string | null
  name?: string | null
  size?: 'sm' | 'md' | 'lg' | 'xl'
  status?: 'online' | 'busy' | 'offline'
  className?: string
}

export const Avatar: React.FC<AvatarProps> = ({
  src,
  name,
  size = 'md',
  status,
  className = '',
}) => {
  const sizePx = { sm: 32, md: 40, lg: 52, xl: 64 }[size]
  const initials = name
    ? name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .substring(0, 2)
        .toUpperCase()
    : 'U'

  return (
    <div
      className={`avatar avatar-${size} ${className}`}
      style={{
        width: `${sizePx}px`,
        height: `${sizePx}px`,
        borderRadius: '50%',
        backgroundColor: 'var(--primary-muted)',
        border: '1px solid var(--border-default)',
        color: 'var(--primary)',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontWeight: 700,
        fontSize: size === 'sm' ? '0.75rem' : size === 'lg' ? '1.25rem' : '0.95rem',
        position: 'relative',
        flexShrink: 0,
        overflow: 'visible',
      }}
    >
      {src ? (
        <img
          src={src}
          alt={name || 'Avatar'}
          style={{ width: '100%', height: '100%', borderRadius: '50%', objectFit: 'cover' }}
        />
      ) : (
        <span>{initials}</span>
      )}
      {status && (
        <span
          style={{
            position: 'absolute',
            bottom: '0px',
            right: '0px',
            width: `${Math.max(8, sizePx * 0.25)}px`,
            height: `${Math.max(8, sizePx * 0.25)}px`,
            borderRadius: '50%',
            backgroundColor:
              status === 'online'
                ? 'var(--accent-emerald)'
                : status === 'busy'
                ? 'var(--accent-rose)'
                : 'var(--text-muted)',
            border: '2px solid var(--bg-surface)',
          }}
        />
      )}
    </div>
  )
}

export interface TabItem {
  id: string
  label: string
  badge?: string | number
  icon?: React.ReactNode
}

export interface TabsProps {
  tabs: TabItem[]
  activeTab: string
  onChange: (tabId: string) => void
  variant?: 'pill' | 'underline'
  className?: string
}

export const Tabs: React.FC<TabsProps> = ({
  tabs,
  activeTab,
  onChange,
  variant = 'pill',
  className = '',
}) => {
  return (
    <div
      className={`tabs-container tabs-${variant} ${className}`}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: variant === 'pill' ? '0.5rem' : '1.5rem',
        borderBottom: variant === 'underline' ? '1px solid var(--border-subtle)' : 'none',
        overflowX: 'auto',
        paddingBottom: variant === 'underline' ? '0' : '0',
      }}
      role="tablist"
    >
      {tabs.map((tab) => {
        const isActive = tab.id === activeTab
        return (
          <button
            key={tab.id}
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(tab.id)}
            style={{
              background:
                variant === 'pill'
                  ? isActive
                    ? 'var(--primary)'
                    : 'var(--bg-surface-elevated)'
                  : 'none',
              color: isActive
                ? variant === 'pill'
                  ? '#ffffff'
                  : 'var(--primary)'
                : 'var(--text-secondary)',
              border: variant === 'pill' ? '1px solid' : 'none',
              borderColor:
                variant === 'pill'
                  ? isActive
                    ? 'var(--primary)'
                    : 'var(--border-subtle)'
                  : 'transparent',
              borderBottom:
                variant === 'underline'
                  ? `2px solid ${isActive ? 'var(--primary)' : 'transparent'}`
                  : undefined,
              borderRadius: variant === 'pill' ? 'var(--radius-full)' : '0',
              padding: variant === 'pill' ? '0.4rem 1rem' : '0.65rem 0.25rem',
              fontSize: '0.875rem',
              fontWeight: isActive ? 600 : 500,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.5rem',
              transition: 'all var(--transition-fast)',
              whiteSpace: 'nowrap',
              outline: 'none',
            }}
          >
            {tab.icon && <span>{tab.icon}</span>}
            {tab.label}
            {tab.badge !== undefined && (
              <span
                style={{
                  fontSize: '0.72rem',
                  padding: '1px 6px',
                  borderRadius: '9999px',
                  backgroundColor: isActive
                    ? 'rgba(255, 255, 255, 0.25)'
                    : 'var(--bg-surface-hover)',
                  color: 'inherit',
                }}
              >
                {tab.badge}
              </span>
            )}
          </button>
        )
      })}
    </div>
  )
}
