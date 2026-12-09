import React, { useEffect, useState } from 'react'
import { Sparkles } from 'lucide-react'
import { AppShell } from './components/layout/AppShell'
import { useAuth } from './context/AuthContext'
import { AICoachPage } from './pages/AICoachPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { AuthPage } from './pages/AuthPage'
import { BookmarksPage } from './pages/BookmarksPage'
import { CodingInterviewPage } from './pages/CodingInterviewPage'
import { CommunicationCoachingPage } from './pages/CommunicationCoachingPage'
import { CompanyPrepPage } from './pages/CompanyPrepPage'
import { DashboardPage } from './pages/DashboardPage'
import { DiagnosticReportPage } from './pages/DiagnosticReportPage'
import { MockInterviewPage } from './pages/MockInterviewPage'
import { PracticePage } from './pages/PracticePage'
import { ProgressPage } from './pages/ProgressPage'
import { QuestionBankPage } from './pages/QuestionBankPage'
import { ResumeBuilderPage } from './pages/ResumeBuilderPage'
import { SettingsPage } from './pages/SettingsPage'
import { VoiceInterviewPage } from './pages/VoiceInterviewPage'
import { getInterview, InterviewSession } from './services/interviewApi'
import { NavRouteId } from './types/ui'

const VALID_ROUTES: NavRouteId[] = [
  'dashboard',
  'practice',
  'mock-interview',
  'voice-interview',
  'coding-interview',
  'company-prep',
  'ai-coach',
  'communication-coaching',
  'analytics',
  'question-bank',
  'resume',
  'progress',
  'bookmarks',
  'settings',
  'diagnostic-report',
]

export const App: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth()
  const [activeInterviewSession, setActiveInterviewSession] = useState<InterviewSession | null>(null)
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null)

  // Hash-based route extraction
  const getInitialRoute = (): NavRouteId => {
    const hash = window.location.hash.replace('#', '') as NavRouteId
    return VALID_ROUTES.includes(hash) ? hash : 'dashboard'
  }

  const [currentRoute, setCurrentRoute] = useState<NavRouteId>(getInitialRoute)

  // Re-hydrate active session on page refresh
  useEffect(() => {
    if (!isAuthenticated) return
    const storedId = localStorage.getItem('active_interview_id')
    if (storedId && !storedId.startsWith('demo-') && !activeInterviewSession) {
      getInterview(storedId)
        .then((res) => {
          if (res.success && res.data && res.data.status !== 'completed' && res.data.status !== 'abandoned') {
            setActiveInterviewSession(res.data)
          } else {
            localStorage.removeItem('active_interview_id')
          }
        })
        .catch(() => {
          localStorage.removeItem('active_interview_id')
        })
    }
  }, [isAuthenticated, activeInterviewSession])

  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash.replace('#', '') as NavRouteId
      if (VALID_ROUTES.includes(hash)) {
        setCurrentRoute(hash)
      }
    }

    window.addEventListener('hashchange', handleHashChange)
    return () => window.removeEventListener('hashchange', handleHashChange)
  }, [])

  const navigateTo = (route: NavRouteId, reportId?: string) => {
    if (reportId) {
      setSelectedReportId(reportId)
    }
    setCurrentRoute(route)
    window.location.hash = `#${route}`
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  // Loading Screen
  if (isLoading) {
    return (
      <div
        style={{
          minHeight: '100vh',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: 'var(--bg-base)',
          gap: 'var(--space-4)',
        }}
      >
        <div
          style={{
            width: '48px',
            height: '48px',
            borderRadius: 'var(--radius-xl)',
            background: 'linear-gradient(135deg, var(--primary-500), var(--accent-purple))',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#ffffff',
            boxShadow: '0 8px 24px var(--primary-glow)',
            animation: 'pulse 1.5s infinite',
          }}
        >
          <Sparkles size={24} />
        </div>
        <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
          Initializing Intelligence Workspace...
        </div>
      </div>
    )
  }

  // Unauthenticated -> Auth Page
  if (!isAuthenticated) {
    return <AuthPage />
  }

  // Authenticated -> App Shell
  const renderCurrentPage = () => {
    switch (currentRoute) {
      case 'dashboard':
        return (
          <DashboardPage
            onNavigate={navigateTo}
            onInterviewCreated={(session) => setActiveInterviewSession(session)}
          />
        )
      case 'practice':
        return <PracticePage onNavigate={navigateTo} />
      case 'mock-interview':
        return <MockInterviewPage onNavigate={navigateTo} activeSession={activeInterviewSession} />
      case 'voice-interview':
        return <VoiceInterviewPage onBackToDashboard={() => navigateTo('dashboard')} />
      case 'coding-interview':
        return <CodingInterviewPage onBackToDashboard={() => navigateTo('dashboard')} />
      case 'company-prep':
        return (
          <CompanyPrepPage
            onStartInterview={() => {
              navigateTo('mock-interview')
            }}
          />
        )
      case 'ai-coach':
        return <AICoachPage onNavigate={navigateTo} />
      case 'communication-coaching':
        return <CommunicationCoachingPage onStartDrill={() => navigateTo('practice')} />
      case 'analytics':
        return <AnalyticsPage onNavigate={navigateTo} />

      case 'question-bank':
        return <QuestionBankPage onNavigate={navigateTo} />
      case 'resume':
        return <ResumeBuilderPage onNavigate={navigateTo} />
      case 'progress':
        return <ProgressPage onNavigate={navigateTo} />
      case 'bookmarks':
        return <BookmarksPage onNavigate={navigateTo} />
      case 'settings':
        return <SettingsPage onNavigate={navigateTo} />
      case 'diagnostic-report':
        return <DiagnosticReportPage onNavigate={navigateTo} selectedInterviewId={selectedReportId} />
      default:
        return <DashboardPage onNavigate={navigateTo} />
    }
  }

  return (
    <AppShell currentRoute={currentRoute} onNavigate={navigateTo}>
      {renderCurrentPage()}
    </AppShell>
  )
}

export default App
