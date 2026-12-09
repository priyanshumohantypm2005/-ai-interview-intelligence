import { APIErrorResponse, APIResponse } from '../types/auth'
import { getStoredToken } from './authApi'

import { API_BASE_URL } from './authApi'
export { API_BASE_URL }

export type InterviewMode = 'text' | 'voice' | 'coding'
export type DifficultyLevel = 'easy' | 'medium' | 'hard' | 'adaptive'
export type InterviewStatus = 'created' | 'in_progress' | 'completed' | 'abandoned'

export interface InterviewCreatePayload {
  title: string
  interview_mode: InterviewMode
  difficulty_level: DifficultyLevel
  job_id?: string
  resume_id?: string
}

export interface InterviewSession {
  id: string
  user_id: string
  job_id?: string | null
  resume_id?: string | null
  title: string
  interview_mode: InterviewMode
  difficulty_level: DifficultyLevel
  status: InterviewStatus
  overall_score?: number | null
  total_duration_seconds: number
  created_at: string
  completed_at?: string | null
}

export interface QuestionPublicData {
  id: string
  interview_id: string
  order_index: number
  category: string
  topic: string
  difficulty: string
  question_text: string
  context_notes?: string | null
}

export type InterviewerState =
  | 'PREPARING'
  | 'INTRODUCTION'
  | 'ASKING'
  | 'LISTENING'
  | 'PROCESSING'
  | 'EVALUATING'
  | 'FOLLOW_UP_DECISION'
  | 'FOLLOW_UP'
  | 'TRANSITIONING'
  | 'COMPLETING'
  | 'PAUSED'
  | 'ERROR_RECOVERY'

export interface StartInterviewResponse {
  id: string
  status: InterviewStatus
  current_question: QuestionPublicData
  question_number: number
  total_questions: number
  completed_questions: number
  adaptation_action?: string
  adaptation_reason?: string
  target_competency?: string
  adapted_difficulty?: string
  interviewer_opening?: string | null
  interviewer_utterance?: string | null
}

export interface ConversationTurnPublic {
  question_id: string
  order_index: number
  question_text: string
  category: string
  topic: string
  difficulty: string
  is_follow_up?: boolean
  candidate_answer?: string | null
  duration_seconds: number
  submitted_at?: string | null
}

export interface CurrentQuestionResponse {
  interview_id: string
  status: InterviewStatus
  question?: QuestionPublicData | null
  question_number: number
  total_questions: number
  completed_questions: number
  interview_completed: boolean
  interviewer_utterance?: string | null
  is_follow_up?: boolean
  follow_up_depth_type?: string | null
  topic_transition?: string | null
  conversation_history?: ConversationTurnPublic[]
}

export interface AnswerSubmissionPayload {
  candidate_answer: string
  duration_seconds: number
  audio_transcript?: string | null
  audio_recording_url?: string | null
}

export interface AnswerSubmissionResponse {
  submitted_question_id: string
  next_question?: QuestionPublicData | null
  question_number: number
  total_questions: number
  completed_questions: number
  interview_completed: boolean
  adaptation_action?: string
  adaptation_reason?: string
  target_competency?: string
  adapted_difficulty?: string
  is_follow_up?: boolean
  interviewer_utterance?: string | null
  topic_transition?: string | null
  follow_up_depth_type?: string | null
}

export interface AdaptiveDecisionResponse {
  interview_id: string
  question?: QuestionPublicData | null
  adaptation_action: string
  adaptation_reason: string
  target_competency: string
  adapted_difficulty: string
  question_number: number
  completed_questions: number
  interview_completed: boolean
}


export interface DimensionEvaluation {
  dimension_name: string
  score: number
  max_score: number
  weight: number
  level: string
  evidence: string
  explanation: string
  confidence: number
}

export interface EvidenceLedger {
  observed_evidence: string[]
  inferred_evidence: string[]
  unknown_evidence: string[]
  negative_evidence: string[]
}

export interface CalibrationMetadata {
  seniority_standard: string
  difficulty_level: string
  rubric_type: string
  raw_score: number
  calibrated_score: number
  adjustment_reason: string
  evaluator_confidence: number
}

export interface QuestionEvaluationResponse {
  question_id: string
  depth_score: number
  problem_solving_score: number
  correctness_score: number
  communication_score: number
  relevance_score: number
  final_weighted_score: number
  feedback_summary: string
  strengths: string[]
  weaknesses: string[]
  missing_points: string[]
  model_answer: string
  dimensions?: DimensionEvaluation[]
  evidence_ledger?: EvidenceLedger | null
  calibration?: CalibrationMetadata | null
  confidence?: number
  rubric_type?: string
}

export interface CompetencyScores {
  technical_depth: number
  problem_solving: number
  confidence_presence: number
  clarity_structure: number
  behavioral_leadership: number
  communication_conciseness: number
}

export interface SpeechTelemetry {
  speaking_pace_wpm?: number | null
  filler_words: number
  confidence_signal: string
  clarity_score: number
}

export interface CompetencyEvaluationInsight {
  dimension: string
  score: number
  evidence: string
  historical_context?: string | null
  what_improved?: string | null
  what_needs_work: string
  next_action: string
}

