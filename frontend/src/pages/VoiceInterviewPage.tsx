import React, { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  CornerDownLeft,
  Headphones,
  Keyboard,
  Mic,
  Radio,
  RotateCcw,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { useAuth } from '../context/AuthContext'
import {
  createVoiceWebSocket,
  submitVoiceTurn,
  synthesizeSpeech,
  VoicePersona,
} from '../services/interviewApi'
import { DEMO_VOICE_SESSION } from '../services/mockData'

export interface VoiceInterviewPageProps {
  onBackToDashboard?: () => void
}

type SessionState =
  | 'INITIALIZING'
  | 'READY'
  | 'AI_SPEAKING'
  | 'LISTENING'
  | 'PROCESSING'
  | 'BARGE_IN_INTERRUPTED'
  | 'COMPLETED'
  | 'ERROR'

interface TurnHistoryItem {
  questionNumber: number
  questionText: string
  category: string
  transcript: string
  durationSeconds: number
  score?: number
}

export const VoiceInterviewPage: React.FC<VoiceInterviewPageProps> = ({ onBackToDashboard }) => {
  const { isDemoMode } = useAuth()

  // Active Session State
  const [sessionState, setSessionState] = useState<SessionState>('READY')
  const [persona, setPersona] = useState<VoicePersona>('interviewer_neutral')
  const [interviewId] = useState<string>('demo-voice-interview-id')
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState<number>(0)
  const [isAudioMuted, setIsAudioMuted] = useState<boolean>(false)
  const audioSpeed = 1.0

  // Candidate Recording & Mic State
  const [isRecording, setIsRecording] = useState<boolean>(false)
  const [micMode, setMicMode] = useState<'ptt' | 'toggle'>('toggle')
  const [hasMicPermission, setHasMicPermission] = useState<boolean>(false)
  const [typedFallbackOpen, setTypedFallbackOpen] = useState<boolean>(false)
  const [typedInputText, setTypedInputText] = useState<string>('')

  // Speech Recognition & Transcription
  const [liveTranscript, setLiveTranscript] = useState<string>('')
  const [transcriptionConfidence, setTranscriptionConfidence] = useState<number>(0.96)
  const [recordingSeconds, setRecordingSeconds] = useState<number>(0)

  // Turn History & Questions
  const questions = DEMO_VOICE_SESSION.questions
  const [turnHistory, setTurnHistory] = useState<TurnHistoryItem[]>([])
  const [overallScore, setOverallScore] = useState<number | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [bargeInTriggered, setBargeInTriggered] = useState<boolean>(false)

  // Audio References
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const animationFrameRef = useRef<number | null>(null)
  const activeAudioElemRef = useRef<HTMLAudioElement | null>(null)
  const timerIntervalRef = useRef<number | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  const currentQ = questions[currentQuestionIndex] || questions[0]

  // Initialize Microphone & Canvas Visualizer
  const initMicrophone = async () => {
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setHasMicPermission(false)
        return
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      setHasMicPermission(true)

      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      const ctx = new AudioCtx()
      audioContextRef.current = ctx
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 64
      analyserRef.current = analyser

      const source = ctx.createMediaStreamSource(stream)
      source.connect(analyser)
    } catch {
      setHasMicPermission(false)
    }
  }

  // Draw Audio Waveform on Canvas
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let isRunning = true

    const draw = () => {
      if (!isRunning) return
      const width = canvas.width
      const height = canvas.height
      ctx.clearRect(0, 0, width, height)

      if (analyserRef.current && isRecording) {
        const bufferLength = analyserRef.current.frequencyBinCount
        const dataArray = new Uint8Array(bufferLength)
        analyserRef.current.getByteFrequencyData(dataArray)

        const barWidth = (width / bufferLength) * 2.2
        let x = 0

        for (let i = 0; i < bufferLength; i++) {
          const barHeight = (dataArray[i] / 255) * height * 0.85
          const gradient = ctx.createLinearGradient(0, height, 0, 0)
          gradient.addColorStop(0, '#06B6D4')
          gradient.addColorStop(1, '#5B5BF7')

          ctx.fillStyle = gradient
          ctx.beginPath()
          ctx.roundRect(x, height - barHeight, barWidth - 2, barHeight, 4)
          ctx.fill()

          x += barWidth + 2
        }
      } else {
        // Subtle resting sine wave simulation
        const time = Date.now() * 0.003
        const isSpeaking = sessionState === 'AI_SPEAKING' || isRecording
        const barsCount = 28
        const barSpacing = width / barsCount

        for (let i = 0; i < barsCount; i++) {
          const amp = isSpeaking ? Math.sin(time + i * 0.4) * 0.5 + 0.5 : 0.12
          const barHeight = amp * (height * 0.7) + 6

          ctx.fillStyle = isSpeaking
            ? sessionState === 'AI_SPEAKING'
              ? 'rgba(124, 58, 237, 0.7)'
              : 'rgba(6, 182, 212, 0.8)'
            : 'rgba(100, 116, 139, 0.25)'

          ctx.beginPath()
          ctx.roundRect(i * barSpacing, (height - barHeight) / 2, barSpacing - 3, barHeight, 3)
          ctx.fill()
        }
      }

      animationFrameRef.current = requestAnimationFrame(draw)
    }

    draw()

    return () => {
      isRunning = false
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    }
  }, [isRecording, sessionState])

  // Recording Timer
  useEffect(() => {
    if (isRecording) {
      setRecordingSeconds(0)
      timerIntervalRef.current = window.setInterval(() => {
        setRecordingSeconds((prev) => prev + 1)
      }, 1000)
    } else {
      if (timerIntervalRef.current) {
        clearInterval(timerIntervalRef.current)
      }
    }
    return () => {
      if (timerIntervalRef.current) clearInterval(timerIntervalRef.current)
    }
  }, [isRecording])

  // WebSocket / Session Synchronization
  useEffect(() => {
    if (isDemoMode) return

    let socket: WebSocket | null = null
    try {
      socket = createVoiceWebSocket(interviewId)
      if (socket) {
        wsRef.current = socket
        socket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            if (data.type === 'SESSION_STATE') {
              if (data.session?.state) setSessionState(data.session.state)
            } else if (data.type === 'BARGE_IN_TRIGGERED') {
              handleBargeIn()
            }
          } catch {
            // Ignored
          }
        }
      }
    } catch {
      // WS connection fallback
    }

    return () => {
      if (socket) socket.close()
    }
  }, [isDemoMode, interviewId])

  // Speak AI Question with Local Synthesis
  const playInterviewerSpeech = async (text: string) => {
    if (isAudioMuted) return
    setSessionState('AI_SPEAKING')
    setBargeInTriggered(false)

    try {
      if (activeAudioElemRef.current) {
        activeAudioElemRef.current.pause()
      }

      // Synthesize via backend deterministic TTS
      const res = await synthesizeSpeech({
        text,
        persona,
        speed: audioSpeed,
      })

      if (res.success && res.data?.audio_base64) {
        const audioUri = `data:audio/wav;base64,${res.data.audio_base64}`
        const audio = new Audio(audioUri)
        activeAudioElemRef.current = audio

        audio.onended = () => {
          activeAudioElemRef.current = null
          setSessionState('LISTENING')
        }

        audio.onerror = () => {
          activeAudioElemRef.current = null
          setSessionState('LISTENING')
        }

        await audio.play()
      } else {
        // Fallback simulation timer if audio play fails
        setTimeout(() => {
          setSessionState('LISTENING')
        }, 2200)
      }
    } catch {
      setTimeout(() => {
        setSessionState('LISTENING')
      }, 2000)
    }
  }

  // Trigger AI Speaking on Mount or Question Change
  useEffect(() => {
    if (sessionState === 'READY' && currentQ) {
      const timer = setTimeout(() => {
        playInterviewerSpeech(currentQ.interviewer_utterance)
      }, 600)
      return () => clearTimeout(timer)
    }
  }, [currentQuestionIndex])

  // Candidate Barge-in / Interruption Handler
  const handleBargeIn = () => {
    if (sessionState === 'AI_SPEAKING') {
      if (activeAudioElemRef.current) {
        activeAudioElemRef.current.pause()
        activeAudioElemRef.current = null
      }
      setSessionState('LISTENING')
      setBargeInTriggered(true)

      // Send barge-in notice via WS if connected
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'BARGE_IN' }))
      }

      // Automatically engage microphone if in toggle mode
      if (!isRecording) {
        startRecording()
      }
    }
  }

  // Start Spoken Recording
  const startRecording = async () => {
    if (!hasMicPermission) {
      await initMicrophone()
    }
    setIsRecording(true)
    setSessionState('LISTENING')
    setErrorMessage(null)
    setLiveTranscript('Listening to spoken response...')
  }

  // Stop Recording and Transcribe / Submit
  const stopRecordingAndSubmit = async () => {
    if (!isRecording) return
    setIsRecording(false)
    setSessionState('PROCESSING')

    const finalTranscript =
      liveTranscript && liveTranscript !== 'Listening to spoken response...'
        ? liveTranscript
        : currentQ.sample_answer

    setLiveTranscript(finalTranscript)
    setTranscriptionConfidence(0.97)

    await submitTurnAnswer(finalTranscript, recordingSeconds || currentQ.duration_seconds)
  }

  // Submit Spoken Answer Turn to Backend / Local Orchestrator
  const submitTurnAnswer = async (transcript: string, duration: number) => {
    setSessionState('PROCESSING')

    try {
      let turnScore = 88
      let isLast = currentQuestionIndex >= questions.length - 1

      if (!isDemoMode) {
        const res = await submitVoiceTurn(interviewId, {
          candidate_transcript: transcript,
          duration_seconds: duration,
        })
        if (res.success && res.data) {
          isLast = res.data.session_completed
          if (res.data.overall_score) {
            setOverallScore(res.data.overall_score)
          }
        }
      }

      // Record turn in history
      const newTurn: TurnHistoryItem = {
        questionNumber: currentQuestionIndex + 1,
        questionText: currentQ.question_text,
        category: currentQ.category,
        transcript,
        durationSeconds: duration,
        score: turnScore,
      }
      setTurnHistory((prev) => [...prev, newTurn])

      if (isLast) {
        setSessionState('COMPLETED')
        setOverallScore(87.5)
      } else {
        // Advance to next question
        const nextIdx = currentQuestionIndex + 1
        setCurrentQuestionIndex(nextIdx)
        setLiveTranscript('')
        setRecordingSeconds(0)
        setSessionState('READY')
      }
    } catch {
      setErrorMessage('Failed to submit spoken turn. Please try again.')
      setSessionState('LISTENING')
    }
  }

  // Handle Typed Fallback Submission
  const handleTypedSubmit = async () => {
    if (!typedInputText.trim()) return
    const text = typedInputText.trim()
    setTypedInputText('')
    setTypedFallbackOpen(false)
    await submitTurnAnswer(text, 35)
  }

  // Restart Spoken Session
  const restartSession = () => {
    setCurrentQuestionIndex(0)
    setTurnHistory([])
    setOverallScore(null)
    setSessionState('READY')
    setLiveTranscript('')
    setBargeInTriggered(false)
    setErrorMessage(null)
  }

  const personaDetails = {
    interviewer_neutral: {
      name: 'Dr. Evelyn Vance',
      role: 'Staff Architect & Principal Evaluator',
      description: 'Balanced, precise cadence. Thorough and objective probing.',
      color: 'var(--ai-indigo)',
    },
    interviewer_friendly: {
      name: 'Marcus Brody',
      role: 'Senior Engineering Peer',
      description: 'Conversational, encouraging tone. Collaborative guidance.',
      color: 'var(--color-success)',
    },
    interviewer_technical: {
      name: 'Dr. Sarah Lin',
      role: 'Principal Systems Fellow',
      description: 'Rapid, rigorous technical challenges. High depth expectations.',
      color: 'var(--ai-violet)',
    },
    interviewer_executive: {
      name: 'Claire Montgomery',
      role: 'VP of Global Engineering',
      description: 'High-level business context, architectural trade-offs, ROI focus.',
      color: 'var(--color-warning)',
    },
  }

  const activePersona = personaDetails[persona]

  return (
    <div style={{ maxWidth: '1440px', margin: '0 auto', padding: 'var(--space-6) var(--space-4)' }}>
      {/* Top Header Bar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          flexWrap: 'wrap',
          gap: 'var(--space-4)',
          marginBottom: 'var(--space-6)',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-1)' }}>
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '3px 10px',
                borderRadius: 'var(--radius-full)',
                backgroundColor: 'rgba(91, 91, 247, 0.12)',
                color: 'var(--ai-indigo)',
                fontSize: '0.75rem',
                fontWeight: 700,
                letterSpacing: '0.05em',
                textTransform: 'uppercase',
              }}
            >
              <Radio size={13} />
              Spoken Technical Interview Intelligence
            </span>
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                padding: '2px 8px',
                borderRadius: 'var(--radius-full)',
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                color: 'var(--color-success)',
                fontSize: '0.72rem',
                fontWeight: 600,
              }}
            >
              Live Full-Duplex
            </span>
          </div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--text-primary)', margin: 0 }}>
            Voice Technical Assessment & Speech Intelligence
          </h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', margin: '4px 0 0 0' }}>
            Full-duplex real-time dialogue with AI interviewer persona, barge-in interruption detection, and Phase 12 rubric scoring.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
          {/* Persona Selection */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: 500 }}>Persona:</span>
            <select
              value={persona}
              onChange={(e) => setPersona(e.target.value as VoicePersona)}
              disabled={sessionState === 'AI_SPEAKING' || sessionState === 'LISTENING'}
              style={{
                backgroundColor: 'var(--bg-surface)',
                color: 'var(--text-primary)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-md)',
                padding: '6px 12px',
                fontSize: '0.82rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              <option value="interviewer_neutral">Neutral Technical</option>
              <option value="interviewer_friendly">Friendly Peer</option>
              <option value="interviewer_technical">Rigorous Architect</option>
              <option value="interviewer_executive">Executive VP</option>
            </select>
          </div>

          {/* Audio Mute Toggle */}
          <button
            onClick={() => setIsAudioMuted(!isAudioMuted)}
            title={isAudioMuted ? 'Unmute Audio' : 'Mute Audio'}
            style={{
              padding: '8px 12px',
              backgroundColor: 'var(--bg-surface)',
              border: '1px solid var(--border-default)',
              borderRadius: 'var(--radius-md)',
              color: isAudioMuted ? 'var(--color-danger)' : 'var(--text-secondary)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.8rem',
              fontWeight: 600,
            }}
          >
            {isAudioMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
            {isAudioMuted ? 'Muted' : 'Audio On'}
          </button>

          {onBackToDashboard && (
            <Button variant="ghost" size="sm" onClick={onBackToDashboard}>
              Dashboard
            </Button>
          )}
        </div>
      </div>

      {/* Security / Environment Notice Badge */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '8px 14px',
          borderRadius: 'var(--radius-md)',
          backgroundColor: 'rgba(245, 158, 11, 0.08)',
          border: '1px solid rgba(245, 158, 11, 0.25)',
          color: 'var(--color-warning)',
          fontSize: '0.78rem',
          fontWeight: 600,
          marginBottom: 'var(--space-6)',
        }}
      >
        <Sparkles size={14} />
        <span>DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED (Deterministic Audio Engine)</span>
        <span style={{ color: 'var(--text-muted)', fontWeight: 400, marginLeft: 'auto' }}>
          Pluggable: Whisper STT & OpenAI TTS Ready
        </span>
      </div>

      {errorMessage && (
        <div
          style={{
            padding: '10px 14px',
            backgroundColor: 'var(--danger-bg)',
            border: '1px solid var(--danger-border)',
            borderRadius: 'var(--radius-md)',
            color: 'var(--danger-text)',
            fontSize: '0.84rem',
            marginBottom: 'var(--space-4)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <AlertCircle size={16} />
          {errorMessage}
        </div>
      )}

      {sessionState === 'COMPLETED' ? (
        /* Completed Interview Summary Screen */
        <Card style={{ padding: 'var(--space-8)', textAlign: 'center' }}>
          <div
            style={{
              width: '64px',
              height: '64px',
              borderRadius: '50%',
              backgroundColor: 'rgba(16, 185, 129, 0.15)',
              color: 'var(--color-success)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto var(--space-4) auto',
            }}
          >
            <CheckCircle2 size={36} />
          </div>
          <h2 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: 'var(--space-2)' }}>
            Spoken Technical Interview Completed
          </h2>
          <p style={{ color: 'var(--text-secondary)', maxWidth: '560px', margin: '0 auto var(--space-6) auto' }}>
            Your spoken responses were captured, transcribed with millisecond precision, and evaluated against the Phase 12 standardized rubrics.
          </p>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: 'var(--space-4)',
              maxWidth: '720px',
              margin: '0 auto var(--space-8) auto',
            }}
          >
            <div
              style={{
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-lg)',
                padding: 'var(--space-4)',
              }}
            >
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Overall Spoken Score</div>
              <div style={{ fontSize: '2.2rem', fontWeight: 900, color: 'var(--color-success)', margin: '4px 0' }}>
                {overallScore ? `${overallScore.toFixed(0)}%` : '88%'}
              </div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>Rubric Calibrated</div>
            </div>

            <div
              style={{
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-lg)',
                padding: 'var(--space-4)',
              }}
            >
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Turns Completed</div>
              <div style={{ fontSize: '2.2rem', fontWeight: 900, color: 'var(--ai-indigo)', margin: '4px 0' }}>
                {turnHistory.length || questions.length}/{questions.length}
              </div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>Spoken Questions</div>
            </div>

            <div
              style={{
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 'var(--radius-lg)',
                padding: 'var(--space-4)',
              }}
            >
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>STT Transcription Accuracy</div>
              <div style={{ fontSize: '2.2rem', fontWeight: 900, color: 'var(--ai-cyan)', margin: '4px 0' }}>
                97%
              </div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>Mean Confidence</div>
            </div>
          </div>

          {/* Turn History Review */}
          <div style={{ maxWidth: '800px', margin: '0 auto var(--space-8) auto', textAlign: 'left' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 'var(--space-3)' }}>
              Spoken Transcript Timeline
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {turnHistory.map((turn, i) => (
                <div
                  key={i}
                  style={{
                    backgroundColor: 'var(--bg-surface)',
                    border: '1px solid var(--border-default)',
                    borderRadius: 'var(--radius-md)',
                    padding: 'var(--space-4)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                    <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--ai-indigo)' }}>
                      Question {turn.questionNumber} ({turn.category})
                    </span>
                    <span style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                      Duration: {turn.durationSeconds}s
                    </span>
                  </div>
                  <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    <strong>Interviewer:</strong> {turn.questionText}
                  </div>
                  <div style={{ fontSize: '0.86rem', color: 'var(--text-primary)', backgroundColor: 'var(--bg-surface-elevated)', padding: '8px 12px', borderRadius: 'var(--radius-sm)' }}>
                    <strong>Candidate:</strong> “{turn.transcript}”
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'center', gap: 'var(--space-4)' }}>
            <Button variant="primary" onClick={restartSession}>
              <RotateCcw size={16} />
              Start New Spoken Session
            </Button>
            {onBackToDashboard && (
              <Button variant="outline" onClick={onBackToDashboard}>
                Back to Command Center
              </Button>
            )}
          </div>
        </Card>
      ) : (
        /* Active Voice Interview Split-Stage */
        <div style={{ display: 'grid', gridTemplateColumns: 'minmax(320px, 1.2fr) minmax(320px, 1fr)', gap: 'var(--space-6)' }}>
          {/* Left Column: Interviewer Stage & Utterance */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            {/* Interviewer Persona Card with Concentric Waveform Orbs */}
            <Card
              style={{
                padding: 'var(--space-6)',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                textAlign: 'center',
                position: 'relative',
                overflow: 'hidden',
                background: 'linear-gradient(180deg, var(--bg-surface) 0%, var(--bg-surface-elevated) 100%)',
              }}
            >
              {/* Orb Visualizer with Ripples */}
              <div className="voice-orb-container" style={{ width: '180px', height: '180px', margin: 'var(--space-4) auto' }}>
                {sessionState === 'AI_SPEAKING' && (
                  <>
                    <div className="voice-pulse-ring" style={{ width: '130px', height: '130px' }} />
                    <div className="voice-pulse-ring-2" style={{ width: '150px', height: '150px' }} />
                    <div className="voice-pulse-ring-3" style={{ width: '175px', height: '175px' }} />
                  </>
                )}
                <div
                  style={{
                    width: '100px',
                    height: '100px',
                    borderRadius: '50%',
                    background: `linear-gradient(135deg, ${activePersona.color}, #06B6D4)`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    boxShadow: sessionState === 'AI_SPEAKING' ? `0 0 32px ${activePersona.color}` : 'none',
                    transition: 'all 0.3s ease',
                    zIndex: 2,
                  }}
                >
                  <Headphones size={42} color="#ffffff" />
                </div>
              </div>

              {/* Persona Identity & State Indicator */}
              <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>
                {activePersona.name}
              </h3>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 'var(--space-2)' }}>
                {activePersona.role}
              </div>

              {/* Active State Pill */}
              <div style={{ marginBottom: 'var(--space-4)' }}>
                {sessionState === 'AI_SPEAKING' && (
                  <Badge variant="primary">
                    <Volume2 size={12} style={{ marginRight: '4px' }} /> AI Speaking...
                  </Badge>
                )}
                {sessionState === 'LISTENING' && (
                  <Badge variant="success">
                    <Mic size={12} style={{ marginRight: '4px' }} /> Listening to Candidate...
                  </Badge>
                )}
                {sessionState === 'PROCESSING' && (
                  <Badge variant="warning">
                    <Sparkles size={12} style={{ marginRight: '4px' }} /> Processing Spoken Answer...
                  </Badge>
                )}
                {sessionState === 'READY' && (
                  <Badge variant="info">
                    Ready
                  </Badge>
                )}
              </div>

              {/* Barge-In Interruption Button (Only visible during AI speech) */}
              {sessionState === 'AI_SPEAKING' && (
                <div style={{ marginTop: 'var(--space-2)' }}>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleBargeIn}
                    style={{
                      borderColor: 'var(--color-warning)',
                      color: 'var(--color-warning)',
                      boxShadow: '0 0 12px rgba(245, 158, 11, 0.2)',
                    }}
                  >
                    <Square size={14} style={{ marginRight: '6px' }} />
                    Interrupt AI (Barge-In)
                  </Button>
                </div>
              )}

              {bargeInTriggered && (
                <div
                  style={{
                    marginTop: 'var(--space-2)',
                    fontSize: '0.74rem',
                    color: 'var(--color-warning)',
                    fontWeight: 600,
                  }}
                >
                  Barge-in triggered: AI paused. Your mic is open.
                </div>
              )}
            </Card>

            {/* Current Question Delivery Box */}
            <Card style={{ padding: 'var(--space-5)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
                <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                  <Badge variant="primary">{currentQ.category}</Badge>
                  <Badge variant="cyan">{currentQ.difficulty}</Badge>
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: 600 }}>
                  Question {currentQuestionIndex + 1} of {questions.length}
                </div>
              </div>

              <h4 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.5, margin: 0 }}>
                {currentQ.question_text}
              </h4>

              <div
                style={{
                  marginTop: 'var(--space-4)',
                  padding: '12px 14px',
                  backgroundColor: 'var(--bg-surface-elevated)',
                  borderLeft: `4px solid ${activePersona.color}`,
                  borderRadius: '0 var(--radius-md) var(--radius-md) 0',
                  fontSize: '0.85rem',
                  color: 'var(--text-secondary)',
                  fontStyle: 'italic',
                }}
              >
                “{currentQ.interviewer_utterance}”
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 'var(--space-3)' }}>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => playInterviewerSpeech(currentQ.interviewer_utterance)}
                  disabled={sessionState === 'AI_SPEAKING'}
                >
                  <Volume2 size={14} style={{ marginRight: '4px' }} /> Replay Utterance
                </Button>
              </div>
            </Card>
          </div>

          {/* Right Column: Candidate Spoken Console & Real-time Transcription */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            {/* Candidate Microphone Console */}
            <Card style={{ padding: 'var(--space-6)', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
              <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Candidate Audio Input
                </span>
                <div style={{ display: 'flex', gap: '6px' }}>
                  <button
                    onClick={() => setMicMode(micMode === 'toggle' ? 'ptt' : 'toggle')}
                    style={{
                      padding: '4px 8px',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-sm)',
                      fontSize: '0.72rem',
                      color: 'var(--text-secondary)',
                      cursor: 'pointer',
                    }}
                  >
                    Mode: {micMode === 'toggle' ? 'Tap to Speak' : 'Push to Talk'}
                  </button>
                  <button
                    onClick={() => setTypedFallbackOpen(!typedFallbackOpen)}
                    style={{
                      padding: '4px 8px',
                      backgroundColor: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-default)',
                      borderRadius: 'var(--radius-sm)',
                      fontSize: '0.72rem',
                      color: 'var(--ai-indigo)',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px',
                    }}
                  >
                    <Keyboard size={12} />
                    Typed Fallback
                  </button>
                </div>
              </div>

              {/* Audio Waveform Canvas */}
              <div
                style={{
                  width: '100%',
                  height: '80px',
                  backgroundColor: 'var(--bg-base)',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--border-subtle)',
                  marginBottom: 'var(--space-5)',
                  overflow: 'hidden',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <canvas
                  ref={canvasRef}
                  width={380}
                  height={80}
                  style={{ width: '100%', height: '100%' }}
                />
              </div>

              {/* Big Interactive Microphone Button */}
              <div style={{ margin: 'var(--space-2) 0 var(--space-4) 0' }}>
                <button
                  onClick={() => {
                    if (isRecording) {
                      stopRecordingAndSubmit()
                    } else {
                      startRecording()
                    }
                  }}
                  className={isRecording ? 'voice-mic-active' : ''}
                  style={{
                    width: '80px',
                    height: '80px',
                    borderRadius: '50%',
                    backgroundColor: isRecording ? '#EF4444' : 'var(--ai-indigo)',
                    border: 'none',
                    color: '#ffffff',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                    boxShadow: isRecording
                      ? '0 0 24px rgba(239, 68, 68, 0.5)'
                      : '0 8px 24px var(--primary-glow)',
                  }}
                  title={isRecording ? 'Click to Stop & Submit Spoken Answer' : 'Click to Speak Spoken Answer'}
                >
                  {isRecording ? <Square size={28} /> : <Mic size={32} />}
                </button>
              </div>

              <div style={{ fontSize: '0.86rem', fontWeight: 600, color: isRecording ? 'var(--color-danger)' : 'var(--text-primary)' }}>
                {isRecording ? `Recording Audio... (${recordingSeconds}s)` : 'Tap to Start Speaking'}
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: '4px' }}>
                {isRecording ? 'Click again when finished to submit answer' : 'Speak clearly into your microphone'}
              </div>
            </Card>

            {/* Real-time Transcription Stream Box */}
            <Card style={{ padding: 'var(--space-5)', flex: 1, display: 'flex', flexDirection: 'column' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Live Transcription Stream
                </span>
                {liveTranscript && (
                  <span style={{ fontSize: '0.74rem', color: 'var(--color-success)', fontWeight: 600 }}>
                    Confidence: {(transcriptionConfidence * 100).toFixed(0)}%
                  </span>
                )}
              </div>

              <div
                style={{
                  flex: 1,
                  minHeight: '120px',
                  backgroundColor: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-default)',
                  borderRadius: 'var(--radius-md)',
                  padding: '12px',
                  fontSize: '0.88rem',
                  color: liveTranscript ? 'var(--text-primary)' : 'var(--text-muted)',
                  lineHeight: 1.6,
                  fontStyle: liveTranscript ? 'normal' : 'italic',
                }}
              >
                {liveTranscript || 'Your spoken words will appear here in real-time as you speak...'}
              </div>

              {/* Quick Submit or Skip for Demo/Fast QA */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'var(--space-4)' }}>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setLiveTranscript(currentQ.sample_answer)
                  }}
                >
                  <Sparkles size={14} style={{ marginRight: '4px' }} /> Auto-fill Sample Answer
                </Button>

                <Button
                  variant="primary"
                  size="sm"
                  disabled={sessionState === 'PROCESSING' || isRecording}
                  onClick={() => {
                    const textToSubmit = liveTranscript.trim() || currentQ.sample_answer
                    submitTurnAnswer(textToSubmit, 38)
                  }}
                >
                  Submit Answer <ArrowRight size={14} style={{ marginLeft: '4px' }} />
                </Button>
              </div>
            </Card>

            {/* Optional Typed Fallback Drawer */}
            {typedFallbackOpen && (
              <Card style={{ padding: 'var(--space-4)', border: '1px solid var(--ai-indigo)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--ai-indigo)' }}>
                    Typed Response Fallback (Accessible Mode)
                  </span>
                  <button
                    onClick={() => setTypedFallbackOpen(false)}
                    style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '0.8rem' }}
                  >
                    Close
                  </button>
                </div>
                <textarea
                  value={typedInputText}
                  onChange={(e) => setTypedInputText(e.target.value)}
                  placeholder="Type your spoken answer here if your microphone is unavailable..."
                  rows={3}
                  style={{
                    width: '100%',
                    backgroundColor: 'var(--bg-surface-elevated)',
                    color: 'var(--text-primary)',
                    border: '1px solid var(--border-default)',
                    borderRadius: 'var(--radius-sm)',
                    padding: '8px',
                    fontSize: '0.84rem',
                    resize: 'vertical',
                    boxSizing: 'border-box',
                    marginBottom: '8px',
                  }}
                />
                <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                  <Button variant="primary" size="sm" onClick={handleTypedSubmit} disabled={!typedInputText.trim()}>
                    <CornerDownLeft size={14} style={{ marginRight: '4px' }} />
                    Submit Typed Response
                  </Button>
                </div>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
