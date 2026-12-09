import React, { useState } from 'react'
import { AlertCircle, Cpu, Loader2, Sparkles } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import {
  createInterview,
  DifficultyLevel,
  InterviewMode,
  InterviewSession,
} from '../../services/interviewApi'
import { Button, Modal, Select } from '../ui'

interface InterviewSetupModalProps {
  isOpen: boolean
  onClose: () => void
  onInterviewCreated: (interview: InterviewSession) => void
}

const ROLE_OPTIONS = [
  { value: 'Senior Distributed Systems Architect', label: 'Senior Distributed Systems Architect' },
  { value: 'Staff Frontend Engineer (React/TypeScript)', label: 'Staff Frontend Engineer (React/TypeScript)' },
  { value: 'Full Stack Cloud Engineer', label: 'Full Stack Cloud Engineer' },
  { value: 'AI / Machine Learning Systems Engineer', label: 'AI / Machine Learning Systems Engineer' },
  { value: 'Engineering Manager (Behavioral & Leadership)', label: 'Engineering Manager (Behavioral & Leadership)' },
]

const MODE_OPTIONS = [
  { value: 'text', label: 'Interactive Text Simulation' },
  { value: 'voice', label: 'Neural Voice & Telemetry Simulation' },
  { value: 'coding', label: 'Live Algorithmic Challenge' },
]

const DIFFICULTY_OPTIONS = [
  { value: 'medium', label: 'Mid-Level Professional (Medium)' },
  { value: 'hard', label: 'Senior / Staff Architect (Hard)' },
  { value: 'easy', label: 'Entry Level / Fundamentals (Easy)' },
  { value: 'adaptive', label: 'Adaptive Neural Difficulty' },
]

export const InterviewSetupModal: React.FC<InterviewSetupModalProps> = ({
  isOpen,
  onClose,
  onInterviewCreated,
}) => {
  const { isDemoMode, user } = useAuth()
  const { showToast } = useToast()
  const [title, setTitle] = useState(ROLE_OPTIONS[0].value)
  const [mode, setMode] = useState<InterviewMode>('text')
  const [difficulty, setDifficulty] = useState<DifficultyLevel>('hard')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsSubmitting(true)
    setError(null)

    if (isDemoMode) {
      // Offline/Demo Workspace Simulation
      const demoSession: InterviewSession = {
        id: `demo-${Date.now()}`,
        user_id: user?.id || 'demo-user-id',
        title,
        interview_mode: mode,
        difficulty_level: difficulty,
        status: 'created',
        total_duration_seconds: 0,
        created_at: new Date().toISOString(),
      }
      showToast({
        title: 'Simulation Session Initialized',
        message: `Created demo session: ${title}`,
        type: 'success',
      })
      onInterviewCreated(demoSession)
      onClose()
      setIsSubmitting(false)
      return
    }

    try {
      const response = await createInterview({
        title,
        interview_mode: mode,
        difficulty_level: difficulty,
      })

      if (response.success && response.data) {
        showToast({
          title: 'Interview Initialized',
          message: `Created session: ${response.data.title}`,
          type: 'success',
        })
        onInterviewCreated(response.data)
        onClose()
      } else {
        throw new Error('Failed to create interview session.')
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Backend connection failure'
      setError(msg)
      showToast({
        title: 'Interview Setup Failed',
        message: msg,
        type: 'error',
      })
    } finally {
      setIsSubmitting(false)
    }
  }



  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Configure AI Mock Interview"
      description="Initialize an AI simulation session tailored to your target role and seniority."
      maxWidth="560px"
    >
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        {error && (
          <div
            style={{
              padding: '10px 14px',
              backgroundColor: 'var(--danger-bg)',
              border: '1px solid var(--danger-border)',
              borderRadius: 'var(--radius-md)',
              color: 'var(--danger-text)',
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        <Select
          label="Target Role / Domain"
          options={ROLE_OPTIONS}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          helperText="Select the architectural domain to calibrate interview questions."
        />

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-3)' }}>
          <Select
            label="Simulation Mode"
            options={MODE_OPTIONS}
            value={mode}
            onChange={(e) => setMode(e.target.value as InterviewMode)}
            helperText="Text, Neural Voice, or Live Coding."
          />

          <Select
            label="Difficulty Tier"
            options={DIFFICULTY_OPTIONS}
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as DifficultyLevel)}
            helperText="Calibrates evaluation stringency."
          />
        </div>

        {/* AI Calibrated Benchmark Notice */}
        <div
          style={{
            backgroundColor: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-default)',
            borderRadius: 'var(--radius-md)',
            padding: '12px 14px',
            display: 'flex',
            alignItems: 'flex-start',
            gap: '10px',
            marginTop: 'var(--space-1)',
          }}
        >
          <div style={{ color: 'var(--primary)', marginTop: '2px' }}>
            <Cpu size={18} />
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            <strong style={{ color: 'var(--text-primary)' }}>Session Calibration:</strong> Questions, speech telemetry, and AI scoring rubrics will be calibrated to your selected role and seniority standards.
          </div>
        </div>

        {/* Modal Footer Controls */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'flex-end',
            gap: 'var(--space-3)',
            marginTop: 'var(--space-2)',
            borderTop: '1px solid var(--border-subtle)',
            paddingTop: 'var(--space-3)',
          }}
        >
          <Button type="button" variant="secondary" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            type="submit"
            variant="primary"
            disabled={isSubmitting}
            leftIcon={isSubmitting ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
          >
            {isSubmitting ? 'Initializing Session...' : 'Start Interview Session'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}
