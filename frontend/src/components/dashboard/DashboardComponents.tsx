import React, { useState } from 'react'
import {
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  Flame,
  History,
  Lightbulb,
  Mic,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import {
  InterviewHistoryItem,
  ProgressAnalyticsResponse,
} from '../../services/interviewApi'
import {
  DEMO_COACH_RECOMMENDATIONS,
  DEMO_RECENT_INTERVIEWS,
  DEMO_SKILL_SCORES,
  DEMO_STATS,
  DEMO_TRAJECTORY_DATA,
} from '../../services/mockData'
import { NavRouteId } from '../../types/ui'
import { LineChart } from '../charts/ChartContainer'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card, CircularProgress, ProgressBar, StatCard } from '../ui/Card'

export interface DashboardComponentBaseProps {
  onNavigate?: (route: NavRouteId, reportId?: string) => void
  progressData?: ProgressAnalyticsResponse | null
  recentInterviews?: InterviewHistoryItem[]
  isDemoMode?: boolean
}

export const AIIntelligenceInsightStrip: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  const strongest = isLive
    ? summary?.strongest_competency || 'Technical Core'
    : isDemoMode
    ? 'Technical Depth (88%)'
    : 'Pending Calibration'

  const weakest = isLive
    ? summary?.weakest_competency || 'Communication'
    : isDemoMode
    ? 'Communication (72%)'
    : 'Pending Calibration'

  const predictedReadiness = isLive && summary
    ? count === 1
      ? `${Math.round(summary.latest_readiness || summary.average_readiness)}% baseline`
      : `${Math.round(summary.latest_readiness || summary.average_readiness)}% current index`
    : isDemoMode
    ? '84% in 30 days'
    : '0% baseline'

  const headerTitle = isLive
    ? count === 1
      ? 'Single Session Baseline Calibration'
      : count === 2
      ? 'Initial 2-Session Progress Telemetry'
      : 'Telemetry & Competency Diagnostics'
    : 'Telemetry & Competency Diagnostics'

  return (
    <div className="ai-intelligence-strip">
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
        <div
          style={{
            width: '32px',
            height: '32px',
            borderRadius: 'var(--radius-md)',
            backgroundColor: 'var(--primary)',
            color: '#FFFFFF',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 2px 8px var(--primary-glow)',
            flexShrink: 0,
          }}
        >
          <Sparkles size={16} />
        </div>
        <div>
          <div style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--primary)' }}>
            INTERVIEW INTELLIGENCE
          </div>
          <div style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--text-primary)' }}>
            {headerTitle}
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-6)', flexWrap: 'wrap' }}>
        <div className="ai-strip-metric-item">
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Strongest Area</span>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--success-text)' }}>
            {strongest}
          </span>
        </div>

        <div className="ai-strip-metric-item">
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Primary Opportunity</span>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--warning-text)' }}>
            {weakest}
          </span>
        </div>

        <div className="ai-strip-metric-item">
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Readiness Index</span>
          <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--primary)' }}>
            {predictedReadiness}
          </span>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={() => onNavigate && onNavigate('ai-coach')}
          rightIcon={<ArrowRight size={13} />}
        >
          View Strategy
        </Button>
      </div>
    </div>
  )
}