export interface InterviewReportResponse {
  interview_id: string
  overall_score: number
  role: string
  interview_mode: string
  duration_seconds: number
  competency_scores: CompetencyScores
  strengths: string[]
  improvements: string[]
  speech_telemetry: SpeechTelemetry
  question_evaluations: QuestionEvaluationResponse[]
  competency_insights?: CompetencyEvaluationInsight[]
  cross_answer_consistency_notes?: string[]
}


interface FastAPIErrorPayload {
  success?: boolean
  detail?: string | { message?: string } | Array<string | { msg?: string }>
}

function extractErrorMessage(payload: unknown, status: number): string {
  if (payload && typeof payload === 'object') {
    const errorResponse = payload as Partial<APIErrorResponse> & FastAPIErrorPayload
    if (
      typeof errorResponse.error?.message === 'string' &&
      errorResponse.error.message.trim() !== ''
    ) {
      return errorResponse.error.message
    }

    const { detail } = errorResponse
    if (typeof detail === 'string' && detail.trim() !== '') {
      return detail
    }
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) =>
          typeof item === 'string'
            ? item
            : item && typeof item === 'object' && typeof item.msg === 'string'
              ? item.msg
              : ''
        )
        .filter((msg) => msg.trim() !== '')
      if (messages.length > 0) {
        return messages.join('; ')
      }
    } else if (
      detail &&
      typeof detail === 'object' &&
      typeof detail.message === 'string' &&
      detail.message.trim() !== ''
    ) {
      return detail.message
    }
  }

  return `Request failed with HTTP status ${status}`
}

export async function handleResponse<T>(response: Response): Promise<APIResponse<T>> {
  let json: unknown = null
  try {
    json = await response.json()
  } catch {
    if (!response.ok) {
      throw new Error(`Request failed with HTTP status ${response.status}`)
    }
    throw new Error('Invalid JSON response from server')
  }

  const parsed = json as FastAPIErrorPayload | null
  if (!response.ok || parsed?.success === false) {
    throw new Error(extractErrorMessage(json, response.status))
  }
  return json as APIResponse<T>
}

function getAuthHeaders(): Record<string, string> {
  const token = getStoredToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  return headers
}

export async function createInterview(
  payload: InterviewCreatePayload
): Promise<APIResponse<InterviewSession>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse<InterviewSession>(response)
}

export async function getInterview(
  interviewId: string
): Promise<APIResponse<InterviewSession>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewSession>(response)
}

export async function listInterviews(
  limit: number = 20
): Promise<APIResponse<InterviewSession[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews?limit=${limit}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewSession[]>(response)
}

export async function startInterview(
  interviewId: string
): Promise<APIResponse<StartInterviewResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/start`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })
  return handleResponse<StartInterviewResponse>(response)
}

export async function getCurrentQuestion(
  interviewId: string
): Promise<APIResponse<CurrentQuestionResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/current-question`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CurrentQuestionResponse>(response)
}

export async function submitAnswer(
  interviewId: string,
  questionId: string,
  payload: AnswerSubmissionPayload
): Promise<APIResponse<AnswerSubmissionResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/${interviewId}/questions/${questionId}/answer`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    }
  )
  return handleResponse<AnswerSubmissionResponse>(response)
}

export async function cancelInterview(
  interviewId: string
): Promise<APIResponse<InterviewSession>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/cancel`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewSession>(response)
}

export async function evaluateInterview(
  interviewId: string
): Promise<APIResponse<InterviewReportResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/evaluate`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewReportResponse>(response)
}

export async function getInterviewReport(
  interviewId: string
): Promise<APIResponse<InterviewReportResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/report`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewReportResponse>(response)
}

export async function getInterviewEvaluations(
  interviewId: string
): Promise<APIResponse<QuestionEvaluationResponse[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/evaluations`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<QuestionEvaluationResponse[]>(response)
}

export async function getNextAdaptiveQuestion(
  interviewId: string
): Promise<APIResponse<AdaptiveDecisionResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/next-question`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })
  return handleResponse<AdaptiveDecisionResponse>(response)
}


export type RecommendationPriority = 'critical' | 'high' | 'medium' | 'low'
export type GapLevel = 'EXCELLENT' | 'STRONG' | 'DEVELOPING' | 'NEEDS_IMPROVEMENT' | 'CRITICAL_GAP'
export type ReadinessLevel = 'INTERVIEW_READY' | 'STRONG_CANDIDATE' | 'NEARLY_READY' | 'NEEDS_MORE_PRACTICE' | 'NOT_READY'

export interface CompetencyGapResponse {
  dimension: string
  score: number
  level: GapLevel
  priority: RecommendationPriority
  explanation: string
  recommended_action: string
}

export interface RecommendationItemResponse {
  id: string
  category: string
  priority: RecommendationPriority
  title: string
  reason: string
  current_score: number
  target_score: number
  gap: number
  action: string
  expected_impact: string
  practice_time_minutes: number
}

export interface ActionPlanItem {
  title: string
  description: string
  category: string
  priority: RecommendationPriority
  estimated_minutes: number
  measurable_goal: string
}

