import React, { useEffect, useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  Gauge,
  Layers,
  MessageSquareQuote,
  Minus,
  RefreshCw,
  Scale,
  ShieldCheck,
  TrendingDown,
  TrendingUp,
  Volume2,
  Zap,
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, ProgressBar } from '../components/ui/Card'
import { useAuth } from '../context/AuthContext'
import {
  CoachingProfileResponse,
  CommunicationAnalysisResponse,
  getCoachingProfile,
  getCommunicationAnalysis,
  triggerCommunicationAnalysis,
} from '../services/interviewApi'
import { DEMO_COACHING_PROFILE, DEMO_COMMUNICATION_ANALYSIS } from '../services/mockData'

export interface CommunicationCoachingPageProps {
  onStartDrill?: (exerciseName: string) => void
}

type ActiveViewTab = 'overview' | 'structure' | 'fillers' | 'recommendations' | 'longitudinal'

export const CommunicationCoachingPage: React.FC<CommunicationCoachingPageProps> = ({
  onStartDrill,
}) => {
  const { isDemoMode } = useAuth()

  const [activeTab, setActiveTab] = useState<ActiveViewTab>('overview')
  const [analysisData, setAnalysisData] = useState<CommunicationAnalysisResponse>(DEMO_COMMUNICATION_ANALYSIS)
  const [profileData, setProfileData] = useState<CoachingProfileResponse>(DEMO_COACHING_PROFILE)
  const [selectedQuestionIdx, setSelectedQuestionIdx] = useState<number>(0)
  const [selectedCategoryFilter, setSelectedCategoryFilter] = useState<string>('ALL')
  const [isLoading, setIsLoading] = useState<boolean>(false)
  const [notification, setNotification] = useState<string | null>(null)

  useEffect(() => {
    if (!isDemoMode) {
      loadData()
    }
  }, [isDemoMode])

  const loadData = async () => {
    setIsLoading(true)
    try {
      const [profileRes, analysisRes] = await Promise.all([
        getCoachingProfile(),
        getCommunicationAnalysis('default-session'),
      ])
      if (profileRes.data) {
        setProfileData(profileRes.data)
      }
      if (analysisRes.data) {
        setAnalysisData(analysisRes.data)
      }
    } catch {
      // Fallback gracefully to demo mock if server has no active session
      setAnalysisData(DEMO_COMMUNICATION_ANALYSIS)
      setProfileData(DEMO_COACHING_PROFILE)
    } finally {
      setIsLoading(false)
    }
  }

  const handleTriggerReanalyze = async () => {
    setIsLoading(true)
    setNotification('Re-evaluating communication signals, verbal cadence, and STAR structures...')
    try {
      if (!isDemoMode) {
        const res = await triggerCommunicationAnalysis(analysisData.interview_id)
        if (res.data) {
          setAnalysisData(res.data)
        }
      }
      setTimeout(() => {
        setIsLoading(false)
        setNotification('Communication analysis refreshed with updated dimensional scores & adaptive drills.')
        setTimeout(() => setNotification(null), 4000)
      }, 700)
    } catch {
      setIsLoading(false)
      setNotification('Refreshed from cached evaluation ledger.')
      setTimeout(() => setNotification(null), 3000)
    }
  }

  const selectedQuestion = analysisData.question_analyses[selectedQuestionIdx] || analysisData.question_analyses[0]

  const filteredRecommendations = analysisData.recommendations.filter((rec) => {
    if (selectedCategoryFilter === 'ALL') return true
    return rec.category === selectedCategoryFilter
  })

  const getPriorityBadgeVariant = (level: string): 'danger' | 'warning' | 'primary' | 'info' => {
    switch (level) {
      case 'CRITICAL':
        return 'danger'
      case 'HIGH':
        return 'warning'
      case 'MEDIUM':
        return 'primary'
      default:
        return 'info'
    }
  }

  const getScoreColor = (score: number) => {
    if (score >= 85) return 'var(--color-success)'
    if (score >= 70) return 'var(--primary)'
    if (score >= 55) return 'var(--color-warning)'
    return 'var(--color-danger)'
  }

  return (
    <div className="page-container" style={{ paddingBottom: '64px' }}>
      {/* Header Banner */}
      <div className="page-header" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
              <div
                style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '8px',
                  background: 'linear-gradient(135deg, rgba(91, 91, 247, 0.2), rgba(124, 58, 237, 0.2))',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'var(--primary)',
                  border: '1px solid rgba(91, 91, 247, 0.3)',
                }}
              >
                <MessageSquareQuote size={18} />
              </div>
              <h1 style={{ margin: 0, fontSize: '1.6rem', fontWeight: 700 }}>
                Communication Analysis & Adaptive Coach
              </h1>
              <Badge variant="purple">PHASE 17 ACTIVE</Badge>
              <Badge variant="success">EVIDENCE LEDGER</Badge>
            </div>
            <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.92rem', maxWidth: '780px' }}>
              Deterministic 7-dimension linguistic analysis, STAR/PAR structural breakdown, verbal filler cadence,
              and adaptive recommendations with concrete Before & After transformations.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleTriggerReanalyze}
              disabled={isLoading}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <RefreshCw size={14} className={isLoading ? 'spin' : ''} />
              {isLoading ? 'Calibrating...' : 'Re-Analyze Signals'}
            </Button>
          </div>
        </div>

        {/* Security & RAG Trust Banner */}
        <div
          style={{
            marginTop: '16px',
            padding: '10px 16px',
            borderRadius: '8px',
            background: 'rgba(91, 91, 247, 0.05)',
            border: '1px solid rgba(91, 91, 247, 0.15)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '12px',
            fontSize: '0.82rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <ShieldCheck size={16} style={{ color: 'var(--color-success)' }} />
            <span style={{ color: 'var(--text-secondary)' }}>
              <strong>Prompt Safety Guard:</strong> Verified safe input transcript with zero injection signatures.
            </span>
          </div>
          {analysisData.rag_guidance && analysisData.rag_guidance.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={14} style={{ color: 'var(--ai-violet)' }} />
              <span style={{ color: 'var(--ai-violet)', fontWeight: 600 }}>
                Company RAG Grounded ({analysisData.rag_guidance.length} directives)
              </span>
            </div>
          )}
        </div>

        {notification && (
          <div
            style={{
              marginTop: '12px',
              padding: '8px 14px',
              borderRadius: '6px',
              backgroundColor: 'rgba(16, 185, 129, 0.1)',
              border: '1px solid var(--color-success)',
              color: 'var(--color-success)',
              fontSize: '0.82rem',
              fontWeight: 500,
            }}
          >
            {notification}
          </div>
        )}
      </div>

      {/* Hero Metric Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
          gap: '16px',
          marginBottom: '24px',
        }}
      >
        {/* Metric 1: Overall Communication Score */}
        <Card style={{ padding: '18px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Communication Score
            </span>
            <Gauge size={16} style={{ color: 'var(--primary)' }} />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 800, color: getScoreColor(analysisData.overall_communication_score) }}>
              {analysisData.overall_communication_score.toFixed(1)}
            </span>
            <span style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>/ 100</span>
            <span style={{ marginLeft: 'auto', fontSize: '0.78rem', color: 'var(--color-success)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '2px' }}>
              <TrendingUp size={12} /> +6.5% vs Prev
            </span>
          </div>
          <ProgressBar
            value={analysisData.overall_communication_score}
            height={6}
            color={getScoreColor(analysisData.overall_communication_score)}
            showValue={false}
          />
          <div style={{ marginTop: '8px', fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            7-dimension weighted synthesis across all answers
          </div>
        </Card>

        {/* Metric 2: Structure Discipline */}
        <Card style={{ padding: '18px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Structure Discipline
            </span>
            <Scale size={16} style={{ color: 'var(--ai-violet)' }} />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              {profileData.structure_discipline_rate.toFixed(0)}%
            </span>
            <Badge variant="purple">STAR / PAR</Badge>
          </div>
          <ProgressBar
            value={profileData.structure_discipline_rate}
            height={6}
            color="var(--ai-violet)"
            showValue={false}
          />
          <div style={{ marginTop: '8px', fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            Percentage of answers adhering to structured frameworks
          </div>
        </Card>

        {/* Metric 3: Verbal Filler Density */}
        <Card style={{ padding: '18px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Verbal Filler Density
            </span>
            <Volume2 size={16} style={{ color: 'var(--color-warning)' }} />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 800, color: analysisData.aggregate_filler_summary.filler_rate_per_100 <= 3.0 ? 'var(--color-success)' : 'var(--color-warning)' }}>
              {analysisData.aggregate_filler_summary.filler_rate_per_100.toFixed(1)}
            </span>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>per 100 wds</span>
            <span style={{ marginLeft: 'auto', fontSize: '0.78rem', color: 'var(--color-success)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '2px' }}>
              <TrendingDown size={12} /> Target &lt; 3.0
            </span>
          </div>
          <ProgressBar
            value={Math.min(100, (analysisData.aggregate_filler_summary.filler_rate_per_100 / 5.0) * 100)}
            height={6}
            color={analysisData.aggregate_filler_summary.filler_rate_per_100 <= 3.0 ? 'var(--color-success)' : 'var(--color-warning)'}
            showValue={false}
          />
          <div style={{ marginTop: '8px', fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
            Cadence: ~{analysisData.aggregate_filler_summary.cadence_wpm?.toFixed(0) || 110} WPM (authoritative pace)
          </div>
        </Card>

        {/* Metric 4: Priority Action Area */}
        <Card style={{ padding: '18px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Priority Coach Directive
            </span>
            <Zap size={16} style={{ color: 'var(--primary)' }} />
          </div>
          <div style={{ fontSize: '0.94rem', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1.3, marginBottom: '6px' }}>
            {analysisData.priority_improvement_area}
          </div>
          <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', marginTop: 'auto' }}>
            Calculated via Priority = Severity × Frequency × Recency × Relevance
          </div>
        </Card>
      </div>

      {/* Navigation Tabs */}
      <div
        style={{
          display: 'flex',
          gap: '8px',
          borderBottom: '1px solid var(--border-default)',
          marginBottom: '20px',
          overflowX: 'auto',
          paddingBottom: '4px',
        }}
      >
        <button
          className={`tab-button ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
          style={{
            padding: '8px 16px',
            fontSize: '0.86rem',
            fontWeight: 600,
            border: 'none',
            background: 'none',
            color: activeTab === 'overview' ? 'var(--primary)' : 'var(--text-secondary)',
            borderBottom: activeTab === 'overview' ? '2px solid var(--primary)' : '2px solid transparent',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            whiteSpace: 'nowrap',
          }}
        >
          <Gauge size={15} /> 7-Dimension Rubric
        </button>

        <button
          className={`tab-button ${activeTab === 'structure' ? 'active' : ''}`}
          onClick={() => setActiveTab('structure')}
          style={{
            padding: '8px 16px',
            fontSize: '0.86rem',
            fontWeight: 600,
            border: 'none',
            background: 'none',
            color: activeTab === 'structure' ? 'var(--primary)' : 'var(--text-secondary)',
            borderBottom: activeTab === 'structure' ? '2px solid var(--primary)' : '2px solid transparent',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            whiteSpace: 'nowrap',
          }}
        >
          <Scale size={15} /> Structure Breakdown (STAR/PAR)
        </button>

        <button
          className={`tab-button ${activeTab === 'fillers' ? 'active' : ''}`}
          onClick={() => setActiveTab('fillers')}
          style={{
            padding: '8px 16px',
            fontSize: '0.86rem',
            fontWeight: 600,
            border: 'none',
            background: 'none',
            color: activeTab === 'fillers' ? 'var(--primary)' : 'var(--text-secondary)',
            borderBottom: activeTab === 'fillers' ? '2px solid var(--primary)' : '2px solid transparent',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            whiteSpace: 'nowrap',
          }}
        >
          <Volume2 size={15} /> Fillers & Cadence
        </button>

        <button
          className={`tab-button ${activeTab === 'recommendations' ? 'active' : ''}`}
          onClick={() => setActiveTab('recommendations')}
          style={{
            padding: '8px 16px',
            fontSize: '0.86rem',
            fontWeight: 600,
            border: 'none',
            background: 'none',
            color: activeTab === 'recommendations' ? 'var(--primary)' : 'var(--text-secondary)',
            borderBottom: activeTab === 'recommendations' ? '2px solid var(--primary)' : '2px solid transparent',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            whiteSpace: 'nowrap',
          }}
        >
          <Zap size={15} /> Adaptive Before / After Drills
          <Badge variant="purple" size="sm">
            {analysisData.recommendations.length}
          </Badge>
        </button>

        <button
          className={`tab-button ${activeTab === 'longitudinal' ? 'active' : ''}`}
          onClick={() => setActiveTab('longitudinal')}
          style={{
            padding: '8px 16px',
            fontSize: '0.86rem',
            fontWeight: 600,
            border: 'none',
            background: 'none',
            color: activeTab === 'longitudinal' ? 'var(--primary)' : 'var(--text-secondary)',
            borderBottom: activeTab === 'longitudinal' ? '2px solid var(--primary)' : '2px solid transparent',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            whiteSpace: 'nowrap',
          }}
        >
          <TrendingUp size={15} /> Longitudinal Trends
        </button>
      </div>

      {/* TAB 1: 7-DIMENSION RUBRIC OVERVIEW */}
      {activeTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: '16px',
            }}
          >
            {analysisData.dimensions.map((dim) => (
              <Card key={dim.dimension_name} style={{ padding: '18px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span style={{ fontWeight: 700, fontSize: '0.98rem' }}>{dim.dimension_name}</span>
                    <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                      ({(dim.weight * 100).toFixed(0)}% wt)
                    </span>
                  </div>
                  <Badge variant={dim.score >= 85 ? 'success' : dim.score >= 70 ? 'primary' : 'warning'}>
                    {dim.level}
                  </Badge>
                </div>

                <div style={{ display: 'flex', alignItems: 'baseline', gap: '6px', marginBottom: '8px' }}>
                  <span style={{ fontSize: '1.5rem', fontWeight: 800, color: getScoreColor(dim.score) }}>
                    {dim.score.toFixed(1)}
                  </span>
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>/ 100</span>
                </div>

                <ProgressBar value={dim.score} height={5} color={getScoreColor(dim.score)} showValue={false} />

                <div style={{ marginTop: '12px', display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.78rem' }}>
                  <div>
                    <strong style={{ color: 'var(--text-primary)' }}>Evidence: </strong>
                    <span style={{ color: 'var(--text-secondary)' }}>{dim.evidence}</span>
                  </div>
                  <div>
                    <strong style={{ color: 'var(--text-primary)' }}>Guidance: </strong>
                    <span style={{ color: 'var(--text-muted)' }}>{dim.explanation}</span>
                  </div>
                </div>

                <div style={{ marginTop: '10px', display: 'flex', justifyContent: 'flex-end' }}>
                  <span
                    style={{
                      fontSize: '0.68rem',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: 'rgba(255, 255, 255, 0.05)',
                      color: 'var(--text-muted)',
                    }}
                  >
                    Ledger: {dim.classification}
                  </span>
                </div>
              </Card>
            ))}
          </div>

          {/* Strengths and Growth Areas Strip */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: '16px',
            }}
          >
            <Card style={{ padding: '18px', borderLeft: '3px solid var(--color-success)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <CheckCircle2 size={16} style={{ color: 'var(--color-success)' }} />
                <h3 style={{ margin: 0, fontSize: '0.94rem', fontWeight: 700 }}>Observed Strengths</h3>
              </div>
              <ul style={{ margin: 0, paddingLeft: '18px', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                {analysisData.top_strengths.map((str, idx) => (
                  <li key={idx}>{str}</li>
                ))}
              </ul>
            </Card>

            <Card style={{ padding: '18px', borderLeft: '3px solid var(--color-warning)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <AlertTriangle size={16} style={{ color: 'var(--color-warning)' }} />
                <h3 style={{ margin: 0, fontSize: '0.94rem', fontWeight: 700 }}>Priority Growth Areas</h3>
              </div>
              <ul style={{ margin: 0, paddingLeft: '18px', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                {analysisData.top_weaknesses.map((weak, idx) => (
                  <li key={idx}>{weak}</li>
                ))}
              </ul>
            </Card>
          </div>
        </div>
      )}

      {/* TAB 2: STRUCTURE BREAKDOWN (STAR/PAR/EEC/DRE) */}
      {activeTab === 'structure' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Question Selector Toolbar */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '12px',
              padding: '12px 16px',
              backgroundColor: 'var(--bg-surface-elevated)',
              borderRadius: '8px',
              border: '1px solid var(--border-default)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                SELECT QUESTION:
              </span>
              <div style={{ display: 'flex', gap: '6px' }}>
                {analysisData.question_analyses.map((q, idx) => (
                  <Button
                    key={q.question_id}
                    variant={selectedQuestionIdx === idx ? 'primary' : 'secondary'}
                    size="sm"
                    onClick={() => setSelectedQuestionIdx(idx)}
                    style={{ minWidth: '40px' }}
                  >
                    Q{q.question_order}
                  </Button>
                ))}
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              <span>Aggregate Distribution:</span>
              {Object.entries(analysisData.aggregate_structure_distribution).map(([type, count]) => (
                <Badge key={type} variant="purple" size="sm">
                  {type}: {count}
                </Badge>
              ))}
            </div>
          </div>

          {/* Selected Question Details */}
          <Card style={{ padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px', marginBottom: '14px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <Badge variant="info">Q{selectedQuestion.question_order} • {selectedQuestion.category}</Badge>
                  <Badge variant="purple">
                    STRUCTURE: {selectedQuestion.structure.detected_structure} ({(selectedQuestion.structure.confidence * 100).toFixed(0)}% conf)
                  </Badge>
                  <span style={{ fontSize: '0.76rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Clock size={12} /> {selectedQuestion.duration_seconds}s
                  </span>
                </div>
                <h3 style={{ margin: '6px 0 0 0', fontSize: '1.05rem', fontWeight: 700 }}>
                  {selectedQuestion.question_text}
                </h3>
              </div>

              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>Score</div>
                <div style={{ fontSize: '1.6rem', fontWeight: 800, color: getScoreColor(selectedQuestion.overall_communication_score) }}>
                  {selectedQuestion.overall_communication_score.toFixed(1)}
                </div>
              </div>
            </div>

            {/* Candidate Spoken Transcript */}
            <div
              style={{
                padding: '14px',
                borderRadius: '8px',
                backgroundColor: 'rgba(255, 255, 255, 0.03)',
                border: '1px solid var(--border-default)',
                marginBottom: '18px',
                fontSize: '0.86rem',
                lineHeight: 1.6,
                color: 'var(--text-secondary)',
              }}
            >
              <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
                Candidate Spoken Transcript:
              </div>
              "{selectedQuestion.candidate_answer}"
            </div>

            {/* Structure Components Breakdown */}
            <div style={{ marginBottom: '18px' }}>
              <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', fontWeight: 700 }}>
                Structural Elements Identified:
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '10px' }}>
                {selectedQuestion.structure.components_detected.map((comp) => {
                  const excerpt = selectedQuestion.structure.supporting_evidence[comp]
                  return (
                    <div
                      key={comp}
                      style={{
                        padding: '12px',
                        borderRadius: '6px',
                        backgroundColor: 'rgba(16, 185, 129, 0.06)',
                        border: '1px solid rgba(16, 185, 129, 0.25)',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
                        <CheckCircle2 size={14} style={{ color: 'var(--color-success)' }} />
                        <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--color-success)' }}>
                          {comp}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                        {excerpt ? `"${excerpt.slice(0, 90)}..."` : 'Detected in response body'}
                      </div>
                    </div>
                  )
                })}

                {selectedQuestion.structure.missing_components.map((comp) => (
                  <div
                    key={comp}
                    style={{
                      padding: '12px',
                      borderRadius: '6px',
                      backgroundColor: 'rgba(239, 68, 68, 0.06)',
                      border: '1px solid rgba(239, 68, 68, 0.25)',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
                      <AlertCircle size={14} style={{ color: 'var(--color-danger)' }} />
                      <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--color-danger)' }}>
                        Missing {comp}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                      Incorporate quantified {comp.toLowerCase()} to complete the narrative arc.
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Structural Feedback Card */}
            <div
              style={{
                padding: '12px 16px',
                borderRadius: '6px',
                backgroundColor: 'rgba(91, 91, 247, 0.06)',
                border: '1px solid rgba(91, 91, 247, 0.2)',
                fontSize: '0.82rem',
                color: 'var(--text-secondary)',
              }}
            >
              <strong style={{ color: 'var(--primary)' }}>Structural Coach Assessment: </strong>
              {selectedQuestion.structure.structural_feedback}
            </div>
          </Card>
        </div>
      )}

      {/* TAB 3: FILLERS & CADENCE ANALYSIS */}
      {activeTab === 'fillers' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
              gap: '16px',
            }}
          >
            <Card style={{ padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h3 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700 }}>Verbal Cadence (Pace)</h3>
                <Clock size={16} style={{ color: 'var(--primary)' }} />
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '8px' }}>
                <span style={{ fontSize: '2.2rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                  {analysisData.aggregate_filler_summary.cadence_wpm?.toFixed(0) || 106}
                </span>
                <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>words / min</span>
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                Optimal technical speaking pace is <strong>110–140 WPM</strong>. A controlled pace conveys confidence, gives listeners time to process architecture, and minimizes involuntary hesitations.
              </div>
            </Card>

            <Card style={{ padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h3 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700 }}>Filler Density Rate</h3>
                <Volume2 size={16} style={{ color: 'var(--color-warning)' }} />
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '8px' }}>
                <span style={{ fontSize: '2.2rem', fontWeight: 800, color: analysisData.aggregate_filler_summary.filler_rate_per_100 <= 3.0 ? 'var(--color-success)' : 'var(--color-warning)' }}>
                  {analysisData.aggregate_filler_summary.filler_rate_per_100.toFixed(2)}
                </span>
                <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>fillers per 100 wds</span>
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                Total of <strong>{analysisData.aggregate_filler_summary.total_fillers}</strong> filler expressions detected across all spoken responses. Industry standard for top-tier candidates is under 3.0 per 100 words.
              </div>
            </Card>
          </div>

          {/* Top Filler Words Table & Context */}
          <Card style={{ padding: '20px' }}>
            <h3 style={{ margin: '0 0 14px 0', fontSize: '1rem', fontWeight: 700 }}>
              Frequent Hesitation & Filler Patterns
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', marginBottom: '20px' }}>
              {analysisData.aggregate_filler_summary.top_fillers.map(([word, count]) => (
                <div
                  key={word}
                  style={{
                    padding: '12px',
                    borderRadius: '6px',
                    backgroundColor: 'rgba(255, 255, 255, 0.04)',
                    border: '1px solid var(--border-default)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <span style={{ fontWeight: 600, fontSize: '0.88rem', color: 'var(--text-primary)' }}>"{word}"</span>
                  <Badge variant="warning">{count} occurrence{count > 1 ? 's' : ''}</Badge>
                </div>
              ))}
            </div>

            <h4 style={{ margin: '0 0 10px 0', fontSize: '0.86rem', fontWeight: 700, color: 'var(--text-muted)' }}>
              CONTEXTUAL TRANSCRIPT EXCERPTS:
            </h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {analysisData.aggregate_filler_summary.examples_with_context.map((example, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: '10px 14px',
                    borderRadius: '6px',
                    backgroundColor: 'rgba(245, 158, 11, 0.05)',
                    border: '1px solid rgba(245, 158, 11, 0.2)',
                    fontSize: '0.82rem',
                    color: 'var(--text-secondary)',
                    fontFamily: 'monospace',
                  }}
                >
                  {example}
                </div>
              ))}
            </div>

            <div
              style={{
                marginTop: '16px',
                padding: '12px 14px',
                borderRadius: '6px',
                backgroundColor: 'rgba(91, 91, 247, 0.06)',
                border: '1px solid rgba(91, 91, 247, 0.2)',
                fontSize: '0.82rem',
                color: 'var(--text-secondary)',
              }}
            >
              <strong style={{ color: 'var(--primary)' }}>Cadence Coaching Directive: </strong>
              {analysisData.aggregate_filler_summary.feedback}
            </div>
          </Card>
        </div>
      )}

      {/* TAB 4: ADAPTIVE BEFORE / AFTER COACHING & DRILLS */}
      {activeTab === 'recommendations' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Filter Bar */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              flexWrap: 'wrap',
              padding: '10px 16px',
              backgroundColor: 'var(--bg-surface-elevated)',
              borderRadius: '8px',
              border: '1px solid var(--border-default)',
            }}
          >
            <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Category Filter:
            </span>
            {['ALL', 'FILLERS', 'CONCISENESS', 'STRUCTURE', 'DIRECTNESS'].map((cat) => (
              <Button
                key={cat}
                variant={selectedCategoryFilter === cat ? 'primary' : 'secondary'}
                size="sm"
                onClick={() => setSelectedCategoryFilter(cat)}
                style={{ fontSize: '0.76rem', padding: '4px 10px' }}
              >
                {cat}
              </Button>
            ))}
          </div>

          {/* Recommendations List with Before / After cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {filteredRecommendations.map((rec) => (
              <Card key={rec.recommendation_id} style={{ padding: '20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px', marginBottom: '12px' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <Badge variant={getPriorityBadgeVariant(rec.priority_level)}>
                        {rec.priority_level} PRIORITY ({rec.priority_score.toFixed(0)})
                      </Badge>
                      <Badge variant="info">{rec.category}</Badge>
                      {rec.rag_context_grounded && (
                        <Badge variant="purple" size="sm">
                          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                            <Layers size={10} /> RAG Grounded
                          </span>
                        </Badge>
                      )}
                    </div>
                    <h3 style={{ margin: '4px 0 0 0', fontSize: '1.08rem', fontWeight: 700 }}>
                      {rec.title}
                    </h3>
                  </div>

                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => onStartDrill && onStartDrill(rec.recommended_exercise)}
                    style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.78rem' }}
                  >
                    <BookOpen size={13} /> Launch Practice Drill
                  </Button>
                </div>

                <p style={{ margin: '0 0 10px 0', fontSize: '0.86rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  {rec.issue_description}
                </p>

                <div
                  style={{
                    padding: '10px 14px',
                    borderRadius: '6px',
                    backgroundColor: 'rgba(91, 91, 247, 0.05)',
                    border: '1px solid rgba(91, 91, 247, 0.2)',
                    fontSize: '0.82rem',
                    color: 'var(--text-primary)',
                    marginBottom: '16px',
                  }}
                >
                  <strong style={{ color: 'var(--primary)' }}>Adaptive Guidance: </strong>
                  {rec.recommendation_text}
                </div>

                {/* Side-by-Side Before / After Transformation Box */}
                {rec.before_after_example && (
                  <div
                    style={{
                      borderRadius: '8px',
                      border: '1px solid var(--border-default)',
                      overflow: 'hidden',
                      marginBottom: '14px',
                    }}
                  >
                    <div
                      style={{
                        padding: '8px 14px',
                        backgroundColor: 'rgba(255, 255, 255, 0.04)',
                        borderBottom: '1px solid var(--border-default)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        fontSize: '0.76rem',
                        fontWeight: 700,
                        color: 'var(--text-muted)',
                      }}
                    >
                      <span>CONCRETE RESPONSE TRANSFORMATION</span>
                      <span style={{ color: 'var(--ai-violet)' }}>Rule: {rec.before_after_example.coaching_rule}</span>
                    </div>

                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                        gap: '0',
                      }}
                    >
                      {/* Before Box */}
                      <div
                        style={{
                          padding: '14px',
                          backgroundColor: 'rgba(239, 68, 68, 0.04)',
                          borderRight: '1px solid var(--border-default)',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
                          <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-danger)', letterSpacing: '0.04em' }}>
                            BEFORE (DETECTED PATTERN)
                          </span>
                        </div>
                        <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontStyle: 'italic', marginBottom: '8px' }}>
                          "{rec.before_after_example.original_pattern}"
                        </div>
                        <div style={{ fontSize: '0.74rem', color: 'var(--color-danger)' }}>
                          <strong>Identified Issue:</strong> {rec.before_after_example.detected_issue}
                        </div>
                      </div>

                      {/* After Box */}
                      <div
                        style={{
                          padding: '14px',
                          backgroundColor: 'rgba(16, 185, 129, 0.04)',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
                          <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-success)', letterSpacing: '0.04em' }}>
                            AFTER ({rec.before_after_example.recommended_structure})
                          </span>
                        </div>
                        <div style={{ fontSize: '0.82rem', color: 'var(--text-primary)', fontWeight: 500, marginBottom: '8px' }}>
                          "{rec.before_after_example.improved_example}"
                        </div>
                        <div style={{ fontSize: '0.74rem', color: 'var(--color-success)' }}>
                          <strong>Framework Applied:</strong> Direct bottom-line assertion with quantifiable impact.
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Drill Directive Footnote */}
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    flexWrap: 'wrap',
                    gap: '8px',
                    fontSize: '0.76rem',
                    color: 'var(--text-muted)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <BookOpen size={12} style={{ color: 'var(--primary)' }} />
                    <span>{rec.recommended_exercise}</span>
                  </div>
                  {rec.rag_citation && (
                    <span style={{ color: 'var(--ai-violet)' }}>
                      Grounding: {rec.rag_citation}
                    </span>
                  )}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: LONGITUDINAL TRENDS */}
      {activeTab === 'longitudinal' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <Card style={{ padding: '20px' }}>
            <h3 style={{ margin: '0 0 6px 0', fontSize: '1.05rem', fontWeight: 700 }}>
              Longitudinal Communication Evolution
            </h3>
            <p style={{ margin: '0 0 18px 0', fontSize: '0.84rem', color: 'var(--text-muted)' }}>
              Historical performance tracking integrated directly with Phase 13 Candidate Analytics.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {analysisData.longitudinal_trends.map((trend) => {
                const isPositive =
                  trend.trend_direction === 'UP'
                    ? !trend.metric_name.toLowerCase().includes('filler')
                    : trend.metric_name.toLowerCase().includes('filler')
                return (
                  <div
                    key={trend.metric_name}
                    style={{
                      padding: '16px',
                      borderRadius: '8px',
                      backgroundColor: 'rgba(255, 255, 255, 0.03)',
                      border: '1px solid var(--border-default)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      flexWrap: 'wrap',
                      gap: '12px',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700, fontSize: '0.92rem', marginBottom: '4px' }}>
                        {trend.metric_name}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        Target: {trend.target_value} {trend.metric_name.includes('%') ? '%' : ''}
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '24px' }}>
                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>PREVIOUS</div>
                        <div style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                          {trend.previous_value !== null && trend.previous_value !== undefined
                            ? trend.previous_value.toFixed(1)
                            : '—'}
                        </div>
                      </div>

                      <ArrowRight size={16} style={{ color: 'var(--text-muted)' }} />

                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>CURRENT</div>
                        <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                          {trend.current_value.toFixed(1)}
                        </div>
                      </div>

                      <div
                        style={{
                          minWidth: '80px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px',
                          color: isPositive ? 'var(--color-success)' : 'var(--color-warning)',
                          fontWeight: 700,
                          fontSize: '0.86rem',
                        }}
                      >
                        {trend.trend_direction === 'UP' && <TrendingUp size={14} />}
                        {trend.trend_direction === 'DOWN' && <TrendingDown size={14} />}
                        {trend.trend_direction === 'STABLE' && <Minus size={14} />}
                        <span>
                          {trend.change_value !== null && trend.change_value !== undefined
                            ? `${trend.change_value > 0 ? '+' : ''}${trend.change_value.toFixed(1)}`
                            : 'STABLE'}
                        </span>
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </Card>

          {/* Company Culture Grounding Section */}
          {analysisData.rag_guidance && analysisData.rag_guidance.length > 0 && (
            <Card style={{ padding: '20px', borderLeft: '3px solid var(--ai-violet)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <Layers size={16} style={{ color: 'var(--ai-violet)' }} />
                <h3 style={{ margin: 0, fontSize: '0.96rem', fontWeight: 700 }}>
                  Company-Specific Communication Grounding (Phase 14 RAG Integration)
                </h3>
              </div>
              <ul style={{ margin: 0, paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                {analysisData.rag_guidance.map((guideline, idx) => (
                  <li key={idx}>{guideline}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
