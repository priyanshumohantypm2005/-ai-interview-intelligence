import React, { useEffect, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  Building2,
  Database,
  Layers,
  Play,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { useAuth } from '../context/AuthContext'
import {
  CompanyPreparationReport,
  deleteRAGSource,
  getCompanyPreparation,
  ingestRAGSource,
  listRAGSources,
  RAGSourceItem,
  searchRAG,
  SemanticSearchResult,
  SourceCitation,
} from '../services/interviewApi'
import { DEMO_COMPANY_PREPARATION, DEMO_RAG_SOURCES } from '../services/mockData'

export interface CompanyPrepPageProps {
  onStartInterview?: (role?: string, company?: string, difficulty?: string) => void
}

export const CompanyPrepPage: React.FC<CompanyPrepPageProps> = ({ onStartInterview }) => {
  const { isDemoMode } = useAuth()

  const [activeTab, setActiveTab] = useState<'report' | 'sources' | 'search'>('report')
  const [sources, setSources] = useState<RAGSourceItem[]>(isDemoMode ? DEMO_RAG_SOURCES : [])
  const [selectedSourceId, setSelectedSourceId] = useState<string>(
    isDemoMode ? DEMO_RAG_SOURCES[0].source_id : ''
  )
  const [prepReport, setPrepReport] = useState<CompanyPreparationReport | null>(
    isDemoMode ? DEMO_COMPANY_PREPARATION : null
  )

  // Ingestion form state
  const [ingestTitle, setIngestTitle] = useState('')
  const [ingestCompany, setIngestCompany] = useState('')
  const [ingestSeniority, setIngestSeniority] = useState('senior')
  const [ingestSourceType, setIngestSourceType] = useState<'JOB_DESCRIPTION' | 'COMPANY_DOC'>('JOB_DESCRIPTION')
  const [ingestRawText, setIngestRawText] = useState('')
  const [isIngesting, setIsIngesting] = useState(false)
  const [ingestError, setIngestError] = useState<string | null>(null)
  const [ingestSuccess, setIngestSuccess] = useState<string | null>(null)

  // Search state
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResult, setSearchResult] = useState<SemanticSearchResult | null>(null)
  const [isSearching, setIsSearching] = useState(false)

  // Citation popover/modal state
  const [activeCitation, setActiveCitation] = useState<SourceCitation | null>(null)

  const [isLoading, setIsLoading] = useState(!isDemoMode)

  // Load sources on mount
  useEffect(() => {
    if (isDemoMode) {
      setSources(DEMO_RAG_SOURCES)
      setPrepReport(DEMO_COMPANY_PREPARATION)
      setIsLoading(false)
      return
    }

    loadSources()
  }, [isDemoMode])

  const loadSources = async () => {
    setIsLoading(true)
    try {
      const res = await listRAGSources()
      if (res.success && res.data) {
        setSources(res.data)
        if (res.data.length > 0 && !selectedSourceId) {
          setSelectedSourceId(res.data[0].source_id)
          loadPrepReport(res.data[0].source_id)
        }
      }
    } catch (err) {
      console.error('Failed to load sources:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const loadPrepReport = async (sourceId: string) => {
    if (isDemoMode) {
      setPrepReport(DEMO_COMPANY_PREPARATION)
      return
    }
    setIsLoading(true)
    try {
      const res = await getCompanyPreparation(sourceId)
      if (res.success && res.data) {
        setPrepReport(res.data)
      }
    } catch (err) {
      console.error('Failed to load preparation report:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const handleSelectSource = (id: string) => {
    setSelectedSourceId(id)
    loadPrepReport(id)
  }

  const handleIngestSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!ingestTitle.trim() || !ingestRawText.trim()) {
      setIngestError('Title and document text are required.')
      return
    }

    setIsIngesting(true)
    setIngestError(null)
    setIngestSuccess(null)

    try {
      if (isDemoMode) {
        const fakeItem: RAGSourceItem = {
          source_id: `demo-${Date.now()}`,
          title: ingestTitle,
          company: ingestCompany || 'Demo Tech Inc',
          seniority_level: ingestSeniority,
          source_type: ingestSourceType,
          status: 'INDEXED',
          chunk_count: 2,
          requirements_count: 4,
          created_at: new Date().toISOString(),
        }
        setSources([fakeItem, ...sources])
        setSelectedSourceId(fakeItem.source_id)
        setIngestSuccess(`Demo document "${ingestTitle}" indexed successfully!`)
        setIngestTitle('')
        setIngestCompany('')
        setIngestRawText('')
        setActiveTab('report')
        return
      }

      const res = await ingestRAGSource({
        title: ingestTitle,
        company: ingestCompany || undefined,
        seniority_level: ingestSeniority,
        source_type: ingestSourceType,
        raw_text: ingestRawText,
      })

      if (res.success && res.data) {
        setIngestSuccess(res.message || 'Document indexed successfully!')
        setIngestTitle('')
        setIngestCompany('')
        setIngestRawText('')
        await loadSources()
        setActiveTab('report')
      } else {
        setIngestError(res.message || 'Ingestion failed.')
      }
    } catch (err: any) {
      setIngestError(err.message || 'An error occurred during ingestion.')
    } finally {
      setIsIngesting(false)
    }
  }

  const handleDeleteSource = async (sourceId: string) => {
    if (!window.confirm('Are you sure you want to delete this context source?')) return

    try {
      if (isDemoMode) {
        const remaining = sources.filter((s) => s.source_id !== sourceId)
        setSources(remaining)
        if (selectedSourceId === sourceId) {
          setSelectedSourceId(remaining[0]?.source_id || '')
        }
        return
      }

      await deleteRAGSource(sourceId)
      await loadSources()
    } catch (err) {
      console.error('Failed to delete source:', err)
    }
  }

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!searchQuery.trim()) return

    setIsSearching(true)
    try {
      if (isDemoMode) {
        setSearchResult({
          query: searchQuery,
          confidence: 'HIGH',
          summary: 'Retrieved 2 relevant citations with HIGH confidence (Demo Sandbox).',
          citations: DEMO_COMPANY_PREPARATION.citations,
        })
        return
      }

      const res = await searchRAG(searchQuery, 4, 0.25, selectedSourceId || undefined)
      if (res.success && res.data) {
        setSearchResult(res.data)
      }
    } catch (err) {
      console.error('Search failed:', err)
    } finally {
      setIsSearching(false)
    }
  }

  return (
    <div className="page-container" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Page Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
            <h1 style={{ fontSize: '1.75rem', fontWeight: 800, margin: 0, color: 'var(--text-primary)' }}>
              Company & Job Prep
            </h1>
            <Badge variant="purple" size="sm">
              RAG Grounded
            </Badge>
            <Badge variant="cyan" size="sm">
              Source Provenance
            </Badge>
          </div>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Retrieval-Augmented Intelligence extracting verified company requirements, personalized gap alignment, and grounded interview practice.
          </p>
        </div>

        {/* Tab Switcher */}
        <div
          style={{
            display: 'inline-flex',
            backgroundColor: 'var(--bg-surface-elevated)',
            padding: '4px',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <button
            onClick={() => setActiveTab('report')}
            style={{
              padding: '6px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              borderRadius: 'var(--radius-md)',
              border: 'none',
              backgroundColor: activeTab === 'report' ? 'var(--primary)' : 'transparent',
              color: activeTab === 'report' ? '#fff' : 'var(--text-secondary)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <Sparkles size={14} /> Preparation Report
          </button>
          <button
            onClick={() => setActiveTab('sources')}
            style={{
              padding: '6px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              borderRadius: 'var(--radius-md)',
              border: 'none',
              backgroundColor: activeTab === 'sources' ? 'var(--primary)' : 'transparent',
              color: activeTab === 'sources' ? '#fff' : 'var(--text-secondary)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <Layers size={14} /> Context Sources ({sources.length})
          </button>
          <button
            onClick={() => setActiveTab('search')}
            style={{
              padding: '6px 14px',
              fontSize: '0.84rem',
              fontWeight: 600,
              borderRadius: 'var(--radius-md)',
              border: 'none',
              backgroundColor: activeTab === 'search' ? 'var(--primary)' : 'transparent',
              color: activeTab === 'search' ? '#fff' : 'var(--text-secondary)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <Search size={14} /> Knowledge Search
          </button>
        </div>
      </div>

      {/* TAB 1: PREPARATION REPORT */}
      {activeTab === 'report' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
          {/* Target Source Selector Banner */}
          {sources.length > 0 ? (
            <div
              style={{
                backgroundColor: 'var(--bg-surface)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-lg)',
                padding: '12px 18px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '12px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Building2 size={20} style={{ color: 'var(--primary)' }} />
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '0.76rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                      Active Target Source
                    </span>
                    {isLoading && <Badge variant="info" size="sm">Loading intelligence...</Badge>}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <select
                      value={selectedSourceId}
                      onChange={(e) => handleSelectSource(e.target.value)}
                      style={{
                        backgroundColor: 'var(--bg-surface-elevated)',
                        color: 'var(--text-primary)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: 'var(--radius-md)',
                        padding: '4px 10px',
                        fontSize: '0.88rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                      }}
                    >
                      {sources.map((s) => (
                        <option key={s.source_id} value={s.source_id}>
                          {s.company ? `${s.company} — ` : ''}{s.title} ({s.chunk_count} chunks)
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() =>
                    onStartInterview?.(prepReport?.title, prepReport?.company || undefined, 'Hard')
                  }
                  leftIcon={<Play size={14} />}
                >
                  Practice Grounded Interview
                </Button>
              </div>
            </div>
          ) : (
            <Card>
              <div style={{ textAlign: 'center', padding: 'var(--space-8) 0' }}>
                <Database size={40} style={{ color: 'var(--text-muted)', marginBottom: '12px' }} />
                <h3 style={{ margin: '0 0 6px', color: 'var(--text-primary)' }}>No Context Sources Ingested</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.86rem', maxWidth: '440px', margin: '0 auto 16px' }}>
                  Paste a job description or company engineering document to unlock grounded interview intelligence.
                </p>
                <Button variant="primary" onClick={() => setActiveTab('sources')} leftIcon={<Plus size={14} />}>
                  Ingest Job Description
                </Button>
              </div>
            </Card>
          )}

          {prepReport && (
            <>
              {/* Dual Intelligence Cards: Candidate Match + Target Summary */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-4)' }}>
                {/* Card A: Personalized Candidate Match */}
                <Card
                  title="Personalized Candidate Match"
                  subtitle={`Alignment with ${prepReport.company || 'target role'} competencies`}
                  action={
                    <Badge variant={prepReport.candidate_match.match_percentage >= 80 ? 'success' : 'warning'}>
                      {Math.round(prepReport.candidate_match.match_percentage)}% Match
                    </Badge>
                  }
                >
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.5 }}>
                      {prepReport.candidate_match.summary}
                    </p>

                    {/* Strengths */}
                    {prepReport.candidate_match.demonstrated_strengths.length > 0 && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--success-text)', textTransform: 'uppercase' }}>
                          Demonstrated Strengths
                        </span>
                        {prepReport.candidate_match.demonstrated_strengths.map((st, i) => (
                          <div
                            key={i}
                            style={{
                              backgroundColor: 'var(--success-bg)',
                              border: '1px solid var(--success-border)',
                              borderRadius: 'var(--radius-md)',
                              padding: '6px 10px',
                              fontSize: '0.78rem',
                            }}
                          >
                            <strong>{st.requirement}</strong>: {st.evidence}
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Gaps */}
                    {prepReport.candidate_match.skill_gaps.length > 0 && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--warning-text)', textTransform: 'uppercase' }}>
                          Targeted Skill Gaps (Phase 13 Longitudinal)
                        </span>
                        {prepReport.candidate_match.skill_gaps.map((sg, i) => (
                          <div
                            key={i}
                            style={{
                              backgroundColor: 'var(--warning-bg)',
                              border: '1px solid var(--warning-border)',
                              borderRadius: 'var(--radius-md)',
                              padding: '6px 10px',
                              fontSize: '0.78rem',
                            }}
                          >
                            <strong>{sg.requirement}</strong>: {sg.gap_details}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </Card>

                {/* Card B: Targeted Preparation Directives */}
                <Card title="Targeted Preparation Plan" subtitle="Prioritized focus areas before interview">
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {prepReport.targeted_preparation.map((item, idx) => (
                      <div
                        key={idx}
                        style={{
                          display: 'flex',
                          alignItems: 'flex-start',
                          gap: '8px',
                          backgroundColor: 'var(--bg-surface-elevated)',
                          padding: '10px 12px',
                          borderRadius: 'var(--radius-md)',
                          border: '1px solid var(--border-subtle)',
                        }}
                      >
                        <ArrowRight size={15} style={{ color: 'var(--primary)', marginTop: '2px', flexShrink: 0 }} />
                        <span style={{ fontSize: '0.82rem', color: 'var(--text-primary)', lineHeight: 1.4 }}>
                          {item}
                        </span>
                      </div>
                    ))}

                    <div style={{ marginTop: '8px', padding: '8px 10px', backgroundColor: 'var(--bg-base)', borderRadius: 'var(--radius-sm)', fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                      🔒 {prepReport.disclaimer}
                    </div>
                  </div>
                </Card>
              </div>

              {/* Requirement Matrix */}
              <Card
                title="Extracted Job Requirement Matrix"
                subtitle="Categorized requirements with explicitness provenance"
                action={<Badge variant="cyan">{prepReport.requirements_matrix.length} Extracted</Badge>}
              >
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '10px' }}>
                  {prepReport.requirements_matrix.map((req, idx) => (
                    <div
                      key={idx}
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
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Badge variant="purple" size="sm">
                          {req.category}
                        </Badge>
                        <Badge variant={req.explicitness === 'EXPLICITLY_STATED' ? 'success' : 'info'} size="sm">
                          {req.explicitness === 'EXPLICITLY_STATED' ? 'EXPLICIT' : 'INFERRED'}
                        </Badge>
                      </div>

                      <div style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--text-primary)' }}>
                        {req.requirement}
                      </div>

                      {req.evidence_excerpt && (
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                          "{req.evidence_excerpt}"
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </Card>

              {/* Grounded Interview Questions */}
              <Card
                title="Grounded Interview Practice Questions"
                subtitle="Questions formulated directly from verified source citations"
                action={<Badge variant="success">Evidence-Grounded</Badge>}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {prepReport.grounded_questions.map((q, idx) => (
                    <div
                      key={q.question_id || idx}
                      style={{
                        backgroundColor: 'var(--bg-surface-elevated)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: 'var(--radius-md)',
                        padding: '14px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span style={{ fontWeight: 700, color: 'var(--primary)', fontSize: '0.88rem' }}>
                            Scenario {idx + 1}
                          </span>
                          <Badge variant="cyan" size="sm">
                            {q.competency}
                          </Badge>
                          <Badge variant="warning" size="sm">
                            {q.difficulty}
                          </Badge>
                        </div>
                        <Badge variant={q.grounding_level === 'DIRECTLY_GROUNDED' ? 'success' : 'info'} size="sm">
                          {q.grounding_level.replace(/_/g, ' ')}
                        </Badge>
                      </div>

                      <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-primary)', lineHeight: 1.5, fontWeight: 600 }}>
                        {q.question}
                      </p>

                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                        <strong>Rationale:</strong> {q.rationale}
                      </div>

                      {q.citations && q.citations.length > 0 && (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap', marginTop: '4px' }}>
                          <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>Citations:</span>
                          {q.citations.map((c, cIdx) => (
                            <button
                              key={cIdx}
                              onClick={() => setActiveCitation(c)}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px',
                                background: 'var(--primary-muted)',
                                color: 'var(--primary)',
                                border: '1px solid var(--primary)',
                                borderRadius: 'var(--radius-sm)',
                                padding: '2px 8px',
                                fontSize: '0.72rem',
                                cursor: 'pointer',
                              }}
                            >
                              <BookOpen size={11} />
                              {c.source_title} ({c.section}) — {Math.round(c.relevance_score * 100)}%
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            </>
          )}
        </div>
      )}

      {/* TAB 2: CONTEXT SOURCES & INGESTION MANAGER */}
      {activeTab === 'sources' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
          {/* Ingestion Form Card */}
          <Card title="Ingest New Context Document" subtitle="Add job description or company preparation material">
            <form onSubmit={handleIngestSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Document / Role Title *
                  </label>
                  <input
                    type="text"
                    value={ingestTitle}
                    onChange={(e) => setIngestTitle(e.target.value)}
                    placeholder="e.g. Senior Distributed Systems Architect"
                    required
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.86rem',
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Company Name
                  </label>
                  <input
                    type="text"
                    value={ingestCompany}
                    onChange={(e) => setIngestCompany(e.target.value)}
                    placeholder="e.g. CloudScale Dynamics"
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.86rem',
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Source Type
                  </label>
                  <select
                    value={ingestSourceType}
                    onChange={(e) => setIngestSourceType(e.target.value as any)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.86rem',
                    }}
                  >
                    <option value="JOB_DESCRIPTION">Job Description</option>
                    <option value="COMPANY_DOC">Company Engineering Document</option>
                    <option value="INTERVIEW_NOTES">Interview Preparation Notes</option>
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Target Seniority
                  </label>
                  <select
                    value={ingestSeniority}
                    onChange={(e) => setIngestSeniority(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.86rem',
                    }}
                  >
                    <option value="junior">Junior</option>
                    <option value="mid">Mid-Level</option>
                    <option value="senior">Senior</option>
                    <option value="staff">Staff / Lead</option>
                    <option value="principal">Principal</option>
                  </select>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                  Raw Document / Description Content *
                </label>
                <textarea
                  value={ingestRawText}
                  onChange={(e) => setIngestRawText(e.target.value)}
                  placeholder="Paste the full job description or technical documentation here..."
                  rows={8}
                  required
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-subtle)',
                    color: 'var(--text-primary)',
                    fontSize: '0.84rem',
                    fontFamily: 'monospace',
                    resize: 'vertical',
                  }}
                />
              </div>

              {ingestError && (
                <div style={{ color: 'var(--danger-text)', backgroundColor: 'var(--danger-bg)', padding: '8px 12px', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem' }}>
                  {ingestError}
                </div>
              )}

              {ingestSuccess && (
                <div style={{ color: 'var(--success-text)', backgroundColor: 'var(--success-bg)', padding: '8px 12px', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem' }}>
                  {ingestSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <Button variant="primary" type="submit" disabled={isIngesting} leftIcon={<Plus size={14} />}>
                  {isIngesting ? 'Chunking & Indexing...' : 'Index Document with RAG'}
                </Button>
              </div>
            </form>
          </Card>

          {/* Sources List Card */}
          <Card title="Your Ingested Context Sources" subtitle="Deterministic chunked knowledge base">
            {sources.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {sources.map((s) => (
                  <div
                    key={s.source_id}
                    style={{
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: selectedSourceId === s.source_id ? '2px solid var(--primary)' : '1px solid var(--border-subtle)',
                      borderRadius: 'var(--radius-md)',
                      padding: '12px 16px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      flexWrap: 'wrap',
                      gap: '12px',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 700, fontSize: '0.92rem', color: 'var(--text-primary)' }}>
                          {s.title}
                        </span>
                        {s.company && <Badge variant="cyan" size="sm">{s.company}</Badge>}
                        <Badge variant="purple" size="sm">{s.source_type}</Badge>
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '4px' }}>
                        {s.chunk_count} semantic chunks • {s.requirements_count} requirements • Ingested {new Date(s.created_at).toLocaleDateString()}
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Button
                        variant={selectedSourceId === s.source_id ? 'primary' : 'outline'}
                        size="sm"
                        onClick={() => handleSelectSource(s.source_id)}
                      >
                        {selectedSourceId === s.source_id ? 'Selected' : 'Select'}
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDeleteSource(s.source_id)}
                        leftIcon={<Trash2 size={14} style={{ color: 'var(--danger-text)' }} />}
                      >
                        Delete
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: 'var(--space-6) 0', color: 'var(--text-muted)' }}>
                No documents uploaded yet.
              </div>
            )}
          </Card>
        </div>
      )}

      {/* TAB 3: KNOWLEDGE SEARCH */}
      {activeTab === 'search' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
          <Card title="Semantic Knowledge Search" subtitle="Retrieve verified source passages with cosine similarity scores">
            <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Ask about architectural requirements, tech stacks, SLAs, or leadership expectations..."
                style={{
                  flex: 1,
                  padding: '10px 14px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                  color: 'var(--text-primary)',
                  fontSize: '0.88rem',
                }}
              />
              <Button variant="primary" type="submit" disabled={isSearching} leftIcon={<Search size={14} />}>
                {isSearching ? 'Searching...' : 'Search'}
              </Button>
            </form>

            {searchResult && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    {searchResult.summary}
                  </span>
                  <Badge variant={searchResult.confidence === 'HIGH' ? 'success' : 'info'}>
                    {searchResult.confidence} CONFIDENCE
                  </Badge>
                </div>

                {searchResult.citations.length > 0 ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {searchResult.citations.map((c, idx) => (
                      <div
                        key={idx}
                        style={{
                          backgroundColor: 'var(--bg-surface-elevated)',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: 'var(--radius-md)',
                          padding: '12px 14px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '6px',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontWeight: 700, fontSize: '0.84rem', color: 'var(--primary)' }}>
                            {c.source_title} — {c.section}
                          </span>
                          <Badge variant="cyan" size="sm">
                            {Math.round(c.relevance_score * 100)}% Similarity
                          </Badge>
                        </div>
                        <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-primary)', lineHeight: 1.4 }}>
                          "{c.excerpt}"
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', padding: 'var(--space-6) 0', color: 'var(--text-muted)' }}>
                    No matching passages found above the minimum relevance threshold.
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Citation Popover Modal */}
      {activeCitation && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(0,0,0,0.6)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '20px',
          }}
          onClick={() => setActiveCitation(null)}
        >
          <div
            style={{
              backgroundColor: 'var(--bg-surface)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-lg)',
              maxWidth: '560px',
              width: '100%',
              padding: '20px',
              boxShadow: 'var(--shadow-xl)',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BookOpen size={18} style={{ color: 'var(--primary)' }} />
                <h4 style={{ margin: 0, fontSize: '1rem', color: 'var(--text-primary)' }}>
                  Verified Source Provenance
                </h4>
              </div>
              <Badge variant="success" size="sm">
                {Math.round(activeCitation.relevance_score * 100)}% Relevance
              </Badge>
            </div>

            <div style={{ marginBottom: '12px' }}>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                Document Title & Section
              </div>
              <div style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {activeCitation.source_title} ({activeCitation.section})
              </div>
            </div>

            <div
              style={{
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-md)',
                padding: '12px',
                fontSize: '0.84rem',
                color: 'var(--text-primary)',
                lineHeight: 1.5,
                maxHeight: '260px',
                overflowY: 'auto',
                fontFamily: 'monospace',
                marginBottom: '16px',
              }}
            >
              {activeCitation.excerpt}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <Button variant="primary" size="sm" onClick={() => setActiveCitation(null)}>
                Close Excerpt
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