export interface PracticeQuestionRecommendation {
  question_id: string
  topic: string
  category: string
  difficulty: string
  reason: string
  target_competency: string
}

export interface ReadinessResponse {
  interview_id: string
  readiness_score: number
  readiness_level: ReadinessLevel
  biggest_risk: string
  strongest_area: { name: string; score: number }
  next_best_action: string
}

export interface InterviewRecommendationResponse {
  interview_id: string
  overall_score: number
  readiness_score: number
  readiness_level: ReadinessLevel
  strongest_area: { name: string; score: number }
  biggest_gap: { name: string; score: number }
  competency_gaps: CompetencyGapResponse[]
  recommendations: RecommendationItemResponse[]
  action_plan: ActionPlanItem[]
  practice_questions: PracticeQuestionRecommendation[]
  coaching_summary: string
  next_best_action: string
}

export async function getInterviewRecommendations(
  interviewId: string
): Promise<APIResponse<InterviewRecommendationResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/recommendations`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewRecommendationResponse>(response)
}

export async function generateInterviewRecommendations(
  interviewId: string
): Promise<APIResponse<InterviewRecommendationResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/recommendations`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })
  return handleResponse<InterviewRecommendationResponse>(response)
}

export async function getInterviewReadiness(
  interviewId: string
): Promise<APIResponse<ReadinessResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/${interviewId}/readiness`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<ReadinessResponse>(response)
}

export type TrendDirection = 'IMPROVING' | 'STABLE' | 'DECLINING' | 'INSUFFICIENT_DATA'
export type WeaknessSeverity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW'

export interface InterviewHistoryItem {
  interview_id: string
  created_at: string
  completed_at?: string | null
  role: string
  interview_mode: string
  difficulty: string
  status: string
  duration_seconds: number
  overall_score?: number | null
  readiness_score?: number | null
  strongest_competency?: string | null
  weakest_competency?: string | null
}

export interface PaginatedInterviewHistory {
  items: InterviewHistoryItem[]
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface PerformanceSummary {
  total_interviews: number
  completed_interviews: number
  average_score: number
  latest_score: number
  best_score: number
  score_change_from_previous: number
  average_readiness: number
  latest_readiness: number
  strongest_competency: string
  weakest_competency: string
  improvement_status: TrendDirection
  practice_priority: string
}

export interface ScoreTrendPoint {
  date: string
  interview_id: string
  role: string
  overall_score: number
  readiness_score: number
}

export interface CompetencyTrendPoint {
  date: string
  interview_id: string
  technical_depth: number
  problem_solving: number
  confidence_presence: number
  clarity_structure: number
  behavioral_leadership: number
  communication_conciseness: number
}

export interface CompetencyDimensionTrend {
  dimension: string
  latest_score: number
  average_score: number
  best_score: number
  previous_score: number
  score_change: number
  trend: TrendDirection
  number_of_interviews: number
}

export interface CompetencyTrendResponse {
  dimensions: CompetencyDimensionTrend[]
  points: CompetencyTrendPoint[]
}

export interface RoleAnalyticsItem {
  role: string
  number_of_interviews: number
  average_score: number
  best_score: number
  latest_score: number
  average_readiness: number
  strongest_competency: string
  weakest_competency: string
}

export interface RecurringWeakness {
  weakness: string
  frequency: number
  affected_interviews: number
  severity: WeaknessSeverity
  latest_score: number
  recommended_focus: string
}

export interface BestInterview {
  interview_id: string
  role: string
  date: string
  overall_score: number
  readiness_score: number
  strongest_competency: string
}

export interface MostImprovedCompetency {
  competency: string
  baseline_score: number
  latest_score: number
  improvement_points: number
  number_of_interviews: number
}

export interface ReadinessProgression {
  latest_readiness: number
  average_readiness: number
  best_readiness: number
  readiness_trend: TrendDirection
  readiness_change: number
}

export interface NextBestFocus {
  competency: string
  reason: string
  recommended_focus: string
}

export interface ProgressAnalyticsResponse {
  summary: PerformanceSummary
  score_trends: ScoreTrendPoint[]
  competency_trends: CompetencyTrendResponse
  recurring_weaknesses: RecurringWeakness[]
  role_analytics: RoleAnalyticsItem[]
  best_interview?: BestInterview | null
  most_improved_competency?: MostImprovedCompetency | null
  readiness_progression: ReadinessProgression
  next_best_focus: NextBestFocus
}

export async function getInterviewHistory(
  page: number = 1,
  pageSize: number = 10
): Promise<APIResponse<PaginatedInterviewHistory>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/history?page=${page}&page_size=${pageSize}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<PaginatedInterviewHistory>(response)
}

export async function getPerformanceSummary(): Promise<APIResponse<PerformanceSummary>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/analytics/summary`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<PerformanceSummary>(response)
}

export async function getScoreTrend(limit: number = 20): Promise<APIResponse<ScoreTrendPoint[]>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/analytics/score-trend?limit=${limit}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<ScoreTrendPoint[]>(response)
}

export async function getCompetencyTrends(
  limit: number = 20
): Promise<APIResponse<CompetencyTrendResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/analytics/competency-trends?limit=${limit}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<CompetencyTrendResponse>(response)
}