export const MetricGrid: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  // 1. Overall Readiness Metric
  const readinessVal = isLive && summary
    ? `${Math.round(summary.latest_readiness || summary.average_readiness)}%`
    : isDemoMode
    ? `${DEMO_STATS.readinessScore}%`
    : '0%'

  const readinessChange = isLive && summary
    ? count === 1
      ? 'Baseline Calibration'
      : count === 2
      ? summary.score_change_from_previous >= 0
        ? `+${summary.score_change_from_previous}% vs Session 1`
        : `${summary.score_change_from_previous}% vs Session 1`
      : summary.improvement_status === 'IMPROVING'
      ? 'Trending Up'
      : summary.improvement_status === 'DECLINING'
      ? 'Needs Focus'
      : 'Stable Benchmark'
    : isDemoMode
    ? '+6.2% this week'
    : 'Pending Session'

  const readinessTrend: 'up' | 'down' | 'neutral' = isLive && summary
    ? count === 1
      ? 'neutral'
      : summary.score_change_from_previous < 0
      ? 'down'
      : 'up'
    : 'up'

  // 2. Practice Sessions Metric
  const practiceSessionsVal = isLive && summary
    ? `${summary.total_interviews}`
    : isDemoMode
    ? `${DEMO_STATS.practiceSessions}`
    : '0'

  const practiceSessionsChange = isLive && summary
    ? count === 1
      ? 'Active study plan'
      : summary.practice_priority
      ? `Focus: ${summary.practice_priority}`
      : `${summary.total_interviews} sessions tracked`
    : isDemoMode
    ? '+4 sessions'
    : 'No drills logged'

  // 3. Mock Interviews Metric
  const mockInterviewsVal = isLive && summary
    ? `${summary.completed_interviews}`
    : isDemoMode
    ? `${DEMO_STATS.mockInterviews}`
    : '0'

  const mockInterviewsChange = isLive && summary
    ? count === 1
      ? '1 completed session'
      : count === 2
      ? '2 completed sessions'
      : `${summary.completed_interviews} completed sessions`
    : isDemoMode
    ? '3 completed'
    : 'Ready for calibration'

  // 4. Average Score Metric
  const avgScoreVal = isLive && summary
    ? `${Math.round(summary.average_score)}%`
    : isDemoMode
    ? `${DEMO_STATS.averageScore}%`
    : '0%'

  const avgScoreChange = isLive && summary
    ? count === 1
      ? 'Single session benchmark'
      : count === 2
      ? 'Session 1 & 2 avg'
      : summary.best_score
      ? `Best: ${Math.round(summary.best_score)}%`
      : 'Across all modes'
    : isDemoMode
    ? '+2.4 pts'
    : 'Initial Benchmark'

  // 5. Latest Session Score / Streak
  const streakOrLatestLabel = isLive
    ? 'Latest Session Score'
    : isDemoMode
    ? 'Learning Streak'
    : 'Latest Session'

  const streakOrLatestVal = isLive && summary
    ? `${Math.round(summary.latest_score)}%`
    : isDemoMode
    ? `${DEMO_STATS.learningStreakDays} Days`
    : '—'

  const streakOrLatestChange = isLive && summary
    ? count === 1
      ? 'Initial Calibration'
      : count === 2
      ? summary.score_change_from_previous >= 0
        ? `+${summary.score_change_from_previous}% vs Session 1`
        : `${summary.score_change_from_previous}% vs Session 1`
      : summary.score_change_from_previous >= 0
      ? `+${summary.score_change_from_previous}% vs prior`
      : `${summary.score_change_from_previous}% vs prior`
    : isDemoMode
    ? 'Personal Best!'
    : 'No sessions recorded'

  const latestTrend: 'up' | 'down' | 'neutral' = isLive && summary
    ? count === 1
      ? 'neutral'
      : summary.score_change_from_previous < 0
      ? 'down'
      : 'up'
    : 'up'

  // Sparklines: In real mode, require >= 2 points for a trajectory sparkline. 1 session = empty sparkline.
  const liveScoreSparkline = isLive && count >= 2 && progressData?.score_trends && progressData.score_trends.length >= 2
    ? progressData.score_trends.map((t) => t.overall_score)
    : []

  const liveReadinessSparkline = isLive && count >= 2 && progressData?.score_trends && progressData.score_trends.length >= 2
    ? progressData.score_trends.map((t) => t.readiness_score)
    : []

  return (
    <div className="stat-card-grid">
      <StatCard
        label="Overall Readiness"
        value={readinessVal}
        change={readinessChange}
        trend={readinessTrend}
        icon={<Award size={18} />}
        accentColor="var(--primary)"
        sparklineData={isLive ? liveReadinessSparkline : isDemoMode ? DEMO_STATS.practiceSessionsSpark : []}
        onClick={() => onNavigate && onNavigate('analytics')}
      />
      <StatCard
        label="Practice Sessions"
        value={practiceSessionsVal}
        change={practiceSessionsChange}
        trend="neutral"
        icon={<BookOpen size={18} />}
        accentColor="var(--ai-cyan)"
        sparklineData={isDemoMode ? DEMO_STATS.practiceSessionsSpark : []}
        onClick={() => onNavigate && onNavigate('practice')}
      />
      <StatCard
        label="Mock Interviews"
        value={mockInterviewsVal}
        change={mockInterviewsChange}
        trend="neutral"
        icon={<Mic size={18} />}
        accentColor="var(--ai-violet)"
        sparklineData={isLive ? liveScoreSparkline : isDemoMode ? DEMO_STATS.mockInterviewsSpark : []}
        onClick={() => onNavigate && onNavigate('mock-interview')}
      />
      <StatCard
        label="Average Score"
        value={avgScoreVal}
        change={avgScoreChange}
        trend={readinessTrend}
        icon={<TrendingUp size={18} />}
        accentColor="var(--color-success)"
        sparklineData={isLive ? liveScoreSparkline : isDemoMode ? DEMO_STATS.averageScoreSpark : []}
      />
      <StatCard
        label={streakOrLatestLabel}
        value={streakOrLatestVal}
        change={streakOrLatestChange}
        trend={latestTrend}
        icon={<Flame size={18} />}
        accentColor="var(--color-warning)"
      />
    </div>
  )
}

