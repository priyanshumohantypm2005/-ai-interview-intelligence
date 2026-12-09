import React, { useEffect, useRef, useState } from 'react'
import {
  Clock,
  Keyboard,
  Mic,
  MicOff,
  Pause,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  StopCircle,
  Target,
} from 'lucide-react'

import { useToast } from '../../context/ToastContext'
import {
  cancelInterview,
  evaluateInterview,
  getCurrentQuestion,
  getInterviewRecommendations,
  getInterviewReport,
  InterviewRecommendationResponse,
  InterviewReportResponse,
  InterviewSession,
  InterviewerState,
  QuestionPublicData,
  startInterview,
  submitAnswer,
} from '../../services/interviewApi'

import { AIInterviewerState, LiveTranscriptItem, NavRouteId } from '../../types/ui'
import { DiagnosticReportView } from '../report/DiagnosticReportView'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card } from '../ui/Card'
import { Modal } from '../ui/Modal'

export const AudioWaveform: React.FC<{ isRecording: boolean }> = ({ isRecording }) => {
  const [bars, setBars] = useState<number[]>([14, 28, 18, 36, 48, 30, 52, 38, 22, 34, 46, 18, 26, 40, 20, 32])

  useEffect(() => {
    if (!isRecording) return
    const interval = setInterval(() => {
      setBars(Array.from({ length: 16 }, () => Math.floor(Math.random() * 44) + 8))
    }, 120)
    return () => clearInterval(interval)
  }, [isRecording])

  return (
    <div className="audio-waveform-container" role="presentation" aria-hidden="true">
      {bars.map((h, i) => (
        <div
          key={i}
          className="audio-waveform-bar"
          style={{
            height: isRecording ? `${h}px` : '5px',
            backgroundColor: isRecording ? 'var(--primary)' : 'var(--border-default)',
          }}
        />
      ))}
    </div>
  )
}

const DEFAULT_DEMO_QUESTION: QuestionPublicData = {
  id: 'demo-q1',
  interview_id: 'demo-interview',
  order_index: 1,
  category: 'System Design',
  topic: 'Distributed Rate Limiting & Scalability',
  difficulty: 'hard',
  question_text:
    'How would you design a horizontally scalable, multi-tenant distributed rate limiter capable of handling 100,000 requests per second with sub-millisecond latency guarantees?',
  context_notes:
    'Focus on sliding window log vs token bucket algorithms, Redis cluster memory overhead, and partition tolerance.',
}

// Type definition for browser Web Speech Recognition API
interface SpeechRecognitionEvent {
  resultIndex: number
  results: {
    length: number
    [index: number]: {
      isFinal: boolean
      [index: number]: {
        transcript: string
      }
    }
  }
}

interface SpeechRecognitionInstance {
  continuous: boolean
  interimResults: boolean
  lang: string
  start: () => void
  stop: () => void
  abort: () => void
  onresult: ((event: SpeechRecognitionEvent) => void) | null
  onerror: ((event: { error?: string }) => void) | null
  onend: (() => void) | null
}

interface SpeechRecognitionConstructor {
  new (): SpeechRecognitionInstance
}

interface WindowWithSpeech extends Window {
  SpeechRecognition?: SpeechRecognitionConstructor
  webkitSpeechRecognition?: SpeechRecognitionConstructor
}

export type MicCapabilityStatus =
  | 'checking'
  | 'available'
  | 'permission_pending'
  | 'permission_denied'
  | 'unsupported'
  | 'error'

interface AnswerGuidance {
  categoryLabel: string
  title: string
  steps: string[]
  timeline: string
}

function getAnswerGuidance(question: QuestionPublicData): AnswerGuidance {
  const category = (question.category || '').toLowerCase()
  const topic = (question.topic || '').toLowerCase()
  const text = (question.question_text || '').toLowerCase()

  // 1. Behavioral & Leadership
  if (
    category.includes('behavioral') ||
    category.includes('leadership') ||
    topic.includes('behavioral') ||
    topic.includes('leadership') ||
    text.includes('tell me about a time') ||
    text.includes('describe a situation') ||
    text.includes('how do you handle')
  ) {
    if (category.includes('leadership') || topic.includes('leadership')) {
      return {
        categoryLabel: 'Leadership Guidance',
        title: 'Suggested Structure (Executive Poise)',
        steps: [
          'Context & Key Stakeholders (30s)',
          'Strategic Decision & Trade-offs (1.5m)',
          'Execution & Team Alignment (1.5m)',
          'Measurable Outcome & Long-Term Impact (1m)',
        ],
        timeline: 'Context → Decision Strategy → Team Alignment → Measurable Impact',
      }
    }
    return {
      categoryLabel: 'STAR Framework Guidance',
      title: 'Suggested Structure (STAR Model)',
      steps: [
        'Situation: Business context & core challenge (30s)',
        'Task: Your direct responsibility & constraints (30s)',
        'Action: Technical decisions and specific steps taken (2.5m)',
        'Result: Quantifiable metric impact & key reflection (1m)',
      ],
      timeline: 'Situation → Task → Action → Result & Reflection',
    }
  }

  // 2. Algorithm & Coding
  if (
    category.includes('algorithm') ||
    category.includes('coding') ||
    topic.includes('algorithm') ||
    topic.includes('data structure') ||
    topic.includes('leetcode') ||
    text.includes('time complexity') ||
    text.includes('space complexity')
  ) {
    return {
      categoryLabel: 'Algorithmic Guidance',
      title: 'Suggested Structure (Problem Solving)',
      steps: [
        'Clarification & Edge Constraints (1m)',
        'Brute Force vs Optimal Strategy (2m)',
        'Complexity Analysis — Time & Space (1m)',
        'Corner Cases & Testing Scenarios (1m)',
      ],
      timeline: 'Clarify Constraints → Optimal Strategy → Big-O Complexity → Edge Cases',
    }
  }

  // 3. Database & Storage Architecture
  if (
    category.includes('database') ||
    category.includes('data') ||
    topic.includes('database') ||
    topic.includes('sql') ||
    topic.includes('storage') ||
    topic.includes('postgres') ||
    topic.includes('redis') ||
    text.includes('schema') ||
    text.includes('isolation') ||
    text.includes('indexing')
  ) {
    return {
      categoryLabel: 'Data Systems Guidance',
      title: 'Suggested Structure (Data Architecture)',
      steps: [
        'Schema & Relational/NoSQL Selection (1m)',
        'Query Access Patterns & Indexing Strategy (2m)',
        'Consistency Guarantees & Transaction Isolation (1.5m)',
        'Sharding, Replication & Failover Trade-offs (1m)',
      ],
      timeline: 'Data Model → Query Indexing → ACID/Isolation → Sharding & Replication',
    }
  }

  // 4. System Design & Distributed Architecture (Default / High Priority)
  if (
    category.includes('system design') ||
    category.includes('architecture') ||
    topic.includes('distributed') ||
    topic.includes('scalability') ||
    topic.includes('rate limiting') ||
    topic.includes('microservices') ||
    text.includes('design a') ||
    text.includes('scale')
  ) {
    return {
      categoryLabel: 'System Design Guidance',
      title: 'Suggested Structure (Senior Architecture)',
      steps: [
        'Requirements & Scale Estimation (1m)',
        'High-Level Architecture & API Boundaries (2m)',
        'Data Flow, Caching & Partitioning Strategy (2m)',
        'Bottlenecks, Fault Tolerance & Trade-offs (1m)',
      ],
      timeline: 'Requirements → High-Level Design → Deep-Dive Scalability → Failure Modes',
    }
  }

  // 5. Technical Depth / General Technical
  return {
    categoryLabel: 'Technical Depth Guidance',
    title: 'Suggested Structure (Technical Rigor)',
    steps: [
      'Core Principle & Definition (30s)',
      'Underlying Mechanisms & Architecture (2m)',
      'Production Edge Cases & Failure Modes (1.5m)',
      'Performance Trade-offs & Recommendations (1m)',
    ],
    timeline: 'Core Concept → Mechanism & Nuance → Edge Cases → Trade-off Analysis',
  }
}

