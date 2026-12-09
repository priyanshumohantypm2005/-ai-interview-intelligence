import React from 'react'
import { ChevronRight, Home } from 'lucide-react'
import { NavRouteId } from '../../types/ui'

export interface BreadcrumbItem {
  label: string
  routeId?: NavRouteId
}

export interface PageHeaderProps {
  title: string
  subtitle?: string
  badge?: React.ReactNode
  breadcrumbs?: BreadcrumbItem[]
  actions?: React.ReactNode
  onNavigate?: (route: NavRouteId) => void
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  subtitle,
  badge,
  breadcrumbs,
  actions,
  onNavigate,
}) => {
  return (
    <div className="page-header">
      <div className="page-header-text">
        {breadcrumbs && breadcrumbs.length > 0 && (
          <nav
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.8rem',
              color: 'var(--text-muted)',
              marginBottom: '6px',
            }}
            aria-label="Breadcrumbs"
          >
            <button
              onClick={() => onNavigate && onNavigate('dashboard')}
              style={{ background: 'none', border: 'none', color: 'inherit', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
            >
              <Home size={13} />
            </button>
            {breadcrumbs.map((b, i) => (
              <React.Fragment key={b.label}>
                <ChevronRight size={12} />
                {b.routeId && onNavigate ? (
                  <button
                    onClick={() => onNavigate(b.routeId!)}
                    style={{ background: 'none', border: 'none', color: 'inherit', cursor: 'pointer' }}
                  >
                    {b.label}
                  </button>
                ) : (
                  <span style={{ color: i === breadcrumbs.length - 1 ? 'var(--text-primary)' : 'inherit', fontWeight: i === breadcrumbs.length - 1 ? 600 : 400 }}>
                    {b.label}
                  </span>
                )}
              </React.Fragment>
            ))}
          </nav>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <h1>{title}</h1>
          {badge}
        </div>
        {subtitle && <p style={{ fontSize: '0.95rem', marginTop: '4px' }}>{subtitle}</p>}
      </div>

      {actions && <div className="page-header-actions">{actions}</div>}
    </div>
  )
}

export const PageContainer: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = '',
}) => {
  return <main className={`page-container ${className}`}>{children}</main>
}