export const ReadinessScoreCard: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  const readinessScore = isLive && summary
    ? Math.round(summary.latest_readiness || summary.average_readiness)
    : isDemoMode
    ? DEMO_STATS.readinessScore
    : 0

  const circularSubtitle = isLive && summary
    ? count === 1
      ? 'Baseline'
      : count === 2
      ? `${summary.score_change_from_previous >= 0 ? '+' : ''}${summary.score_change_from_previous}% vs session 1`
      : `${summary.score_change_from_previous >= 0 ? '+' : ''}${summary.score_change_from_previous}% vs prior`
    : isDemoMode
    ? '+6.2% this wk'
    : 'Uncalibrated'

  const strongestSkill = isLive && summary
    ? summary.strongest_competency || 'Evaluated Core'
    : isDemoMode
    ? DEMO_STATS.strongestSkill
    : 'None evaluated'

  const weakestSkill = isLive && summary
    ? summary.weakest_competency || 'In Progress'
    : isDemoMode
    ? DEMO_STATS.weakestSkill
    : 'None evaluated'

  const aiInsight = isLive && progressData?.next_best_focus
    ? `${progressData.next_best_focus.recommended_focus} — ${progressData.next_best_focus.reason}`
    : isLive
    ? 'Complete interview simulations to calibrate tailored growth roadmaps.'
    : isDemoMode
    ? DEMO_STATS.aiInsight
    : 'Complete your first AI mock interview to generate personalized rubric insights.'

  return (
    <Card
      title="Candidate Interview Readiness"
      subtitle="Evaluated across Technical, Communication, Confidence & Behavioral Rubrics"
      action={
        <button
          className="btn btn-outline btn-sm"
          onClick={() => onNavigate && onNavigate('analytics')}
        >
          Full Diagnostics <ChevronRight size={14} />
        </button>
      }
    >
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 'var(--space-6)',
          alignItems: 'center',
          padding: 'var(--space-2) 0',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ position: 'relative' }}>
            <CircularProgress
              value={readinessScore}
              size={150}
              strokeWidth={12}
              color="var(--primary)"
              label="Readiness"
              subtitle={circularSubtitle}
            />
          </div>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '8px' }}>
            Benchmark: 85% Senior Target
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Strongest Competency
            </span>
            <span style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--success-text)' }}>
              ✓ {strongestSkill}
            </span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Primary Opportunity
            </span>
            <span style={{ fontSize: '0.84rem', color: 'var(--warning-text)', lineHeight: 1.4 }}>
              ⚡ {weakestSkill}
            </span>
          </div>

          <div
            style={{
              backgroundColor: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-md)',
              padding: '10px 12px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '8px',
            }}
          >
            <Lightbulb size={16} style={{ color: 'var(--primary)', flexShrink: 0, marginTop: '2px' }} />
            <p style={{ fontSize: '0.8rem', color: 'var(--text-primary)', margin: 0 }}>
              {aiInsight}
            </p>
          </div>

          <Button
            variant="primary"
            size="sm"
            style={{ width: 'fit-content' }}
            onClick={() => onNavigate && onNavigate('mock-interview')}
            leftIcon={<Sparkles size={14} />}
          >
            Launch Adaptive Simulation
          </Button>
        </div>
      </div>
    </Card>
  )
}