export async function getRoleAnalytics(): Promise<APIResponse<RoleAnalyticsItem[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/analytics/roles`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<RoleAnalyticsItem[]>(response)
}

export async function getRecurringWeaknesses(): Promise<APIResponse<RecurringWeakness[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/analytics/weaknesses`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<RecurringWeakness[]>(response)
}

export async function getProgressAnalytics(): Promise<APIResponse<ProgressAnalyticsResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/analytics/progress`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<ProgressAnalyticsResponse>(response)
}


// ============================================================
// PHASE 9: CANDIDATE INTELLIGENCE & PERSONALIZATION
// ============================================================

export type CalibrationState = 'NO_DATA' | 'BASELINE' | 'CALIBRATING' | 'CALIBRATED'
export type CompetencyPriorityLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'UNRATED'

export interface RolePerformanceItem {
  role: string
  interview_count: number
  average_score: number
  latest_score: number
  readiness_level: string
}

export interface PerformanceProfile {
  total_interviews: number
  completed_interviews: number
  baseline_score?: number | null
  latest_score?: number | null
  average_score?: number | null
  score_delta?: number | null
  score_trend: 'improving' | 'declining' | 'stable' | 'insufficient_data'
  strongest_competency?: string | null
  weakest_competency?: string | null
  consistency_score?: number | null
  role_performance: RolePerformanceItem[]
}

export interface CompetencyProfileItem {
  dimension: string
  current_score?: number | null
  historical_average?: number | null
  trend: 'improving' | 'declining' | 'stable' | 'insufficient_data'
  priority_level: CompetencyPriorityLevel
  calibration_state: CalibrationState
}

export interface ReadinessProfile {
  current_readiness?: number | null
  readiness_level?: string | null
  readiness_direction: 'improving' | 'declining' | 'stable' | 'insufficient_data'
  top_blockers: string[]
  calibration_status: string
}

export interface LongitudinalInsights {
  persistent_weaknesses: string[]
  resolved_weaknesses: string[]
  fastest_improving_competency?: string | null
  slowest_improving_competency?: string | null
  consistency_rating: string
  key_patterns: string[]
}

export interface ResumeSkillItem {
  skill: string
  claimed_in_resume: boolean
  verified_in_interview: boolean
  interview_score?: number | null
}

export interface ResumeIntelligenceConnection {
  has_resume: boolean
  resume_id?: string | null
  target_role?: string | null
  extracted_skills: string[]
  verified_skills: string[]
  unverified_resume_skills: string[]
  skills_breakdown: ResumeSkillItem[]
  distinction_note: string
}

export interface CandidateIntelligenceProfile {
  user_id: string
  calibration_state: CalibrationState
  calibration_message: string
  performance_profile: PerformanceProfile
  competency_profile: CompetencyProfileItem[]
  readiness_profile: ReadinessProfile
  longitudinal_insights?: LongitudinalInsights | null
  resume_intelligence: ResumeIntelligenceConnection
  suggested_practice_priority?: string | null
}

export interface InterviewPlanResponse {
  role: string
  target_difficulty: string
  primary_focus_competency: string
  secondary_focus_competency?: string | null
  planned_question_count: number
  candidate_rationale: string
  reinforcement_topics: string[]
  excluded_previous_questions_count: number
}

export interface CoachChatResponse {
  reply: string
  practice_topic: string
  target_competency: string
  expected_impact: string
  calibration_note?: string | null
}

export async function getCandidateIntelligenceProfile(): Promise<APIResponse<CandidateIntelligenceProfile>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/intelligence/profile`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CandidateIntelligenceProfile>(response)
}

export async function getIntelligencePlan(
  role: string = 'Senior Distributed Systems Architect',
  difficulty: string = 'medium'
): Promise<APIResponse<InterviewPlanResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/intelligence/plan?role=${encodeURIComponent(role)}&difficulty=${encodeURIComponent(difficulty)}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<InterviewPlanResponse>(response)
}

