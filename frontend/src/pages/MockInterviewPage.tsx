import { MockInterviewStudio } from '../components/interview/InterviewComponents'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge } from '../components/ui'
import { InterviewSession } from '../services/interviewApi'
import { NavRouteId } from '../types/ui'

export const MockInterviewPage: React.FC<{
  onNavigate: (route: NavRouteId) => void
  activeSession?: InterviewSession | null
}> = ({
  onNavigate,
  activeSession,
}) => {
  return (
    <PageContainer>
      <PageHeader
        title="Mock Interview Studio"
        subtitle="Simulate real-time voice, coding, and behavioral technical interviews with instant AI feedback."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Mock Interview' }]}
        badge={<Badge variant="purple" dot>{activeSession?.difficulty_level ? `${activeSession.difficulty_level.toUpperCase()} Mode` : 'AI Studio Active'}</Badge>}
        onNavigate={onNavigate}
      />

      <MockInterviewStudio onNavigate={onNavigate} activeSession={activeSession} />
    </PageContainer>
  )
}