function formatAdaptationReason(reason: string | null): string | null {
  if (!reason) return null
  const r = reason.toLowerCase()
  if (r.includes('increase_difficulty') || r.includes('high score') || r.includes('exceeded')) {
    return 'Strong answer depth — escalating question difficulty upward.'
  }
  if (r.includes('decrease_difficulty') || r.includes('low score') || r.includes('foundational')) {
    return 'Calibrating to foundational architectural principles.'
  }
  if (r.includes('follow_up') || r.includes('probe')) {
    return 'Exploring an architectural follow-up scenario.'
  }
  if (r.includes('target_competency') || r.includes('gap')) {
    return 'Targeting focused competency calibration.'
  }
  return reason
}

export const MockInterviewStudio: React.FC<{
  onNavigate?: (route: NavRouteId) => void
  activeSession?: InterviewSession | null
}> = ({
  onNavigate,
  activeSession,
}) => {
  const { showToast } = useToast()
  const [aiState, setAiState] = useState<AIInterviewerState>('idle')
  const [sessionStatus, setSessionStatus] = useState<string>(activeSession?.status || 'created')
  const [currentQuestion, setCurrentQuestion] = useState<QuestionPublicData>(DEFAULT_DEMO_QUESTION)
  const [questionNumber, setQuestionNumber] = useState(1)
  const [totalQuestions, setTotalQuestions] = useState(3)
  const [completedQuestions, setCompletedQuestions] = useState(0)
  const [isRecording, setIsRecording] = useState(false)
  const [isPaused, setIsPaused] = useState(false)
  const [secondsElapsed, setSecondsElapsed] = useState(activeSession?.total_duration_seconds || 0)
  const [questionTimer, setQuestionTimer] = useState(0)
  const [candidateTextAnswer, setCandidateTextAnswer] = useState('')
  const [rawVoiceTranscript, setRawVoiceTranscript] = useState('')
  const [speakingPaceWpm, setSpeakingPaceWpm] = useState(136)
  const [showReportModal, setShowReportModal] = useState(false)
  const [showExitConfirmModal, setShowExitConfirmModal] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [transitionStatus, setTransitionStatus] = useState<string | null>(null)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [liveReport, setLiveReport] = useState<InterviewReportResponse | null>(null)
  const [liveRecommendations, setLiveRecommendations] = useState<InterviewRecommendationResponse | null>(null)
  const [adaptationReason, setAdaptationReason] = useState<string | null>(null)
  const [targetCompetency, setTargetCompetency] = useState<string | null>(null)
  const [adaptedDifficulty, setAdaptedDifficulty] = useState<string | null>(null)
  const [micStatus, setMicStatus] = useState<MicCapabilityStatus>('checking')
  const [liveAnnouncement, setLiveAnnouncement] = useState<string>('Interview simulation ready.')

  // Phase 10 Conversational Interviewer State
  const [interviewerState, setInterviewerState] = useState<InterviewerState>('PREPARING')
  const [interviewerUtterance, setInterviewerUtterance] = useState<string>(
    'Welcome. Today’s session will evaluate core architectural foundations and distributed systems trade-offs. Let’s begin with our first question.'
  )
  const [isFollowUp, setIsFollowUp] = useState<boolean>(false)
  const [followUpDepthType, setFollowUpDepthType] = useState<string | null>(null)
  const [topicTransition, setTopicTransition] = useState<string | null>(null)

  // Audio and Speech Recognition Refs
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)

  // 1. Microphone Pre-flight Check on mount
  useEffect(() => {
    const checkMicCapabilities = async () => {
      const win = window as unknown as WindowWithSpeech
      const SpeechRecognitionClass = win.SpeechRecognition || win.webkitSpeechRecognition
      const hasGetUserMedia = Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)

      if (!SpeechRecognitionClass && !hasGetUserMedia) {
        setMicStatus('unsupported')
        return
      }

      if (navigator.permissions && navigator.permissions.query) {
        try {
          const perm = await navigator.permissions.query({ name: 'microphone' as PermissionName })
          if (perm.state === 'granted') {
            setMicStatus('available')
          } else if (perm.state === 'denied') {
            setMicStatus('permission_denied')
          } else {
            setMicStatus('available')
          }
          perm.onchange = () => {
            if (perm.state === 'granted') setMicStatus('available')
            else if (perm.state === 'denied') setMicStatus('permission_denied')
          }
          return
        } catch {
          // Permissions query unsupported for microphone in some browsers
        }
      }
      setMicStatus('available')
    }

    checkMicCapabilities()
  }, [])

  // Update ARIA live region announcement with concise, meaningful messages
  useEffect(() => {
    if (sessionStatus === 'completed') {
      setLiveAnnouncement('Interview completed. Generating comprehensive performance diagnostic report.')
    } else if (isPaused) {
      setLiveAnnouncement('Answer recording paused.')
    } else if (micStatus === 'permission_denied') {
      setLiveAnnouncement('Microphone access is unavailable. Typed answer mode is active.')
    } else if (aiState === 'listening') {
      setLiveAnnouncement('AI Interviewer is listening. Speak your response now.')
    } else if (aiState === 'analyzing') {
      setLiveAnnouncement(transitionStatus || 'AI Interviewer is evaluating your answer across rubric dimensions.')
    } else if (aiState === 'speaking') {
      setLiveAnnouncement('AI Interviewer is speaking.')
    } else if (aiState === 'idle') {
      setLiveAnnouncement(`Question ${questionNumber} of ${totalQuestions} ready: ${currentQuestion.question_text}`)
    }
  }, [aiState, questionNumber, totalQuestions, currentQuestion.question_text, transitionStatus, isPaused, sessionStatus, micStatus])

  // Fetch live AI diagnostic report and personalized recommendations on session completion
  useEffect(() => {
    if (!showReportModal) return
    if (!activeSession?.id || activeSession.id.startsWith('demo-')) return

    const loadDiagnosticAndRecommendations = async () => {
      try {
        const repRes = await getInterviewReport(activeSession.id)
        if (repRes.success && repRes.data) {
          setLiveReport(repRes.data)
        } else {
          const evalRes = await evaluateInterview(activeSession.id)
          if (evalRes.success && evalRes.data) {
            setLiveReport(evalRes.data)
          }
        }
      } catch {
        // Fallback
      }

      try {
        const recRes = await getInterviewRecommendations(activeSession.id)
        if (recRes.success && recRes.data) {
          setLiveRecommendations(recRes.data)
        }
      } catch {
        // Fallback
      }
    }

    loadDiagnosticAndRecommendations()
  }, [showReportModal, activeSession?.id])

  const [liveTranscripts, setLiveTranscripts] = useState<LiveTranscriptItem[]>([
    {
      id: 't-1',
      speaker: 'AI Interviewer',
      text: 'Welcome to this session. Question 1: How would you design a horizontally scalable, multi-tenant distributed rate limiter capable of handling 100,000 requests per second with sub-millisecond latency?',
      timestamp: '00:05',
    },
  ])

  // Stop microphone stream tracks and release hardware
  const stopAudioStreams = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop()
      } catch {
        // Ignore
      }
      recognitionRef.current = null
    }

    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop()
      } catch {
        // Ignore
      }
      mediaRecorderRef.current = null
    }

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track: MediaStreamTrack) => track.stop())
      mediaStreamRef.current = null
    }
  }

  // Cleanup microphone on component unmount
  useEffect(() => {
    return () => {
      stopAudioStreams()
    }
  }, [])

  // Load current question on mount or initialize active interview
  useEffect(() => {
    if (!activeSession?.id || activeSession.id.startsWith('demo-')) return

    try {
      localStorage.setItem('active_interview_id', activeSession.id)
    } catch {
      // Ignore localStorage quota or restriction
    }

    const loadInterviewState = async () => {
      try {
        if (activeSession.status === 'created') {
          const startRes = await startInterview(activeSession.id)
          if (startRes.success && startRes.data) {
            setSessionStatus('in_progress')
            setCurrentQuestion(startRes.data.current_question)
            setQuestionNumber(startRes.data.question_number)
            setTotalQuestions(startRes.data.total_questions)
            setCompletedQuestions(startRes.data.completed_questions)
            if (startRes.data.adaptation_reason) setAdaptationReason(startRes.data.adaptation_reason)
            if (startRes.data.target_competency) setTargetCompetency(startRes.data.target_competency)
            if (startRes.data.adapted_difficulty) setAdaptedDifficulty(startRes.data.adapted_difficulty)
            const initialUtterance = startRes.data.interviewer_utterance || startRes.data.current_question.question_text
            setInterviewerUtterance(initialUtterance)
            setInterviewerState('ASKING')
            setLiveTranscripts([
              {
                id: `t-${Date.now()}`,
                speaker: 'AI Interviewer',
                text: startRes.data.interviewer_opening || `Welcome to this session. Question ${startRes.data.question_number}: ${startRes.data.current_question.question_text}`,
                timestamp: '00:05',
              },
            ])
          }
        } else {
          const curRes = await getCurrentQuestion(activeSession.id)
          if (curRes.success && curRes.data) {
            setSessionStatus(curRes.data.status)
            if (curRes.data.question) {
              setCurrentQuestion(curRes.data.question)
            }
            setQuestionNumber(curRes.data.question_number)
            setTotalQuestions(curRes.data.total_questions)
            setCompletedQuestions(curRes.data.completed_questions)
            if (curRes.data.interviewer_utterance) {
              setInterviewerUtterance(curRes.data.interviewer_utterance)
            }
            setIsFollowUp(Boolean(curRes.data.is_follow_up))
            if (curRes.data.follow_up_depth_type) setFollowUpDepthType(curRes.data.follow_up_depth_type)
            if (curRes.data.topic_transition) setTopicTransition(curRes.data.topic_transition)
            setInterviewerState(curRes.data.is_follow_up ? 'FOLLOW_UP' : 'ASKING')

            // Reconstruct full conversation history from persistent backend records
            if (curRes.data.conversation_history && curRes.data.conversation_history.length > 0) {
              const restoredTranscripts: LiveTranscriptItem[] = []
              curRes.data.conversation_history.forEach((turn, idx) => {
                restoredTranscripts.push({
                  id: `hist-ai-${turn.question_id}`,
                  speaker: 'AI Interviewer',
                  text: turn.question_text,
                  timestamp: `0${Math.floor((idx * 60) / 60)}:00`,
                })
                if (turn.candidate_answer) {
                  restoredTranscripts.push({
                    id: `hist-cand-${turn.question_id}`,
                    speaker: 'Candidate',
                    text: turn.candidate_answer,
                    timestamp: `0${Math.floor((idx * 60 + turn.duration_seconds) / 60)}:${String(turn.duration_seconds % 60).padStart(2, '0')}`,
                  })
                }
              })
              if (curRes.data.question) {
                restoredTranscripts.push({
                  id: `hist-cur-${curRes.data.question.id}`,
                  speaker: 'AI Interviewer',
                  text: curRes.data.interviewer_utterance || curRes.data.question.question_text,
                  timestamp: 'Current',
                })
              }
              setLiveTranscripts(restoredTranscripts)
            }

            if (curRes.data.interview_completed) {
              setShowReportModal(true)
            }
          }
        }
      } catch {
        // Fallback to offline/mock studio state smoothly
      }
    }

    loadInterviewState()
  }, [activeSession?.id, activeSession?.status])

  // Session clock & speaking telemetry timer
  useEffect(() => {
    let timer: number | undefined
    if (sessionStatus === 'in_progress' && isRecording && !isPaused) {
      timer = window.setInterval(() => {
        setSecondsElapsed((prev) => prev + 1)
        setQuestionTimer((prev) => prev + 1)
        if (Math.random() > 0.7) {
          setSpeakingPaceWpm((prev) => Math.min(155, Math.max(125, prev + Math.floor(Math.random() * 5) - 2)))
        }
      }, 1000)
    }
    return () => {
      if (timer) clearInterval(timer)
    }
  }, [sessionStatus, isRecording, isPaused])

  const handleStartAnswer = async () => {
    setValidationError(null)
    setIsRecording(true)
    setIsPaused(false)
    setAiState('listening')

    // 1. Initialize Speech Recognition if supported
    const win = window as unknown as WindowWithSpeech
    const SpeechRecognitionClass = win.SpeechRecognition || win.webkitSpeechRecognition
    if (SpeechRecognitionClass) {
      try {
        const recognition: SpeechRecognitionInstance = new SpeechRecognitionClass()
        recognition.continuous = true
        recognition.interimResults = true
        recognition.lang = 'en-US'

        recognition.onresult = (event: SpeechRecognitionEvent) => {
          let accumulated = ''
          for (let i = 0; i < event.results.length; i++) {
            accumulated += event.results[i][0].transcript + ' '
          }
          const text = accumulated.trim()
          if (text) {
            setCandidateTextAnswer(text)
            setRawVoiceTranscript(text)
          }
        }

        recognition.onerror = (err) => {
          if (err?.error === 'not-allowed') {
            setMicStatus('permission_denied')
          } else if (err?.error === 'no-speech') {
            // keep listening
          } else {
            setMicStatus('error')
          }
        }

        recognition.start()
        recognitionRef.current = recognition
        setMicStatus('available')
      } catch {
        setMicStatus('error')
      }
    } else {
      setMicStatus('unsupported')
    }

    // 2. Request microphone stream for waveform
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      navigator.mediaDevices
        .getUserMedia({ audio: true })
        .then((stream) => {
          mediaStreamRef.current = stream
          setMicStatus('available')
          if (typeof MediaRecorder !== 'undefined') {
            try {
              const recorder = new MediaRecorder(stream)
              recorder.start()
              mediaRecorderRef.current = recorder
            } catch {
              // Ignore recorder errors
            }
          }
        })
        .catch((err) => {
          if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
            setMicStatus('permission_denied')
          } else {
            setMicStatus('error')
          }
        })
    }

    // 3. If session was CREATED, transition to IN_PROGRESS on backend
    if (activeSession?.id && !activeSession.id.startsWith('demo-')) {
      if (sessionStatus === 'created') {
        try {
          const res = await startInterview(activeSession.id)
          if (res.success && res.data) {
            setSessionStatus('in_progress')
            setCurrentQuestion(res.data.current_question)
            setQuestionNumber(res.data.question_number)
          }
        } catch {
          setSessionStatus('in_progress')
        }
      }
    } else {
      setSessionStatus('in_progress')
    }
  }

  const handlePauseAnswer = () => {
    setIsPaused(!isPaused)
    setAiState(isPaused ? 'listening' : 'idle')
    if (!isPaused) {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop()
        } catch {
          // Ignore
        }
      }
    }
  }

  const handleRepeatQuestion = () => {
    const textToRepeat = interviewerUtterance || currentQuestion.question_text
    setLiveAnnouncement(`Repeating prompt: ${textToRepeat}`)
    showToast({
      title: isFollowUp ? 'Follow-Up Repeated' : 'Question Repeated',
      message: textToRepeat.length > 80 ? `${textToRepeat.slice(0, 80)}...` : textToRepeat,
      type: 'info',
    })
  }

  const handleSubmitAnswer = async () => {
    if (isSubmitting) return
    const trimmed = candidateTextAnswer.trim()
    if (!trimmed) {
      setValidationError('Please provide or dictate your answer before submitting.')
      showToast({
        title: 'Answer Required',
        message: 'Please provide an answer or dictate your response before submitting.',
        type: 'warning',
      })
      return
    }

    setValidationError(null)
    setIsRecording(false)
    stopAudioStreams()
    setAiState('analyzing')
    setInterviewerState('PROCESSING')
    setIsSubmitting(true)
    setTransitionStatus('Evaluating response depth and architectural trade-offs...')

    const submittedText = trimmed
    const timeString = `${Math.floor(secondsElapsed / 60)
      .toString()
      .padStart(2, '0')}:${(secondsElapsed % 60).toString().padStart(2, '0')}`

    setLiveTranscripts((prev) => [
      ...prev,
      {
        id: `t-${Date.now()}`,
        speaker: 'Candidate',
        text: submittedText,
        timestamp: timeString,
      },
    ])

    // Backend Submission
    if (activeSession?.id && !activeSession.id.startsWith('demo-') && currentQuestion?.id) {
      try {
        const res = await submitAnswer(activeSession.id, currentQuestion.id, {
          candidate_answer: submittedText,
          audio_transcript: rawVoiceTranscript.trim() || null,
          duration_seconds: questionTimer || 45,
        })

        if (res.success && res.data) {
          if (res.data.interview_completed) {
            setSessionStatus('completed')
            setInterviewerState('COMPLETING')
            setCompletedQuestions(res.data.completed_questions)
            setTransitionStatus('Interview complete! Preparing comprehensive diagnostic report...')
            if (res.data.interviewer_utterance) {
              setInterviewerUtterance(res.data.interviewer_utterance)
            }
            showToast({
              title: 'Interview Complete',
              message: 'All questions completed. Generating diagnostic report...',
              type: 'success',
            })
            setTimeout(() => {
              setAiState('idle')
              setIsSubmitting(false)
              setTransitionStatus(null)
              setShowReportModal(true)
            }, 900)
            return
          } else if (res.data.next_question) {
            const nextQ = res.data.next_question
            setCurrentQuestion(nextQ)
            setQuestionNumber(res.data.question_number)
            setCompletedQuestions(res.data.completed_questions)
            if (res.data.adaptation_reason) setAdaptationReason(res.data.adaptation_reason)
            if (res.data.target_competency) setTargetCompetency(res.data.target_competency)
            if (res.data.adapted_difficulty) setAdaptedDifficulty(res.data.adapted_difficulty)

            const isFu = Boolean(res.data.is_follow_up)
            setIsFollowUp(isFu)
            setFollowUpDepthType(res.data.follow_up_depth_type || null)
            setTopicTransition(res.data.topic_transition || null)

            const spokenText = res.data.interviewer_utterance || nextQ.question_text
            setInterviewerUtterance(spokenText)
            setInterviewerState(isFu ? 'FOLLOW_UP' : res.data.topic_transition ? 'TRANSITIONING' : 'ASKING')
            setTransitionStatus(isFu ? 'Contextual Follow-Up Probe' : `Moving to Question ${res.data.question_number}...`)

            setCandidateTextAnswer('')
            setRawVoiceTranscript('')
            setQuestionTimer(0)

            setLiveTranscripts((prev) => [
              ...prev,
              {
                id: `t-${Date.now() + 1}`,
                speaker: 'AI Interviewer',
                text: spokenText,
                timestamp: timeString,
              },
            ])

            setTimeout(() => {
              setAiState('idle')
              setIsSubmitting(false)
              setTransitionStatus(null)
            }, 600)
            return
          }
        }
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : 'Failed to submit answer.'
        setValidationError(msg)
        setIsSubmitting(false)
        setTransitionStatus(null)
        setAiState('idle')
        setInterviewerState('ERROR_RECOVERY')
        showToast({
          title: 'Submission Error',
          message: msg,
          type: 'error',
        })
        return
      }
    }

    // Demo Mode / Offline Fallback Progression
    const isNextFollowUp = questionNumber === 1
    setTransitionStatus('Calibrating next challenge in simulation...')
    setTimeout(() => {
      setAiState('idle')
      setIsSubmitting(false)
      setTransitionStatus(null)
      if (questionNumber < totalQuestions) {
        setQuestionNumber((prev) => prev + 1)
        setCompletedQuestions((prev) => prev + 1)
        setIsFollowUp(isNextFollowUp)
        if (isNextFollowUp) {
          setFollowUpDepthType('scalability')
          setInterviewerState('FOLLOW_UP')
          const demoFollowUp =
            'You mentioned a Redis Cluster for rate limiting. How would you approach read scaling, replication lag, and node failover under a sudden 10x traffic spike?'
          setInterviewerUtterance(demoFollowUp)
          setLiveTranscripts((prev) => [
            ...prev,
            {
              id: `t-${Date.now() + 1}`,
              speaker: 'AI Interviewer',
              text: demoFollowUp,
              timestamp: timeString,
            },
          ])
        } else {
          setIsFollowUp(false)
          setTopicTransition('Let us shift from technical architecture to how you lead and communicate technical decisions.')
          setInterviewerState('TRANSITIONING')
          const demoTransition =
            'Let us shift from technical architecture to how you lead and communicate technical decisions.'
          setInterviewerUtterance(demoTransition)
        }
        setCandidateTextAnswer('')
        setRawVoiceTranscript('')
        setQuestionTimer(0)
      } else {
        setSessionStatus('completed')
        setInterviewerState('COMPLETING')
        setCompletedQuestions(totalQuestions)
        setShowReportModal(true)
      }
    }, 800)
  }

  const handleEndInterview = async () => {
    setIsRecording(false)
    stopAudioStreams()
    setAiState('idle')

    if (activeSession?.id && !activeSession.id.startsWith('demo-')) {
      try {
        await cancelInterview(activeSession.id)
      } catch {
        // Ignore
      }
    }

    setSessionStatus('completed')
    setShowReportModal(true)
  }

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60)
    const s = sec % 60
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
  }

  const guidance = getAnswerGuidance(currentQuestion)
  const formattedAdaptation = formatAdaptationReason(adaptationReason)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
      {/* Screen Reader Accessibility Live Region */}
      <div aria-live="polite" aria-atomic="true" className="sr-only">
        {liveAnnouncement}
      </div>

      {/* Studio Header Bar */}
      <Card padding="sm">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', padding: '0 4px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <Badge
              variant={
                aiState === 'listening'
                  ? 'cyan'
                  : aiState === 'speaking'
                  ? 'purple'
                  : aiState === 'analyzing'
                  ? 'warning'
                  : 'primary'
              }
              dot
            >
              {aiState === 'listening'
                ? 'AI LISTENING'
                : aiState === 'speaking'
                ? 'AI SPEAKING'
                : aiState === 'analyzing'
                ? 'AI ANALYZING'
                : 'SIMULATION ACTIVE'}
            </Badge>
            <span style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              {activeSession?.title || 'Senior Distributed Systems Architect'}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            {/* Audio Capability Status Pill */}
            {micStatus === 'permission_denied' && (
              <Badge variant="warning" size="sm">
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                  <MicOff size={12} /> Typed Answers Active
                </span>
              </Badge>
            )}

            {micStatus === 'unsupported' && (
              <Badge variant="info" size="sm">
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                  <Keyboard size={12} /> Typed Input Mode
                </span>
              </Badge>
            )}

            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                backgroundColor: 'var(--bg-surface-elevated)',
                padding: '3px 10px',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-default)',
              }}
            >
              <Clock size={15} style={{ color: 'var(--color-warning)' }} />
              <span className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, fontSize: '0.95rem' }}>
                {formatTimer(secondsElapsed)}
              </span>
            </div>

            <Button
              variant="danger"
              size="sm"
              onClick={() => setShowExitConfirmModal(true)}
              leftIcon={<StopCircle size={14} />}
              aria-label="End Interview Early"
            >
              End Interview
            </Button>
          </div>
        </div>
      </Card>

      {/* 3-Panel Flagship AI Interview Room */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 290px), 1fr))',
          gap: 'var(--space-5)',
          alignItems: 'stretch',
        }}
      >
        {/* LEFT: Question Intelligence & Dynamic Guidance */}
        <Card
          title={isFollowUp ? `Follow-Up on Question ${Math.max(1, questionNumber - 1)}` : `Question ${questionNumber} of ${totalQuestions}`}
          subtitle={`Topic: ${currentQuestion.topic || 'Distributed Systems & Scalability'}`}
          action={
            <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'wrap' }}>
              {isFollowUp && (
                <Badge variant="purple" dot>
                  FOLLOW-UP PROBE
                </Badge>
              )}
              {targetCompetency && (
                <Badge variant="cyan">
                  {targetCompetency}
                </Badge>
              )}
              <Badge
                variant={
                  (adaptedDifficulty || currentQuestion.difficulty)?.toLowerCase() === 'easy'
                    ? 'success'
                    : (adaptedDifficulty || currentQuestion.difficulty)?.toLowerCase() === 'medium'
                    ? 'warning'
                    : 'danger'
                }
              >
                {`${((adaptedDifficulty || currentQuestion.difficulty) || 'HARD').toUpperCase()} Difficulty`}
              </Badge>
            </div>
          }
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)', height: '100%', justifyContent: 'space-between' }}>
            <div>
              {/* Candidate-Friendly Adaptive Progression Note */}
              {formattedAdaptation && (
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '0.74rem',
                    color: 'var(--ai-cyan)',
                    backgroundColor: 'rgba(6, 182, 212, 0.08)',
                    border: '1px solid rgba(6, 182, 212, 0.22)',
                    padding: '6px 10px',
                    borderRadius: 'var(--radius-sm)',
                    marginBottom: 'var(--space-3)',
                  }}
                >
                  <Sparkles size={14} style={{ flexShrink: 0 }} />
                  <span>{formattedAdaptation}</span>
                </div>
              )}

              {/* Main Question Text */}
              <p style={{ fontSize: '1rem', color: 'var(--text-primary)', fontWeight: 500, lineHeight: 1.6 }}>
                "{currentQuestion.question_text}"
              </p>

              {/* Key Focus & Context Notes */}
              {currentQuestion.context_notes && (
                <div
                  style={{
                    backgroundColor: 'var(--bg-surface-elevated)',
                    padding: 'var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--border-default)',
                    marginTop: 'var(--space-3)',
                  }}
                >
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>
                    Key Focus & Architectural Guidance
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                    {currentQuestion.context_notes}
                  </div>
                </div>
              )}

              {/* Dynamic Category-Aware Answer Guidance */}
              <div
                style={{
                  backgroundColor: 'var(--primary-muted)',
                  border: '1px solid rgba(91, 91, 247, 0.2)',
                  padding: '10px 12px',
                  borderRadius: 'var(--radius-md)',
                  marginTop: 'var(--space-3)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase' }}>
                    {guidance.title}
                  </div>
                  <Badge variant="purple" size="sm">{guidance.categoryLabel}</Badge>
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-primary)', marginTop: '2px', lineHeight: 1.4 }}>
                  {guidance.timeline}
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-muted)', borderTop: '1px solid var(--border-subtle)', paddingTop: '8px' }}>
              <span>Progress: {completedQuestions}/{totalQuestions} Completed</span>
              <span>Senior Engineering Rubric</span>
            </div>
          </div>
        </Card>

        {/* CENTER: Flagship Orbital AI Interviewer Core & Answer Studio */}
        <Card
          title="Conversational AI Interviewer"
          subtitle="Principal Technical Interviewer • Conversational Flow"
          action={
            <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
              <Badge variant={interviewerState === 'FOLLOW_UP' ? 'purple' : interviewerState === 'TRANSITIONING' ? 'cyan' : interviewerState === 'COMPLETING' ? 'success' : 'primary'}>
                {interviewerState === 'FOLLOW_UP' ? 'FOLLOW-UP PROBE' : interviewerState === 'TRANSITIONING' ? 'TRANSITION' : interviewerState === 'LISTENING' ? 'LISTENING' : interviewerState === 'PROCESSING' ? 'EVALUATING' : interviewerState === 'COMPLETING' ? 'COMPLETED' : 'CONVERSATIONAL'}
              </Badge>
              <Badge variant={micStatus === 'permission_denied' ? 'warning' : 'purple'}>
                {micStatus === 'permission_denied' ? 'Manual Text' : 'Neural Voice'}
              </Badge>
            </div>
          }
        >
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-4)', padding: 'var(--space-2) 0' }}>
            {/* Multi-Ring Orbital AI Core */}
            <div
              className={`ai-core-container ${
                aiState === 'listening'
                  ? 'ai-core-listening'
                  : aiState === 'speaking'
                  ? 'ai-core-speaking'
                  : aiState === 'analyzing'
                  ? 'ai-core-analyzing'
                  : 'ai-core-idle'
              }`}
            >
              <div className="ai-orbital-ring-1" />
              <div className="ai-orbital-ring-2" />
              <div className="ai-core-sphere">
                <Sparkles size={36} />
              </div>
            </div>

            {/* AI Status & Transition Banner */}
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '0.76rem',
                fontWeight: 600,
                color: 'var(--text-primary)',
              }}
            >
              <span>AI INTERVIEWER</span>
              <span style={{ color: 'var(--text-muted)' }}>•</span>
              <span style={{ color: 'var(--primary)' }}>Conversational Strategy</span>
              <span style={{ color: 'var(--text-muted)' }}>•</span>
              <span style={{ color: aiState === 'listening' ? 'var(--ai-cyan)' : aiState === 'analyzing' ? 'var(--color-warning)' : 'var(--color-success)' }}>
                ● {aiState === 'listening' ? 'Listening' : aiState === 'analyzing' ? 'Analyzing' : 'Ready'}
              </span>
            </div>

            {/* Transition State Message */}
            {transitionStatus && (
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--primary)',
                  backgroundColor: 'var(--primary-muted)',
                  padding: '4px 12px',
                  borderRadius: 'var(--radius-full)',
                  border: '1px solid rgba(91, 91, 247, 0.25)',
                  textAlign: 'center',
                  animation: 'fadeIn 150ms ease-out',
                }}
              >
                {transitionStatus}
              </div>
            )}

            {/* Conversational Spoken Utterance Box */}
            <div
              style={{
                width: '100%',
                backgroundColor: isFollowUp ? 'rgba(147, 51, 234, 0.08)' : 'var(--bg-surface-elevated)',
                border: isFollowUp ? '1px solid rgba(147, 51, 234, 0.28)' : '1px solid var(--border-default)',
                borderRadius: 'var(--radius-md)',
                padding: 'var(--space-3) var(--space-4)',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
                textAlign: 'left',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Sparkles size={14} style={{ color: isFollowUp ? 'var(--color-purple)' : 'var(--primary)' }} />
                  <span style={{ fontSize: '0.74rem', fontWeight: 700, textTransform: 'uppercase', color: isFollowUp ? 'var(--color-purple)' : 'var(--primary)' }}>
                    {isFollowUp ? 'Interviewer Follow-Up Probe' : 'Interviewer Spoken Prompt'}
                  </span>
                </div>
                {followUpDepthType && isFollowUp && (
                  <Badge variant="purple" size="sm">
                    {followUpDepthType.replace('_', ' ').toUpperCase()}
                  </Badge>
                )}
                {topicTransition && !isFollowUp && (
                  <Badge variant="cyan" size="sm">
                    TOPIC TRANSITION
                  </Badge>
                )}
              </div>

              <p style={{ fontSize: '0.88rem', color: 'var(--text-primary)', margin: 0, lineHeight: 1.5, fontWeight: 500 }}>
                "{interviewerUtterance || currentQuestion.question_text}"
              </p>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '2px' }}>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleRepeatQuestion}
                  leftIcon={<RotateCcw size={12} />}
                  aria-label="Repeat current prompt"
                >
                  Repeat Question
                </Button>
              </div>
            </div>

            {/* Multi-Frequency Audio Waveform */}
            <div style={{ width: '100%' }}>
              <AudioWaveform isRecording={isRecording && !isPaused} />
            </div>

            {/* Microphone Permission / Status Subtle Feedback Banner */}
            {micStatus === 'permission_denied' && (
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--warning-text)',
                  backgroundColor: 'var(--warning-bg)',
                  border: '1px solid var(--warning-border)',
                  borderRadius: 'var(--radius-md)',
                  padding: '6px 12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  width: '100%',
                }}
              >
                <MicOff size={14} style={{ flexShrink: 0 }} />
                <span>Microphone access is unavailable. You can continue with typed answers below.</span>
              </div>
            )}

            {micStatus === 'unsupported' && (
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--info-text)',
                  backgroundColor: 'var(--info-bg)',
                  border: '1px solid var(--info-border)',
                  borderRadius: 'var(--radius-md)',
                  padding: '6px 12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  width: '100%',
                }}
              >
                <Keyboard size={14} style={{ flexShrink: 0 }} />
                <span>Voice recognition isn't supported in this browser. Typed answers are fully enabled.</span>
              </div>
            )}

            {/* Candidate Answer Textarea (Phase 11 Dedicated Text Interview Surface) */}
            <div style={{ width: '100%', padding: '0 4px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px', flexWrap: 'wrap', gap: '4px' }}>
                <label
                  htmlFor="candidate-answer-input"
                  style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}
                >
                  Candidate Answer & Architecture Notes
                </label>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <span>
                    {candidateTextAnswer.trim() ? candidateTextAnswer.trim().split(/\s+/).length : 0} words • {candidateTextAnswer.length} chars
                  </span>
                  <span style={{ opacity: 0.7 }}>• Ctrl+Enter to submit</span>
                </div>
              </div>
              <textarea
                id="candidate-answer-input"
                className="input-field"
                aria-label="Candidate answer and talking points"
                disabled={isSubmitting || isPaused}
                placeholder={
                  isPaused
                    ? 'Interview session paused. Click Resume below to continue.'
                    : isRecording
                    ? 'Speak your response or refine your architectural points here...'
                    : 'Type your structured architectural response here... (Press Ctrl+Enter to submit)'
                }
                value={candidateTextAnswer}
                onChange={(e) => setCandidateTextAnswer(e.target.value)}
                onKeyDown={(e) => {
                  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                    e.preventDefault()
                    if (!isSubmitting && !isPaused && candidateTextAnswer.trim().length > 0) {
                      handleSubmitAnswer()
                    }
                  }
                }}
                style={{
                  width: '100%',
                  minHeight: '110px',
                  fontSize: '0.84rem',
                  padding: '10px 12px',
                  resize: 'vertical',
                  lineHeight: 1.5,
                  opacity: isPaused ? 0.6 : 1,
                }}
              />
            </div>

            {/* Paused Session Notice */}
            {isPaused && (
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--warning-text)',
                  backgroundColor: 'var(--warning-bg)',
                  border: '1px solid var(--warning-border)',
                  borderRadius: 'var(--radius-md)',
                  padding: '6px 12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  width: '100%',
                }}
              >
                <Pause size={14} style={{ flexShrink: 0 }} />
                <span>Interview paused. Timer halted. Click Resume to continue answering.</span>
              </div>
            )}

            {/* Submitting Progress Indicator */}
            {isSubmitting && (
              <div
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--primary)',
                  backgroundColor: 'var(--primary-muted)',
                  border: '1px solid rgba(91, 91, 247, 0.25)',
                  borderRadius: 'var(--radius-md)',
                  padding: '6px 12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  width: '100%',
                }}
              >
                <Sparkles size={14} style={{ flexShrink: 0 }} />
                <span>Evaluating response depth and architectural trade-offs...</span>
              </div>
            )}

            {validationError && (
              <div
                style={{
                  fontSize: '0.76rem',
                  color: 'var(--danger-text)',
                  backgroundColor: 'var(--danger-bg)',
                  padding: '4px 10px',
                  borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--danger-border)',
                  textAlign: 'center',
                  width: '100%',
                }}
              >
                {validationError}
              </div>
            )}

            {/* Bottom Controls */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap', justifyContent: 'center' }}>
              <Button
                variant="primary"
                onClick={handleSubmitAnswer}
                disabled={isSubmitting || isPaused || candidateTextAnswer.trim().length === 0}
                leftIcon={<Send size={14} />}
                aria-label="Submit answer"
              >
                {isSubmitting
                  ? 'Submitting...'
                  : questionNumber === totalQuestions
                  ? 'Submit Final Answer'
                  : 'Submit Answer'}
              </Button>

              <Button
                variant="secondary"
                onClick={handlePauseAnswer}
                leftIcon={isPaused ? <Play size={14} /> : <Pause size={14} />}
                aria-label={isPaused ? 'Resume interview' : 'Pause interview'}
              >
                {isPaused ? 'Resume' : 'Pause'}
              </Button>

              <Button
                variant="ghost"
                onClick={handleRepeatQuestion}
                leftIcon={<RotateCcw size={14} />}
                aria-label="Repeat active prompt"
              >
                Repeat Question
              </Button>

              {micStatus !== 'unsupported' && micStatus !== 'permission_denied' && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={isRecording ? () => { setIsRecording(false); stopAudioStreams(); } : handleStartAnswer}
                  leftIcon={<Mic size={14} />}
                  aria-label={isRecording ? 'Stop voice recording' : 'Dictate answer with voice'}
                >
                  {isRecording ? 'Stop Voice' : 'Voice Dictation'}
                </Button>
              )}
            </div>
          </div>
        </Card>

        {/* RIGHT: Live Interview Telemetry Suite & Live Transcripts */}
        <Card title="Live Interview Telemetry" subtitle="Voice, Delivery & AI Signal Metrics">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', height: '100%', justifyContent: 'space-between' }}>
            {/* 3 Structured Telemetry Pillars */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '6px' }}>
              {/* VOICE Pillar */}
              <div className="telemetry-pillar">
                <div className="telemetry-pillar-header">Voice</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Pace: <b style={{ color: 'var(--text-primary)' }}>{speakingPaceWpm} WPM</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Stability: <b style={{ color: 'var(--success-text)' }}>92%</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Fillers: <b style={{ color: 'var(--success-text)' }}>2 det.</b></div>
              </div>

              {/* DELIVERY Pillar */}
              <div className="telemetry-pillar">
                <div className="telemetry-pillar-header">Delivery</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Confidence: <b style={{ color: 'var(--primary)' }}>84%</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Clarity: <b style={{ color: 'var(--primary)' }}>78%</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Energy: <b style={{ color: 'var(--success-text)' }}>High</b></div>
              </div>

              {/* AI SIGNAL Pillar */}
              <div className="telemetry-pillar">
                <div className="telemetry-pillar-header">AI Signal</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Depth: <b style={{ color: 'var(--success-text)' }}>88%</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Structure: <b style={{ color: 'var(--primary)' }}>82%</b></div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Relevance: <b style={{ color: 'var(--success-text)' }}>94%</b></div>
              </div>
            </div>

            {/* Live Streaming Transcript */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '180px', overflowY: 'auto' }}>
              {liveTranscripts.map((t) => (
                <div
                  key={t.id}
                  className={`transcript-bubble ${
                    t.speaker === 'AI Interviewer' ? 'transcript-bubble-ai' : 'transcript-bubble-candidate'
                  }`}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', fontWeight: 600, marginBottom: '2px', color: 'var(--text-muted)' }}>
                    <span>{t.speaker}</span>
                    <span className="tabular-nums">{t.timestamp}</span>
                  </div>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-primary)', margin: 0 }}>{t.text}</p>
                </div>
              ))}
            </div>

            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textAlign: 'center' }}>
              ✓ Telemetry streaming in real-time to Neural Diagnostic Engine
            </div>
          </div>
        </Card>
      </div>

      {/* ============================================================
          SAFE ACCIDENTAL INTERVIEW EXIT CONFIRMATION MODAL (Phase 6.1 baseline)
          ============================================================ */}
      <Modal
        isOpen={showExitConfirmModal}
        onClose={() => setShowExitConfirmModal(false)}
        title="End this interview?"
        description="Are you sure you want to finish this session early? Your completed answers will be saved, but unanswered questions won't be evaluated."
        maxWidth="480px"
        footer={
          <div style={{ display: 'flex', gap: '8px', width: '100%', justifyContent: 'flex-end', flexWrap: 'wrap' }}>
            <Button variant="secondary" onClick={() => setShowExitConfirmModal(false)}>
              Continue Interview
            </Button>
            <Button
              variant="danger"
              onClick={() => {
                setShowExitConfirmModal(false)
                handleEndInterview()
              }}
              leftIcon={<StopCircle size={14} />}
            >
              End Interview
            </Button>
          </div>
        }
      >
        <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          Ending now will conclude your live recording and generate a performance diagnostic report based on your answered questions ({completedQuestions} of {totalQuestions} completed).
        </div>
      </Modal>

      {/* ============================================================
          POST-INTERVIEW DIAGNOSTIC REPORT MODAL
          ============================================================ */}
      <Modal
        isOpen={showReportModal}
        onClose={() => setShowReportModal(false)}
        title="Comprehensive Interview Diagnostic Report"
        description="Detailed multi-dimensional AI scoring and actionable practice roadmap"
        maxWidth="860px"
        footer={
          <div style={{ display: 'flex', gap: '8px', width: '100%', justifyContent: 'flex-end', flexWrap: 'wrap' }}>
            <Button variant="secondary" onClick={() => setShowReportModal(false)}>
              Close Modal
            </Button>
            {onNavigate && (
              <Button
                variant="secondary"
                onClick={() => {
                  setShowReportModal(false)
                  onNavigate('diagnostic-report')
                }}
                leftIcon={<Sparkles size={14} />}
              >
                Open Full Report View
              </Button>
            )}
            <Button
              variant="primary"
              onClick={() => {
                setShowReportModal(false)
                if (onNavigate) onNavigate('practice')
              }}
              leftIcon={<Target size={14} />}
            >
              Start Recommended Practice
            </Button>
          </div>
        }
      >
        <DiagnosticReportView
          interviewId={activeSession?.id}
          initialReport={liveReport}
          initialRecommendations={liveRecommendations}
          isDemoMode={!activeSession?.id || activeSession.id.startsWith('demo-')}
          isModal={true}
          onClose={() => setShowReportModal(false)}
          onNavigate={onNavigate}
        />
      </Modal>
    </div>
  )
}