export async function sendCoachChatMessage(
  message: string
): Promise<APIResponse<CoachChatResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/interviews/intelligence/coach/chat`, {
    method: 'POST',
    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ message }),
  })
  return handleResponse<CoachChatResponse>(response)
}


// ============================================================
// PHASE 13: LONGITUDINAL CANDIDATE ANALYTICS & COHORT BENCHMARKING
// ============================================================

export type DataSufficiencyState = 'NO_DATA' | 'EARLY_DATA' | 'EMERGING_TREND' | 'RELIABLE_TREND'
export type SkillVelocityRating = 'RAPIDLY_IMPROVING' | 'IMPROVING' | 'STABLE' | 'DECLINING' | 'INSUFFICIENT_DATA'
export type BenchmarkStatus = 'AVAILABLE' | 'INSUFFICIENT_COHORT_DATA' | 'UNAVAILABLE'
export type BenchmarkConfidence = 'HIGH' | 'MEDIUM' | 'LOW' | 'UNAVAILABLE'
export type CohortFallbackLevel = 'EXACT_MATCH' | 'ROLE_AND_SENIORITY' | 'SENIORITY_ONLY' | 'UNAVAILABLE'

export interface RecurringStrengthItem {
  competency: string
  evidence_count: number
  average_score: number
  supporting_evidence: string[]
  confidence: number
}

export interface HistoricalComparisonItem {
  latest_score: number
  previous_score?: number | null
  historical_average: number
  latest_vs_previous_delta?: number | null
  latest_vs_average_delta: number
  is_improvement: boolean
  summary: string
}

export interface CohortBenchmarkResponse {
  status: BenchmarkStatus
  fallback_level: CohortFallbackLevel
  cohort_size: number
  min_required_cohort_size: number
  percentile_rank?: number | null
  cohort_mean?: number | null
  cohort_median?: number | null
  confidence: BenchmarkConfidence
  comparison_label: string
  disclaimer: string
}

export interface LongitudinalProfile {
  candidate_id: string
  analysis_period: string
  completed_interviews: number
  data_sufficiency: DataSufficiencyState
  data_sufficiency_message: string
  overall_score_trend: TrendDirection
  competency_progression: CompetencyDimensionTrend[]
  skill_velocity: SkillVelocityRating
  skill_velocity_explanation: string
  readiness_trajectory: ReadinessProgression
  recurring_strengths: RecurringStrengthItem[]
  recurring_weaknesses: RecurringWeakness[]
  recent_changes: string[]
  historical_comparison?: HistoricalComparisonItem | null
  benchmark: CohortBenchmarkResponse
  confidence: number
  last_updated: string
}

export async function getLongitudinalAnalytics(
  minCohortSize: number = 30
): Promise<APIResponse<LongitudinalProfile>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/analytics/longitudinal?min_cohort_size=${minCohortSize}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<LongitudinalProfile>(response)
}

export async function getCohortBenchmarks(
  params?: {
    role?: string
    seniority?: string
    difficulty?: string
    min_cohort_size?: number
  }
): Promise<APIResponse<CohortBenchmarkResponse>> {
  const query = new URLSearchParams()
  if (params?.role) query.append('role', params.role)
  if (params?.seniority) query.append('seniority', params.seniority)
  if (params?.difficulty) query.append('difficulty', params.difficulty)
  if (params?.min_cohort_size) query.append('min_cohort_size', params.min_cohort_size.toString())

  const response = await fetch(
    `${API_BASE_URL}/api/v1/interviews/analytics/benchmarks?${query.toString()}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<CohortBenchmarkResponse>(response)
}

// ============================================================================
// PHASE 14 — RAG / COMPANY-SPECIFIC INTERVIEW INTELLIGENCE INTERFACES & API
// ============================================================================

export type RAGSourceType = 'JOB_DESCRIPTION' | 'COMPANY_DOC' | 'INTERVIEW_NOTES'
export type RAGIngestionStatus = 'INDEXED' | 'INSUFFICIENT_CONTENT' | 'DUPLICATE' | 'FAILED'
export type RequirementCategory =
  | 'TECHNICAL'
  | 'ARCHITECTURE'
  | 'ALGORITHMS'
  | 'DEBUGGING'
  | 'COMMUNICATION'
  | 'BEHAVIORAL'
  | 'LEADERSHIP'
  | 'DOMAIN'
export type ExplicitnessLevel = 'EXPLICITLY_STATED' | 'INFERRED' | 'UNKNOWN'
export type QuestionGroundingLevel = 'DIRECTLY_GROUNDED' | 'INFERRED_FROM_SOURCES' | 'GENERAL'
export type RetrievalConfidence = 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT_CONTEXT'

export interface SourceCitation {
  citation_id: string
  source_id: string
  source_title: string
  section: string
  excerpt: string
  relevance_score: number
  source_type: RAGSourceType
}

export interface JobRequirementItem {
  requirement: string
  category: RequirementCategory
  importance: 'HIGH' | 'MEDIUM' | 'LOW'
  explicitness: ExplicitnessLevel
  evidence_excerpt?: string | null
  confidence: number
}

export interface CandidateJobMatchItem {
  match_percentage: number
  demonstrated_strengths: Array<{
    requirement: string
    category: string
    evidence: string
  }>
  skill_gaps: Array<{
    requirement: string
    category: string
    gap_details: string
    priority: string
  }>
  untested_requirements: Array<{
    requirement: string
    category: string
    explicitness: string
    recommendation: string
  }>
  summary: string
}

export interface GroundedQuestionItem {
  question_id: string
  question: string
  question_type: string
  competency: string
  difficulty: string
  grounding_level: QuestionGroundingLevel
  rationale: string
  citations: SourceCitation[]
  target_weakness?: string | null
}

export interface RAGSourceItem {
  source_id: string
  title: string
  company?: string | null
  seniority_level: string
  source_type: string
  status: string
  chunk_count: number
  requirements_count: number
  created_at: string
}

export interface CompanyPreparationReport {
  source_id: string
  title: string
  company?: string | null
  seniority_level: string
  ingestion_status: string
  total_chunks: number
  requirements_matrix: JobRequirementItem[]
  candidate_match: CandidateJobMatchItem
  grounded_questions: GroundedQuestionItem[]
  citations: SourceCitation[]
  targeted_preparation: string[]
  disclaimer: string
}

export interface SemanticSearchResult {
  query: string
  confidence: RetrievalConfidence
  summary: string
  citations: SourceCitation[]
}

