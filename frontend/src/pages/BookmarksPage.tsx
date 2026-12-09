import React from 'react'
import { Bookmark, Play, Trash2 } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, EmptyState, IconButton } from '../components/ui'
import { DEMO_QUESTIONS } from '../services/mockData'
import { NavRouteId } from '../types/ui'

export const BookmarksPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const bookmarkedItems = DEMO_QUESTIONS.slice(0, 3)

  return (
    <PageContainer>
      <PageHeader
        title="Saved Bookmarks & Drills"
        subtitle="Quick access to pinned interview questions, AI coaching feedback snippets, and case studies."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Bookmarks' }]}
        badge={<Badge variant="primary">{bookmarkedItems.length} Saved Items</Badge>}
        onNavigate={onNavigate}
      />

      {bookmarkedItems.length === 0 ? (
        <EmptyState
          icon={<Bookmark size={32} />}
          title="No Bookmarked Questions Yet"
          description="Click the bookmark icon on any question in the Question Bank or Practice modules to save them here."
          actionLabel="Browse Question Bank"
          onAction={() => onNavigate('question-bank')}
        />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {bookmarkedItems.map((q) => (
            <Card key={q.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                    <Badge variant={q.difficulty === 'Hard' ? 'danger' : 'warning'} size="sm">
                      {q.difficulty}
                    </Badge>
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{q.category}</span>
                  </div>
                  <h3 style={{ fontSize: '1.05rem', color: 'var(--text-primary)', marginBottom: '6px' }}>
                    {q.title}
                  </h3>
                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                    {q.tags.map((t) => (
                      <span
                        key={t}
                        style={{
                          fontSize: '0.72rem',
                          color: 'var(--text-secondary)',
                          backgroundColor: 'var(--bg-surface-elevated)',
                          padding: '2px 6px',
                          borderRadius: '4px',
                        }}
                      >
                        #{t}
                      </span>
                    ))}
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => onNavigate('mock-interview')}
                    leftIcon={<Play size={14} />}
                  >
                    Simulate
                  </Button>
                  <IconButton
                    icon={<Trash2 size={16} />}
                    ariaLabel="Remove bookmark"
                    variant="ghost"
                    size="sm"
                    onClick={() => alert('Removed from saved bookmarks.')}
                  />
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </PageContainer>
  )
}
