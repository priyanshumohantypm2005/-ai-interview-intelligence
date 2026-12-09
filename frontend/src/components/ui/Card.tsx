import React, { memo } from 'react'
import { MiniSparkline } from '../charts/ChartContainer'

export interface CardProps {
  title?: string
  subtitle?: string
  action?: React.ReactNode
  children: React.ReactNode
  interactive?: boolean
  className?: string
  onClick?: () => void
  headerBorder?: boolean
  padding?: 'none' | 'sm' | 'md' | 'lg'
  style?: React.CSSProperties
}

export const Card: React.FC<CardProps> = memo(({
  title,
  subtitle,
  action,
  children,
  interactive = false,
  className = '',
  onClick,
  headerBorder = false,
  padding = 'md',
  style,
}) => {
  const paddingStyle = {
    none: '0',
    sm: 'var(--space-4)',
    md: 'var(--space-6)',
    lg: 'var(--space-8)',
  }[padding]

  return (
    <div
      className={`card ${interactive ? 'interactive' : ''} ${className}`}
      onClick={onClick}
      style={{ padding: paddingStyle, cursor: interactive ? 'pointer' : 'default', ...style }}
    >
      {(title || action) && (
        <div
          className="card-header"
          style={{
            borderBottom: headerBorder ? '1px solid var(--border-subtle)' : 'none',
            paddingBottom: headerBorder ? 'var(--space-4)' : '0',
          }}
        >
          <div>
            {title && <h3 className="card-title">{title}</h3>}
            {subtitle && <p className="card-subtitle">{subtitle}</p>}
          </div>
          {action && <div className="card-action">{action}</div>}
        </div>
      )}
      {children}
    </div>
  )
})

Card.displayName = 'Card'

export interface StatCardProps {
  label: string
  value: string | number
  change?: string
  trend?: 'up' | 'down' | 'neutral'
  icon?: React.ReactNode
  accentColor?: string
  description?: string
  sparklineData?: number[]
  onClick?: () => void
}

export const StatCard: React.FC<StatCardProps> = memo(({
  label,
  value,
  change,
  trend,
  icon,
  accentColor = 'var(--primary)',
  description,
  sparklineData,
  onClick,
}) => {
  return (
    <Card interactive={!!onClick} onClick={onClick} className="stat-card">
      <div className="stat-card-top">
        <span className="stat-card-label">{label}</span>
        {icon && (
          <div
            className="stat-card-icon"
            style={{
              backgroundColor: `${accentColor}18`,
              color: accentColor,
            }}
          >
            {icon}
          </div>
        )}
      </div>

      <div className="stat-card-value-row">
        <div className="stat-card-value tabular-nums">{value}</div>
        {sparklineData && (
          <MiniSparkline data={sparklineData} color={accentColor} width={64} height={26} />
        )}
      </div>

      {(change || description) && (
        <div className="stat-card-footer">
          {change && (
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '2px',
                fontWeight: 600,
                color:
                  trend === 'up'
                    ? 'var(--success-text)'
                    : trend === 'down'
                    ? 'var(--danger-text)'
                    : 'var(--text-muted)',
              }}
            >
              {trend === 'up' && '↑'}
              {trend === 'down' && '↓'}
              {change}
            </span>
          )}
          {description && (
            <span style={{ color: 'var(--text-muted)' }}>{description}</span>
          )}
        </div>
      )}
    </Card>
  )
})

StatCard.displayName = 'StatCard'

export interface ProgressBarProps {
  value: number
  max?: number
  label?: string
  showValue?: boolean
  color?: string
  height?: number
  className?: string
}

export const ProgressBar: React.FC<ProgressBarProps> = memo(({
  value,
  max = 100,
  label,
  showValue = true,
  color = 'var(--primary)',
  height = 8,
  className = '',
}) => {
  const percentage = Math.min(100, Math.max(0, Math.round((value / max) * 100)))

  return (
    <div className={`progress-bar-container ${className}`} style={{ width: '100%' }}>
      {(label || showValue) && (
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: '0.82rem',
            marginBottom: '4px',
            color: 'var(--text-secondary)',
          }}
        >
          {label && <span style={{ fontWeight: 500 }}>{label}</span>}
          {showValue && <span className="tabular-nums" style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{percentage}%</span>}
        </div>
      )}
      <div
        style={{
          width: '100%',
          height: `${height}px`,
          backgroundColor: 'var(--bg-surface-elevated)',
          borderRadius: '9999px',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${percentage}%`,
            height: '100%',
            backgroundColor: color,
            borderRadius: '9999px',
            transition: 'width 0.5s cubic-bezier(0.4, 0, 0.2, 1)',
          }}
        />
      </div>
    </div>
  )
})

ProgressBar.displayName = 'ProgressBar'

export interface CircularProgressProps {
  value: number
  max?: number
  size?: number
  strokeWidth?: number
  color?: string
  label?: string
  subtitle?: string
}

export const CircularProgress: React.FC<CircularProgressProps> = memo(({
  value,
  max = 100,
  size = 140,
  strokeWidth = 12,
  color = 'var(--primary)',
  label,
  subtitle,
}) => {
  const percentage = Math.min(100, Math.max(0, Math.round((value / max) * 100)))
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (percentage / 100) * circumference

  return (
    <div
      style={{
        display: 'inline-flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        width: `${size}px`,
        height: `${size}px`,
      }}
    >
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="var(--bg-surface-elevated)"
          strokeWidth={strokeWidth}
          fill="none"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          fill="none"
          style={{ transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4, 0, 0.2, 1)' }}
        />
      </svg>
      <div
        style={{
          position: 'absolute',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <span className="tabular-nums" style={{ fontSize: `${size * 0.24}px`, fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1 }}>
          {percentage}%
        </span>
        {label && (
          <span style={{ fontSize: `${size * 0.09}px`, color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600, marginTop: '2px' }}>
            {label}
          </span>
        )}
        {subtitle && (
          <span style={{ fontSize: `${size * 0.08}px`, color: 'var(--success-text)', fontWeight: 600 }}>
            {subtitle}
          </span>
        )}
      </div>
    </div>
  )
})

CircularProgress.displayName = 'CircularProgress'
