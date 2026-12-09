export type ThemeMode = 'dark' | 'light'

export type NavRouteId =
  | 'dashboard'
  | 'practice'
  | 'mock-interview'
  | 'voice-interview'
  | 'coding-interview'
  | 'communication-coaching'
  | 'company-prep'
  | 'ai-coach'
  | 'analytics'
  | 'question-bank'
  | 'resume'
  | 'progress'
  | 'bookmarks'
  | 'settings'
  | 'diagnostic-report'

export interface NavItemConfig {
  id: NavRouteId
  label: string
  iconName: string
  badge?: string | number
  badgeVariant?: 'primary' | 'accent' | 'success' | 'warning'
  description?: string
}

export interface MetricSummary {
  label: string
  value: string | number
  change?: string
  trend?: 'up' | 'down' | 'neutral'
  iconName: string
  accentColor?: string
  sparklineData?: number[]
}

export type SkillCategory =
  | 'Technical'
  | 'Communication'
  | 'Confidence'
  | 'Clarity'
  | 'Problem Solving'
  | 'Behavioral'

export interface SkillScore {
  name: string
  score: number
  target: number
  category: SkillCategory
  description?: string
}

export interface CompetencyMatrixRow {
  name: string
  score: number
  target: number
  average?: number
  best?: number
  change?: number
  trend?: string
  description?: string
}

export interface RecentInterviewItem {
  id: string
  role: string
  companyType: string
  date: string
  durationMinutes: number
  score: number
  mode: 'voice' | 'coding' | 'text'
  feedbackSnippet: string
  improvementDelta?: string
}

export interface CoachRecommendation {
  id: string
  title: string
  category: string
  priority: 'high' | 'medium' | 'low'
  estimatedMinutes: number
  reason: string
}

export interface QuestionItem {
  id: string
  title: string
  category: string
  difficulty: 'Easy' | 'Medium' | 'Hard'
  tags: string[]
  expectedTime: string
  completionRate: number
  description?: string
}

export interface MilestoneProgress {
  id: string
  title: string
  targetDate: string
  completed: boolean
  progressPercent: number
  category?: string
}

export interface ChartDataPoint {
  label: string
  value: number
  secondaryValue?: number
}

export interface ToastMessage {
  id: string
  type: 'success' | 'error' | 'info' | 'warning'
  title: string
  message?: string
  durationMs?: number
}

export type AIInterviewerState = 'idle' | 'speaking' | 'listening' | 'analyzing'

export interface LiveTranscriptItem {
  id: string
  speaker: 'AI Interviewer' | 'Candidate'
  text: string
  timestamp: string
}

export interface PostInterviewReportData {
  overallScore: number
  role: string
  interviewType: string
  durationFormatted: string
  date: string
  skillScores: {
    category: SkillCategory
    score: number
    benchmark: number
  }[]
  strengths: string[]
  improvements: string[]
  speechTelemetry: {
    speakingPaceWpm: number
    fillerWordCount: number
    fillerWordsList: { word: string; count: number }[]
    clarityScore: number
    confidenceSignal: 'High' | 'Moderate' | 'Needs Focus'
  }
  answerBreakdown: {
    questionNumber: number
    questionTitle: string
    score: number
    aiEvaluation: string
  }[]
}
