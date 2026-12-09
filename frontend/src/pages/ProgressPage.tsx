import React from 'react'
import { Award, CheckCircle2, Flame, Sparkles, Target } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge, Button, Card, ProgressBar, StatCard, Timeline } from '../components/ui'
import { DEMO_STATS } from '../services/mockData'
import { NavRouteId } from '../types/ui'

export const ProgressPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const timelineItems = [
    {
      id: 'm-1',
      title: 'Phase 1: System Design & Distributed Fundamentals',
      description: 'Completed comprehensive evaluation in Raft consensus, distributed caches, and partition isolation.',
      date: 'Aug 20, 2026',
      status: 'completed' as const,
      icon: <CheckCircle2 size={16} />,
    },
    {
      id: 'm-2',
      title: 'Phase 2: Distributed Transactions & Failure Rollback',
      description: 'Current active focus area: Master saga orchestration and Serializable Snapshot Isolation (70% completed).',
      date: 'Sep 05, 2026',
      status: 'in-progress' as const,
      icon: <Target size={16} />,
    },
    {
      id: 'm-3',
      title: 'Phase 3: Executive Behavioral & STAR Articulation',
      description: 'Upcoming milestone: Refine leadership conflict management and eliminate conversational filler words.',
      date: 'Sep 15, 2026',
      status: 'pending' as const,
    },
    {
      id: 'm-4',
      title: 'Phase 4: Full-Length Senior Simulation & Final Assessment',
      description: 'Upcoming milestone: Complete a 90-minute multi-part simulation before target job interview.',
      date: 'Sep 25, 2026',
      status: 'pending' as const,
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Learning Roadmaps & Milestones"
        subtitle="Track your structured milestone trajectory toward candidate interview mastery."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Progress' }]}
        badge={<Badge variant="success">Active Roadmap</Badge>}
        actions={
          <Button variant="primary" onClick={() => onNavigate('mock-interview')} leftIcon={<Sparkles size={16} />}>
            Continue Next Milestone
          </Button>
        }
        onNavigate={onNavigate}
      />

      {/* KPI Cards */}
      <div className="stat-card-grid">
        <StatCard
          label="Learning Streak"
          value={`${DEMO_STATS.learningStreakDays} Days`}
          change="Consistent Prep"
          trend="up"
          icon={<Flame size={20} />}
          accentColor="var(--accent-amber)"
          sparklineData={[1, 2, 3, 4, 5, 6, 7]}
        />
        <StatCard
          label="Roadmap Progress"
          value="2 / 4 Milestones"
          change="On Track"
          trend="up"
          icon={<Target size={20} />}
          accentColor="var(--primary)"
          sparklineData={[25, 35, 50, 60, 70]}
        />
        <StatCard
          label="Target Competency"
          value="Senior Tier"
          change="84% target score"
          trend="neutral"
          icon={<Award size={20} />}
          accentColor="var(--accent-cyan)"
        />
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--space-6)',
        }}
      >
        <Card title="Candidate Milestone Roadmap" subtitle="Structured progression: Completed → Current Focus → Upcoming">
          <Timeline items={timelineItems} />
        </Card>

        <Card title="Active Milestone Progress" subtitle="Weekly targeted study checklist">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            <ProgressBar label="System Design Patterns" value={100} color="var(--accent-emerald)" />
            <ProgressBar label="Distributed Concurrency & Locks" value={70} color="var(--primary)" />
            <ProgressBar label="Behavioral STAR Articulation" value={45} color="var(--accent-amber)" />
            <ProgressBar label="Live Coding Speed & Cleanliness" value={30} color="var(--accent-purple)" />
          </div>
        </Card>
      </div>
    </PageContainer>
  )
}
