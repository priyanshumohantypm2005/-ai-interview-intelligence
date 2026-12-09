import React from 'react'
import { AICoachStudio } from '../components/coach/CoachComponents'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge } from '../components/ui'
import { NavRouteId } from '../types/ui'

export const AICoachPage: React.FC<{ onNavigate: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  return (
    <PageContainer>
      <PageHeader
        title="AI Interview Coach"
        subtitle="Conversational coaching, personalized recommendations, and targeted drills based on your interview telemetry."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'AI Coach' }]}
        badge={<Badge variant="primary">Adaptive AI</Badge>}
        onNavigate={onNavigate}
      />

      <AICoachStudio onNavigate={onNavigate} />
    </PageContainer>
  )
}
