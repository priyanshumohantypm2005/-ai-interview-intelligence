import React, { useEffect, useState } from 'react'
import { ArrowLeft } from 'lucide-react'
import { PageContainer, PageHeader } from '../components/layout/PageContainer'
import { DiagnosticReportView } from '../components/report/DiagnosticReportView'
import { Badge, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { getInterviewHistory } from '../services/interviewApi'
import { NavRouteId } from '../types/ui'

export const DiagnosticReportPage: React.FC<{
  onNavigate: (route: NavRouteId) => void
  selectedInterviewId?: string | null
}> = ({ onNavigate, selectedInterviewId }) => {
  const { isDemoMode } = useAuth()
  const [targetInterviewId, setTargetInterviewId] = useState<string | null>(selectedInterviewId || null)

  useEffect(() => {
    if (selectedInterviewId) {
      setTargetInterviewId(selectedInterviewId)
      return
    }

    if (isDemoMode) {
      setTargetInterviewId('demo-interview')
      return
    }

    // Fetch the most recent completed interview if none was passed
    const fetchLatestInterview = async () => {
      try {
        const histRes = await getInterviewHistory(1, 1)
        if (histRes.success && histRes.data && histRes.data.items.length > 0) {
          setTargetInterviewId(histRes.data.items[0].interview_id)
        }
      } catch {
        // Fallback
      }
    }

    fetchLatestInterview()
  }, [selectedInterviewId, isDemoMode])

  return (
    <PageContainer>
      <PageHeader
        title="Comprehensive Interview Diagnostic Report"
        subtitle="Detailed multi-dimensional AI scoring, question-by-question breakdown, and personalized coaching roadmap."
        breadcrumbs={[
          { label: 'Dashboard', routeId: 'dashboard' },
          { label: 'Analytics', routeId: 'analytics' },
          { label: 'Diagnostic Report' },
        ]}
        badge={<Badge variant="purple">Neural Evaluation</Badge>}
        actions={
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onNavigate('dashboard')}
            leftIcon={<ArrowLeft size={14} />}
          >
            Back to Dashboard
          </Button>
        }
        onNavigate={onNavigate}
      />

      <DiagnosticReportView
        interviewId={targetInterviewId}
        isDemoMode={isDemoMode}
        isModal={false}
        onNavigate={onNavigate}
      />
    </PageContainer>
  )
}
