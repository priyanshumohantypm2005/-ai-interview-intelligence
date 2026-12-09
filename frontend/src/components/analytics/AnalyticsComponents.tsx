import React, { useEffect, useMemo, useState } from 'react'
import {
  AlertCircle,
  Award,
  BarChart3,
  BookOpen,
  BrainCircuit,
  CheckCircle2,
  FileText,
  Gauge,
  History,
  Mic,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingDown,
  TrendingUp,
  Users,
  Zap,
} from 'lucide-react'

import { useAuth } from '../../context/AuthContext'
import {
  getInterviewHistory,
  getLongitudinalAnalytics,
  getProgressAnalytics,
  InterviewHistoryItem,
  LongitudinalProfile,
  ProgressAnalyticsResponse,
  TrendDirection,
} from '../../services/interviewApi'
import {
  DEMO_LONGITUDINAL_PROFILE,
  DEMO_SKILL_SCORES,
  DEMO_STATS,
  DEMO_TRAJECTORY_DATA,
} from '../../services/mockData'
import { CompetencyMatrixRow, NavRouteId } from '../../types/ui'
import { DonutChart, LineChart, RadarChart } from '../charts/ChartContainer'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card, StatCard } from '../ui/Card'
import { Column, DataTable } from '../ui/DataTable'
import { Skeleton } from '../ui/Modal'

interface AnalyticsOverviewProps {
  onNavigate?: (route: NavRouteId, reportId?: string) => void
}

