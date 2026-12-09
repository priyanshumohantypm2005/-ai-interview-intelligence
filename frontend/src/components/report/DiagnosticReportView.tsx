import React, { useEffect, useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  Layers,
  Lightbulb,
  Mic,
  Printer,
  RotateCcw,
  Sparkles,
  Target,
  Zap,
} from 'lucide-react'
import {
  evaluateInterview,
  getInterviewRecommendations,
  getInterviewReport,
  InterviewRecommendationResponse,
  InterviewReportResponse,
  QuestionEvaluationResponse,
} from '../../services/interviewApi'
import { DEMO_POST_INTERVIEW_REPORT } from '../../services/mockData'
import { NavRouteId } from '../../types/ui'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card, CircularProgress, ProgressBar } from '../ui/Card'

export type ReportTabId = 'summary' | 'competency' | 'questions' | 'telemetry' | 'coaching'

export interface DiagnosticReportViewProps {
  interviewId?: string | null
  initialReport?: InterviewReportResponse | null
  initialRecommendations?: InterviewRecommendationResponse | null
  isDemoMode?: boolean
  isModal?: boolean
  onClose?: () => void
  onNavigate?: (route: NavRouteId) => void
}

export const DiagnosticReportView: React.FC<DiagnosticReportViewProps> = ({
  interviewId,
  initialReport,
  initialRecommendations,
  isDemoMode = false,
  isModal: _isModal = false,
  onClose,
  onNavigate,
}) => {
  const [activeTab, setActiveTab] = useState<ReportTabId>('summary')
  const [report, setReport] = useState<InterviewReportResponse | null>(initialReport || null)
  const [recommendations, setRecommendations] = useState<InterviewRecommendationResponse | null>(
    initialRecommendations || null
  )
  const [isLoading, setIsLoading] = useState<boolean>(!initialReport && Boolean(interviewId && !isDemoMode))
  const [loadingStep, setLoadingStep] = useState<number>(1)
  const [error, setError] = useState<string | null>(null)
  const [expandedQuestionIds, setExpandedQuestionIds] = useState<Record<string, boolean>>({
    '0': true, // First question expanded by default
  })

  // Staged loading effect for authentic UX feedback
  useEffect(() => {
    if (!isLoading) return
    const timer = setInterval(() => {
      setLoadingStep((prev) => (prev < 4 ? prev + 1 : prev))
    }, 600)
    return () => clearInterval(timer)
  }, [isLoading])

  // Fetch report data if not provided
  useEffect(() => {
    if (initialReport) {
      setReport(initialReport)
    }
    if (initialRecommendations) {
      setRecommendations(initialRecommendations)
    }

    if (!interviewId || isDemoMode) {
      if (!initialReport && isDemoMode) {
        // Prepare demo report representation
        setReport({
          interview_id: 'demo-interview',
          overall_score: DEMO_POST_INTERVIEW_REPORT.overallScore,
          role: 'Senior Distributed Systems Architect',
          interview_mode: 'voice',
          duration_seconds: 345,
          competency_scores: {
            technical_depth: 88,
            problem_solving: 85,
            confidence_presence: 81,
            clarity_structure: 84,
            behavioral_leadership: 82,
            communication_conciseness: 74,
          },
          strengths: DEMO_POST_INTERVIEW_REPORT.strengths,
          improvements: DEMO_POST_INTERVIEW_REPORT.improvements,
          speech_telemetry: {
            speaking_pace_wpm: 136,
            filler_words: 2,
            confidence_signal: 'High',
            clarity_score: 84,
          },
          cross_answer_consistency_notes: [
            'Demonstrated consistent architectural principles balancing synchronous APIs with asynchronous event pipelines.',
            'Maintained disciplined trade-off framing (consistency vs availability) across both design and incident triage scenarios.',
          ],
          question_evaluations: [
            {
              question_id: 'demo-q1',
              depth_score: 90,
              problem_solving_score: 86,
              correctness_score: 88,
              communication_score: 75,
              relevance_score: 92,
              final_weighted_score: 86,
              rubric_type: 'system_design',
              confidence: 0.94,
              feedback_summary:
                'Exceptional distributed architectural articulation. Clearly identified sliding window counter trade-offs and Redis memory bounds.',
              strengths: ['Sliding window vs token bucket analysis', 'Redis memory cluster sharding'],
              weaknesses: ['Opening overview could be 30 seconds more concise'],
              missing_points: ['Explicit network partition failure recovery guarantees (CAP Theorem context)'],
              model_answer:
                'For a horizontally scalable distributed rate limiter at 100k QPS:\n1. Use a Sliding Window Counter algorithm backed by Redis Cluster with Lua scripts to ensure atomic increment and expiration.\n2. Implement a local in-memory L1 cache (sliding token bucket) on edge proxies with a 1-second sync interval to reduce Redis round-trips by 85%.\n3. Implement graceful degradation: if Redis latency spikes > 5ms or partitions, fail open to local heuristics with alert telemetry.\n4. Space complexity: O(N) where N = active user keys; time complexity O(1) per request evaluation.',
              dimensions: [
                {
                  dimension_name: 'Architecture & Modularity',
                  score: 90,
                  max_score: 100,
                  weight: 0.25,
                  level: 'Exemplary',
                  evidence: 'Articulated clean edge proxy L1 cache separation and Redis cluster backing.',
                  explanation: 'Strong structural separation between edge enforcement and centralized state.',
                  confidence: 0.95,
                },
                {
                  dimension_name: 'Scalability & Performance',
                  score: 92,
                  max_score: 100,
                  weight: 0.25,
                  level: 'Exemplary',
                  evidence: 'Explicit memory budgeting for 100k QPS with sub-millisecond Lua script execution.',
                  explanation: 'Exemplary understanding of high-throughput capacity bottlenecks.',
                  confidence: 0.94,
                },
                {
                  dimension_name: 'Tradeoffs & Constraints',
                  score: 84,
                  max_score: 100,
                  weight: 0.20,
                  level: 'Strong',
                  evidence: 'Compared sliding window counter vs token bucket memory consumption.',
                  explanation: 'Well-reasoned trade-off analysis balancing precision with memory overhead.',
                  confidence: 0.90,
                },
                {
                  dimension_name: 'Reliability & Failure Handling',
                  score: 78,
                  max_score: 100,
                  weight: 0.15,
                  level: 'Strong',
                  evidence: 'Identified local fallback mode during Redis partition events.',
                  explanation: 'Demonstrated resilience awareness; could specify circuit breaker recovery thresholds.',
                  confidence: 0.88,
                },
                {
                  dimension_name: 'Clarity & Structure',
                  score: 82,
                  max_score: 100,
                  weight: 0.15,
                  level: 'Strong',
                  evidence: 'Sequenced from problem framing to cache hierarchy to edge failover.',
                  explanation: 'Clear logical progression following standard system design methodology.',
                  confidence: 0.92,
                },
              ],
              evidence_ledger: {
                observed_evidence: [
                  "Explicitly proposed: 'Redis Cluster with Lua scripts'",
                  "Defined two-tier hierarchy: 'L1 edge proxy cache + L2 central Redis'",
                  "Specified failure mode: 'fail open to local heuristics during partition'",
                ],
                inferred_evidence: [
                  'Demonstrates senior-level understanding of atomic state management in distributed clusters.',
                  'Prioritizes availability over strict consistency during network partitions.',
                ],
                unknown_evidence: [
                  'Did not explicitly quantify CAP theorem trade-off implications for global multi-region replication.',
                ],
                negative_evidence: [
                  'Initial framing took 3.5 minutes before outlining system diagram.',
                ],
              },
              calibration: {
                seniority_standard: 'Senior',
                difficulty_level: 'Hard',
                rubric_type: 'system_design',
                raw_score: 85.5,
                calibrated_score: 86.0,
                adjustment_reason: 'Normalized for Senior Architecture bar on Hard distributed systems prompt.',
                evaluator_confidence: 0.94,
              },
            },
          ],
        })
      }
      return
    }

    if (initialReport && initialRecommendations) return

    const loadData = async () => {
      setIsLoading(true)
      setError(null)
      try {
        const [repRes, recRes] = await Promise.allSettled([
          getInterviewReport(interviewId),
          getInterviewRecommendations(interviewId),
        ])

        if (repRes.status === 'fulfilled' && repRes.value.success && repRes.value.data) {
          setReport(repRes.value.data)
        } else {
          // Try trigger evaluate endpoint if report wasn't generated yet
          const evalRes = await evaluateInterview(interviewId)
          if (evalRes.success && evalRes.data) {
            setReport(evalRes.data)
          } else {
            throw new Error('Unable to retrieve interview evaluation report.')
          }
        }

        if (recRes.status === 'fulfilled' && recRes.value.success && recRes.value.data) {
          setRecommendations(recRes.value.data)
        }
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : 'Failed to load diagnostic report.'
        setError(msg)
      } finally {
        setIsLoading(false)
      }
    }

    loadData()
  }, [interviewId, isDemoMode, initialReport, initialRecommendations])

  const toggleQuestion = (idx: string) => {
    setExpandedQuestionIds((prev) => ({
      ...prev,
      [idx]: !prev[idx],
    }))
  }

  const handlePrint = () => {
    window.print()
  }

  // Loading State with Structured Stages
  if (isLoading) {
    return (
      <div
        style={{
          padding: 'var(--space-8) var(--space-4)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          textAlign: 'center',
          gap: 'var(--space-4)',
        }}
      >
        <div
          style={{
            width: '48px',
            height: '48px',
            borderRadius: 'var(--radius-full)',
            background: 'linear-gradient(135deg, var(--primary), var(--ai-violet))',
            color: '#FFFFFF',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 4px 16px var(--primary-glow)',
            animation: 'pulse 1.5s infinite',
          }}
        >
          <Sparkles size={24} />
        </div>

        <div>
          <h3 style={{ fontSize: '1.15rem', color: 'var(--text-primary)' }}>
            Generating AI Diagnostic Report...
          </h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-muted)', marginTop: '4px' }}>
            {loadingStep === 1 && 'Step 1 of 4: Evaluating multi-dimensional question answers...'}
            {loadingStep === 2 && 'Step 2 of 4: Calibrating 6-competency rubric scores...'}
            {loadingStep === 3 && 'Step 3 of 4: Processing speech pace & delivery signals...'}
            {loadingStep === 4 && 'Step 4 of 4: Assembling personalized practice roadmap...'}
          </p>
        </div>

        <div style={{ width: '260px', marginTop: 'var(--space-2)' }}>
          <ProgressBar value={loadingStep * 25} color="var(--primary)" height={6} />
        </div>
      </div>
    )
  }

  // Error State with Retry Action
  if (error && !report) {
    return (
      <Card style={{ margin: 'var(--space-4) 0' }}>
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
              width: '44px',
              height: '44px',
              borderRadius: '50%',
              backgroundColor: 'var(--danger-bg)',
              color: 'var(--danger-text)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <AlertCircle size={22} />
          </div>
          <h3 style={{ fontSize: '1.1rem', color: 'var(--text-primary)' }}>
            Your diagnostic report couldn't be loaded
          </h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', maxWidth: '420px' }}>
            {error}
          </p>
          <div style={{ display: 'flex', gap: '8px' }}>
            {onClose && (
              <Button variant="secondary" onClick={onClose}>
                Close
              </Button>
            )}
            <Button
              variant="primary"
              onClick={() => {
                setError(null)
                setIsLoading(true)
              }}
              leftIcon={<RotateCcw size={14} />}
            >
              Retry
            </Button>
          </div>
        </div>
      </Card>
    )
  }

  const overallScore = report ? Math.round(report.overall_score) : 0
  const readinessScore = recommendations ? Math.round(recommendations.readiness_score) : Math.round(overallScore * 0.98)
  const competencies = report?.competency_scores || {
    technical_depth: 0,
    problem_solving: 0,
    confidence_presence: 0,
    clarity_structure: 0,
    behavioral_leadership: 0,
    communication_conciseness: 0,
  }

  const competencyItems = [
    {
      name: 'Technical Depth',
      score: Math.round(competencies.technical_depth),
      desc: 'Domain architectural knowledge, mechanisms, and implementation details.',
      benchmark: 85,
    },
    {
      name: 'Problem Solving',
      score: Math.round(competencies.problem_solving),
      desc: 'Trade-off evaluation, edge cases, and algorithmic rigor.',
      benchmark: 85,
    },
    {
      name: 'Confidence & Presence',
      score: Math.round(competencies.confidence_presence),
      desc: 'Assertiveness, decisive recommendations, and poise.',
      benchmark: 80,
    },
    {
      name: 'Clarity & Structure',
      score: Math.round(competencies.clarity_structure),
      desc: 'STAR framework adherence and systematic presentation.',
      benchmark: 85,
    },
    {
      name: 'Behavioral & Leadership',
      score: Math.round(competencies.behavioral_leadership),
      desc: 'Ownership, cross-team alignment, and incident mitigation.',
      benchmark: 85,
    },
    {
      name: 'Communication & Conciseness',
      score: Math.round(competencies.communication_conciseness),
      desc: 'Brevity, minimal filler words, and high signal-to-noise ratio.',
      benchmark: 85,
    },
  ]

  const strongestComp = competencyItems.reduce((max, c) => (c.score > max.score ? c : max), competencyItems[0])
  const weakestComp = competencyItems.reduce((min, c) => (c.score < min.score ? c : min), competencyItems[0])

  const nextBestActionText =
    recommendations?.next_best_action ||
    `Complete a targeted drill on ${weakestComp.name} to close primary score gaps.`

  const tabSequence: ReportTabId[] = ['summary', 'competency', 'questions', 'telemetry', 'coaching']

  const handleTabKeyDown = (e: React.KeyboardEvent) => {
    const currentIndex = tabSequence.indexOf(activeTab)
    if (e.key === 'ArrowRight') {
      e.preventDefault()
      const nextTab = tabSequence[(currentIndex + 1) % tabSequence.length]
      setActiveTab(nextTab)
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault()
      const prevTab = tabSequence[(currentIndex - 1 + tabSequence.length) % tabSequence.length]
      setActiveTab(prevTab)
    }
  }

  return (
    <div className="diagnostic-report-container" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
      {/* ============================================================
          TOP REPORT HEADER & KPI STRIP
          ============================================================ */}
      <div
        style={{
          backgroundColor: 'var(--bg-surface-elevated)',
          border: '1px solid var(--border-default)',
          borderRadius: 'var(--radius-xl)',
          padding: 'var(--space-5)',
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--space-4)',
        }}
      >
        {/* Header Title Row */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <Badge variant="purple">Comprehensive Diagnostic Report</Badge>
              <Badge variant="primary">{report?.interview_mode?.toUpperCase() || 'VOICE'}</Badge>
              <Badge variant="info">Completed</Badge>
            </div>
            <h1 style={{ fontSize: '1.45rem', color: 'var(--text-primary)', margin: 0 }}>
              {report?.role || 'Senior Distributed Systems Architect'}
            </h1>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '4px', margin: 0 }}>
              Duration: {Math.round((report?.duration_seconds || 0) / 60)} mins • {report?.question_evaluations?.length || 1} questions evaluated
            </p>
          </div>

          {/* Action Buttons (Print & Full View) */}
          <div className="report-action-controls" style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={handlePrint}
              leftIcon={<Printer size={14} />}
              aria-label="Print or save as PDF"
            >
              Print / Save as PDF
            </Button>
            {onClose && (
              <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close report">
                Close
              </Button>
            )}
          </div>
        </div>

        {/* 4-Metric Diagnostic KPI Strip */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
            gap: 'var(--space-3)',
            borderTop: '1px solid var(--border-subtle)',
            paddingTop: 'var(--space-4)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <CircularProgress
              value={overallScore}
              size={56}
              strokeWidth={6}
              color={overallScore >= 80 ? 'var(--color-success)' : 'var(--primary)'}
              label=""
            />
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
                Overall Score
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {overallScore}%
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>
                vs 85% Senior Target
              </div>
            </div>
          </div>

          <div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Readiness Index
            </div>
            <div style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--primary)', marginTop: '2px' }}>
              {readinessScore}%
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--success-text)', fontWeight: 600 }}>
              {recommendations?.readiness_level?.replace(/_/g, ' ') || 'STRONG CANDIDATE'}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Top Strength
            </div>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--success-text)', marginTop: '4px' }}>
              ✓ {strongestComp.name}
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              Score: {strongestComp.score}% (Above Benchmark)
            </div>
          </div>

          <div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>
              Primary Opportunity
            </div>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--warning-text)', marginTop: '4px' }}>
              ⚡ {weakestComp.name}
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              Score: {weakestComp.score}% (Gap to Close)
            </div>
          </div>
        </div>
      </div>

      {/* ============================================================
          STRUCTURED 5-TAB NAVIGATION BAR
          ============================================================ */}
      <div
        className="report-tab-bar"
        role="tablist"
        aria-label="Diagnostic report sections"
        onKeyDown={handleTabKeyDown}
        style={{
          display: 'flex',
          gap: '6px',
          borderBottom: '1px solid var(--border-default)',
          paddingBottom: '8px',
          overflowX: 'auto',
          WebkitOverflowScrolling: 'touch',
        }}
      >
        <Button
          variant={activeTab === 'summary' ? 'primary' : 'ghost'}
          size="sm"
          onClick={() => setActiveTab('summary')}
          role="tab"
          aria-selected={activeTab === 'summary'}
          aria-controls="tab-panel-summary"
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <Sparkles size={14} /> Summary
          </span>
        </Button>

        <Button
          variant={activeTab === 'competency' ? 'primary' : 'ghost'}
          size="sm"
          onClick={() => setActiveTab('competency')}
          role="tab"
          aria-selected={activeTab === 'competency'}
          aria-controls="tab-panel-competency"
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <Layers size={14} /> Competency Matrix
          </span>
        </Button>

        <Button
          variant={activeTab === 'questions' ? 'primary' : 'ghost'}
          size="sm"
          onClick={() => setActiveTab('questions')}
          role="tab"
          aria-selected={activeTab === 'questions'}
          aria-controls="tab-panel-questions"
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <HelpCircle size={14} /> Question Reviews ({report?.question_evaluations?.length || 1})
          </span>
        </Button>

        <Button
          variant={activeTab === 'telemetry' ? 'primary' : 'ghost'}
          size="sm"
          onClick={() => setActiveTab('telemetry')}
          role="tab"
          aria-selected={activeTab === 'telemetry'}
          aria-controls="tab-panel-telemetry"
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <Mic size={14} /> Speech & Delivery
          </span>
        </Button>

        <Button
          variant={activeTab === 'coaching' ? 'primary' : 'ghost'}
          size="sm"
          onClick={() => setActiveTab('coaching')}
          role="tab"
          aria-selected={activeTab === 'coaching'}
          aria-controls="tab-panel-coaching"
        >
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <Target size={14} /> Action Plan & Drills
          </span>
        </Button>
      </div>

      {/* ============================================================
          TAB 1: EXECUTIVE SUMMARY
          ============================================================ */}
      {activeTab === 'summary' && (
        <div id="tab-panel-summary" role="tabpanel" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {/* Next Best Action Highlight */}
          <div
            style={{
              backgroundColor: 'rgba(91, 91, 247, 0.08)',
              border: '1px solid rgba(91, 91, 247, 0.25)',
              borderRadius: 'var(--radius-lg)',
              padding: 'var(--space-4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '12px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div
                style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--primary)',
                  color: '#FFFFFF',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}
              >
                <Zap size={18} />
              </div>
              <div>
                <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase' }}>
                  ★ IMMEDIATE NEXT BEST ACTION
                </div>
                <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary)', marginTop: '2px' }}>
                  {nextBestActionText}
                </div>
              </div>
            </div>

            {onNavigate && (
              <Button
                variant="primary"
                size="sm"
                onClick={() => onNavigate('practice')}
                rightIcon={<ArrowRight size={13} />}
              >
                Start Recommended Drill
              </Button>
            )}
          </div>

          {/* AI Executive Assessment */}
          <Card title="AI Performance Diagnostic Assessment" subtitle="Automated synthesis against senior hiring rubric">
            <p style={{ fontSize: '0.88rem', color: 'var(--text-primary)', lineHeight: 1.6, margin: 0 }}>
              {recommendations?.coaching_summary ||
                `Overall performance evaluated at ${overallScore}%, demonstrating strong architectural competence in ${strongestComp.name} (${strongestComp.score}%). Primary hiring risk centers on ${weakestComp.name} (${weakestComp.score}%), where tighter conciseness and quantifiable trade-off metrics will solidify hiring committee consensus.`}
            </p>
          </Card>

          {/* Side-by-Side Strengths vs Opportunities */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-4)' }}>
            <div
              style={{
                backgroundColor: 'var(--success-bg)',
                border: '1px solid var(--success-border)',
                borderRadius: 'var(--radius-lg)',
                padding: 'var(--space-4)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--success-text)', fontWeight: 700, fontSize: '0.82rem', marginBottom: '8px', textTransform: 'uppercase' }}>
                <CheckCircle2 size={16} /> Demonstrated Strengths
              </div>
              <ul style={{ fontSize: '0.82rem', color: 'var(--text-primary)', paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '6px', margin: 0 }}>
                {report?.strengths && report.strengths.length > 0 ? (
                  report.strengths.map((st, i) => <li key={i}>{st}</li>)
                ) : (
                  <li>Structured architectural foundations with clear technical depth.</li>
                )}
              </ul>
            </div>

            <div
              style={{
                backgroundColor: 'var(--warning-bg)',
                border: '1px solid var(--warning-border)',
                borderRadius: 'var(--radius-lg)',
                padding: 'var(--space-4)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--warning-text)', fontWeight: 700, fontSize: '0.82rem', marginBottom: '8px', textTransform: 'uppercase' }}>
                <Lightbulb size={16} /> Key Growth Opportunities
              </div>
              <ul style={{ fontSize: '0.82rem', color: 'var(--text-primary)', paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '6px', margin: 0 }}>
                {report?.improvements && report.improvements.length > 0 ? (
                  report.improvements.map((imp, i) => <li key={i}>{imp}</li>)
                ) : (
                  <li>Quantify operational latency trade-offs with concrete production metrics.</li>
                )}
              </ul>
            </div>
          </div>

          {/* Phase 12 Cross-Answer Architectural Consistency */}
          {report?.cross_answer_consistency_notes && report.cross_answer_consistency_notes.length > 0 && (
            <Card title="Cross-Answer Architectural Consistency" subtitle="Session-wide coherence and technical alignment">
              <ul style={{ fontSize: '0.85rem', color: 'var(--text-primary)', margin: 0, paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {report.cross_answer_consistency_notes.map((note, i) => (
                  <li key={i}>{note}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}

      {/* ============================================================
          TAB 2: COMPETENCY MATRIX (6 DIMENSIONS)
          ============================================================ */}
      {activeTab === 'competency' && (
        <div id="tab-panel-competency" role="tabpanel" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <Card title="6 Standard Competency Dimensions" subtitle="Benchmarked against Senior & Staff Engineering hiring bars">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)', paddingTop: 'var(--space-1)' }}>
              {competencyItems.map((comp) => {
                const meetsBenchmark = comp.score >= comp.benchmark
                return (
                  <div
                    key={comp.name}
                    style={{
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-md)',
                      padding: 'var(--space-3) var(--space-4)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                          {comp.name}
                        </div>
                        <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                          {comp.desc}
                        </div>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Badge variant={meetsBenchmark ? 'success' : comp.score >= 75 ? 'primary' : 'warning'}>
                          {meetsBenchmark ? 'Benchmark Met' : comp.score >= 75 ? 'Developing' : 'Priority Focus'}
                        </Badge>
                        <span
                          className="tabular-nums"
                          style={{
                            fontSize: '1.1rem',
                            fontWeight: 700,
                            color: meetsBenchmark ? 'var(--success-text)' : 'var(--primary)',
                          }}
                        >
                          {comp.score}%
                        </span>
                      </div>
                    </div>
                    <ProgressBar
                      value={comp.score}
                      color={meetsBenchmark ? 'var(--color-success)' : 'var(--primary)'}
                      height={6}
                    />

                    {/* Phase 9: Personalized Evidence & Historical Context */}
                    {report?.competency_insights && (
                      <div style={{ marginTop: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.78rem', borderTop: '1px solid var(--border-subtle)', paddingTop: 'var(--space-2)' }}>
                        {(() => {
                          const insight = report.competency_insights.find(i => i.dimension === comp.name)
                          if (!insight) return null
                          return (
                            <>
                              <div style={{ color: 'var(--text-secondary)' }}>
                                <strong style={{ color: 'var(--text-primary)' }}>Evidence:</strong> {insight.evidence}
                              </div>
                              {insight.historical_context && (
                                <div style={{ color: 'var(--text-secondary)' }}>
                                  <strong style={{ color: 'var(--primary)' }}>Historical Context:</strong> {insight.historical_context}
                                </div>
                              )}
                              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '6px', marginTop: '2px' }}>
                                <div style={{ backgroundColor: 'var(--bg-surface)', padding: '6px 8px', borderRadius: '4px' }}>
                                  <span style={{ color: 'var(--success-text)', fontWeight: 600 }}>What Improved: </span>
                                  <span>{insight.what_improved || 'Baseline established'}</span>
                                </div>
                                <div style={{ backgroundColor: 'var(--bg-surface)', padding: '6px 8px', borderRadius: '4px' }}>
                                  <span style={{ color: 'var(--warning-text)', fontWeight: 600 }}>Needs Work: </span>
                                  <span>{insight.what_needs_work}</span>
                                </div>
                              </div>
                              <div style={{ color: 'var(--primary)', marginTop: '2px', fontWeight: 500 }}>
                                <strong>Next Action:</strong> {insight.next_action}
                              </div>
                            </>
                          )
                        })()}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </Card>
        </div>
      )}

      {/* ============================================================
          TAB 3: QUESTION-BY-QUESTION REVIEW (ACCORDIONS)
          ============================================================ */}
      {activeTab === 'questions' && (
        <div id="tab-panel-questions" role="tabpanel" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {report?.question_evaluations && report.question_evaluations.length > 0 ? (
            report.question_evaluations.map((qEval: QuestionEvaluationResponse, idx: number) => {
              const isExpanded = expandedQuestionIds[idx.toString()] ?? false
              return (
                <div
                  key={qEval.question_id || idx}
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-default)',
                    borderRadius: 'var(--radius-lg)',
                    overflow: 'hidden',
                  }}
                >
                  {/* Collapsible Accordion Header */}
                  <button
                    onClick={() => toggleQuestion(idx.toString())}
                    aria-expanded={isExpanded}
                    style={{
                      width: '100%',
                      padding: 'var(--space-4)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      background: 'none',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'left',
                      gap: '12px',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '2px', flexWrap: 'wrap' }}>
                        <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase' }}>
                          Question {idx + 1}
                        </span>
                        <Badge variant="cyan">
                          {qEval.rubric_type ? `${qEval.rubric_type.replace('_', ' ').toUpperCase()} RUBRIC` : 'RUBRIC EVALUATED'}
                        </Badge>
                        {qEval.confidence !== undefined && (
                          <Badge variant="info" size="sm">
                            Confidence: {Math.round(qEval.confidence * 100)}%
                          </Badge>
                        )}
                        {qEval.calibration?.seniority_standard && (
                          <Badge variant="purple" size="sm">
                            {qEval.calibration.seniority_standard.toUpperCase()} BAR
                          </Badge>
                        )}
                      </div>
                      <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                        {qEval.feedback_summary.slice(0, 85)}...
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span
                        className="tabular-nums"
                        style={{
                          fontSize: '1.1rem',
                          fontWeight: 700,
                          color: qEval.final_weighted_score >= 80 ? 'var(--success-text)' : 'var(--primary)',
                        }}
                      >
                        {Math.round(qEval.final_weighted_score)}%
                      </span>
                      {isExpanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                    </div>
                  </button>

                  {/* Expanded Accordion Body */}
                  {isExpanded && (
                    <div
                      style={{
                        padding: '0 var(--space-4) var(--space-4) var(--space-4)',
                        borderTop: '1px solid var(--border-subtle)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 'var(--space-3)',
                        marginTop: '4px',
                        paddingTop: 'var(--space-3)',
                      }}
                    >
                      {/* Phase 12 Multi-Dimensional Rubric Cards */}
                      {qEval.dimensions && qEval.dimensions.length > 0 ? (
                        <div>
                          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '8px' }}>
                            Multi-Dimensional Rubric Assessment ({qEval.rubric_type?.replace('_', ' ') || 'standard'})
                          </div>
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '8px' }}>
                            {qEval.dimensions.map((dim, dIdx) => (
                              <div
                                key={dIdx}
                                style={{
                                  backgroundColor: 'var(--bg-surface)',
                                  border: '1px solid var(--border-subtle)',
                                  borderRadius: 'var(--radius-md)',
                                  padding: '10px 12px',
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                                  <span style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--text-primary)' }}>
                                    {dim.dimension_name}
                                  </span>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                    <Badge
                                      variant={
                                        dim.score >= 88 ? 'success' : dim.score >= 74 ? 'cyan' : dim.score >= 58 ? 'warning' : 'danger'
                                      }
                                      size="sm"
                                    >
                                      {dim.level}
                                    </Badge>
                                    <span style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--text-primary)' }}>
                                      {Math.round(dim.score)}%
                                    </span>
                                  </div>
                                </div>
                                <ProgressBar value={dim.score} height={4} />
                                {dim.evidence && (
                                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '6px', lineHeight: 1.4 }}>
                                    <strong style={{ color: 'var(--text-primary)' }}>Evidence:</strong> {dim.evidence}
                                  </div>
                                )}
                                {dim.explanation && (
                                  <div style={{ fontSize: '0.73rem', color: 'var(--text-muted)', marginTop: '2px', lineHeight: 1.3 }}>
                                    {dim.explanation}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      ) : (
                        /* Legacy 5-Dimension Rubric Scoring */
                        <div>
                          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
                            5-Dimension Rubric Scoring
                          </div>
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '8px' }}>
                            <div>
                              <ProgressBar label="Technical Depth" value={qEval.depth_score} height={5} />
                            </div>
                            <div>
                              <ProgressBar label="Problem Solving" value={qEval.problem_solving_score} height={5} />
                            </div>
                            <div>
                              <ProgressBar label="Correctness" value={qEval.correctness_score} height={5} />
                            </div>
                            <div>
                              <ProgressBar label="Communication" value={qEval.communication_score} height={5} />
                            </div>
                            <div>
                              <ProgressBar label="Relevance" value={qEval.relevance_score} height={5} />
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Phase 12 Evidence Ledger (Observed vs Inferred vs Negative) */}
                      {qEval.evidence_ledger && (
                        <div
                          style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
                            gap: '8px',
                          }}
                        >
                          {/* Observed Evidence */}
                          <div
                            style={{
                              backgroundColor: 'var(--success-bg)',
                              border: '1px solid var(--success-border)',
                              borderRadius: 'var(--radius-md)',
                              padding: '10px 12px',
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--success-text)', fontWeight: 700, fontSize: '0.72rem', textTransform: 'uppercase', marginBottom: '4px' }}>
                              <CheckCircle2 size={13} /> Observed Candidate Evidence
                            </div>
                            <ul style={{ fontSize: '0.78rem', color: 'var(--text-primary)', paddingLeft: '1.1rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '2px' }}>
                              {qEval.evidence_ledger.observed_evidence.length > 0 ? (
                                qEval.evidence_ledger.observed_evidence.map((obs, i) => <li key={i}>{obs}</li>)
                              ) : (
                                <li>Direct technical evidence verified across response.</li>
                              )}
                            </ul>
                          </div>

                          {/* Evaluator Deductions (Inferred) */}
                          <div
                            style={{
                              backgroundColor: 'var(--bg-surface)',
                              border: '1px solid var(--border-subtle)',
                              borderRadius: 'var(--radius-md)',
                              padding: '10px 12px',
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--primary)', fontWeight: 700, fontSize: '0.72rem', textTransform: 'uppercase', marginBottom: '4px' }}>
                              <Sparkles size={13} /> Evaluator Inferred Deductions
                            </div>
                            <ul style={{ fontSize: '0.78rem', color: 'var(--text-primary)', paddingLeft: '1.1rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '2px' }}>
                              {qEval.evidence_ledger.inferred_evidence.length > 0 ? (
                                qEval.evidence_ledger.inferred_evidence.map((inf, i) => <li key={i}>{inf}</li>)
                              ) : (
                                <li>No extraneous inferences; scored strictly on stated evidence.</li>
                              )}
                            </ul>
                          </div>

                          {/* Negative Evidence */}
                          {qEval.evidence_ledger.negative_evidence && qEval.evidence_ledger.negative_evidence.length > 0 && (
                            <div
                              style={{
                                backgroundColor: 'var(--warning-bg)',
                                border: '1px solid var(--warning-border)',
                                borderRadius: 'var(--radius-md)',
                                padding: '10px 12px',
                              }}
                            >
                              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--warning-text)', fontWeight: 700, fontSize: '0.72rem', textTransform: 'uppercase', marginBottom: '4px' }}>
                                <AlertCircle size={13} /> Negative Evidence & Gaps
                              </div>
                              <ul style={{ fontSize: '0.78rem', color: 'var(--text-primary)', paddingLeft: '1.1rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '2px' }}>
                                {qEval.evidence_ledger.negative_evidence.map((neg, i) => <li key={i}>{neg}</li>)}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}

                      {/* Qualitative Feedback */}
                      <div style={{ backgroundColor: 'var(--bg-surface)', padding: '10px 12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                        <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase', marginBottom: '2px' }}>
                          Evaluator Feedback Summary
                        </div>
                        <p style={{ fontSize: '0.82rem', color: 'var(--text-primary)', margin: 0, lineHeight: 1.5 }}>
                          {qEval.feedback_summary}
                        </p>
                      </div>

                      {/* Missing Points / Gaps */}
                      {qEval.missing_points && qEval.missing_points.length > 0 && (
                        <div style={{ backgroundColor: 'var(--warning-bg)', border: '1px solid var(--warning-border)', padding: '10px 12px', borderRadius: 'var(--radius-md)' }}>
                          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--warning-text)', textTransform: 'uppercase', marginBottom: '4px' }}>
                            ⚡ Identified Gaps & Missing Rubric Concepts
                          </div>
                          <ul style={{ fontSize: '0.8rem', color: 'var(--text-primary)', paddingLeft: '1.2rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '3px' }}>
                            {qEval.missing_points.map((mp, i) => (
                              <li key={i}>{mp}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Exemplar / Model Answer */}
                      {qEval.model_answer ? (
                        <div style={{ backgroundColor: 'var(--bg-surface)', border: '1px solid var(--border-default)', padding: '12px', borderRadius: 'var(--radius-md)' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                            <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--color-success)', textTransform: 'uppercase' }}>
                              ✓ Benchmark Exemplar Answer
                            </span>
                            <Badge variant="purple" size="sm">Staff Rubric Standard</Badge>
                          </div>
                          <pre
                            style={{
                              fontSize: '0.8rem',
                              color: 'var(--text-primary)',
                              fontFamily: 'var(--font-sans)',
                              whiteSpace: 'pre-wrap',
                              wordBreak: 'break-word',
                              overflowWrap: 'anywhere',
                              margin: 0,
                              lineHeight: 1.55,
                            }}
                          >
                            {qEval.model_answer}
                          </pre>
                        </div>
                      ) : (
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                          Model answer unavailable for this question format.
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })
          ) : (
            <Card>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', textAlign: 'center', margin: 'var(--space-4) 0' }}>
                No individual question evaluations recorded for this session.
              </p>
            </Card>
          )}
        </div>
      )}

      {/* ============================================================
          TAB 4: SPEECH & DELIVERY TELEMETRY
          ============================================================ */}
      {activeTab === 'telemetry' && (
        <div id="tab-panel-telemetry" role="tabpanel" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-4)' }}>
            <Card title="Speaking Pace" subtitle="Cadence Analysis">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: 'var(--space-2)' }}>
                <div className="tabular-nums" style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {report?.speech_telemetry?.speaking_pace_wpm || 136} <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>WPM</span>
                </div>
                <Badge variant="success" size="sm">Optimal Range (125-155 WPM)</Badge>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '6px', margin: 0 }}>
                  Within a strong conversational cadence for architectural discussions.
                </p>
              </div>
            </Card>

            <Card title="Verbal Filler Analysis" subtitle="Brevity & Conciseness">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: 'var(--space-2)' }}>
                <div className="tabular-nums" style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--success-text)' }}>
                  {report?.speech_telemetry?.filler_words || 2} <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>detected</span>
                </div>
                <Badge variant="success" size="sm">High Precision</Badge>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '6px', margin: 0 }}>
                  Low filler word density indicates structured articulation and composure.
                </p>
              </div>
            </Card>

            <Card title="Delivery Confidence" subtitle="Assertiveness Heuristic">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: 'var(--space-2)' }}>
                <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--primary)' }}>
                  {report?.speech_telemetry?.confidence_signal || 'High'}
                </div>
                <Badge variant="purple" size="sm">Executive Presence</Badge>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '6px', margin: 0 }}>
                  Clear technical decisions without hesitation or hedging.
                </p>
              </div>
            </Card>

            <Card title="Verbal Clarity" subtitle="Text & Speech Precision">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: 'var(--space-2)' }}>
                <div className="tabular-nums" style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--color-success)' }}>
                  {report?.speech_telemetry?.clarity_score || 84}%
                </div>
                <Badge variant="cyan" size="sm">Signal-to-Noise: High</Badge>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '6px', margin: 0 }}>
                  High domain precision and minimal extraneous vocabulary.
                </p>
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* ============================================================
          TAB 5: AI COACHING & ACTION PLAN
          ============================================================ */}
      {activeTab === 'coaching' && (
        <div id="tab-panel-coaching" role="tabpanel" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {/* Action Plan List */}
          <Card title="Personalized 3-Step Action Plan" subtitle="Tailored drills to accelerate hiring readiness">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {(recommendations?.action_plan && recommendations.action_plan.length > 0
                ? recommendations.action_plan
                : [
                    {
                      title: 'Master Concurrency Control & Snapshot Isolation',
                      description: 'Deep dive on Serializable Snapshot Isolation vs 2-Phase Locking trade-offs.',
                      category: 'System Design',
                      priority: 'high' as const,
                      estimated_minutes: 30,
                      measurable_goal: 'Articulate write skew anomalies and resolution within 90 seconds.',
                    },
                    {
                      title: 'Refine STAR Story: Production Incident Mitigation',
                      description: 'Structure an executive incident triage narrative with quantitative metrics.',
                      category: 'Behavioral',
                      priority: 'medium' as const,
                      estimated_minutes: 25,
                      measurable_goal: 'Deliver clear technical action points under 2 minutes.',
                    },
                  ]
              ).map((step, i) => (
                <div
                  key={i}
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-default)',
                    borderRadius: 'var(--radius-md)',
                    padding: 'var(--space-3) var(--space-4)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: '10px',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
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
                        fontWeight: 700,
                        fontSize: '0.85rem',
                        flexShrink: 0,
                      }}
                    >
                      {i + 1}
                    </div>
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.88rem', color: 'var(--text-primary)' }}>
                        {step.title}
                      </div>
                      <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                        {step.category} • ~{step.estimated_minutes} mins • Goal: {step.measurable_goal}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Badge variant={step.priority === 'high' ? 'danger' : 'warning'} size="sm">
                      {step.priority.toUpperCase()}
                    </Badge>
                    {onNavigate && (
                      <Button size="sm" variant="secondary" onClick={() => onNavigate('practice')}>
                        Practice
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Targeted Practice Questions */}
          {recommendations?.practice_questions && recommendations.practice_questions.length > 0 && (
            <Card title="Recommended Practice Questions" subtitle="Targeted interview questions selected by Question Engine">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 'var(--space-3)' }}>
                {recommendations.practice_questions.map((pq, idx) => (
                  <div
                    key={pq.question_id || idx}
                    style={{
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-md)',
                      padding: '12px 14px',
                      display: 'flex',
                      flexDirection: 'column',
                      justifyContent: 'space-between',
                      gap: '8px',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                        <Badge variant="info">{pq.category}</Badge>
                        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                          {pq.difficulty}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                        {pq.topic}
                      </div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                        {pq.reason}
                      </div>
                    </div>

                    {onNavigate && (
                      <Button
                        size="sm"
                        variant="ghost"
                        style={{ alignSelf: 'flex-start', padding: '0 4px' }}
                        onClick={() => onNavigate('mock-interview')}
                      >
                        Launch Simulation →
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* AI Coach Continuity Card */}
          <div
            style={{
              backgroundColor: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-lg)',
              padding: 'var(--space-4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '12px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Bot size={24} style={{ color: 'var(--primary)' }} />
              <div>
                <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                  Continue Discussion with AI Coach
                </div>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                  Deep dive into these rubric scores with continuous adaptive coaching.
                </div>
              </div>
            </div>

            {onNavigate && (
              <Button variant="primary" size="sm" onClick={() => onNavigate('ai-coach')} leftIcon={<Bot size={14} />}>
                Open AI Coach
              </Button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