export async function ingestRAGSource(payload: {
  title: string
  company?: string
  seniority_level?: string
  source_type?: RAGSourceType
  raw_text: string
}): Promise<APIResponse<{ source_id: string; title: string; status: string; message: string; chunk_count: number; requirements_count: number }>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rag/sources`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse(response)
}

export async function listRAGSources(): Promise<APIResponse<RAGSourceItem[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rag/sources`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<RAGSourceItem[]>(response)
}

export async function deleteRAGSource(sourceId: string): Promise<APIResponse<{ source_id: string }>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rag/sources/${sourceId}`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  })
  return handleResponse(response)
}

export async function searchRAG(
  query: string,
  topK: number = 4,
  minRelevanceThreshold: number = 0.25,
  sourceId?: string
): Promise<APIResponse<SemanticSearchResult>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rag/search`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({
      query,
      top_k: topK,
      min_relevance_threshold: minRelevanceThreshold,
      source_id: sourceId,
    }),
  })
  return handleResponse<SemanticSearchResult>(response)
}

export async function getCompanyPreparation(sourceId: string): Promise<APIResponse<CompanyPreparationReport>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/rag/preparation?source_id=${encodeURIComponent(sourceId)}`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<CompanyPreparationReport>(response)
}

export async function generateGroundedQuestions(params: {
  role: string
  seniority?: string
  difficulty?: string
  source_id?: string
  count?: number
}): Promise<APIResponse<{ role: string; source_id?: string; questions: GroundedQuestionItem[] }>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rag/questions`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(params),
  })
  return handleResponse(response)
}

// ==========================================
// PHASE 15: Coding Interview & Code Assessment
// ==========================================

export interface VisibleTestCase {
  test_id: string
  input_data: Record<string, unknown>
  expected_output: unknown
  explanation?: string
}

export interface CodingProblemSummary {
  problem_id: string
  title: string
  category: string
  difficulty: 'Easy' | 'Medium' | 'Hard'
  estimated_minutes: number
  supported_languages: string[]
  rag_grounded?: boolean
  company_tag?: string
  citations?: string[]
}

export interface CodingProblemDetail extends CodingProblemSummary {
  description: string
  constraints: string[]
  examples: Array<{
    input: Record<string, unknown>
    output: unknown
    explanation?: string
  }>
  function_name: string
  starter_code: Record<string, string>
  visible_test_cases: VisibleTestCase[]
  expected_complexity?: {
    time: string
    space: string
  }
}

export interface TestCaseResultItem {
  test_id: string
  status: string
  passed: boolean
  input_data?: Record<string, unknown>
  expected_output?: unknown
  actual_output?: unknown
  stdout?: string
  error_message?: string
  execution_time_ms?: number
  is_hidden?: boolean
}

export interface CodeExecutionResponse {
  execution_id: string
  status: string
  language: string
  passed_tests: number
  total_tests: number
  execution_time_ms: number
  memory_used_mb: number
  stdout: string
  stderr: string
  test_results: TestCaseResultItem[]
  security_notice: string
}

export interface CodingEvaluationDetail {
  final_score: number
  correctness_score: number
  algorithmic_score: number
  complexity_score: number
  edge_case_score: number
  code_quality_score: number
  feedback_summary: string
  strengths: string[]
  improvements: string[]
  complexity_analysis: {
    detected_time: string
    detected_space: string
    loop_nesting_depth: number
    is_optimal: boolean
  }
  evidence_ledger: Array<{
    claim: string
    classification: string
    evidence: string
  }>
}

export interface CodingSubmissionResponse {
  submission_id: string
  interview_id: string
  problem_id: string
  language: string
  status: string
  passed_tests: number
  total_tests: number
  execution_time_ms: number
  memory_used_mb: number
  evaluation: CodingEvaluationDetail
  test_results: TestCaseResultItem[]
  security_notice: string
  submitted_at: string
}

export interface SubmissionHistoryItem {
  submission_id: string
  interview_id: string
  language: string
  status: string
  test_cases_passed: number
  total_test_cases: number
  execution_time_ms?: number
  submitted_at?: string
}

export async function listCodingProblems(
  category?: string,
  difficulty?: string
): Promise<APIResponse<CodingProblemSummary[]>> {
  const params = new URLSearchParams()
  if (category) params.set('category', category)
  if (difficulty) params.set('difficulty', difficulty)
  const qs = params.toString() ? `?${params.toString()}` : ''
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/problems${qs}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CodingProblemSummary[]>(response)
}

export async function getCodingProblem(problemId: string): Promise<APIResponse<CodingProblemDetail>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/problems/${encodeURIComponent(problemId)}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CodingProblemDetail>(response)
}

export async function runCode(payload: {
  problem_id: string
  language: string
  source_code: string
}): Promise<APIResponse<CodeExecutionResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/run`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse<CodeExecutionResponse>(response)
}

export async function submitCode(payload: {
  problem_id: string
  language: string
  source_code: string
  interview_id?: string
  idempotency_key?: string
}): Promise<APIResponse<CodingSubmissionResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/submit`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse<CodingSubmissionResponse>(response)
}