export const ScoreTrendCard: React.FC<DashboardComponentBaseProps> = ({
  progressData,
  isDemoMode = false,
}) => {
  const [range, setRange] = useState<'7D' | '30D' | '90D' | 'ALL'>('7D')
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  const liveChartData = isLive && progressData?.score_trends
    ? progressData.score_trends.map((pt) => ({
        label: pt.date,
        value: Math.round(pt.overall_score),
        secondaryValue: Math.round(pt.readiness_score),
      }))
    : []

  const chartSubtitle = isLive
    ? count === 1
      ? 'Single session baseline calibration'
      : count === 2
      ? 'Initial 2-session trajectory (Session 1 → Session 2)'
      : `Overall score vs readiness index over ${liveChartData.length} evaluated sessions`
    : isDemoMode
    ? 'Candidate performance vs Senior Benchmark target'
    : 'No trajectory telemetry recorded yet'

  return (
    <Card
      title="Score Improvement Trajectory"
      subtitle={chartSubtitle}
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
      {/* 1 session: honest truthful baseline state, no fake chart lines */}
      {isLive && count === 1 ? (
        <div style={{ height: '200px', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', color: 'var(--text-muted)' }}>
          <div style={{ width: '44px', height: '44px', borderRadius: '50%', backgroundColor: 'var(--primary-muted)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '8px' }}>
            <TrendingUp size={22} />
          </div>
          <div style={{ fontWeight: 600, fontSize: '0.96rem', color: 'var(--text-primary)' }}>
            Baseline Calibration: {Math.round(summary?.latest_score || 0)}%
          </div>
          <div style={{ fontSize: '0.78rem', marginTop: '4px', maxWidth: '340px', lineHeight: 1.4 }}>
            Complete a second interview simulation to unlock velocity trajectory lines and comparative delta insights.
          </div>
        </div>
      ) : isLive && liveChartData.length >= 2 ? (
        /* 2 or 3+ sessions: render real data line chart */
        <LineChart data={liveChartData} height={200} />
      ) : isDemoMode ? (
        /* Demo mode: render demo trajectory */
        <LineChart data={DEMO_TRAJECTORY_DATA[range]} height={200} />
      ) : (
        /* Zero sessions fallback: honest prompt */
        <div style={{ height: '200px', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', color: 'var(--text-muted)' }}>
          <History size={32} style={{ color: 'var(--primary)', marginBottom: '8px' }} />
          <div style={{ fontWeight: 600, fontSize: '0.92rem', color: 'var(--text-primary)' }}>
            No Trajectory Data Yet
          </div>
          <div style={{ fontSize: '0.76rem', marginTop: '4px', maxWidth: '300px' }}>
            Complete mock interviews to track your longitudinal performance velocity.
          </div>
        </div>
      )}
    </Card>
  )
}

export const SkillBreakdownCard: React.FC<DashboardComponentBaseProps> = ({
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  const skillScores = isLive && progressData?.competency_trends.dimensions.length
    ? progressData.competency_trends.dimensions.map((dim) => ({
        name: dim.dimension,
        category: count === 1
          ? 'Baseline Dimension'
          : count === 2
          ? `${dim.score_change >= 0 ? '+' : ''}${dim.score_change}% vs S1`
          : `Avg: ${Math.round(dim.average_score)}%`,
        score: Math.round(dim.latest_score || dim.average_score),
      }))
    : isDemoMode
    ? DEMO_SKILL_SCORES
    : []

  return (
    <Card
      title="Skill Breakdown (6 Core Dimensions)"
      subtitle={
        isLive
          ? count === 1
            ? 'Baseline scores established from your first simulation'
            : count === 2
            ? 'Dimension scores comparing Session 1 & 2'
            : 'Longitudinal competency benchmarks against senior target'
          : 'Benchmarked against Senior Engineering standards'
      }
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', paddingTop: 'var(--space-1)' }}>
        {skillScores.length > 0 ? (
          skillScores.map((s) => (
            <div key={s.name}>
              <ProgressBar
                label={`${s.name} (${s.category})`}
                value={s.score}
                color={
                  s.score >= 85
                    ? 'var(--color-success)'
                    : s.score >= 78
                    ? 'var(--primary)'
                    : 'var(--color-warning)'
                }
              />
            </div>
          ))
        ) : (
          <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
            Complete your first interview simulation to calibrate the 6 core competency rubrics.
          </div>
        )}
      </div>
    </Card>
  )
}

export const TodayPlanCard: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)

  const planItems = isLive
    ? progressData?.recurring_weaknesses && progressData.recurring_weaknesses.length > 0
      ? progressData.recurring_weaknesses.map((w, idx) => ({
          id: `plan-weakness-${idx}`,
          title: w.weakness,
          category: `Priority: ${w.severity}`,
          estimatedMinutes: 30,
          priority: w.severity === 'CRITICAL' || w.severity === 'HIGH' ? 'high' : 'medium',
        }))
      : progressData?.next_best_focus
      ? [
          {
            id: 'plan-focus-1',
            title: progressData.next_best_focus.recommended_focus,
            category: 'Targeted Remediation',
            estimatedMinutes: 30,
            priority: 'high',
          },
          {
            id: 'plan-focus-2',
            title: `30-Minute ${summary?.weakest_competency || 'Architecture'} Mastery Drill`,
            category: 'Rubric Gap Remediation',
            estimatedMinutes: 30,
            priority: 'medium',
          },
        ]
      : [
          {
            id: 'plan-default',
            title: `Targeted Practice: ${summary?.weakest_competency || 'Core Competency'} Focus`,
            category: 'Recommended Practice',
            estimatedMinutes: 25,
            priority: 'medium',
          },
        ]
    : isDemoMode
    ? DEMO_COACH_RECOMMENDATIONS
    : []

  return (
    <Card
      title="Recommended Plan"
      subtitle={
        isLive
          ? 'Targeted study roadmap based on your evaluated performance'
          : isDemoMode
          ? 'AI-generated daily study roadmap based on recent gap detection'
          : 'Personalized practice recommendations'
      }
      action={<Badge variant="purple">{isLive ? 'Personalized' : isDemoMode ? 'AI Generated' : 'Calibration'}</Badge>}
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
        {planItems.length > 0 ? (
          planItems.map((rec) => (
            <div
              key={rec.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '10px 12px',
                backgroundColor: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-default)',
                cursor: 'pointer',
                transition: 'all var(--transition-fast)',
              }}
              onClick={() => onNavigate && onNavigate('practice')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
                <div
                  style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: 'var(--radius-sm)',
                    backgroundColor: 'var(--primary-muted)',
                    color: 'var(--primary)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                  }}
                >
                  <CheckCircle2 size={16} />
                </div>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.86rem', color: 'var(--text-primary)' }}>
                    {rec.title}
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                    {rec.category} • ~{rec.estimatedMinutes} mins
                  </div>
                </div>
              </div>

              <Badge variant={rec.priority === 'high' ? 'danger' : 'warning'} size="sm">
                {rec.priority.toUpperCase()}
              </Badge>
            </div>
          ))
        ) : (
          <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
            No study plan active yet. Complete a simulation to generate tailored drills.
          </div>
        )}
      </div>
    </Card>
  )
}

export const RecentInterviewsList: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  recentInterviews,
  isDemoMode = false,
}) => {
  const isLive = !isDemoMode && Boolean(recentInterviews && recentInterviews.length > 0)

  return (
    <Card
      title="Recent Interview Simulations"
      subtitle="Audio transcripts, telemetry, and structured scoring"
      action={
        <button className="btn btn-ghost btn-sm" onClick={() => onNavigate && onNavigate('analytics')}>
          View All History
        </button>
      }
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
        {isLive && recentInterviews ? (
          recentInterviews.map((item) => (
            <div
              key={item.interview_id}
              style={{
                padding: 'var(--space-3) var(--space-4)',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '6px' }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                    {item.role}
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                    {item.difficulty.toUpperCase()} • {item.created_at ? new Date(item.created_at).toLocaleDateString() : 'Recent'} ({Math.round(item.duration_seconds / 60)} mins)
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Badge variant={item.interview_mode === 'voice' ? 'primary' : item.interview_mode === 'coding' ? 'purple' : 'info'}>
                    {item.interview_mode.toUpperCase()}
                  </Badge>
                  <Badge variant={item.status === 'completed' ? 'success' : 'info'}>
                    {item.status.toUpperCase()}
                  </Badge>
                  <span
                    className="tabular-nums"
                    style={{
                      fontSize: '1.05rem',
                      fontWeight: 700,
                      color: item.overall_score && item.overall_score >= 80 ? 'var(--success-text)' : 'var(--primary)',
                    }}
                  >
                    {item.overall_score ? `${Math.round(item.overall_score)}%` : '—'}
                  </span>
                </div>
              </div>
              {item.strongest_competency && (
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', margin: 0 }}>
                  Strongest evaluated area: <strong>{item.strongest_competency}</strong>
                </p>
              )}
              {onNavigate && item.status === 'completed' && (
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '2px' }}>
                  <button
                    className="btn btn-ghost btn-sm"
                    style={{ fontSize: '0.74rem', padding: '2px 8px', color: 'var(--primary)' }}
                    onClick={() => onNavigate('diagnostic-report', item.interview_id)}
                  >
                    View Diagnostic Report →
                  </button>
                </div>
              )}
            </div>
          ))
        ) : isDemoMode ? (
          DEMO_RECENT_INTERVIEWS.map((item) => (
            <div
              key={item.id}
              style={{
                padding: 'var(--space-3) var(--space-4)',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '6px' }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                    {item.role}
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                    {item.companyType} • {item.date} ({item.durationMinutes} mins)
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  {item.improvementDelta && (
                    <span style={{ fontSize: '0.74rem', color: 'var(--success-text)', fontWeight: 600 }}>
                      {item.improvementDelta}
                    </span>
                  )}
                  <Badge variant={item.mode === 'voice' ? 'primary' : item.mode === 'coding' ? 'purple' : 'info'}>
                    {item.mode.toUpperCase()}
                  </Badge>
                  <span
                    className="tabular-nums"
                    style={{
                      fontSize: '1.05rem',
                      fontWeight: 700,
                      color: item.score >= 85 ? 'var(--success-text)' : 'var(--primary)',
                    }}
                  >
                    {item.score}%
                  </span>
                </div>
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontStyle: 'italic', margin: 0 }}>
                "{item.feedbackSnippet}"
              </p>
              {onNavigate && (
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '2px' }}>
                  <button
                    className="btn btn-ghost btn-sm"
                    style={{ fontSize: '0.74rem', padding: '2px 8px', color: 'var(--primary)' }}
                    onClick={() => onNavigate('diagnostic-report', 'demo-interview')}
                  >
                    View Diagnostic Report →
                  </button>
                </div>
              )}
            </div>
          ))
        ) : (
          <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>
            No interview history recorded yet. Complete your first session to see transcripts and detailed rubric feedback.
          </div>
        )}
      </div>
    </Card>
  )
}