export const AnalyticsOverview: React.FC<AnalyticsOverviewProps> = ({ onNavigate }) => {
  const { isDemoMode } = useAuth()
  const [range, setRange] = useState<'7D' | '30D' | '90D' | 'ALL'>('30D')
  const [analyticsData, setAnalyticsData] = useState<ProgressAnalyticsResponse | null>(null)
  const [longitudinalProfile, setLongitudinalProfile] = useState<LongitudinalProfile | null>(
    isDemoMode ? DEMO_LONGITUDINAL_PROFILE : null
  )
  const [historyItems, setHistoryItems] = useState<InterviewHistoryItem[]>([])
  const [historyPage, setHistoryPage] = useState(1)
  const [historyTotal, setHistoryTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(!isDemoMode)
  const [error, setError] = useState<string | null>(null)

  const loadData = async () => {
    if (isDemoMode) {
      setLongitudinalProfile(DEMO_LONGITUDINAL_PROFILE)
      setIsLoading(false)
      setError(null)
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      const [progressRes, historyRes, longRes] = await Promise.allSettled([
        getProgressAnalytics(),
        getInterviewHistory(historyPage, 10),
        getLongitudinalAnalytics(),
      ])

      if (progressRes.status === 'fulfilled' && progressRes.value.success && progressRes.value.data) {
        setAnalyticsData(progressRes.value.data)
      }
      if (historyRes.status === 'fulfilled' && historyRes.value.success && historyRes.value.data) {
        setHistoryItems(historyRes.value.data.items)
        setHistoryTotal(historyRes.value.data.total)
      }
      if (longRes.status === 'fulfilled' && longRes.value.success && longRes.value.data) {
        setLongitudinalProfile(longRes.value.data)
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Unable to load your intelligence analytics.'
      setError(msg)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [historyPage, isDemoMode])

  const summary = analyticsData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = isDemoMode ? 3 : (summary?.completed_interviews || 0)
  const longProfile = isDemoMode ? DEMO_LONGITUDINAL_PROFILE : longitudinalProfile

  // Explicit, mutually exclusive data-state distinctions
  const hasNoInterviews = !isDemoMode && !isLoading && !error && count === 0
  const hasOneInterview = !isDemoMode && !isLoading && !error && count === 1
  const hasTwoInterviews = !isDemoMode && !isLoading && !error && count === 2
  const hasMultipleInterviews = !isDemoMode && !isLoading && !error && count >= 3
  const hasError = !isLoading && Boolean(error)

  // Trend Badge Helper
  const renderTrendBadge = (trend?: TrendDirection, sessionCount?: number) => {
    if (sessionCount === 1) {
      return (
        <Badge variant="info">
          <span>BASELINE</span>
        </Badge>
      )
    }

    switch (trend) {
      case 'IMPROVING':
        return (
          <Badge variant="success">
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
              <TrendingUp size={12} /> IMPROVING
            </span>
          </Badge>
        )
      case 'DECLINING':
        return (
          <Badge variant="danger">
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
              <TrendingDown size={12} /> DECLINING
            </span>
          </Badge>
        )
      case 'STABLE':
        return (
          <Badge variant="primary">
            <span>STABLE</span>
          </Badge>
        )
      default:
        return (
          <Badge variant="info">
            <span>CALIBRATED</span>
          </Badge>
        )
    }
  }

  // Transform live score trends to Chart series
  const liveChartData = useMemo(() => {
    return isLive && analyticsData?.score_trends
      ? analyticsData.score_trends.map((pt) => ({
          label: pt.date,
          value: Math.round(pt.overall_score),
          secondaryValue: Math.round(pt.readiness_score),
        }))
      : []
  }, [isLive, analyticsData?.score_trends])

  // Transform live 6 dimensions to Radar & Table
  const competencyMatrixData: CompetencyMatrixRow[] = useMemo(() => {
    return isLive && analyticsData?.competency_trends?.dimensions?.length
      ? analyticsData.competency_trends.dimensions.map((dim) => ({
          name: dim.dimension,
          score: Math.round(dim.latest_score),
          target: 85,
          average: Math.round(dim.average_score),
          best: Math.round(dim.best_score),
          change: dim.score_change,
          trend: count === 1 ? ('INSUFFICIENT_DATA' as TrendDirection) : dim.trend,
          description: count === 1
            ? 'Baseline established in Session 1'
            : count === 2
            ? `Compared across Sessions 1 & 2 (${dim.score_change >= 0 ? '+' : ''}${dim.score_change} pts)`
            : `Evaluated across ${dim.number_of_interviews} session(s)`,
        }))
      : []
  }, [isLive, analyticsData?.competency_trends?.dimensions, count])

  const radarSkills = useMemo(() => {
    return isLive && competencyMatrixData.length > 0
      ? competencyMatrixData.map((d) => ({
          name: d.name,
          score: d.score,
          target: 85,
        }))
      : isDemoMode
      ? DEMO_SKILL_SCORES
      : []
  }, [isLive, competencyMatrixData, isDemoMode])

  // Category distribution: derive from role analytics
  const categorySegments = useMemo(() => {
    return isLive && analyticsData?.role_analytics && analyticsData.role_analytics.length > 0
      ? analyticsData.role_analytics.map((ra, idx) => ({
          label: ra.role,
          value: ra.number_of_interviews,
          color: idx === 0 ? 'var(--primary)' : idx === 1 ? 'var(--ai-cyan)' : idx === 2 ? 'var(--ai-violet)' : 'var(--color-success)',
        }))
      : isDemoMode
      ? [
          { label: 'System Design & Arch', value: 35, color: 'var(--primary)' },
          { label: 'Technical Core', value: 25, color: 'var(--ai-cyan)' },
          { label: 'Problem Solving', value: 20, color: 'var(--color-success)' },
          { label: 'Behavioral & Leadership', value: 12, color: 'var(--ai-violet)' },
          { label: 'Communication & Poise', value: 8, color: 'var(--color-warning)' },
        ]
      : []
  }, [isLive, analyticsData?.role_analytics, isDemoMode])

  const columns: Column<CompetencyMatrixRow>[] = useMemo(() => [
    {
      key: 'name',
      header: 'Competency Dimension',
      render: (s: CompetencyMatrixRow) => (
        <div>
          <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{s.name}</div>
          <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>{s.description}</div>
        </div>
      ),
    },
    {
      key: 'score',
      header: 'Latest',
      render: (s: CompetencyMatrixRow) => (
        <span className="tabular-nums" style={{ fontWeight: 700, color: s.score >= 80 ? 'var(--success-text)' : 'var(--primary)' }}>
          {s.score}%
        </span>
      ),
    },
    {
      key: 'average',
      header: 'Average',
      render: (s: CompetencyMatrixRow) => (
        <span className="tabular-nums" style={{ color: 'var(--text-secondary)' }}>
          {s.average !== undefined ? `${s.average}%` : '—'}
        </span>
      ),
    },
    {
      key: 'best',
      header: 'Best',
      render: (s: CompetencyMatrixRow) => (
        <span className="tabular-nums" style={{ color: 'var(--text-secondary)' }}>
          {s.best !== undefined ? `${s.best}%` : '—'}
        </span>
      ),
    },
    {
      key: 'trend',
      header: 'Longitudinal Trend',
      render: (s: CompetencyMatrixRow) => renderTrendBadge(s.trend as TrendDirection, count),
    },
  ], [count])

  const matrixTableData: CompetencyMatrixRow[] = useMemo(() => {
    if (isLive) return competencyMatrixData
    if (isDemoMode) {
      return DEMO_SKILL_SCORES.map((s) => ({
        name: s.name,
        score: s.score,
        target: s.target,
        average: s.score,
        best: s.score,
        trend: 'IMPROVING',
        description: s.description,
      }))
    }
    return []
  }, [isLive, competencyMatrixData, isDemoMode])

  // Loading Skeleton State
  if (isLoading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
        <div className="stat-card-grid">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i} padding="md">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <Skeleton width="40%" height="12px" />
                <Skeleton width="60%" height="24px" />
                <Skeleton width="50%" height="12px" />
              </div>
            </Card>
          ))}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-5)' }}>
          <Card padding="lg">
            <Skeleton width="100%" height="250px" />
          </Card>
          <Card padding="lg">
            <Skeleton width="100%" height="250px" />
          </Card>
        </div>
      </div>
    )
  }

  // Error State
  if (hasError) {
    return (
      <Card style={{ marginBottom: 'var(--space-6)' }}>
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            textAlign: 'center',
            padding: 'var(--space-6) var(--space-4)',
            gap: 'var(--space-3)',
          }}
        >
          <div
            style={{
              width: '48px',
              height: '48px',
              borderRadius: '50%',
              backgroundColor: 'var(--danger-bg)',
              color: 'var(--danger-text)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <AlertCircle size={24} />
          </div>
          <h3 style={{ fontSize: '1.15rem', color: 'var(--text-primary)' }}>
            Unable to load intelligence analytics
          </h3>
          <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)', maxWidth: '440px' }}>
            {error}
          </p>
          <Button variant="secondary" onClick={loadData} leftIcon={<RotateCcw size={14} />}>
            Retry Loading Analytics
          </Button>
        </div>
      </Card>
    )
  }

  // Zero-Data Onboarding State for Authenticated Candidates (0 Completed Interviews)
  if (hasNoInterviews) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
        {/* Welcoming Empty-State Hero */}
        <Card
          style={{
            background: 'linear-gradient(135deg, rgba(91, 91, 247, 0.09), rgba(124, 58, 237, 0.05))',
            border: '1px solid rgba(91, 91, 247, 0.25)',
            padding: 'var(--space-6)',
          }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <div
                style={{
                  width: '44px',
                  height: '44px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--primary)',
                  color: '#FFFFFF',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 2px 10px var(--primary-glow)',
                  flexShrink: 0,
                }}
              >
                <Sparkles size={22} />
              </div>
              <div>
                <h2 style={{ fontSize: '1.3rem', color: 'var(--text-primary)' }}>
                  Ready for your first simulation?
                </h2>
                <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', marginTop: '3px' }}>
                  No evaluated performance telemetry recorded yet. Complete your first AI mock interview simulation to unlock 6-axis competency radar charts, longitudinal scoring velocity, and systemic gap analytics.
                </p>
              </div>
            </div>

            {/* What the first simulation unlocks */}
            <div
              style={{
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-md)',
                padding: 'var(--space-4)',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
              }}
            >
              <span style={{ fontSize: '0.78rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--primary)' }}>
                Outputs generated from your first simulation:
              </span>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px', marginTop: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  <BrainCircuit size={16} style={{ color: 'var(--primary)', flexShrink: 0, marginTop: '2px' }} />
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    <strong>6-Axis Radar Benchmark</strong> plotted against the 85 Senior target standard
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  <TrendingUp size={16} style={{ color: 'var(--ai-cyan)', flexShrink: 0, marginTop: '2px' }} />
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    <strong>Readiness Velocity Baseline</strong> establishing starting score for comparative trajectories
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  <Target size={16} style={{ color: 'var(--color-warning)', flexShrink: 0, marginTop: '2px' }} />
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    <strong>Systemic Gap Detection</strong> identifying recurring blindspots with targeted drill links
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  <FileText size={16} style={{ color: 'var(--ai-violet)', flexShrink: 0, marginTop: '2px' }} />
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    <strong>Question Model Answers</strong> with rubric evaluations and strengths/improvements lists
                  </span>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap', marginTop: 'var(--space-2)' }}>
              {onNavigate && (
                <>
                  <Button
                    variant="primary"
                    onClick={() => onNavigate('mock-interview')}
                    leftIcon={<Mic size={16} />}
                  >
                    Start AI Mock Interview
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => onNavigate('practice')}
                    leftIcon={<BookOpen size={16} />}
                  >
                    Explore Practice Drills
                  </Button>
                </>
              )}
            </div>
          </div>
        </Card>

        {/* 3 Analytics Feature Pillars */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
            gap: 'var(--space-5)',
          }}
        >
          <Card title="6-Axis Competency Radar" subtitle="Standardized Hiring Committee Rubrics">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--primary)' }}>
                <BrainCircuit size={18} />
                <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Multidimensional Profiling</span>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                Measures depth across Technical Depth, Problem Solving, Confidence, Clarity, Behavioral Leadership, and Conciseness against senior benchmarks.
              </p>
            </div>
          </Card>

          <Card title="Longitudinal Trajectory & Velocity" subtitle="Session-over-Session Growth Trends">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--ai-cyan)' }}>
                <TrendingUp size={18} />
                <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Readiness Velocity Tracking</span>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                Plots your overall score progression alongside senior readiness targets to give you predictable timelines toward hiring committee clearance.
              </p>
            </div>
          </Card>

          <Card title="Systemic Gap Detection" subtitle="Recurring Weakness Remediation">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-warning)' }}>
                <Target size={18} />
                <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Actionable Remediation Drills</span>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                Automatically surfaces recurring architectural or behavioral blindspots and links directly to targeted 30-minute practice modules.
              </p>
            </div>
          </Card>
        </div>
      </div>
    )
  }

  // Populated Real Data or Demo Analytics State
  const readinessValue = isLive && summary
    ? `${Math.round(summary.latest_readiness || summary.average_readiness)}/100`
    : isDemoMode
    ? `${DEMO_STATS.readinessScore}/100`
    : '0/100'

  const readinessChange = isLive && summary
    ? hasOneInterview
      ? 'Baseline Calibration'
      : hasTwoInterviews
      ? summary.score_change_from_previous >= 0
        ? `+${summary.score_change_from_previous}% vs Session 1`
        : `${summary.score_change_from_previous}% vs Session 1`
      : summary.improvement_status === 'IMPROVING'
      ? 'Trending Up'
      : summary.improvement_status === 'DECLINING'
      ? 'Needs Focus'
      : 'Stable Benchmark'
    : isDemoMode
    ? '+6.2% this month'
    : 'No sessions'

  const latestScoreValue = isLive && summary
    ? `${Math.round(summary.latest_score)}/100`
    : isDemoMode
    ? '84/100'
    : '—'

  const latestScoreChange = isLive && summary
    ? hasOneInterview
      ? 'Initial Calibration'
      : hasTwoInterviews
      ? summary.score_change_from_previous >= 0
        ? `+${summary.score_change_from_previous}% vs Session 1`
        : `${summary.score_change_from_previous}% vs Session 1`
      : summary.score_change_from_previous >= 0
      ? `+${summary.score_change_from_previous}% from prior`
      : `${summary.score_change_from_previous}% from prior`
    : isDemoMode
    ? '+4% vs target'
    : 'Pending calibration'

  const averageScoreValue = isLive && summary
    ? `${Math.round(summary.average_score)}%`
    : isDemoMode
    ? '81%'
    : '0%'

  const averageScoreChange = isLive && summary
    ? hasOneInterview
      ? '1 session benchmark'
      : hasTwoInterviews
      ? 'Session 1 & 2 avg'
      : summary.best_score
      ? `Best: ${Math.round(summary.best_score)}%`
      : 'Across all modes'
    : isDemoMode
    ? 'Across all modes'
    : 'Initial Benchmark'

  const improvementStatusValue = isLive && summary
    ? hasOneInterview
      ? 'BASELINE'
      : hasTwoInterviews
      ? summary.score_change_from_previous >= 0
        ? 'IMPROVING'
        : 'DECLINING'
      : summary.improvement_status.replace('_', ' ')
    : isDemoMode
    ? 'IMPROVING'
    : 'PENDING'

  const improvementStatusChange = isLive && summary
    ? `${summary.completed_interviews} Completed Session(s)`
    : isDemoMode
    ? 'Senior Tier'
    : '0 Completed'

  const liveScoreSparkline = isLive && count >= 2 && analyticsData?.score_trends && analyticsData.score_trends.length >= 2
    ? analyticsData.score_trends.map((t) => t.overall_score)
    : []

  const liveReadinessSparkline = isLive && count >= 2 && analyticsData?.score_trends && analyticsData.score_trends.length >= 2
    ? analyticsData.score_trends.map((t) => t.readiness_score)
    : []

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
      {/* Top 4 Metrics */}
      <div className="stat-card-grid">
        <StatCard
          label="Readiness Index"
          value={readinessValue}
          change={readinessChange}
          trend={hasOneInterview ? 'neutral' : summary?.improvement_status === 'DECLINING' ? 'down' : 'up'}
          accentColor="var(--primary)"
          sparklineData={isLive ? liveReadinessSparkline : isDemoMode ? DEMO_STATS.practiceSessionsSpark : []}
        />
        <StatCard
          label="Latest Session Score"
          value={latestScoreValue}
          change={latestScoreChange}
          trend={hasOneInterview ? 'neutral' : summary && summary.score_change_from_previous < 0 ? 'down' : 'up'}
          accentColor="var(--ai-violet)"
          sparklineData={isLive ? liveScoreSparkline : isDemoMode ? DEMO_STATS.mockInterviewsSpark : []}
        />
        <StatCard
          label="Historical Average"
          value={averageScoreValue}
          change={averageScoreChange}
          trend="neutral"
          accentColor="var(--color-success)"
          sparklineData={isLive ? liveScoreSparkline : isDemoMode ? [70, 75, 78, 82, 84, 88] : []}
        />
        <StatCard
          label="Improvement Status"
          value={improvementStatusValue}
          change={improvementStatusChange}
          trend={hasOneInterview ? 'neutral' : summary?.improvement_status === 'DECLINING' ? 'down' : 'up'}
          accentColor="var(--ai-cyan)"
          sparklineData={isLive ? liveScoreSparkline : isDemoMode ? [68, 72, 75, 79, 83, 87] : []}
        />
      </div>

      {/* Next Best Focus Action Banner */}
      <Card padding="sm">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', padding: '0 4px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sparkles size={18} style={{ color: 'var(--primary)' }} />
            <div>
              <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                ★ NEXT RECOMMENDED FOCUS AREA
              </div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                {analyticsData?.next_best_focus?.reason ||
                  (isLive
                    ? `Targeted practice drill to accelerate hiring readiness in ${summary?.weakest_competency || 'core competencies'}.`
                    : isDemoMode
                    ? 'Complete structured simulation drills to accelerate hiring readiness.'
                    : 'Complete a simulation session to generate tailored focal areas.')}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-primary)', fontWeight: 600 }}>
              {analyticsData?.next_best_focus?.recommended_focus ||
                (isLive
                  ? `Practice targeted drills on ${summary?.weakest_competency || 'communication'}.`
                  : isDemoMode
                  ? 'Practice 90-second elevator summaries for complex systems tradeoffs.'
                  : 'Start calibration mock session')}
            </div>
            {onNavigate && (
              <Button size="sm" variant="primary" onClick={() => onNavigate('mock-interview')}>
                Start Practice Drill
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* ============================================================
          PHASE 13: LONGITUDINAL CANDIDATE ANALYTICS & COHORT BENCHMARKING
          ============================================================ */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        {/* 1. Data Sufficiency Status Banner */}
        <div
          style={{
            backgroundColor: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-default)',
            borderRadius: 'var(--radius-lg)',
            padding: 'var(--space-4)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '12px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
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
              <BarChart3 size={20} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '0.92rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Longitudinal Progression Signal
                </span>
                <Badge
                  variant={
                    longProfile?.data_sufficiency === 'RELIABLE_TREND'
                      ? 'success'
                      : longProfile?.data_sufficiency === 'EMERGING_TREND'
                      ? 'primary'
                      : longProfile?.data_sufficiency === 'EARLY_DATA'
                      ? 'info'
                      : 'warning'
                  }
                >
                  {longProfile?.data_sufficiency?.replace('_', ' ') || 'CALIBRATING'}
                </Badge>
                <Badge variant="purple" size="sm">
                  {longProfile?.analysis_period || 'Analysis Window'}
                </Badge>
              </div>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', margin: '4px 0 0', lineHeight: 1.4 }}>
                {longProfile?.data_sufficiency_message ||
                  (hasOneInterview
                    ? 'Your baseline is established in Session 1. Complete more interviews to identify reliable trends.'
                    : 'Complete interviews to calibrate your longitudinal progression.')}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', textAlign: 'right' }}>
              <div>Evaluator Confidence</div>
              <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
                {Math.round((longProfile?.confidence || 0.85) * 100)}%
              </div>
            </div>
          </div>
        </div>

        {/* 2. Dual Intelligence Cards: Skill Velocity + Cohort Benchmarking */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
            gap: 'var(--space-4)',
          }}
        >
          {/* Card A: Skill Velocity & Rate of Change */}
          <Card
            title="Skill Velocity & Rate of Change"
            subtitle="Trajectory speed normalized across question difficulties"
            action={
              <Badge
                variant={
                  longProfile?.skill_velocity === 'RAPIDLY_IMPROVING' || longProfile?.skill_velocity === 'IMPROVING'
                    ? 'success'
                    : longProfile?.skill_velocity === 'DECLINING'
                    ? 'warning'
                    : 'info'
                }
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                  <Gauge size={13} /> {longProfile?.skill_velocity?.replace('_', ' ') || 'CALIBRATING'}
                </span>
              </Badge>
            }
          >
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-primary)', margin: 0, lineHeight: 1.5 }}>
                {longProfile?.skill_velocity_explanation ||
                  (hasOneInterview
                    ? 'Skill velocity calculation requires at least 2 completed interview sessions.'
                    : 'Tracking pace of competency growth across multiple mock interviews.')}
              </p>

              {/* Historical Comparison Deltas */}
              {longProfile?.historical_comparison && (
                <div
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 'var(--radius-md)',
                    padding: '10px 12px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '6px',
                  }}
                >
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase' }}>
                    Historical Score Comparison
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                    <div>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Latest vs Prior: </span>
                      <strong
                        className="tabular-nums"
                        style={{
                          color:
                            (longProfile.historical_comparison.latest_vs_previous_delta ?? 0) >= 0
                              ? 'var(--success-text)'
                              : 'var(--warning-text)',
                        }}
                      >
                        {longProfile.historical_comparison.latest_vs_previous_delta !== null &&
                        longProfile.historical_comparison.latest_vs_previous_delta !== undefined
                          ? `${longProfile.historical_comparison.latest_vs_previous_delta >= 0 ? '+' : ''}${longProfile.historical_comparison.latest_vs_previous_delta} pts`
                          : 'Baseline'}
                      </strong>
                    </div>

                    <div>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Vs Historical Avg: </span>
                      <strong
                        className="tabular-nums"
                        style={{
                          color:
                            longProfile.historical_comparison.latest_vs_average_delta >= 0
                              ? 'var(--success-text)'
                              : 'var(--warning-text)',
                        }}
                      >
                        {longProfile.historical_comparison.latest_vs_average_delta >= 0 ? '+' : ''}
                        {longProfile.historical_comparison.latest_vs_average_delta} pts
                      </strong>
                    </div>
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                    {longProfile.historical_comparison.summary}
                  </div>
                </div>
              )}
            </div>
          </Card>

          {/* Card B: Privacy-Safe Cohort Benchmarking */}
          <Card
            title="Privacy-Safe Cohort Benchmarking"
            subtitle={
              longProfile?.benchmark?.comparison_label ||
              'Statistical comparison against verified peer cohorts'
            }
            action={
              <Badge
                variant={
                  longProfile?.benchmark?.status === 'AVAILABLE'
                    ? 'success'
                    : 'warning'
                }
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                  <ShieldCheck size={13} /> {longProfile?.benchmark?.status === 'AVAILABLE' ? 'COHORT BENCHMARKED' : 'INSUFFICIENT DATA'}
                </span>
              </Badge>
            }
          >
            {longProfile?.benchmark?.status === 'AVAILABLE' && longProfile.benchmark.percentile_rank !== null && longProfile.benchmark.percentile_rank !== undefined ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                  <div>
                    <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
                      Relative Standing
                    </span>
                    <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--primary)' }}>
                      {longProfile.benchmark.percentile_rank}th
                      <span style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-secondary)', marginLeft: '4px' }}>
                        Percentile
                      </span>
                    </div>
                  </div>

                  <Badge variant="cyan" size="sm">
                    {longProfile.benchmark.confidence} CONFIDENCE
                  </Badge>
                </div>

                <div style={{ width: '100%', height: '8px', backgroundColor: 'var(--bg-surface-elevated)', borderRadius: '4px', overflow: 'hidden', border: '1px solid var(--border-subtle)' }}>
                  <div
                    style={{
                      width: `${longProfile.benchmark.percentile_rank}%`,
                      height: '100%',
                      background: 'linear-gradient(90deg, var(--primary), var(--ai-cyan))',
                      borderRadius: '4px',
                      transition: 'width 0.8s ease',
                    }}
                  />
                </div>

                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(3, 1fr)',
                    gap: '8px',
                    textAlign: 'center',
                    borderTop: '1px solid var(--border-subtle)',
                    paddingTop: '8px',
                  }}
                >
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Cohort Size</div>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                      N = {longProfile.benchmark.cohort_size}
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Cohort Mean</div>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                      {longProfile.benchmark.cohort_mean}%
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Cohort Median</div>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                      {longProfile.benchmark.cohort_median}%
                    </div>
                  </div>
                </div>

                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', lineHeight: 1.3 }}>
                  🔒 {longProfile.benchmark.disclaimer}
                </div>
              </div>
            ) : (
              <div style={{ padding: 'var(--space-3) 0', textAlign: 'center', color: 'var(--text-muted)' }}>
                <Users size={28} style={{ color: 'var(--text-muted)', marginBottom: '8px' }} />
                <div style={{ fontWeight: 600, color: 'var(--text-primary)', fontSize: '0.92rem' }}>
                  Benchmark Unavailable — Insufficient Comparable Data
                </div>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', margin: '6px 0 0', lineHeight: 1.4 }}>
                  Statistical cohort percentiles are strictly gated until at least 30 comparable sessions exist, ensuring data privacy and statistical rigor without fabricated percentiles.
                </p>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '8px' }}>
                  Minimum required cohort: 30 verified sessions
                </div>
              </div>
            )}
          </Card>
        </div>

        {/* 3. Recurring Strengths & Recurring Weaknesses Grid */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
            gap: 'var(--space-4)',
          }}
        >
          {/* Recurring Strengths Card */}
          <Card
            title="Multi-Session Recurring Strengths"
            subtitle="Demonstrated competency patterns verified across multiple interviews"
            action={<Badge variant="success">Verified Patterns</Badge>}
          >
            {longProfile?.recurring_strengths && longProfile.recurring_strengths.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {longProfile.recurring_strengths.map((rs, idx) => (
                  <div
                    key={idx}
                    style={{
                      backgroundColor: 'var(--success-bg)',
                      border: '1px solid var(--success-border)',
                      borderRadius: 'var(--radius-md)',
                      padding: '10px 12px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <CheckCircle2 size={14} style={{ color: 'var(--success-text)' }} />
                        <span style={{ fontWeight: 700, fontSize: '0.84rem', color: 'var(--text-primary)' }}>
                          {rs.competency}
                        </span>
                      </div>
                      <Badge variant="success" size="sm">
                        {rs.average_score}% Avg ({rs.evidence_count} Sessions)
                      </Badge>
                    </div>
                    {rs.supporting_evidence && rs.supporting_evidence.length > 0 && (
                      <ul style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', margin: 0, paddingLeft: '1.2rem', lineHeight: 1.3 }}>
                        {rs.supporting_evidence.map((ev, i) => (
                          <li key={i}>{ev}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                <CheckCircle2 size={22} style={{ color: 'var(--text-muted)', marginBottom: '6px' }} />
                <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                  {hasOneInterview ? 'Baseline Session Recorded' : 'Emerging Strengths Calibrating'}
                </div>
                <p style={{ margin: '4px 0 0', fontSize: '0.76rem' }}>
                  {hasOneInterview
                    ? 'Recurring strengths require repeated demonstration across 2 or more simulation sessions.'
                    : 'Complete additional mock interviews to detect stable, recurring competency strengths.'}
                </p>
              </div>
            )}
          </Card>

          {/* Recent Grounded Changes Card */}
          <Card
            title="Recent Performance Observations"
            subtitle="Verified changes between consecutive interview sessions"
            action={<Badge variant="info">Historical Observations</Badge>}
          >
            {longProfile?.recent_changes && longProfile.recent_changes.length > 0 ? (
              <ul style={{ display: 'flex', flexDirection: 'column', gap: '8px', paddingLeft: '1.2rem', margin: 0, fontSize: '0.82rem', color: 'var(--text-primary)' }}>
                {longProfile.recent_changes.map((ch, idx) => (
                  <li key={idx} style={{ lineHeight: 1.4 }}>
                    {ch}
                  </li>
                ))}
              </ul>
            ) : (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                No recent session comparisons available.
              </div>
            )}
          </Card>
        </div>
      </div>

      {/* Main Visuals Grid: Radar Polygon + Score Range Trend */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--space-5)',
        }}
      >
        {/* 6-Axis Multidimensional Radar Chart */}
        <Card
          title="Multi-Dimensional Competency Radar"
          subtitle={
            isLive
              ? hasOneInterview
                ? 'Session 1 evaluated scores (Solid) vs Senior Target (Dashed)'
                : 'Candidate Performance (Solid) vs Senior Benchmark (Dashed)'
              : 'Candidate Performance (Solid) vs Senior Benchmark (Dashed)'
          }
          action={<Badge variant="cyan">6 Dimensions</Badge>}
        >
          {radarSkills.length > 0 ? (
            <RadarChart skills={radarSkills} />
          ) : (
            <div style={{ height: '220px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
              Complete an interview simulation to calibrate the 6-axis radar.
            </div>
          )}
        </Card>

        {/* Score Progression Line Chart with Range Selector */}
        <Card
          title="Score Trajectory & Velocity"
          subtitle={
            isLive
              ? hasOneInterview
                ? 'Single session baseline calibration'
                : hasTwoInterviews
                ? 'Initial 2-session trajectory (Session 1 → Session 2)'
                : hasMultipleInterviews
                ? `Overall Score vs Readiness over ${analyticsData?.score_trends.length || 0} evaluated sessions`
                : 'Longitudinal performance progression'
              : isDemoMode
              ? 'Longitudinal performance progression vs target benchmark'
              : 'Performance trajectory'
          }
          action={
            isDemoMode || (isLive && liveChartData.length >= 3) ? (
              <div style={{ display: 'flex', gap: '3px', backgroundColor: 'var(--bg-surface-elevated)', padding: '2px', borderRadius: 'var(--radius-sm)' }}>
                {(['7D', '30D', '90D', 'ALL'] as const).map((r) => (
                  <button
                    key={r}
                    onClick={() => setRange(r)}
                    style={{
                      background: range === r ? 'var(--primary)' : 'none',
                      color: range === r ? '#FFFFFF' : 'var(--text-muted)',
                      border: 'none',
                      borderRadius: '4px',
                      padding: '2px 8px',
                      fontSize: '0.72rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all var(--transition-fast)',
                    }}
                  >
                    {r}
                  </button>
                ))}
              </div>
            ) : undefined
          }
        >
          {/* Honest truthful 1-session state: no fake line curve */}
          {isLive && hasOneInterview ? (
            <div style={{ height: '220px', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', color: 'var(--text-muted)' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', backgroundColor: 'var(--primary-muted)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '8px' }}>
                <History size={22} />
              </div>
              <div style={{ fontWeight: 600, color: 'var(--text-primary)', fontSize: '0.96rem' }}>
                1 Session Recorded ({liveChartData[0]?.value || Math.round(summary?.latest_score || 0)}/100)
              </div>
              <div style={{ fontSize: '0.78rem', marginTop: '4px', maxWidth: '340px', lineHeight: 1.4 }}>
                Complete a second interview session to render longitudinal trajectory charts and velocity comparisons.
              </div>
            </div>
          ) : isLive && liveChartData.length >= 2 ? (
            /* 2 or 3+ sessions: renders real 2-point or multi-point line chart */
            <LineChart data={liveChartData} height={220} />
          ) : isDemoMode ? (
            /* Demo mode: renders rich demo line chart */
            <LineChart data={DEMO_TRAJECTORY_DATA[range]} height={220} />
          ) : (
            <div style={{ height: '220px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
              No trajectory data recorded yet.
            </div>
          )}
        </Card>
      </div>

      {/* Insights Cards: Strongest, Most Improved, Peak Simulation */}
      {isLive && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: 'var(--space-4)',
          }}
        >
          <div
            style={{
              backgroundColor: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-md)',
              padding: 'var(--space-3) var(--space-4)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--color-success)' }}>
              <Award size={16} />
              <span style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase' }}>All-Time Strongest</span>
            </div>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)', marginTop: '4px' }}>
              {summary?.strongest_competency || 'Technical Depth'}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              {hasOneInterview ? 'Top performing rubric dimension in initial simulation.' : 'Consistently outperforming hiring committee benchmarks.'}
            </div>
          </div>

          <div
            style={{
              backgroundColor: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-md)',
              padding: 'var(--space-3) var(--space-4)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--primary)' }}>
              <TrendingUp size={16} />
              <span style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase' }}>Most Improved</span>
            </div>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)', marginTop: '4px' }}>
              {analyticsData?.most_improved_competency
                ? `${analyticsData.most_improved_competency.competency} (+${analyticsData.most_improved_competency.improvement_points} pts)`
                : hasOneInterview
                ? 'Baseline Established'
                : 'Consistent Performance'}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              {analyticsData?.most_improved_competency
                ? `From baseline ${analyticsData.most_improved_competency.baseline_score}% to ${analyticsData.most_improved_competency.latest_score}%`
                : hasOneInterview
                ? 'Complete session #2 to measure growth delta.'
                : 'Tracking highest gain area across sessions.'}
            </div>
          </div>

          <div
            style={{
              backgroundColor: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-md)',
              padding: 'var(--space-3) var(--space-4)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--ai-violet)' }}>
              <Target size={16} />
              <span style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase' }}>Peak Simulation</span>
            </div>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)', marginTop: '4px' }}>
              {analyticsData?.best_interview
                ? `${analyticsData.best_interview.overall_score}/100 (${analyticsData.best_interview.role})`
                : `${Math.round(summary?.best_score || summary?.latest_score || 0)}/100`}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              {analyticsData?.best_interview?.date ? `Completed ${analyticsData.best_interview.date}` : 'Initial evaluated benchmark'}
            </div>
          </div>
        </div>
      )}

      {/* Recurring Weaknesses and Role Analytics Grid */}
      {isLive && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
            gap: 'var(--space-5)',
          }}
        >
          <Card title="Systemic Recurring Weaknesses" subtitle="Gaps detected across multiple interview evaluations">
            {analyticsData?.recurring_weaknesses && analyticsData.recurring_weaknesses.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {analyticsData.recurring_weaknesses.map((rw, idx) => (
                  <div
                    key={idx}
                    style={{
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-md)',
                      padding: '10px 12px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      flexWrap: 'wrap',
                      gap: '8px',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Badge variant={rw.severity === 'CRITICAL' ? 'danger' : rw.severity === 'HIGH' ? 'warning' : 'info'}>
                          {rw.severity}
                        </Badge>
                        <span style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--text-primary)' }}>
                          {rw.weakness}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: '3px' }}>
                        ⚡ <strong>Drill:</strong> {rw.recommended_focus}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                        {rw.affected_interviews} session(s)
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                <Zap size={20} style={{ color: 'var(--primary)', marginBottom: '6px' }} />
                <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                  {hasOneInterview ? 'Single Session Calibrated' : 'No Systemic Recurring Blindspots'}
                </div>
                <p style={{ margin: '4px 0 0', fontSize: '0.76rem' }}>
                  {hasOneInterview
                    ? 'Recurring pattern detection activates across 2 or more simulation sessions.'
                    : 'Your answers maintain consistent rubric compliance across evaluated domains.'}
                </p>
              </div>
            )}
          </Card>

          <Card title="Performance by Target Role" subtitle="Comparative analysis across simulated roles">
            {analyticsData?.role_analytics && analyticsData.role_analytics.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {analyticsData.role_analytics.map((ra, idx) => (
                  <div
                    key={idx}
                    style={{
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-md)',
                      padding: '10px 12px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--text-primary)' }}>
                        {ra.role}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                        {ra.number_of_interviews} session(s) • Top: {ra.strongest_competency}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--primary)' }}>
                        {Math.round(ra.average_score)}% avg
                      </div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--success-text)' }}>
                        Best: {Math.round(ra.best_score)}%
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                No role analytics recorded yet.
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Breakdown Row: Donut Distribution + Detailed Data Table */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
          gap: 'var(--space-5)',
        }}
      >
        {/* Category Weighting Donut */}
        <Card title="Interview Domain Distribution" subtitle="Proportion of simulated question domains">
          {categorySegments.length > 0 ? (
            <DonutChart
              segments={categorySegments}
              size={180}
              centerValue={isLive ? `${count}` : '100%'}
              centerLabel={isLive ? 'Sessions' : 'Evaluation'}
            />
          ) : (
            <div style={{ height: '180px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
              Complete an interview to see question domain distribution.
            </div>
          )}
        </Card>

        {/* Detailed Competency Matrix Table */}
        <Card title="Competency Benchmark Matrix" subtitle="Detailed breakdown against hiring committee rubrics">
          <DataTable
            columns={columns}
            data={matrixTableData}
            keyExtractor={(s) => s.name}
          />
        </Card>
      </div>

      {/* Recent Interview History Table */}
      {historyItems.length > 0 && (
        <Card title="Recent Interview History" subtitle="Paginated log of candidate mock sessions">
          <div style={{ overflowX: 'auto', WebkitOverflowScrolling: 'touch', width: '100%' }}>
            <table style={{ width: '100%', minWidth: '580px', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-default)', textAlign: 'left' }}>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Role</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Mode</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Difficulty</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Score</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Readiness</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)' }}>Status</th>
                  <th style={{ padding: '8px', color: 'var(--text-muted)', textAlign: 'right' }}>Report</th>
                </tr>
              </thead>
              <tbody>
                {historyItems.map((item) => (
                  <tr key={item.interview_id} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                    <td style={{ padding: '8px', fontWeight: 600, color: 'var(--text-primary)' }}>{item.role}</td>
                    <td style={{ padding: '8px' }}>
                      <Badge variant={item.interview_mode === 'voice' ? 'primary' : item.interview_mode === 'coding' ? 'purple' : 'info'}>
                        {item.interview_mode}
                      </Badge>
                    </td>
                    <td style={{ padding: '8px', textTransform: 'capitalize', color: 'var(--text-secondary)' }}>{item.difficulty}</td>
                    <td style={{ padding: '8px', fontWeight: 700, color: item.overall_score && item.overall_score >= 80 ? 'var(--success-text)' : 'var(--primary)' }}>
                      {item.overall_score ? `${Math.round(item.overall_score)}%` : '—'}
                    </td>
                    <td style={{ padding: '8px', color: 'var(--text-secondary)' }}>
                      {item.readiness_score ? `${Math.round(item.readiness_score)}%` : '—'}
                    </td>
                    <td style={{ padding: '8px' }}>
                      <Badge variant={item.status === 'completed' ? 'success' : 'info'}>
                        {item.status.toUpperCase()}
                      </Badge>
                    </td>
                    <td style={{ padding: '8px', textAlign: 'right' }}>
                      {onNavigate && item.status === 'completed' && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => onNavigate('diagnostic-report', item.interview_id)}
                        >
                          View Report →
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {historyTotal > 10 && (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px', fontSize: '0.78rem' }}>
              <span style={{ color: 'var(--text-muted)' }}>
                Page {historyPage} of {Math.ceil(historyTotal / 10)} ({historyTotal} total sessions)
              </span>
              <div style={{ display: 'flex', gap: '6px' }}>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={historyPage <= 1}
                  onClick={() => setHistoryPage((p) => Math.max(1, p - 1))}
                >
                  Previous
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={historyPage >= Math.ceil(historyTotal / 10)}
                  onClick={() => setHistoryPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  )
}
