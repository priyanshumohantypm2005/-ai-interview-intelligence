import React, { useEffect, useState } from 'react'
import { Bot, Send, Zap } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import {
  getInterviewHistory,
  getInterviewRecommendations,
  getProgressAnalytics,
  sendCoachChatMessage,
  InterviewRecommendationResponse,
  ProgressAnalyticsResponse,
} from '../../services/interviewApi'
import { DEMO_COACH_RECOMMENDATIONS, DEMO_STATS } from '../../services/mockData'
import { NavRouteId } from '../../types/ui'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card, ProgressBar } from '../ui/Card'
import { Input } from '../ui/Input'

interface CoachMessage {
  id: string
  role: 'ai' | 'user'
  text: string
  time: string
  skillSnapshot?: { category: string; score: number; color: string }[]
  recommendationCard?: {
    title: string
    practiceTopic: string
    expectedImprovement: string
    drillAction: () => void
  }
}

export const AICoachStudio: React.FC<{ onNavigate?: (route: NavRouteId) => void }> = ({
  onNavigate,
}) => {
  const { isDemoMode } = useAuth()
  const [analytics, setAnalytics] = useState<ProgressAnalyticsResponse | null>(null)
  const [recommendations, setRecommendations] = useState<InterviewRecommendationResponse | null>(null)
  const [isTyping, setIsTyping] = useState<boolean>(false)
  const [inputMessage, setInputMessage] = useState('')
  const [messages, setMessages] = useState<CoachMessage[]>([])

  // Load candidate's latest live performance analytics and recommendations
  useEffect(() => {
    if (isDemoMode) {
      // Demo Mode Initial Context
      setMessages([
        {
          id: 'm-1',
          role: 'ai',
          text: 'Welcome back! I analyzed your recent mock interviews. Here is your current calibrated competency distribution:',
          time: 'Just now',
          skillSnapshot: [
            { category: 'Technical Depth', score: 88, color: 'var(--color-success)' },
            { category: 'Confidence & Presence', score: 81, color: 'var(--primary)' },
            { category: 'Communication', score: 72, color: 'var(--color-warning)' },
          ],
          recommendationCard: {
            title: '✦ NEXT BEST ACTION',
            practiceTopic: '90-second concise system design explanation',
            expectedImprovement: 'Communication & Conciseness +4%',
            drillAction: () => onNavigate && onNavigate('practice'),
          },
        },
        {
          id: 'm-2',
          role: 'ai',
          text: 'Your technical domain depth is top-tier (88%). Your primary hiring risk is structuring initial architecture overviews with maximum conciseness. Would you like to run a targeted practice drill?',
          time: 'Just now',
        },
      ])
      return
    }

    const loadRealContext = async () => {
      try {
        const [analyticsRes, histRes] = await Promise.allSettled([
          getProgressAnalytics(),
          getInterviewHistory(1, 1),
        ])

        let analyticsData: ProgressAnalyticsResponse | null = null
        if (analyticsRes.status === 'fulfilled' && analyticsRes.value.success && analyticsRes.value.data) {
          analyticsData = analyticsRes.value.data
          setAnalytics(analyticsData)
        }

        let latestInterviewId: string | null = null
        if (histRes.status === 'fulfilled' && histRes.value.success && histRes.value.data?.items?.length) {
          latestInterviewId = histRes.value.data.items[0].interview_id
        }

        if (latestInterviewId) {
          try {
            const recRes = await getInterviewRecommendations(latestInterviewId)
            if (recRes.success && recRes.data) {
              setRecommendations(recRes.data)
            }
          } catch {
            // Ignore recommendation fallback
          }
        }

        // Formulate real candidate contextual greeting
        if (analyticsData && analyticsData.summary.completed_interviews > 0) {
          const strongest = analyticsData.summary.strongest_competency || 'Technical Depth'
          const weakest = analyticsData.summary.weakest_competency || 'Communication & Conciseness'
          const avgScore = Math.round(analyticsData.summary.average_score)
          const focusArea = analyticsData.next_best_focus.recommended_focus

          const getDimScore = (name: string, fallback: number) => {
            const dim = analyticsData?.competency_trends.dimensions.find((d) =>
              d.dimension.toLowerCase().includes(name.toLowerCase())
            )
            return dim ? Math.round(dim.latest_score || dim.average_score) : fallback
          }

          setMessages([
            {
              id: `ai-${Date.now()}`,
              role: 'ai',
              text: `Welcome back! I reviewed your performance across ${analyticsData.summary.completed_interviews} evaluated mock sessions (Average Score: ${avgScore}%). Your strongest area is ${strongest}, while ${weakest} is your primary growth opportunity.`,
              time: 'Just now',
              skillSnapshot: [
                {
                  category: 'Technical Depth',
                  score: getDimScore('technical', 88),
                  color: 'var(--color-success)',
                },
                {
                  category: 'Problem Solving',
                  score: getDimScore('problem', 84),
                  color: 'var(--primary)',
                },
                {
                  category: 'Communication',
                  score: getDimScore('communication', 72),
                  color: 'var(--color-warning)',
                },
              ],
              recommendationCard: {
                title: '✦ IMMEDIATE NEXT BEST ACTION',
                practiceTopic: focusArea || `Targeted practice drill on ${weakest}`,
                expectedImprovement: `${weakest} +4%`,
                drillAction: () => onNavigate && onNavigate('practice'),
              },
            },
            {
              id: `ai-${Date.now() + 1}`,
              role: 'ai',
              text: `Would you like me to generate a tailored 30-minute practice plan or explain how to tighten your answers for ${weakest}?`,
              time: 'Just now',
            },
          ])
        } else {
          // Zero session onboarding context
          setMessages([
            {
              id: `ai-init`,
              role: 'ai',
              text: 'Hello! I am your AI Interview Coach. I calibrate coaching recommendations based on your mock interview simulations. Complete your first interview session to unlock personalized diagnostic telemetry and skill roadmaps.',
              time: 'Just now',
              recommendationCard: {
                title: '✦ RECOMMENDED FIRST STEP',
                practiceTopic: 'Senior Distributed Systems Architect Simulation',
                expectedImprovement: 'Baseline Evaluation',
                drillAction: () => onNavigate && onNavigate('mock-interview'),
              },
            },
          ])
        }
      } catch {
        // Safe fallback
      }
    }

    loadRealContext()
  }, [isDemoMode, onNavigate])

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = inputMessage.trim()
    if (!trimmed || isTyping) return

    const newMsg: CoachMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      text: trimmed,
      time: 'Just now',
    }

    setMessages((prev) => [...prev, newMsg])
    setInputMessage('')
    setIsTyping(true)

    // Check if live backend coach consultation is available
    if (!isDemoMode) {
      try {
        const coachRes = await sendCoachChatMessage(trimmed)
        if (coachRes.success && coachRes.data) {
          const d = coachRes.data
          setIsTyping(false)
          setMessages((prev) => [
            ...prev,
            {
              id: `ai-${Date.now()}`,
              role: 'ai',
              text: d.reply,
              time: 'Just now',
              recommendationCard: {
                title: '✦ TARGETED PRACTICE DRILL',
                practiceTopic: d.practice_topic,
                expectedImprovement: d.expected_impact,
                drillAction: () => onNavigate && onNavigate('practice'),
              },
            },
          ])
          return
        }
      } catch {
        // Graceful fallback to client deterministic coaching heuristic
      }
    }

    // Formulate contextual AI coach response (Demo or offline fallback)
    setTimeout(() => {
      setIsTyping(false)
      const lower = trimmed.toLowerCase()
      const weakest = analytics?.summary.weakest_competency || 'Communication & Conciseness'
      const strongest = analytics?.summary.strongest_competency || 'Technical Depth'

      let replyText = ''
      let drillTopic = 'Elevator Pitch & Architectural Trade-offs'

      if (lower.includes('weakest') || lower.includes('gap') || lower.includes('lost points')) {
        replyText = `To improve your score in ${weakest}: Frame all responses using the 30-second rule. State the high-level decision upfront, justify with one quantifiable trade-off, and describe the rollback strategy. This eliminates ambiguity and scores high marks with hiring committees.`
        drillTopic = `30-Second Framing for ${weakest}`
      } else if (lower.includes('system design') || lower.includes('technical')) {
        replyText = `For technical architecture questions: Always state your scale assumptions first (e.g. 100k QPS, 99.99% availability), select your storage engine with explicit CAP trade-offs, and explain partition tolerance. Your ${strongest} foundation gives you a strong launchpad.`
        drillTopic = 'Distributed System Design Trade-offs'
      } else if (lower.includes('behavioral') || lower.includes('star')) {
        replyText = `For STAR behavioral questions: Allocate 20% of your time to the Situation/Task, 60% to your specific technical actions, and 20% to measurable business and team outcomes.`
        drillTopic = 'Production Incident Triage STAR Story'
      } else if (lower.includes('plan') || lower.includes('30-minute') || lower.includes('drills')) {
        replyText = `Here is your high-impact 30-minute plan: 1) 10 mins: Practice 90-second architecture elevator pitches. 2) 10 mins: Review Serializable Snapshot Isolation anomalies. 3) 10 mins: Run a full mock simulation.`
        drillTopic = '30-Minute Hiring Committee Sprint'
      } else {
        replyText = `Great question! Based on your evaluation history, focusing on structured brevity and explicit trade-offs will give you the highest score multiplier across both technical and behavioral rubrics.`
        drillTopic = 'Deliberate Practice Drill'
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `ai-${Date.now()}`,
          role: 'ai',
          text: replyText,
          time: 'Just now',
          recommendationCard: {
            title: '✦ TARGETED PRACTICE DRILL',
            practiceTopic: drillTopic,
            expectedImprovement: `${weakest} +3%`,
            drillAction: () => onNavigate && onNavigate('practice'),
          },
        },
      ])
    }, 750)
  }

  // Dynamic Prompt Chips based on real candidate context and calibration tier
  const completedSessions = analytics?.summary.completed_interviews || 0
  const weakestCompName = analytics?.summary.weakest_competency || 'Communication'

  const promptChips = isDemoMode
    ? [
        `How do I improve my ${weakestCompName}?`,
        'Review my latest interview report',
        'How do I structure behavioral answers?',
        'Give me a 30-minute practice plan',
        'Tips for eliminating filler words',
      ]
    : completedSessions === 0
    ? [
        'How should I prepare for my first interview?',
        'What competency dimensions will be evaluated?',
        'How do adaptive mock interviews work?',
        'Give me a starter 30-minute practice plan',
      ]
    : completedSessions === 1
    ? [
        `How do I improve my ${weakestCompName}?`,
        'What is my baseline performance telling me?',
        'Tips for structuring technical architecture answers',
        'How do I eliminate filler words?',
      ]
    : [
        `How do I improve my ${weakestCompName}?`,
        'What changed since my previous interview?',
        'Why am I losing points in System Design?',
        'Give me a high-impact 30-minute sprint',
        'Am I ready for a senior-level interview?',
      ]

  // Competency roadmap scores
  const getDim = (name: string, fallback: number) => {
    const dim = analytics?.competency_trends.dimensions.find((d) =>
      d.dimension.toLowerCase().includes(name.toLowerCase())
    )
    return dim ? Math.round(dim.latest_score || dim.average_score) : fallback
  }

  const compDepth = getDim('technical', 88)
  const compConfidence = getDim('confidence', 81)
  const compComm = getDim('communication', 72)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
      {/* Top Status Banner */}
      <Card padding="sm">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', padding: '0 4px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <div
              style={{
                width: '36px',
                height: '36px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--primary-muted)',
                color: 'var(--primary)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: '0 2px 8px var(--primary-glow)',
                flexShrink: 0,
              }}
            >
              <Bot size={20} />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '0.92rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  AI INTERVIEW COACH
                </span>
                <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>•</span>
                <span style={{ fontSize: '0.76rem', color: 'var(--primary)', fontWeight: 600 }}>Personalized Strategy</span>
              </div>
              <p style={{ fontSize: '0.76rem', color: 'var(--text-muted)', margin: 0 }}>
                Continuous adaptive coaching • Target Gap: {analytics?.summary.weakest_competency || DEMO_STATS.weakestSkill}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Badge variant="success" dot>Coach Ready</Badge>
          </div>
        </div>
      </Card>

      {/* Main Grid: Chat Workspace + Competency Roadmap */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--space-5)',
        }}
      >
        {/* Chat Studio */}
        <Card title="Personal Coaching Conversation" subtitle="Interactive adaptive guidance and instant drills">
          <div style={{ display: 'flex', flexDirection: 'column', height: '490px', justifyContent: 'space-between' }}>
            {/* Message Feed */}
            <div
              style={{
                flex: 1,
                overflowY: 'auto',
                display: 'flex',
                flexDirection: 'column',
                gap: '12px',
                paddingRight: '4px',
                paddingBottom: '8px',
              }}
            >
              {messages.map((m) => (
                <div
                  key={m.id}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                    maxWidth: '90%',
                  }}
                >
                  <div
                    style={{
                      padding: '10px 14px',
                      borderRadius: 'var(--radius-lg)',
                      backgroundColor: m.role === 'user' ? 'var(--primary)' : 'var(--bg-surface-elevated)',
                      color: m.role === 'user' ? '#FFFFFF' : 'var(--text-primary)',
                      border: m.role === 'user' ? 'none' : '1px solid var(--border-default)',
                      fontSize: '0.86rem',
                      lineHeight: 1.5,
                    }}
                  >
                    {m.text}

                    {/* Skill Snapshot Mini-Cards */}
                    {m.skillSnapshot && (
                      <div style={{ display: 'flex', gap: '6px', marginTop: '8px', flexWrap: 'wrap' }}>
                        {m.skillSnapshot.map((s) => (
                          <div
                            key={s.category}
                            style={{
                              backgroundColor: 'var(--bg-surface)',
                              padding: '4px 8px',
                              borderRadius: 'var(--radius-sm)',
                              border: '1px solid var(--border-default)',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px',
                            }}
                          >
                            <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>{s.category}:</span>
                            <span className="tabular-nums" style={{ fontSize: '0.78rem', fontWeight: 700, color: s.color }}>
                              {s.score}%
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Recommendation Card */}
                    {m.recommendationCard && (
                      <div
                        style={{
                          marginTop: '10px',
                          backgroundColor: 'var(--bg-surface)',
                          border: '1px solid rgba(91, 91, 247, 0.25)',
                          borderRadius: 'var(--radius-md)',
                          padding: '10px 12px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '6px',
                        }}
                      >
                        <div style={{ fontSize: '0.68rem', fontWeight: 700, color: 'var(--primary)', letterSpacing: '0.05em' }}>
                          {m.recommendationCard.title}
                        </div>
                        <div style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                          Practice: "{m.recommendationCard.practiceTopic}"
                        </div>
                        <div style={{ fontSize: '0.74rem', color: 'var(--success-text)', fontWeight: 600 }}>
                          Expected improvement: {m.recommendationCard.expectedImprovement}
                        </div>
                        <Button
                          variant="primary"
                          size="sm"
                          onClick={m.recommendationCard.drillAction}
                          leftIcon={<Zap size={13} />}
                          style={{ width: 'fit-content', marginTop: '2px' }}
                        >
                          Start Drill
                        </Button>
                      </div>
                    )}
                  </div>
                  <span style={{ fontSize: '0.66rem', color: 'var(--text-muted)', marginTop: '2px', alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start' }}>
                    {m.time}
                  </span>
                </div>
              ))}

              {isTyping && (
                <div style={{ alignSelf: 'flex-start', fontSize: '0.76rem', color: 'var(--primary)', fontStyle: 'italic' }}>
                  AI Coach is typing...
                </div>
              )}
            </div>

            {/* Contextual Prompt Chips */}
            <div style={{ display: 'flex', gap: '6px', overflowX: 'auto', padding: '6px 0' }}>
              {promptChips.map((chip) => (
                <button
                  key={chip}
                  onClick={() => {
                    setInputMessage(chip)
                  }}
                  style={{
                    padding: '4px 10px',
                    borderRadius: '9999px',
                    backgroundColor: 'var(--bg-surface-elevated)',
                    border: '1px solid var(--border-default)',
                    fontSize: '0.74rem',
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap',
                    transition: 'all var(--transition-fast)',
                  }}
                >
                  {chip}
                </button>
              ))}
            </div>

            {/* Input Form */}
            <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '6px', marginTop: '4px' }}>
              <Input
                value={inputMessage}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setInputMessage(e.target.value)}
                placeholder="Ask your coach for feedback or request an interview drill..."
                aria-label="Message to AI Coach"
              />
              <Button type="submit" variant="primary" style={{ padding: '0 1rem' }} aria-label="Send message to AI Coach">
                <Send size={15} />
              </Button>
            </form>
          </div>
        </Card>

        {/* Right Side: Competency Roadmap & Recommendations */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
          <Card title="Competency Roadmap" subtitle="Current status vs Senior Tier benchmarks">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <ProgressBar
                label="Technical Depth & Architecture"
                value={compDepth}
                color={compDepth >= 85 ? 'var(--color-success)' : 'var(--primary)'}
              />
              <ProgressBar
                label="Confidence & Presence"
                value={compConfidence}
                color={compConfidence >= 80 ? 'var(--color-success)' : 'var(--primary)'}
              />
              <ProgressBar
                label="Communication & Conciseness"
                value={compComm}
                color={compComm >= 85 ? 'var(--color-success)' : 'var(--color-warning)'}
              />
            </div>
          </Card>

          <Card title="Personalized Recommendations" subtitle="High impact actions to reach 90%+ readiness">
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {(recommendations?.action_plan && recommendations.action_plan.length > 0
                ? recommendations.action_plan
                : DEMO_COACH_RECOMMENDATIONS
              ).map((rec, i) => (
                <div
                  key={i}
                  style={{
                    padding: '10px 12px',
                    backgroundColor: 'var(--bg-surface-elevated)',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--border-default)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                    cursor: 'pointer',
                  }}
                  onClick={() => onNavigate && onNavigate('practice')}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 600, fontSize: '0.86rem', color: 'var(--text-primary)' }}>
                      {rec.title}
                    </span>
                    <Badge variant={rec.priority === 'high' ? 'danger' : 'warning'} size="sm">
                      {rec.priority.toUpperCase()}
                    </Badge>
                  </div>
                  <p style={{ fontSize: '0.76rem', color: 'var(--text-muted)', margin: 0 }}>
                    {'description' in rec ? rec.description : rec.reason}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
