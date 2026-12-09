import React from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Sparkles,
  UploadCloud,
} from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, ProgressBar, StatCard } from '../components/ui'
import { NavRouteId } from '../types/ui'

export const ResumeBuilderPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const detectedSkills = [
    { name: 'Python', category: 'Backend', confidence: 98 },
    { name: 'FastAPI', category: 'Backend', confidence: 95 },
    { name: 'PostgreSQL', category: 'Database', confidence: 92 },
    { name: 'Docker', category: 'DevOps', confidence: 90 },
    { name: 'Redis', category: 'Caching', confidence: 94 },
    { name: 'AWS', category: 'Cloud', confidence: 88 },
    { name: 'Kubernetes', category: 'Orchestration', confidence: 84 },
    { name: 'Kafka', category: 'Streaming', confidence: 86 },
    { name: 'TypeScript', category: 'Frontend/Fullstack', confidence: 85 },
    { name: 'Distributed Systems', category: 'Architecture', confidence: 94 },
  ]

  const aiCapabilities = [
    { title: 'Skill Extraction', desc: 'Neural identification of 40+ engineering competencies and proficiency tiers.' },
    { title: 'ATS Parsing Analysis', desc: 'Verification of applicant tracking system keyword density and scan compliance.' },
    { title: 'Target Role Matching', desc: 'Direct rubric alignment against Senior Distributed Systems roles.' },
    { title: 'Project Impact Audit', desc: 'Quantitative evaluation of measurable metrics in your project bullet points.' },
    { title: 'Bullet Optimization', desc: 'AI rewrites using action verbs and quantifiable business outcomes.' },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Resume Intelligence"
        subtitle="AI-powered ATS scoring, competency extraction, bullet optimization, and target role benchmark analysis."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Resume Intelligence' }]}
        badge={<Badge variant="purple">Resume Intelligence Engine</Badge>}
        actions={
          <Button
            variant="primary"
            onClick={() => onNavigate('mock-interview')}
            leftIcon={<Sparkles size={16} />}
          >
            Practice Matched Questions
          </Button>
        }
        onNavigate={onNavigate}
      />

      {/* Top Metrics Row */}
      <div className="stat-card-grid">
        <StatCard
          label="Resume Score"
          value="86 / 100"
          change="Top 12%"
          trend="up"
          accentColor="var(--primary)"
          sparklineData={[70, 75, 80, 82, 86]}
        />
        <StatCard
          label="ATS Compatibility"
          value="92%"
          change="High Pass Rate"
          trend="up"
          accentColor="var(--color-success)"
          sparklineData={[80, 84, 88, 90, 92]}
        />
        <StatCard
          label="Target Role Match"
          value="88%"
          change="Senior Distributed"
          trend="up"
          accentColor="var(--ai-cyan)"
          sparklineData={[75, 80, 82, 85, 88]}
        />
        <StatCard
          label="Detected Skills"
          value="18 Core"
          change="+4 Identified"
          trend="up"
          accentColor="var(--ai-violet)"
          sparklineData={[12, 14, 15, 16, 18]}
        />
      </div>

      {/* Upload Zone & Core Score Overview */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--space-5)',
          marginBottom: 'var(--space-5)',
        }}
      >
        {/* Upload Drop Zone */}
        <Card title="Upload & Synchronize Resume" subtitle="Supported formats: PDF, DOCX (Max 5MB)">
          <div
            style={{
              border: '2px dashed var(--border-default)',
              borderRadius: 'var(--radius-lg)',
              padding: 'var(--space-6) var(--space-4)',
              textAlign: 'center',
              backgroundColor: 'var(--bg-surface-elevated)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '10px',
              cursor: 'pointer',
              transition: 'all var(--transition-fast)',
            }}
          >
            <div
              style={{
                width: '48px',
                height: '48px',
                borderRadius: 'var(--radius-full)',
                backgroundColor: 'var(--primary-muted)',
                color: 'var(--primary)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <UploadCloud size={24} />
            </div>
            <div>
              <div style={{ fontWeight: 600, fontSize: '0.95rem', color: 'var(--text-primary)' }}>
                Drop your resume here or browse files
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                PDF / DOCX • Maximum 5MB
              </div>
            </div>
            <Button variant="secondary" size="sm">
              Select Document
            </Button>
          </div>
        </Card>

        {/* Resume Intelligence Score Breakdown */}
        <Card
          title="Resume Intelligence Score"
          subtitle="Analyzed against Senior Distributed Systems benchmarks"
          action={<Badge variant="success">86 / 100 Score</Badge>}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <ProgressBar label="ATS Keyword Density & Structure" value={92} color="var(--color-success)" />
            <ProgressBar label="Technical Skill Match" value={88} color="var(--primary)" />
            <ProgressBar label="Experience & Seniority Quality" value={84} color="var(--ai-cyan)" />
            <ProgressBar label="Project Quantifiable Impact" value={80} color="var(--color-warning)" />

            <div
              style={{
                backgroundColor: 'var(--primary-muted)',
                padding: '8px 12px',
                borderRadius: 'var(--radius-md)',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '0.78rem',
                color: 'var(--primary)',
                marginTop: '4px',
              }}
            >
              <CheckCircle2 size={16} />
              <span>Resume parsed successfully: 18 skills and 4 senior projects recognized.</span>
            </div>
          </div>
        </Card>
      </div>

      {/* Detected Skills Grid + Target Role Benchmark */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--space-5)',
          marginBottom: 'var(--space-5)',
        }}
      >
        {/* Detected Skills Pills */}
        <Card
          title="Extracted Resume Competencies"
          subtitle="Self-reported background parsed from uploaded resume document"
          action={
            <div style={{ display: 'flex', gap: '6px' }}>
              <Badge variant="primary" size="sm">Resume Claimed</Badge>
              <Badge variant="success" size="sm">Interview Verified</Badge>
            </div>
          }
        >
          {/* Phase 9: Explicit Distinction Notice */}
          <div
            style={{
              backgroundColor: 'var(--bg-surface)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-md)',
              padding: '8px 12px',
              marginBottom: 'var(--space-3)',
              fontSize: '0.76rem',
              color: 'var(--text-muted)',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <Sparkles size={14} style={{ color: 'var(--primary)', flexShrink: 0 }} />
            <span>
              <strong>Truthfulness Note:</strong> Resume items indicate self-reported candidate background. Verified skills require demonstrated problem-solving in an evaluated mock interview session.
            </span>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
            {detectedSkills.map((s, idx) => {
              const isVerified = idx < 4 // e.g. Python, FastAPI, PostgreSQL, Docker verified in simulations
              return (
                <div
                  key={s.name}
                  style={{
                    padding: '6px 12px',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: isVerified ? '1px solid var(--color-success)' : '1px solid var(--border-default)',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  <span style={{ fontWeight: 600, fontSize: '0.84rem', color: 'var(--text-primary)' }}>{s.name}</span>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>({s.category})</span>
                  <Badge variant={isVerified ? 'success' : 'info'} size="sm">
                    {isVerified ? '✓ Verified in Interview' : 'Claimed in Resume'}
                  </Badge>
                </div>
              )
            })}
          </div>
        </Card>

        {/* Target Role Match & Gap Warning */}
        <Card title="Target Role Benchmark" subtitle="Target: Senior Distributed Systems Architect">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text-primary)' }}>Overall Match</span>
              <span className="tabular-nums" style={{ fontWeight: 700, fontSize: '1.1rem', color: 'var(--primary)' }}>88%</span>
            </div>
            <ProgressBar value={88} showValue={false} color="var(--primary)" />

            <div
              style={{
                backgroundColor: 'var(--warning-bg)',
                border: '1px solid var(--warning-border)',
                borderRadius: 'var(--radius-md)',
                padding: '10px 12px',
                marginTop: '4px',
              }}
            >
              <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--warning-text)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <AlertCircle size={15} /> Recommended Keywords to Add
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-primary)', marginTop: '4px' }}>
                Adding <b>eBPF</b>, <b>Envoy Service Mesh</b>, and <b>Saga Rollback Patterns</b> will elevate your match score to 95%.
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* AI Parsing Capabilities Grid */}
      <Card title="AI Intelligence Capabilities" subtitle="Automated pipeline analyzing candidate profiles">
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: 'var(--space-3)',
          }}
        >
          {aiCapabilities.map((cap, i) => (
            <div
              key={i}
              style={{
                padding: '10px 12px',
                backgroundColor: 'var(--bg-surface-elevated)',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-default)',
                display: 'flex',
                flexDirection: 'column',
                gap: '4px',
              }}
            >
              <div style={{ fontWeight: 600, fontSize: '0.84rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Sparkles size={14} style={{ color: 'var(--primary)' }} /> {cap.title}
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                {cap.desc}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </PageContainer>
  )
}
