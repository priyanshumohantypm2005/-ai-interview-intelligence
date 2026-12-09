import React, { useEffect, useState } from 'react'
import { ArrowRight, BookOpen, Clock, Sparkles, Target } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, SearchInput, Tabs } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { getProgressAnalytics, ProgressAnalyticsResponse } from '../services/interviewApi'
import { DEMO_QUESTIONS } from '../services/mockData'
import { NavRouteId, QuestionItem } from '../types/ui'

export const PracticePage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const { isDemoMode } = useAuth()
  const [selectedCategory, setSelectedCategory] = useState('all')
  const [searchTerm, setSearchTerm] = useState('')
  const [analytics, setAnalytics] = useState<ProgressAnalyticsResponse | null>(null)

  useEffect(() => {
    if (isDemoMode) {
      return
    }

    const loadContext = async () => {
      try {
        const res = await getProgressAnalytics()
        if (res.success && res.data) {
          setAnalytics(res.data)
        }
      } catch {
        // Fall back gracefully
      }
    }
    loadContext()
  }, [isDemoMode])

  const categories = [
    { id: 'all', label: 'All Modules' },
    { id: 'System Design', label: 'System Design' },
    { id: 'Technical Core', label: 'Technical & Python' },
    { id: 'Behavioral Leadership', label: 'Behavioral & Leadership' },
    { id: 'Database & SQL', label: 'Database & SQL' },
    { id: 'Algorithms', label: 'Algorithms' },
  ]

  const completedCount = analytics?.summary.completed_interviews || 0
  const weakestComp = isDemoMode
    ? 'System Design'
    : analytics?.summary.weakest_competency || null
  const strongestComp = isDemoMode
    ? 'Technical Depth'
    : analytics?.summary.strongest_competency || null

  // Categorize drills based on candidate profile
  const getDrillPriority = (q: QuestionItem): { label: string; variant: 'purple' | 'danger' | 'warning' | 'info' | 'success' } => {
    if (completedCount === 0 && !isDemoMode) {
      return { label: 'Foundation Practice', variant: 'info' }
    }

    const catLower = q.category.toLowerCase()

    if (weakestComp) {
      const wLower = weakestComp.toLowerCase()
      if (
        (wLower.includes('system') && catLower.includes('system')) ||
        (wLower.includes('communication') && catLower.includes('behavioral')) ||
        (wLower.includes('technical') && catLower.includes('technical')) ||
        (wLower.includes('problem') && catLower.includes('algorithms')) ||
        (wLower.includes('leadership') && catLower.includes('behavioral'))
      ) {
        return { label: "TODAY'S PRIORITY", variant: 'purple' }
      }
    }

    if (q.difficulty === 'Hard') {
      return { label: 'HIGH IMPACT', variant: 'warning' }
    }

    if (strongestComp && catLower.includes('technical')) {
      return { label: 'STRENGTH MAINTENANCE', variant: 'success' }
    }

    return { label: 'REINFORCEMENT', variant: 'info' }
  }

  const filteredQuestions = DEMO_QUESTIONS.filter((q) => {
    const matchesCategory = selectedCategory === 'all' || q.category === selectedCategory
    const matchesSearch =
      q.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      q.tags.some((t) => t.toLowerCase().includes(searchTerm.toLowerCase()))
    return matchesCategory && matchesSearch
  })

  return (
    <PageContainer>
      <PageHeader
        title="Interactive Practice Modules"
        subtitle="Self-paced technical drills, algorithm problems, and architectural case studies personalized to your competency telemetry."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Practice Drills' }]}
        actions={
          <Button
            variant="primary"
            onClick={() => onNavigate('mock-interview')}
            leftIcon={<Sparkles size={16} />}
          >
            Launch Live Simulation
          </Button>
        }
        onNavigate={onNavigate}
      />

      {/* Highest-Impact Priority Banner (Only shown when supported by actual data) */}
      {completedCount > 0 || isDemoMode ? (
        <Card
          style={{
            marginBottom: 'var(--space-5)',
            borderLeft: '4px solid var(--primary)',
            background: 'linear-gradient(135deg, rgba(91, 91, 247, 0.06), rgba(124, 58, 237, 0.03))',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <div
                style={{
                  width: '40px',
                  height: '40px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--primary-muted)',
                  color: 'var(--primary)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}
              >
                <Target size={20} />
              </div>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--primary)' }}>
                    HIGHEST-IMPACT PRACTICE AREA
                  </span>
                  <Badge variant="purple" size="sm">CALIBRATED</Badge>
                </div>
                <h3 style={{ fontSize: '1.05rem', color: 'var(--text-primary)', margin: '2px 0 0 0' }}>
                  {weakestComp || 'System Design'}
                </h3>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: 0, marginTop: '2px' }}>
                  {isDemoMode
                    ? "You've struggled with scalability trade-offs in your last 2 interviews."
                    : `Evaluations across ${completedCount} completed sessions indicate ${weakestComp} is your primary hiring committee growth opportunity.`}
                </p>
              </div>
            </div>

            <Button
              variant="secondary"
              size="sm"
              onClick={() => setSelectedCategory('System Design')}
              rightIcon={<ArrowRight size={14} />}
            >
              Filter Priority Drills
            </Button>
          </div>
        </Card>
      ) : (
        <Card style={{ marginBottom: 'var(--space-5)', backgroundColor: 'var(--bg-surface-elevated)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <BookOpen size={20} style={{ color: 'var(--primary)' }} />
            <div>
              <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                Foundation Practice Mode
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', margin: 0 }}>
                Complete your first interview to establish your baseline and unlock prioritized practice recommendations based on your performance gaps.
              </p>
            </div>
          </div>
        </Card>
      )}

      {/* Search & Filter Bar */}
      <Card style={{ marginBottom: 'var(--space-5)' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <SearchInput
            value={searchTerm}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setSearchTerm(e.target.value)}
            placeholder="Filter practice drills by keyword or technology (e.g., Redis, Concurrency, STAR)..."
          />

          <Tabs
            tabs={categories}
            activeTab={selectedCategory}
            onChange={setSelectedCategory}
            variant="pill"
          />
        </div>
      </Card>

      {/* Modules Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(310px, 1fr))',
          gap: 'var(--space-5)',
        }}
      >
        {filteredQuestions.map((q: QuestionItem) => {
          const priority = getDrillPriority(q)
          return (
            <Card
              key={q.id}
              title={q.title}
              subtitle={q.category}
              action={
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Badge variant={priority.variant} size="sm">
                    {priority.label}
                  </Badge>
                  <Badge variant={q.difficulty === 'Hard' ? 'danger' : 'warning'} size="sm">
                    {q.difficulty}
                  </Badge>
                </div>
              }
              interactive
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
                {q.description && (
                  <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>{q.description}</p>
                )}

                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                  {q.tags.map((tag) => (
                    <span
                      key={tag}
                      style={{
                        fontSize: '0.7rem',
                        padding: '2px 7px',
                        borderRadius: '4px',
                        backgroundColor: 'var(--bg-surface-elevated)',
                        color: 'var(--text-secondary)',
                        border: '1px solid var(--border-default)',
                      }}
                    >
                      #{tag}
                    </span>
                  ))}
                </div>

                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    marginTop: 'var(--space-2)',
                    paddingTop: 'var(--space-3)',
                    borderTop: '1px solid var(--border-subtle)',
                  }}
                >
                  <span style={{ fontSize: '0.76rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Clock size={13} /> {q.expectedTime}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onNavigate('mock-interview')}
                    rightIcon={<ArrowRight size={13} />}
                  >
                    Start Drill
                  </Button>
                </div>
              </div>
            </Card>
          )
        })}
      </div>
    </PageContainer>
  )
}
