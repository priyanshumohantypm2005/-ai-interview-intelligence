import React, { useEffect, useState } from 'react'
import {
  AlertCircle,
  Award,
  BookOpen,
  BrainCircuit,
  Compass,
  FileText,
  Mic,
  RotateCcw,
  Sparkles,
  Target,
  Zap,
} from 'lucide-react'
import {
  AIIntelligenceInsightStrip,
  MetricGrid,
  PersonalizedIntelligenceCard,
  ReadinessScoreCard,
  RecentInterviewsList,
  ScoreTrendCard,
  SkillBreakdownCard,
  TodayPlanCard,
} from '../components/dashboard/DashboardComponents'
import { InterviewSetupModal } from '../components/interview/InterviewSetupModal'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, Skeleton } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import {
  getInterviewHistory,
  getProgressAnalytics,
  InterviewHistoryItem,
  InterviewSession,
  ProgressAnalyticsResponse,
} from '../services/interviewApi'
import { NavRouteId } from '../types/ui'

export const DashboardPage: React.FC<{
  onNavigate: (route: NavRouteId, reportId?: string) => void
  onInterviewCreated?: (session: InterviewSession) => void
}> = ({
  onNavigate,
  onInterviewCreated,
}) => {
  const { user, isDemoMode } = useAuth()
  const [isSetupModalOpen, setIsSetupModalOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(!isDemoMode)
  const [error, setError] = useState<string | null>(null)
  const [progressData, setProgressData] = useState<ProgressAnalyticsResponse | null>(null)
  const [recentInterviews, setRecentInterviews] = useState<InterviewHistoryItem[]>([])

  const candidateName =
    user?.full_name?.trim().split(' ')[0] ||
    (user?.email ? user.email.split('@')[0].charAt(0).toUpperCase() + user.email.split('@')[0].slice(1) : 'Candidate')

  const getGreeting = () => {
    const hour = new Date().getHours()
    if (hour < 12) return 'Good morning'
    if (hour < 17) return 'Good afternoon'
    return 'Good evening'
  }

  const loadData = async () => {
    if (isDemoMode) {
      setIsLoading(false)
      setError(null)
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      const [progRes, histRes] = await Promise.allSettled([
        getProgressAnalytics(),
        getInterviewHistory(1, 5),
      ])

      if (progRes.status === 'fulfilled' && progRes.value.success && progRes.value.data) {
        setProgressData(progRes.value.data)
      }
      if (histRes.status === 'fulfilled' && histRes.value.success && histRes.value.data) {
        setRecentInterviews(histRes.value.data.items)
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Unable to load your latest progress.'
      setError(msg)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [isDemoMode])

  const handleInterviewCreated = (session: InterviewSession) => {
    if (onInterviewCreated) {
      onInterviewCreated(session)
    }
    onNavigate('mock-interview')
  }

  // Explicit, truthful data-state model
  const interviewCount = isDemoMode ? 3 : (progressData?.summary?.completed_interviews ?? 0)
  const hasNoInterviews = !isDemoMode && !isLoading && !error && interviewCount === 0
  const hasOneInterview = !isDemoMode && !isLoading && !error && interviewCount === 1
  const hasMultipleInterviews = !isDemoMode && !isLoading && !error && interviewCount >= 2
  const hasError = !isLoading && Boolean(error)

  const headerSubtitle = isDemoMode
    ? 'Interview readiness improved +6.2% this week.'
    : hasNoInterviews
    ? 'Welcome to your AI Interview Intelligence & Coaching Command Center.'
    : hasOneInterview
    ? `Single baseline session completed • Readiness baseline: ${Math.round(progressData?.summary?.latest_readiness || progressData?.summary?.average_readiness || 0)}%`
    : hasMultipleInterviews
    ? `Completed ${progressData?.summary?.completed_interviews} evaluation(s) • Readiness index: ${Math.round(progressData?.summary?.latest_readiness || progressData?.summary?.average_readiness || 0)}%`
    : 'Welcome to your AI Interview Intelligence & Coaching Command Center.'

  return (
    <PageContainer>
      <PageHeader
        title={`${getGreeting()}, ${candidateName} 👋`}
        subtitle={headerSubtitle}
        badge={
          isDemoMode ? (
            <Badge variant="purple">Demo Simulation Active</Badge>
          ) : (
            <Badge variant="success" dot>Live Telemetry Active</Badge>
          )
        }
        actions={
          <Button
            variant="primary"
            onClick={() => setIsSetupModalOpen(true)}
            leftIcon={<Mic size={16} />}
          >
            Start AI Mock Interview
          </Button>
        }
        onNavigate={onNavigate}
      />

      <InterviewSetupModal
        isOpen={isSetupModalOpen}
        onClose={() => setIsSetupModalOpen(false)}
        onInterviewCreated={handleInterviewCreated}
      />

      {/* Loading Skeleton View */}
      {isLoading && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          <Card padding="md">
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
              <Skeleton width="40px" height="40px" circle />
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <Skeleton width="30%" height="16px" />
                <Skeleton width="60%" height="14px" />
              </div>
            </div>
          </Card>

          <div className="stat-card-grid">
            {[1, 2, 3, 4, 5].map((i) => (
              <Card key={i} padding="md">
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <Skeleton width="50%" height="12px" />
                  <Skeleton width="70%" height="24px" />
                  <Skeleton width="40%" height="12px" />
                </div>
              </Card>
            ))}
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: 'var(--space-6)',
            }}
          >
            <Card padding="lg">
              <Skeleton width="100%" height="200px" />
            </Card>
            <Card padding="lg">
              <Skeleton width="100%" height="200px" />
            </Card>
          </div>
        </div>
      )}

      {/* Error & Retry State */}
      {hasError && (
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
              Unable to load candidate intelligence dashboard
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)', maxWidth: '440px' }}>
              {error}
            </p>
            <Button variant="secondary" onClick={loadData} leftIcon={<RotateCcw size={14} />}>
              Retry Loading Dashboard
            </Button>
          </div>
        </Card>
      )}

      {/* Zero-Data State for Authenticated Candidates (0 Interviews) */}
      {hasNoInterviews && (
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
                    Complete an AI mock interview simulation to generate honest, multi-dimensional hiring analytics and personalized practice roadmaps.
                  </p>
                </div>
              </div>

              {/* What the first simulation produces */}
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
                  What your first simulation unlocks:
                </span>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px', marginTop: '4px' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                    <Target size={16} style={{ color: 'var(--primary)', flexShrink: 0, marginTop: '2px' }} />
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      <strong>Baseline Readiness Score</strong> calibrated against Senior benchmark standards
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                    <Award size={16} style={{ color: 'var(--color-success)', flexShrink: 0, marginTop: '2px' }} />
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      <strong>6-Competency Evaluation</strong> across Technical, System Design, Communication & STAR rubrics
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                    <Zap size={16} style={{ color: 'var(--ai-cyan)', flexShrink: 0, marginTop: '2px' }} />
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      <strong>Speech Telemetry</strong> measuring pacing (WPM), filler words, and clarity
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                    <FileText size={16} style={{ color: 'var(--ai-violet)', flexShrink: 0, marginTop: '2px' }} />
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                      <strong>Full Diagnostic Report</strong> with question-by-question model answers and coaching roadmaps
                    </span>
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap', marginTop: 'var(--space-2)' }}>
                <Button
                  variant="primary"
                  onClick={() => setIsSetupModalOpen(true)}
                  leftIcon={<Mic size={16} />}
                >
                  Start Your First Mock Interview
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => onNavigate('practice')}
                  leftIcon={<BookOpen size={16} />}
                >
                  Explore Practice Drills
                </Button>
              </div>
            </div>
          </Card>

          {/* 3 Foundation Preview Pillars */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
              gap: 'var(--space-5)',
            }}
          >
            <Card title="Live Adaptive Simulations" subtitle="Neural Voice, Text & Algorithmic modes">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--ai-cyan)' }}>
                  <BrainCircuit size={18} />
                  <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Dynamic Calibration</span>
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                  Questions automatically adjust in difficulty based on your running depth to accurately identify your competency boundaries.
                </p>
              </div>
            </Card>

            <Card title="6-Competency Evaluation" subtitle="Standardized Hiring Committee Rubrics">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-success)' }}>
                  <Award size={18} />
                  <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Deep Multidimensional Scoring</span>
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                  Assessed across Technical Depth, Problem Solving, Confidence, Clarity, Behavioral Leadership, and Conciseness.
                </p>
              </div>
            </Card>

            <Card title="Personalized Action Plans" subtitle="Targeted Gap Remediation">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', marginTop: 'var(--space-2)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--ai-violet)' }}>
                  <Target size={18} />
                  <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>Measurable Milestones</span>
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0 }}>
                  Get concrete 30-minute practice drills and model answer comparisons to quickly close hiring risks.
                </p>
              </div>
            </Card>
          </div>

          {/* Quick-Start Role Tracks */}
          <Card title="Recommended Starter Simulation Tracks" subtitle="Select a target role track to launch your calibration session">
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                gap: 'var(--space-4)',
                marginTop: 'var(--space-2)',
              }}
            >
              {[
                {
                  role: 'Senior Distributed Systems Architect',
                  desc: 'High-scale rate limiting, consensus protocols, and fault tolerance.',
                  mode: 'Voice & Architecture',
                  icon: <Zap size={18} />,
                  accent: 'var(--primary)',
                },
                {
                  role: 'Staff Frontend Engineer (React/TypeScript)',
                  desc: 'Complex state machines, web performance, and component hierarchy.',
                  mode: 'Text & Coding',
                  icon: <Compass size={18} />,
                  accent: 'var(--ai-cyan)',
                },
                {
                  role: 'Engineering Manager (Behavioral & Leadership)',
                  desc: 'STAR framework execution, executive poise, and conflict mediation.',
                  mode: 'Voice Simulation',
                  icon: <Award size={18} />,
                  accent: 'var(--ai-violet)',
                },
              ].map((rec) => (
                <div
                  key={rec.role}
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-default)',
                    borderRadius: 'var(--radius-md)',
                    padding: 'var(--space-4)',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: 'var(--space-3)',
                    cursor: 'pointer',
                    transition: 'all var(--transition-fast)',
                  }}
                  onClick={() => setIsSetupModalOpen(true)}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <Badge variant="primary">{rec.mode}</Badge>
                    </div>
                    <h4 style={{ fontSize: '0.92rem', color: 'var(--text-primary)', marginBottom: '4px' }}>
                      {rec.role}
                    </h4>
                    <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', margin: 0 }}>
                      {rec.desc}
                    </p>
                  </div>
                  <Button variant="secondary" size="sm" style={{ width: 'fit-content' }}>
                    Configure Simulation
                  </Button>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* Populated Dashboard for Authenticated Mode (1, 2, 3+ interviews) or Demo Mode */}
      {!isLoading && !hasError && !hasNoInterviews && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* AI Intelligence OS Insight Strip */}
          <AIIntelligenceInsightStrip
            onNavigate={onNavigate}
            progressData={progressData}
            isDemoMode={isDemoMode}
          />

          {/* 5 KPI Metric Cards with Sparklines */}
          <MetricGrid
            onNavigate={onNavigate}
            progressData={progressData}
            recentInterviews={recentInterviews}
            isDemoMode={isDemoMode}
          />

          {/* Phase 9: Personalized Candidate Intelligence */}
          <PersonalizedIntelligenceCard
            onNavigate={onNavigate}
            progressData={progressData}
            isDemoMode={isDemoMode}
          />

          {/* Main Intelligence Section: Readiness Score Card + Score Trend Range Chart */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: 'var(--space-6)',
            }}
          >
            <ReadinessScoreCard
              onNavigate={onNavigate}
              progressData={progressData}
              isDemoMode={isDemoMode}
            />
            <ScoreTrendCard
              progressData={progressData}
              isDemoMode={isDemoMode}
            />
          </div>

          {/* 6-Skill Breakdown + Daily Recommended Plan */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: 'var(--space-6)',
            }}
          >
            <SkillBreakdownCard
              progressData={progressData}
              isDemoMode={isDemoMode}
            />
            <TodayPlanCard
              onNavigate={onNavigate}
              progressData={progressData}
              isDemoMode={isDemoMode}
            />
          </div>

          {/* Recent Interviews History */}
          <RecentInterviewsList
            onNavigate={onNavigate}
            recentInterviews={recentInterviews}
            isDemoMode={isDemoMode}
          />
        </div>
      )}
    </PageContainer>
  )
}
