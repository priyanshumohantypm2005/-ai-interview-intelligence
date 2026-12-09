import React, { useState } from 'react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, DataTable, SearchInput } from '../components/ui'
import { DEMO_QUESTIONS } from '../services/mockData'
import { NavRouteId, QuestionItem } from '../types/ui'

export const QuestionBankPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const [searchTerm, setSearchTerm] = useState('')
  const [difficultyFilter, setDifficultyFilter] = useState('All')

  const filteredQuestions = DEMO_QUESTIONS.filter((q) => {
    const matchesSearch =
      q.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      q.category.toLowerCase().includes(searchTerm.toLowerCase()) ||
      q.tags.some((t) => t.toLowerCase().includes(searchTerm.toLowerCase()))
    const matchesDifficulty = difficultyFilter === 'All' || q.difficulty === difficultyFilter
    return matchesSearch && matchesDifficulty
  })

  const columns = [
    {
      key: 'title',
      header: 'Question',
      render: (q: QuestionItem) => (
        <div>
          <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{q.title}</div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{q.category}</div>
        </div>
      ),
    },
    {
      key: 'difficulty',
      header: 'Difficulty',
      render: (q: QuestionItem) => (
        <Badge variant={q.difficulty === 'Hard' ? 'danger' : q.difficulty === 'Medium' ? 'warning' : 'success'}>
          {q.difficulty}
        </Badge>
      ),
    },
    {
      key: 'tags',
      header: 'Key Tags',
      render: (q: QuestionItem) => (
        <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
          {q.tags.map((t) => (
            <span key={t} style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
              #{t}
            </span>
          ))}
        </div>
      ),
    },
    {
      key: 'expectedTime',
      header: 'Est. Time',
      render: (q: QuestionItem) => (
        <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{q.expectedTime}</span>
      ),
    },
    {
      key: 'action',
      header: 'Practice',
      render: () => (
        <Button variant="secondary" size="sm" onClick={() => onNavigate('mock-interview')}>
          Simulate
        </Button>
      ),
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Question Bank"
        subtitle="Explore over 500+ curated technical and behavioral interview questions mapped to career competencies."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Question Bank' }]}
        badge={<Badge variant="primary">500+ Questions</Badge>}
        onNavigate={onNavigate}
      />

      {/* Filters Bar */}
      <Card style={{ marginBottom: 'var(--space-6)' }}>
        <div style={{ display: 'flex', gap: 'var(--space-4)', flexWrap: 'wrap', alignItems: 'center' }}>
          <div style={{ flex: 1, minWidth: '240px' }}>
            <SearchInput
              value={searchTerm}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setSearchTerm(e.target.value)}
              placeholder="Search by keyword, tag, or technology..."
            />
          </div>

          <div style={{ display: 'flex', gap: '6px' }}>
            {['All', 'Easy', 'Medium', 'Hard'].map((diff) => (
              <button
                key={diff}
                className={`btn btn-sm ${difficultyFilter === diff ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setDifficultyFilter(diff)}
              >
                {diff}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {/* Questions Data Table */}
      <Card>
        <DataTable
          columns={columns}
          data={filteredQuestions}
          keyExtractor={(q: QuestionItem) => q.id}
          emptyMessage="No questions match your filter criteria."
        />
      </Card>
    </PageContainer>
  )
}