export async function listCodingSubmissions(
  interviewId?: string
): Promise<APIResponse<SubmissionHistoryItem[]>> {
  const qs = interviewId ? `?interview_id=${encodeURIComponent(interviewId)}` : ''
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/submissions${qs}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<SubmissionHistoryItem[]>(response)
}

export async function getCodingSubmission(
  submissionId: string
): Promise<APIResponse<Record<string, unknown>>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/coding/submissions/${encodeURIComponent(submissionId)}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<Record<string, unknown>>(response)
}

// ============================================================================
// Phase 16: Voice Interview & Speech Intelligence API
// ============================================================================

export type VoicePersona =
  | 'interviewer_neutral'
  | 'interviewer_friendly'
  | 'interviewer_technical'
  | 'interviewer_executive'

export interface WordTimestamp {
  word: string
  start: number
  end: number
  confidence: number
}

export interface TranscribeAudioPayload {
  audio_base64: string
  audio_format?: 'wav' | 'pcm' | 'webm' | 'ogg' | 'mp3'
  expected_context?: string
}

export interface TranscribeAudioResponse {
  transcript: string
  confidence: number
  word_count: number
  duration_seconds: number
  language: string
  words: WordTimestamp[]
  security_notice?: string
}

export interface SynthesizeAudioPayload {
  text: string
  persona?: VoicePersona
  speed?: number
}

export interface SynthesizeAudioResponse {
  audio_base64: string
  format: string
  sample_rate: number
  duration_seconds: number
  voice_persona: string
  security_notice?: string
}

export interface VoiceSessionStatusResponse {
  interview_id: string
  state: 'INITIALIZING' | 'READY' | 'AI_SPEAKING' | 'LISTENING' | 'PROCESSING' | 'BARGE_IN_INTERRUPTED' | 'COMPLETED' | 'ERROR'
  question_number: number
  total_questions: number
  active_question_id?: string | null
  active_question_text?: string | null
  interviewer_utterance?: string | null
  is_barge_in_active: boolean
  persona: string
  turns_completed: number
  session_completed: boolean
}

export interface VoiceTurnSubmitPayload {
  candidate_transcript: string
  duration_seconds: number
  audio_base64?: string
  audio_url?: string
}

export interface VoiceTurnSubmitResponse {
  interview_id: string
  question_id: string
  transcript: string
  duration_seconds: number
  session_completed: boolean
  next_question?: {
    question_id: string
    order_index: number
    category: string
    question_text: string
    interviewer_utterance?: string
  } | null
  overall_score?: number | null
}

export async function transcribeAudio(
  payload: TranscribeAudioPayload
): Promise<APIResponse<TranscribeAudioResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/voice/transcribe`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse<TranscribeAudioResponse>(response)
}

export async function synthesizeSpeech(
  payload: SynthesizeAudioPayload
): Promise<APIResponse<SynthesizeAudioResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/voice/synthesize`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  })
  return handleResponse<SynthesizeAudioResponse>(response)
}

export async function getVoiceSessionStatus(
  interviewId: string,
  persona?: string
): Promise<APIResponse<VoiceSessionStatusResponse>> {
  const qs = persona ? `?persona=${encodeURIComponent(persona)}` : ''
  const response = await fetch(
    `${API_BASE_URL}/api/v1/voice/sessions/${encodeURIComponent(interviewId)}/status${qs}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<VoiceSessionStatusResponse>(response)
}

export async function submitVoiceTurn(
  interviewId: string,
  payload: VoiceTurnSubmitPayload
): Promise<APIResponse<VoiceTurnSubmitResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/voice/sessions/${encodeURIComponent(interviewId)}/turn`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    }
  )
  return handleResponse<VoiceTurnSubmitResponse>(response)
}

