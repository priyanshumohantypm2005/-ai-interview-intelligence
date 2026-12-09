import React from 'react'
import { AnalyticsOverview } from '../components/analytics/AnalyticsComponents'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { Badge } from '../components/ui'
import { NavRouteId } from '../types/ui'

export const AnalyticsPage: React.FC<{
  onNavigate: (route: NavRouteId, reportId?: string) => void
}> = ({
  onNavigate,
}) => {
  return (
    <PageContainer>
      <PageHeader
        title="Intelligence & Performance Analytics"
        subtitle="Longitudinal scoring trends, multidimensional competency benchmarks, and skill gap metrics."
        breadcrumbs={[{ label: 'Dashboard', routeId: 'dashboard' }, { label: 'Analytics' }]}
        badge={<Badge variant="success">Senior Benchmark</Badge>}
        onNavigate={onNavigate}
      />

      <AnalyticsOverview onNavigate={onNavigate} />
    </PageContainer>
  )
}