export const PersonalizedIntelligenceCard: React.FC<DashboardComponentBaseProps> = ({
  onNavigate,
  progressData,
  isDemoMode = false,
}) => {
  const summary = progressData?.summary
  const isLive = !isDemoMode && Boolean(summary && summary.completed_interviews > 0)
  const count = summary?.completed_interviews || 0

  let calibrationText = 'Complete your first interview to establish your baseline.'
  let focusText = 'Complete Baseline Session'
  let improvementText = 'No evaluations yet'
  let nextPractice = '30-minute Architecture Core Drill'
  let readinessTier = 'Not Calibrated'

  if (isLive) {
    if (count === 1) {
      calibrationText = 'Your first interview establishes your baseline.'
      focusText = summary?.weakest_competency || 'Communication'
      improvementText = 'Baseline established (no longitudinal trend)'
      nextPractice = `Targeted drills for ${summary?.weakest_competency || 'Communication'}`
      readinessTier = `${Math.round(summary?.latest_readiness || 70)}% baseline`
    } else if (count === 2) {
      calibrationText = 'Your latest interview can now be compared with your baseline.'
      focusText = summary?.weakest_competency || 'System Design'
      const delta = summary?.score_change_from_previous || 0
      improvementText = delta >= 0 ? `+${delta}% vs baseline` : `${delta}% vs baseline`
      nextPractice = `Reinforce ${summary?.weakest_competency || 'System Design'}`
      readinessTier = `${Math.round(summary?.latest_readiness || 75)}% current index`
    } else {
      calibrationText = 'Your performance history now supports longitudinal insights.'
      focusText = summary?.weakest_competency || 'System Design'
      const delta = summary?.score_change_from_previous || 0
      improvementText = delta >= 0 ? `+${delta}% net trajectory` : `${delta}% net trajectory`
      nextPractice = `Deep-dive drills in ${summary?.weakest_competency || 'System Design'}`
      readinessTier = `${Math.round(summary?.latest_readiness || 82)}% longitudinal readiness`
    }
  } else if (isDemoMode) {
    calibrationText = 'Your performance history now supports longitudinal insights.'
    focusText = 'System Design'
    improvementText = '+8 points since baseline'
    nextPractice = 'Scalability & failure handling'
    readinessTier = '84% interview ready'
  }

  return (
    <Card
      title="Your Interview Intelligence"
      subtitle={calibrationText}
      action={
        <Badge variant={count >= 3 || isDemoMode ? 'success' : count >= 1 ? 'primary' : 'warning'}>
          {count >= 3 || isDemoMode ? 'CALIBRATED' : count === 2 ? 'CALIBRATING' : count === 1 ? 'BASELINE' : 'UNRATED'}
        </Badge>
      }
    >
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: 'var(--space-4)',
          padding: 'var(--space-2) 0',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
            Current Focus
          </span>
          <span style={{ fontSize: '0.96rem', fontWeight: 700, color: 'var(--warning-text)' }}>
            {focusText}
          </span>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            Primary growth opportunity
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
            Trajectory
          </span>
          <span style={{ fontSize: '0.96rem', fontWeight: 700, color: 'var(--success-text)' }}>
            {improvementText}
          </span>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            Verified score progression
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
            Next Practice
          </span>
          <span style={{ fontSize: '0.96rem', fontWeight: 700, color: 'var(--primary)' }}>
            {nextPractice}
          </span>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            High-impact remediation
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
            Readiness Status
          </span>
          <span style={{ fontSize: '0.96rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            {readinessTier}
          </span>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            Hiring committee calibration
          </span>
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 'var(--space-3)', gap: '8px' }}>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onNavigate && onNavigate('practice')}
          leftIcon={<Sparkles size={14} />}
        >
          Practice Recommended Drill
        </Button>
      </div>
    </Card>
  )
}

