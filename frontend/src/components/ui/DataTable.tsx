import React from 'react'

export interface Column<T> {
  key: string
  header: string
  render?: (item: T) => React.ReactNode
  width?: string
}

export interface DataTableProps<T> {
  columns: Column<T>[]
  data: T[]
  keyExtractor: (item: T) => string
  emptyMessage?: string
  onRowClick?: (item: T) => void
}

export function DataTable<T>({
  columns,
  data,
  keyExtractor,
  emptyMessage = 'No records found.',
  onRowClick,
}: DataTableProps<T>): React.ReactElement {
  return (
    <div style={{ width: '100%', overflowX: 'auto', WebkitOverflowScrolling: 'touch' }}>
      <table
        style={{
          width: '100%',
          minWidth: '480px',
          borderCollapse: 'collapse',
          textAlign: 'left',
          fontSize: '0.9rem',
        }}
      >
        <thead>
          <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-muted)' }}>
            {columns.map((col) => (
              <th
                key={col.key}
                style={{
                  padding: 'var(--space-3) var(--space-4)',
                  fontWeight: 600,
                  fontSize: '0.78rem',
                  textTransform: 'uppercase',
                  letterSpacing: '0.05em',
                  width: col.width,
                }}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.length === 0 ? (
            <tr>
              <td
                colSpan={columns.length}
                style={{ padding: 'var(--space-8)', textAlign: 'center', color: 'var(--text-muted)' }}
              >
                {emptyMessage}
              </td>
            </tr>
          ) : (
            data.map((item) => (
              <tr
                key={keyExtractor(item)}
                onClick={() => onRowClick && onRowClick(item)}
                style={{
                  borderBottom: '1px solid var(--border-subtle)',
                  cursor: onRowClick ? 'pointer' : 'default',
                  transition: 'background-color var(--transition-fast)',
                }}
                onMouseEnter={(e) => {
                  if (onRowClick) (e.currentTarget as HTMLElement).style.backgroundColor = 'var(--bg-surface-hover)'
                }}
                onMouseLeave={(e) => {
                  if (onRowClick) (e.currentTarget as HTMLElement).style.backgroundColor = 'transparent'
                }}
              >
                {columns.map((col) => (
                  <td key={col.key} style={{ padding: 'var(--space-4)' }}>
                    {col.render
                      ? col.render(item)
                      : String((item as Record<string, unknown>)[col.key] ?? '')}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  )
}

export interface TimelineItem {
  id: string
  title: string
  description?: string
  date: string
  status?: 'completed' | 'in-progress' | 'pending'
  icon?: React.ReactNode
}

export const Timeline: React.FC<{ items: TimelineItem[] }> = ({ items }) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)', position: 'relative' }}>
      {items.map((item, idx) => (
        <div key={item.id} style={{ display: 'flex', gap: 'var(--space-4)', position: 'relative' }}>
          {/* Vertical connector line */}
          {idx < items.length - 1 && (
            <div
              style={{
                position: 'absolute',
                top: '28px',
                left: '14px',
                bottom: '-20px',
                width: '2px',
                backgroundColor: 'var(--border-default)',
              }}
            />
          )}

          {/* Node Icon/Dot */}
          <div
            style={{
              width: '30px',
              height: '30px',
              borderRadius: '50%',
              backgroundColor:
                item.status === 'completed'
                  ? 'var(--success-bg)'
                  : item.status === 'in-progress'
                  ? 'var(--primary-muted)'
                  : 'var(--bg-surface-elevated)',
              border: `2px solid ${
                item.status === 'completed'
                  ? 'var(--accent-emerald)'
                  : item.status === 'in-progress'
                  ? 'var(--primary)'
                  : 'var(--border-default)'
              }`,
              color:
                item.status === 'completed'
                  ? 'var(--accent-emerald)'
                  : item.status === 'in-progress'
                  ? 'var(--primary)'
                  : 'var(--text-muted)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
              zIndex: 1,
            }}
          >
            {item.icon || (item.status === 'completed' ? '✓' : idx + 1)}
          </div>

          <div style={{ flex: 1, paddingBottom: 'var(--space-2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)', fontSize: '0.95rem' }}>{item.title}</span>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{item.date}</span>
            </div>
            {item.description && (
              <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                {item.description}
              </p>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