export function createVoiceWebSocket(interviewId: string): WebSocket | null {
  const token = getStoredToken()
  if (!token) return null

  let wsBase: string
  if (API_BASE_URL.startsWith('http://')) {
    wsBase = API_BASE_URL.replace(/^http:\/\//, 'ws://')
  } else if (API_BASE_URL.startsWith('https://')) {
    wsBase = API_BASE_URL.replace(/^https:\/\//, 'wss://')
  } else if (API_BASE_URL.startsWith('ws://') || API_BASE_URL.startsWith('wss://')) {
    wsBase = API_BASE_URL
  } else {
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    wsBase = `${proto}//${window.location.host}${API_BASE_URL}`
  }

  return new WebSocket(`${wsBase}/api/v1/voice/ws/${encodeURIComponent(interviewId)}?token=${encodeURIComponent(token)}`)
}

// ============================================================================
// PHASE 17 — COMMUNICATION ANALYSIS & ADAPTIVE COACHING TYPES & CLIENT
// ============================================================================

export type AnswerStructureType = 'STAR' | 'PAR' | 'EEC' | 'DRE' | 'UNSTRUCTURED'
export type CoachingPriorityLevel = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW'
export type CoachingRecommendationCategory =
  | 'STRUCTURE'
  | 'CONCISENESS'
  | 'FILLERS'
  | 'DIRECTNESS'
  | 'TECHNICAL_DEPTH'
  | 'EVIDENCE'
  | 'VOCABULARY'
export type EvidenceClassification = 'OBSERVED' | 'INFERRED' | 'UNKNOWN'

export interface LinguisticSignalsResponse {
  word_count: number
  sentence_count: number
  avg_sentence_length: number
  repetition_ratio: number
  repeated_phrases: string[]
  active_voice_ratio: number
  first_person_ownership_ratio: number
  vague_term_count: number
  vague_terms_found: string[]
  unsupported_claim_count: number
  filler_count: number
  filler_rate_per_100_words: number
  cadence_wpm?: number | null
  directness_score_hint: number
}

export interface StructureAnalysisResponse {
  detected_structure: AnswerStructureType
  confidence: number
  components_detected: string[]
  missing_components: string[]
  supporting_evidence: Record<string, string>
  evidence_classification: EvidenceClassification
  structural_feedback: string
}

export interface FillerAnalysisResponse {
  total_fillers: number
  filler_rate_per_100: number
  top_fillers: [string, number][]
  cadence_wpm?: number | null
  examples_with_context: string[]
  classification: EvidenceClassification
  feedback: string
}

export interface CommunicationDimensionResponse {
  dimension_name: string
  score: number
  weight: number
  level: string
  evidence: string
  explanation: string
  classification: EvidenceClassification
}

export interface BeforeAfterCoachingResponse {
  original_pattern: string
  detected_issue: string
  coaching_rule: string
  recommended_structure: string
  improved_example: string
  is_illustrative_example: boolean
}

export interface CoachingRecommendationResponse {
  recommendation_id: string
  category: CoachingRecommendationCategory
  title: string
  issue_description: string
  recommendation_text: string
  why_generated: string
  priority_score: number
  priority_level: CoachingPriorityLevel
  recommended_exercise: string
  before_after_example?: BeforeAfterCoachingResponse | null
  evidence_classification: EvidenceClassification
  rag_context_grounded: boolean
  rag_citation?: string | null
}

export interface QuestionCommunicationResponse {
  question_id: string
  question_order: number
  question_text: string
  category: string
  candidate_answer: string
  duration_seconds: number
  overall_communication_score: number
  dimensions: CommunicationDimensionResponse[]
  structure: StructureAnalysisResponse
  fillers: FillerAnalysisResponse
  signals: LinguisticSignalsResponse
  strengths: string[]
  growth_areas: string[]
}

export interface LongitudinalCommunicationTrendResponse {
  metric_name: string
  current_value: number
  previous_value?: number | null
  change_value?: number | null
  trend_direction: 'UP' | 'DOWN' | 'STABLE'
  target_value: number
}

export interface CommunicationAnalysisResponse {
  interview_id: string
  candidate_id: string
  overall_communication_score: number
  dimensions: CommunicationDimensionResponse[]
  question_analyses: QuestionCommunicationResponse[]
  aggregate_structure_distribution: Record<string, number>
  aggregate_filler_summary: FillerAnalysisResponse
  top_strengths: string[]
  top_weaknesses: string[]
  priority_improvement_area: string
  recommendations: CoachingRecommendationResponse[]
  longitudinal_trends: LongitudinalCommunicationTrendResponse[]
  rag_guidance: string[]
  security_notice: string
}

export interface CoachingRecommendationsResponse {
  candidate_id: string
  recommendations: CoachingRecommendationResponse[]
  priority_focus: string
  total_recommendations: number
}

export interface CoachingProfileResponse {
  candidate_id: string
  overall_communication_readiness: number
  strengths: string[]
  weaknesses: string[]
  structure_discipline_rate: number
  avg_filler_rate: number
  longitudinal_trends: LongitudinalCommunicationTrendResponse[]
  top_priority_recommendation?: CoachingRecommendationResponse | null
}

export interface AnalyzeAnswerPayload {
  question_id: string
  question_order?: number
  question_text?: string
  category?: string
  candidate_answer: string
  audio_transcript?: string
  duration_seconds?: number
}

export async function getCommunicationAnalysis(
  interviewId: string
): Promise<APIResponse<CommunicationAnalysisResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/coaching/communication/${encodeURIComponent(interviewId)}`,
    {
      method: 'GET',
      headers: getAuthHeaders(),
    }
  )
  return handleResponse<CommunicationAnalysisResponse>(response)
}

export async function triggerCommunicationAnalysis(
  interviewId: string,
  answersPayload?: AnalyzeAnswerPayload[]
): Promise<APIResponse<CommunicationAnalysisResponse>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/coaching/analyze/${encodeURIComponent(interviewId)}`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(answersPayload || []),
    }
  )
  return handleResponse<CommunicationAnalysisResponse>(response)
}

export async function getCoachingRecommendations(
  interviewId?: string
): Promise<APIResponse<CoachingRecommendationsResponse>> {
  const qs = interviewId ? `?interview_id=${encodeURIComponent(interviewId)}` : ''
  const response = await fetch(`${API_BASE_URL}/api/v1/coaching/recommendations${qs}`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CoachingRecommendationsResponse>(response)
}

export async function getCoachingProfile(): Promise<APIResponse<CoachingProfileResponse>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/coaching/profile`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })
  return handleResponse<CoachingProfileResponse>(response)
}
