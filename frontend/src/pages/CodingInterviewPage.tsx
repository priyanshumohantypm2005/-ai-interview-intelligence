import React, { useEffect, useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  Award,
  CheckCircle2,
  ChevronDown,
  Clock,
  Code2,
  Cpu,
  FileCode,
  History,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Sparkles,
  Terminal,
  XCircle,
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { useAuth } from '../context/AuthContext'
import {
  CodeExecutionResponse,
  CodingProblemDetail,
  CodingProblemSummary,
  CodingSubmissionResponse,
  getCodingProblem,
  listCodingProblems,
  listCodingSubmissions,
  runCode,
  submitCode,
  SubmissionHistoryItem,
} from '../services/interviewApi'
import { DEMO_CODING_PROBLEMS } from '../services/mockData'

export interface CodingInterviewPageProps {
  onBackToDashboard?: () => void
}

export const CodingInterviewPage: React.FC<CodingInterviewPageProps> = () => {
  const { isDemoMode } = useAuth()

  // Problem catalogue and selection
  const [problems, setProblems] = useState<CodingProblemSummary[]>(
    isDemoMode ? DEMO_CODING_PROBLEMS : []
  )
  const [selectedProblemId, setSelectedProblemId] = useState<string>(
    isDemoMode ? DEMO_CODING_PROBLEMS[0].problem_id : 'two-sum'
  )
  const [problemDetail, setProblemDetail] = useState<CodingProblemDetail | null>(
    isDemoMode ? (DEMO_CODING_PROBLEMS[0] as unknown as CodingProblemDetail) : null
  )
  const [isLoadingProblem, setIsLoadingProblem] = useState(false)

  // Language & Editor State
  const [language, setLanguage] = useState<'python' | 'javascript'>('python')
  const [sourceCode, setSourceCode] = useState<string>('')
  const [codePerLanguage, setCodePerLanguage] = useState<Record<string, Record<string, string>>>({})

  // Execution & Submission State
  const [isRunning, setIsRunning] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [executionResult, setExecutionResult] = useState<CodeExecutionResponse | null>(null)
  const [submissionResult, setSubmissionResult] = useState<CodingSubmissionResponse | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  // Navigation / Tab states
  const [leftTab, setLeftTab] = useState<'description' | 'history'>('description')
  const [bottomTab, setBottomTab] = useState<'tests' | 'scorecard' | 'terminal'>('tests')
  const [mobileView, setMobileView] = useState<'problem' | 'editor' | 'results'>('problem')

  // Submission history
  const [history, setHistory] = useState<SubmissionHistoryItem[]>([])
  const [isLoadingHistory, setIsLoadingHistory] = useState(false)

  // Load problem catalog
  useEffect(() => {
    let isMounted = true
    const loadCatalog = async () => {
      if (isDemoMode) {
        setProblems(DEMO_CODING_PROBLEMS)
        return
      }
      try {
        const res = await listCodingProblems()
        if (isMounted && res.success && res.data) {
          setProblems(res.data)
        } else if (isMounted) {
          setProblems(DEMO_CODING_PROBLEMS)
        }
      } catch {
        if (isMounted) {
          setProblems(DEMO_CODING_PROBLEMS)
        }
      }
    }
    loadCatalog()
    return () => {
      isMounted = false
    }
  }, [isDemoMode])

  // Load specific problem detail when selected
  useEffect(() => {
    let isMounted = true
    const loadDetail = async () => {
      setIsLoadingProblem(true)
      setErrorMessage(null)
      try {
        if (isDemoMode) {
          const found = DEMO_CODING_PROBLEMS.find((p) => p.problem_id === selectedProblemId)
          if (found && isMounted) {
            setProblemDetail(found as unknown as CodingProblemDetail)
            const starter = found.starter_code[language] || ''
            setSourceCode(codePerLanguage[selectedProblemId]?.[language] || starter)
          }
          setIsLoadingProblem(false)
          return
        }

        const res = await getCodingProblem(selectedProblemId)
        if (isMounted && res.success && res.data) {
          setProblemDetail(res.data)
          const starter = res.data.starter_code[language] || ''
          setSourceCode(codePerLanguage[selectedProblemId]?.[language] || starter)
        } else if (isMounted) {
          const fallback = DEMO_CODING_PROBLEMS.find((p) => p.problem_id === selectedProblemId)
          if (fallback) {
            setProblemDetail(fallback as unknown as CodingProblemDetail)
            const starter = fallback.starter_code[language] || ''
            setSourceCode(codePerLanguage[selectedProblemId]?.[language] || starter)
          }
        }
      } catch {
        if (isMounted) {
          const fallback = DEMO_CODING_PROBLEMS.find((p) => p.problem_id === selectedProblemId)
          if (fallback) {
            setProblemDetail(fallback as unknown as CodingProblemDetail)
            const starter = fallback.starter_code[language] || ''
            setSourceCode(codePerLanguage[selectedProblemId]?.[language] || starter)
          }
        }
      } finally {
        if (isMounted) setIsLoadingProblem(false)
      }
    }
    loadDetail()
  }, [selectedProblemId, isDemoMode])

  // Update source code when language switches
  const handleLanguageChange = (newLang: 'python' | 'javascript') => {
    // Save current code
    setCodePerLanguage((prev) => ({
      ...prev,
      [selectedProblemId]: {
        ...(prev[selectedProblemId] || {}),
        [language]: sourceCode,
      },
    }))

    setLanguage(newLang)
    if (problemDetail) {
      const savedCode = codePerLanguage[selectedProblemId]?.[newLang]
      const starter = problemDetail.starter_code[newLang] || ''
      setSourceCode(savedCode || starter)
    }
  }

  // Reset to starter code
  const handleResetCode = () => {
    if (!problemDetail) return
    const starter = problemDetail.starter_code[language] || ''
    setSourceCode(starter)
    setCodePerLanguage((prev) => ({
      ...prev,
      [selectedProblemId]: {
        ...(prev[selectedProblemId] || {}),
        [language]: starter,
      },
    }))
  }

  // Load submissions history
  const loadHistory = async () => {
    setIsLoadingHistory(true)
    try {
      const res = await listCodingSubmissions()
      if (res.success && res.data) {
        setHistory(res.data)
      }
    } catch {
      // Ignored in demo mode
    } finally {
      setIsLoadingHistory(false)
    }
  }

  useEffect(() => {
    if (leftTab === 'history') {
      loadHistory()
    }
  }, [leftTab])

  // Run Code (Visible Tests Only)
  const handleRunCode = async () => {
    if (!problemDetail) return
    setIsRunning(true)
    setErrorMessage(null)
    setBottomTab('tests')
    setMobileView('results')
    try {
      const res = await runCode({
        problem_id: problemDetail.problem_id,
        language,
        source_code: sourceCode,
      })
      if (res.data) {
        setExecutionResult(res.data)
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Execution error'
      setErrorMessage(msg)
    } finally {
      setIsRunning(false)
    }
  }

  // Submit Code (Visible + Hidden Tests + Phase 12 Evaluation)
  const handleSubmitCode = async () => {
    if (!problemDetail) return
    setIsSubmitting(true)
    setErrorMessage(null)
    setBottomTab('scorecard')
    setMobileView('results')
    try {
      const res = await submitCode({
        problem_id: problemDetail.problem_id,
        language,
        source_code: sourceCode,
        idempotency_key: `sub-${Date.now()}`,
      })
      if (res.data) {
        setSubmissionResult(res.data)
        // Also reflect execution test results
        setExecutionResult({
          execution_id: res.data.submission_id,
          status: res.data.status,
          language: res.data.language,
          passed_tests: res.data.passed_tests,
          total_tests: res.data.total_tests,
          execution_time_ms: res.data.execution_time_ms,
          memory_used_mb: res.data.memory_used_mb,
          stdout: '',
          stderr: '',
          test_results: res.data.test_results,
          security_notice: res.data.security_notice,
        })
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Submission failed'
      setErrorMessage(msg)
    } finally {
      setIsSubmitting(false)
    }
  }

  // Handle Tab key in textarea for indentation
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Tab') {
      e.preventDefault()
      const target = e.currentTarget
      const start = target.selectionStart
      const end = target.selectionEnd
      const spaces = language === 'python' ? '    ' : '  '
      const newCode = sourceCode.substring(0, start) + spaces + sourceCode.substring(end)
      setSourceCode(newCode)
      setTimeout(() => {
        target.selectionStart = target.selectionEnd = start + spaces.length
      }, 0)
    }
  }

  // Calculate line numbers for editor
  const codeLines = sourceCode.split('\n')

  const getDifficultyColor = (diff: string): 'success' | 'warning' | 'danger' | 'info' => {
    switch (diff) {
      case 'Easy':
        return 'success'
      case 'Medium':
        return 'warning'
      case 'Hard':
        return 'danger'
      default:
        return 'info'
    }
  }

  return (
    <div className="coding-interview-page space-y-4" style={{ minHeight: 'calc(100vh - 120px)' }}>
      {/* Top Header & Context Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 p-4 bg-gray-900 border border-gray-800 rounded-xl">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-indigo-500/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400">
            <Code2 size={22} />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-xl font-bold text-white tracking-tight">
                {problemDetail?.title || 'Coding Assessment'}
              </h1>
              {isLoadingProblem && (
                <span className="text-xs text-indigo-400 animate-pulse font-mono">Loading...</span>
              )}
              {problemDetail && (
                <Badge variant={getDifficultyColor(problemDetail.difficulty)} size="sm">
                  {problemDetail.difficulty}
                </Badge>
              )}
              {problemDetail?.category && (
                <span className="text-xs px-2 py-0.5 rounded bg-gray-800 text-gray-400 border border-gray-700">
                  {problemDetail.category}
                </span>
              )}
              {problemDetail?.rag_grounded && (
                <span className="text-xs px-2 py-0.5 rounded bg-purple-950/80 text-purple-300 border border-purple-800/80 flex items-center gap-1">
                  <Sparkles size={11} /> {problemDetail.company_tag || 'Company Grounded'}
                </span>
              )}
            </div>
            <p className="text-xs text-gray-400 mt-0.5 flex items-center gap-2">
              <Clock size={12} /> {problemDetail?.estimated_minutes || 20} min target &bull;{' '}
              Target Big-O: {problemDetail?.expected_complexity?.time || 'O(N)'} Time /{' '}
              {problemDetail?.expected_complexity?.space || 'O(1)'} Space
            </p>
          </div>
        </div>

        {/* Problem Selector & Sandbox Security Notice */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <div className="relative">
            <select
              value={selectedProblemId}
              onChange={(e) => setSelectedProblemId(e.target.value)}
              className="bg-gray-800 text-white text-xs border border-gray-700 rounded-lg px-3 py-2 pr-8 appearance-none focus:outline-none focus:border-indigo-500 cursor-pointer w-full sm:w-auto"
            >
              {problems.map((p) => (
                <option key={p.problem_id} value={p.problem_id}>
                  {p.title} ({p.difficulty})
                </option>
              ))}
            </select>
            <ChevronDown
              size={14}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
            />
          </div>

          <div className="px-2.5 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-300 flex items-center gap-1.5">
            <ShieldAlert size={14} className="text-amber-400 shrink-0" />
            <span className="font-semibold tracking-wide">DEVELOPMENT-ONLY</span>
          </div>
        </div>
      </div>

      {/* Mobile Switcher (Visible on < 1024px screens) */}
      <div className="lg:hidden flex items-center justify-around bg-gray-900 border border-gray-800 rounded-lg p-1">
        <button
          onClick={() => setMobileView('problem')}
          className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
            mobileView === 'problem'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          1. Problem
        </button>
        <button
          onClick={() => setMobileView('editor')}
          className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
            mobileView === 'editor'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          2. Code Editor
        </button>
        <button
          onClick={() => setMobileView('results')}
          className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
            mobileView === 'results'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          3. Test & Eval
        </button>
      </div>

      {/* Error notification banner */}
      {errorMessage && (
        <div className="p-3 bg-red-950/70 border border-red-800/80 rounded-lg text-red-200 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle size={16} className="text-red-400 shrink-0" />
            <span>{errorMessage}</span>
          </div>
          <button
            onClick={() => setErrorMessage(null)}
            className="text-red-400 hover:text-red-200 text-sm font-bold ml-2"
          >
            &times;
          </button>
        </div>
      )}

      {/* Main Workspace Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* LEFT PANE: Problem Description & Constraints (5 cols on desktop) */}
        <div
          className={`lg:col-span-5 flex flex-col space-y-3 ${
            mobileView === 'problem' ? 'block' : 'hidden lg:block'
          }`}
        >
          <Card className="flex-1 flex flex-col bg-gray-900 border-gray-800 p-0 overflow-hidden">
            {/* Tab Header */}
            <div className="flex items-center justify-between border-b border-gray-800 px-4 py-2 bg-gray-900/60">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setLeftTab('description')}
                  className={`px-3 py-1 text-xs font-medium rounded-md transition-colors ${
                    leftTab === 'description'
                      ? 'bg-gray-800 text-indigo-400 font-semibold border border-gray-700'
                      : 'text-gray-400 hover:text-gray-200'
                  }`}
                >
                  Description
                </button>
                <button
                  onClick={() => setLeftTab('history')}
                  className={`px-3 py-1 text-xs font-medium rounded-md transition-colors flex items-center gap-1.5 ${
                    leftTab === 'history'
                      ? 'bg-gray-800 text-indigo-400 font-semibold border border-gray-700'
                      : 'text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <History size={12} /> Submissions
                </button>
              </div>

              {problemDetail?.rag_grounded && (
                <span className="text-[11px] text-purple-400 font-mono">RAG Grounded</span>
              )}
            </div>

            {/* Tab Content */}
            <div className="p-4 space-y-4 overflow-y-auto max-h-[750px] text-sm text-gray-300">
              {leftTab === 'description' ? (
                <>
                  {/* Problem Statement */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                      Problem Statement
                    </h3>
                    <p className="whitespace-pre-line leading-relaxed text-gray-200">
                      {problemDetail?.description || 'Loading problem details...'}
                    </p>
                  </div>

                  {/* Examples */}
                  {problemDetail?.examples && problemDetail.examples.length > 0 && (
                    <div className="space-y-3">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                        Examples
                      </h3>
                      {problemDetail.examples.map((ex, idx) => (
                        <div
                          key={idx}
                          className="bg-gray-950/80 border border-gray-800 rounded-lg p-3 space-y-1.5 font-mono text-xs"
                        >
                          <div className="text-gray-400 font-semibold">Example {idx + 1}:</div>
                          <div>
                            <span className="text-indigo-400 font-semibold">Input: </span>
                            <span className="text-gray-300">{JSON.stringify(ex.input)}</span>
                          </div>
                          <div>
                            <span className="text-emerald-400 font-semibold">Output: </span>
                            <span className="text-gray-300">{JSON.stringify(ex.output)}</span>
                          </div>
                          {ex.explanation && (
                            <div className="text-gray-400 font-sans text-xs italic pt-1 border-t border-gray-900">
                              {ex.explanation}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Constraints */}
                  {problemDetail?.constraints && problemDetail.constraints.length > 0 && (
                    <div className="space-y-2">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                        Constraints
                      </h3>
                      <ul className="list-disc list-inside space-y-1 text-xs text-gray-300 font-mono">
                        {problemDetail.constraints.map((c, idx) => (
                          <li key={idx}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* RAG Grounding Citations */}
                  {problemDetail?.citations && problemDetail.citations.length > 0 && (
                    <div className="mt-4 p-3 bg-purple-950/30 border border-purple-800/40 rounded-lg space-y-1.5">
                      <div className="text-xs font-semibold text-purple-300 flex items-center gap-1.5">
                        <Sparkles size={13} /> Grounded Company Context
                      </div>
                      <p className="text-xs text-purple-200/80">
                        This problem was adapted from company documents or job requirements:
                      </p>
                      <ul className="list-disc list-inside text-xs text-purple-300/90 font-mono">
                        {problemDetail.citations.map((cite, i) => (
                          <li key={i}>{cite}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              ) : (
                /* Submissions History Tab */
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                      Your Submissions
                    </h3>
                    <Button variant="outline" size="sm" onClick={loadHistory} disabled={isLoadingHistory}>
                      Refresh
                    </Button>
                  </div>

                  {isLoadingHistory ? (
                    <div className="text-center py-8 text-gray-500 text-xs">Loading submissions...</div>
                  ) : history.length === 0 ? (
                    <div className="text-center py-8 text-gray-500 text-xs">
                      No submissions recorded yet for this session.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {history.map((sub) => (
                        <div
                          key={sub.submission_id}
                          className="bg-gray-950 border border-gray-800 rounded-lg p-2.5 flex items-center justify-between text-xs"
                        >
                          <div>
                            <div className="font-semibold text-white flex items-center gap-2">
                              <span className="capitalize">{sub.language}</span>
                              <Badge
                                variant={
                                  sub.status === 'ACCEPTED' || sub.status === 'SUCCESS'
                                    ? 'success'
                                    : 'primary'
                                }
                                size="sm"
                              >
                                {sub.status}
                              </Badge>
                            </div>
                            <div className="text-[11px] text-gray-400 mt-0.5">
                              {sub.test_cases_passed} / {sub.total_test_cases} tests passed &bull;{' '}
                              {sub.execution_time_ms ? `${sub.execution_time_ms.toFixed(1)} ms` : ''}
                            </div>
                          </div>
                          <div className="text-right text-[11px] text-gray-500">
                            {sub.submitted_at ? new Date(sub.submitted_at).toLocaleTimeString() : ''}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </Card>
        </div>

        {/* RIGHT PANE: Code Editor & Execution Console (7 cols on desktop) */}
        <div
          className={`lg:col-span-7 flex flex-col space-y-4 ${
            mobileView !== 'problem' ? 'block' : 'hidden lg:block'
          }`}
        >
          {/* CODE EDITOR CARD */}
          <Card
            className={`bg-gray-900 border-gray-800 p-0 overflow-hidden flex flex-col ${
              mobileView === 'editor' ? 'block' : mobileView === 'results' ? 'hidden lg:block' : 'block'
            }`}
          >
            {/* Editor Toolbar */}
            <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 bg-gray-950 border-b border-gray-800">
              <div className="flex items-center gap-2">
                <FileCode size={16} className="text-indigo-400" />
                <div className="flex items-center bg-gray-900 border border-gray-800 rounded-lg p-0.5">
                  <button
                    onClick={() => handleLanguageChange('python')}
                    className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                      language === 'python'
                        ? 'bg-indigo-600 text-white'
                        : 'text-gray-400 hover:text-gray-200'
                    }`}
                  >
                    Python 3.13
                  </button>
                  <button
                    onClick={() => handleLanguageChange('javascript')}
                    className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                      language === 'javascript'
                        ? 'bg-indigo-600 text-white'
                        : 'text-gray-400 hover:text-gray-200'
                    }`}
                  >
                    JavaScript (Node.js)
                  </button>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleResetCode}
                  className="text-xs flex items-center gap-1 text-gray-400 hover:text-gray-200"
                  title="Reset to starter boilerplate"
                >
                  <RotateCcw size={13} /> Reset
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleRunCode}
                  disabled={isRunning || isSubmitting}
                  className="text-xs flex items-center gap-1.5 border-indigo-500/40 text-indigo-300 hover:bg-indigo-950/40"
                >
                  <Play size={13} className="text-indigo-400" />
                  {isRunning ? 'Running...' : 'Run Tests'}
                </Button>

                <Button
                  variant="primary"
                  size="sm"
                  onClick={handleSubmitCode}
                  disabled={isRunning || isSubmitting}
                  className="text-xs flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white"
                >
                  <Send size={13} />
                  {isSubmitting ? 'Evaluating...' : 'Submit Code'}
                </Button>
              </div>
            </div>

            {/* Custom Monospace Code Editor with Line Numbers */}
            <div className="relative flex bg-[#0d1117] text-gray-100 font-mono text-xs overflow-x-auto min-h-[360px] max-h-[460px]">
              {/* Line Numbers Gutter */}
              <div className="select-none py-3 px-3 bg-[#090d13] text-gray-600 text-right border-r border-gray-800/80 shrink-0 font-mono">
                {codeLines.map((_, i) => (
                  <div key={i} className="leading-6">
                    {i + 1}
                  </div>
                ))}
              </div>

              {/* Textarea Code Input */}
              <textarea
                value={sourceCode}
                onChange={(e) => setSourceCode(e.target.value)}
                onKeyDown={handleKeyDown}
                spellCheck={false}
                className="flex-1 w-full bg-transparent text-gray-100 p-3 leading-6 resize-none focus:outline-none font-mono text-xs whitespace-pre"
                style={{
                  tabSize: 4,
                  minHeight: '360px',
                }}
                placeholder="Write your code solution here..."
              />
            </div>

            {/* Editor Footer Status Bar */}
            <div className="flex items-center justify-between px-3 py-1.5 bg-gray-950 border-t border-gray-800 text-[11px] text-gray-500 font-mono">
              <div className="flex items-center gap-3">
                <span>UTF-8</span>
                <span>{language === 'python' ? 'Python' : 'Node.js'}</span>
                <span>{codeLines.length} lines</span>
              </div>
              <div className="text-gray-400">
                {sourceCode.length} chars / max 64,000 bytes
              </div>
            </div>
          </Card>

          {/* BOTTOM PANE: Execution Results & Scorecard */}
          <Card
            className={`bg-gray-900 border-gray-800 p-0 overflow-hidden flex flex-col ${
              mobileView === 'results' ? 'block' : mobileView === 'editor' ? 'hidden lg:block' : 'block'
            }`}
          >
            {/* Results Tab Navigation */}
            <div className="flex items-center justify-between px-4 py-2 bg-gray-950 border-b border-gray-800">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setBottomTab('tests')}
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors flex items-center gap-1.5 ${
                    bottomTab === 'tests'
                      ? 'bg-gray-800 text-indigo-400 border border-gray-700'
                      : 'text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <CheckCircle2 size={13} />
                  Test Results
                  {executionResult && (
                    <span
                      className={`ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
                        executionResult.passed_tests === executionResult.total_tests
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : 'bg-rose-500/20 text-rose-300'
                      }`}
                    >
                      {executionResult.passed_tests}/{executionResult.total_tests}
                    </span>
                  )}
                </button>

                <button
                  onClick={() => setBottomTab('scorecard')}
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors flex items-center gap-1.5 ${
                    bottomTab === 'scorecard'
                      ? 'bg-gray-800 text-indigo-400 border border-gray-700'
                      : 'text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <Award size={13} />
                  Scorecard & Rubric
                  {submissionResult && (
                    <span className="ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-bold bg-indigo-500/20 text-indigo-300">
                      {submissionResult.evaluation.final_score.toFixed(0)}/100
                    </span>
                  )}
                </button>

                <button
                  onClick={() => setBottomTab('terminal')}
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors flex items-center gap-1.5 ${
                    bottomTab === 'terminal'
                      ? 'bg-gray-800 text-indigo-400 border border-gray-700'
                      : 'text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <Terminal size={13} />
                  Terminal Output
                </button>
              </div>

              {/* Telemetry info */}
              {executionResult && (
                <div className="text-[11px] text-gray-400 font-mono hidden sm:flex items-center gap-3">
                  <span>{executionResult.execution_time_ms.toFixed(1)} ms</span>
                  <span>{executionResult.memory_used_mb.toFixed(1)} MB</span>
                </div>
              )}
            </div>

            {/* Results Tab Panels */}
            <div className="p-4 space-y-3 max-h-[420px] overflow-y-auto text-xs">
              {bottomTab === 'tests' && (
                <div className="space-y-3">
                  {!executionResult ? (
                    <div className="text-center py-10 text-gray-500">
                      <Play size={24} className="mx-auto mb-2 opacity-40 text-indigo-400" />
                      <p>Run your code or submit to verify test cases.</p>
                    </div>
                  ) : (
                    <>
                      {/* Overall status banner */}
                      <div
                        className={`p-3 rounded-lg border flex items-center justify-between ${
                          executionResult.passed_tests === executionResult.total_tests
                            ? 'bg-emerald-950/30 border-emerald-800/60 text-emerald-200'
                            : 'bg-rose-950/30 border-rose-800/60 text-rose-200'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          {executionResult.passed_tests === executionResult.total_tests ? (
                            <CheckCircle2 size={18} className="text-emerald-400" />
                          ) : (
                            <XCircle size={18} className="text-rose-400" />
                          )}
                          <span className="font-semibold text-sm">
                            {executionResult.status} ({executionResult.passed_tests} /{' '}
                            {executionResult.total_tests} Tests Passed)
                          </span>
                        </div>
                        <div className="text-[11px] font-mono text-gray-400">
                          Execution: {executionResult.execution_time_ms.toFixed(1)}ms
                        </div>
                      </div>

                      {/* Visible Test Case Cards */}
                      <div className="space-y-2">
                        {executionResult.test_results.map((tr, i) => (
                          <div
                            key={tr.test_id || i}
                            className={`p-3 rounded-lg border text-xs font-mono space-y-1.5 ${
                              tr.passed
                                ? 'bg-gray-950/70 border-emerald-900/40 text-gray-300'
                                : 'bg-gray-950/90 border-rose-900/50 text-gray-200'
                            }`}
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-gray-200 flex items-center gap-1.5">
                                {tr.passed ? (
                                  <CheckCircle2 size={14} className="text-emerald-400" />
                                ) : (
                                  <XCircle size={14} className="text-rose-400" />
                                )}
                                {tr.is_hidden ? `Hidden Test Case ${i + 1}` : `Test Case ${i + 1}`}
                              </span>
                              <span
                                className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                                  tr.passed
                                    ? 'bg-emerald-900/40 text-emerald-300'
                                    : 'bg-rose-900/40 text-rose-300'
                                }`}
                              >
                                {tr.status}
                              </span>
                            </div>

                            {/* Show inputs/outputs ONLY for visible tests */}
                            {!tr.is_hidden ? (
                              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                                {tr.input_data && (
                                  <div className="p-2 rounded bg-gray-900/90 border border-gray-800">
                                    <span className="text-gray-500 font-semibold block text-[10px]">
                                      INPUT
                                    </span>
                                    <span className="text-indigo-300">
                                      {JSON.stringify(tr.input_data)}
                                    </span>
                                  </div>
                                )}
                                <div className="p-2 rounded bg-gray-900/90 border border-gray-800">
                                  <span className="text-gray-500 font-semibold block text-[10px]">
                                    EXPECTED vs ACTUAL
                                  </span>
                                  <div className="text-emerald-300">
                                    Exp: {JSON.stringify(tr.expected_output)}
                                  </div>
                                  <div
                                    className={tr.passed ? 'text-emerald-300' : 'text-rose-400 font-bold'}
                                  >
                                    Act: {JSON.stringify(tr.actual_output)}
                                  </div>
                                </div>
                              </div>
                            ) : (
                              <div className="text-[11px] text-gray-400 italic">
                                [Protected Hidden Test] Inputs and expected outputs are concealed to preserve assessment integrity.
                              </div>
                            )}

                            {tr.error_message && (
                              <div className="p-2 rounded bg-red-950/40 border border-red-800/40 text-red-300 text-[11px]">
                                <span className="font-bold">Error: </span>
                                {tr.error_message}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </>
                  )}
                </div>
              )}

              {/* SCORECARD & PHASE 12 RUBRIC */}
              {bottomTab === 'scorecard' && (
                <div className="space-y-4">
                  {!submissionResult ? (
                    <div className="text-center py-10 text-gray-500">
                      <Award size={24} className="mx-auto mb-2 opacity-40 text-indigo-400" />
                      <p>Click "Submit Code" to receive a multi-dimensional assessment evaluation.</p>
                    </div>
                  ) : (
                    <>
                      {/* Top Overall Score Card */}
                      <div className="p-4 bg-gray-950 border border-indigo-900/40 rounded-xl flex flex-col sm:flex-row items-center justify-between gap-4">
                        <div className="space-y-1 text-center sm:text-left">
                          <span className="text-xs uppercase tracking-wider text-indigo-400 font-bold">
                            Comprehensive Scorecard
                          </span>
                          <h2 className="text-xl font-bold text-white">
                            Overall Score:{' '}
                            <span className="text-indigo-400">
                              {submissionResult.evaluation.final_score.toFixed(1)} / 100
                            </span>
                          </h2>
                          <p className="text-xs text-gray-400">
                            {submissionResult.evaluation.feedback_summary}
                          </p>
                        </div>

                        <div className="w-20 h-20 rounded-full border-4 border-indigo-500/40 flex items-center justify-center bg-indigo-950/40 shrink-0">
                          <span className="text-lg font-black text-indigo-300">
                            {Math.round(submissionResult.evaluation.final_score)}%
                          </span>
                        </div>
                      </div>

                      {/* 5-Part Rubric Breakdown */}
                      <div className="space-y-2">
                        <h4 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                          Multi-Dimensional Rubric (Phase 12 Scoring Engine)
                        </h4>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 font-mono text-xs">
                          <div className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg space-y-1">
                            <div className="flex justify-between text-gray-300">
                              <span>Correctness (35%)</span>
                              <span className="text-indigo-300 font-bold">
                                {submissionResult.evaluation.correctness_score.toFixed(1)} / 35
                              </span>
                            </div>
                            <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-indigo-500 rounded-full"
                                style={{
                                  width: `${(submissionResult.evaluation.correctness_score / 35) * 100}%`,
                                }}
                              />
                            </div>
                          </div>

                          <div className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg space-y-1">
                            <div className="flex justify-between text-gray-300">
                              <span>Algorithmic Approach (20%)</span>
                              <span className="text-indigo-300 font-bold">
                                {submissionResult.evaluation.algorithmic_score.toFixed(1)} / 20
                              </span>
                            </div>
                            <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-indigo-500 rounded-full"
                                style={{
                                  width: `${(submissionResult.evaluation.algorithmic_score / 20) * 100}%`,
                                }}
                              />
                            </div>
                          </div>

                          <div className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg space-y-1">
                            <div className="flex justify-between text-gray-300">
                              <span>Complexity & Efficiency (20%)</span>
                              <span className="text-indigo-300 font-bold">
                                {submissionResult.evaluation.complexity_score.toFixed(1)} / 20
                              </span>
                            </div>
                            <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-indigo-500 rounded-full"
                                style={{
                                  width: `${(submissionResult.evaluation.complexity_score / 20) * 100}%`,
                                }}
                              />
                            </div>
                          </div>

                          <div className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg space-y-1">
                            <div className="flex justify-between text-gray-300">
                              <span>Edge Cases (15%)</span>
                              <span className="text-indigo-300 font-bold">
                                {submissionResult.evaluation.edge_case_score.toFixed(1)} / 15
                              </span>
                            </div>
                            <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-indigo-500 rounded-full"
                                style={{
                                  width: `${(submissionResult.evaluation.edge_case_score / 15) * 100}%`,
                                }}
                              />
                            </div>
                          </div>

                          <div className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg space-y-1 sm:col-span-2">
                            <div className="flex justify-between text-gray-300">
                              <span>Code Quality & Style (10%)</span>
                              <span className="text-indigo-300 font-bold">
                                {submissionResult.evaluation.code_quality_score.toFixed(1)} / 10
                              </span>
                            </div>
                            <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-indigo-500 rounded-full"
                                style={{
                                  width: `${(submissionResult.evaluation.code_quality_score / 10) * 100}%`,
                                }}
                              />
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Complexity Telemetry & Big-O */}
                      <div className="p-3 bg-gray-950 border border-gray-800 rounded-lg space-y-2">
                        <div className="flex items-center gap-1.5 text-xs font-semibold text-gray-300">
                          <Cpu size={14} className="text-indigo-400" />
                          Static Complexity Analysis
                        </div>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                          <div>
                            <span className="text-gray-500 block text-[10px]">DETECTED TIME</span>
                            <span className="text-indigo-300 font-bold">
                              {submissionResult.evaluation.complexity_analysis.detected_time}
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-500 block text-[10px]">DETECTED SPACE</span>
                            <span className="text-indigo-300 font-bold">
                              {submissionResult.evaluation.complexity_analysis.detected_space}
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-500 block text-[10px]">LOOP DEPTH</span>
                            <span className="text-indigo-300 font-bold">
                              {submissionResult.evaluation.complexity_analysis.loop_nesting_depth}
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-500 block text-[10px]">OPTIMALITY</span>
                            <span
                              className={
                                submissionResult.evaluation.complexity_analysis.is_optimal
                                  ? 'text-emerald-400 font-bold'
                                  : 'text-amber-400 font-bold'
                              }
                            >
                              {submissionResult.evaluation.complexity_analysis.is_optimal
                                ? 'Optimal'
                                : 'Sub-Optimal'}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Strengths & Improvements */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="p-3 bg-emerald-950/20 border border-emerald-800/30 rounded-lg space-y-1.5">
                          <div className="text-xs font-semibold text-emerald-400 flex items-center gap-1">
                            <CheckCircle2 size={13} /> Strengths
                          </div>
                          <ul className="list-disc list-inside space-y-1 text-xs text-emerald-200/90">
                            {submissionResult.evaluation.strengths.map((s, i) => (
                              <li key={i}>{s}</li>
                            ))}
                          </ul>
                        </div>

                        <div className="p-3 bg-amber-950/20 border border-amber-800/30 rounded-lg space-y-1.5">
                          <div className="text-xs font-semibold text-amber-400 flex items-center gap-1">
                            <AlertTriangle size={13} /> Growth Areas
                          </div>
                          <ul className="list-disc list-inside space-y-1 text-xs text-amber-200/90">
                            {submissionResult.evaluation.improvements.map((imp, i) => (
                              <li key={i}>{imp}</li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      {/* Evidence Ledger */}
                      {submissionResult.evaluation.evidence_ledger &&
                        submissionResult.evaluation.evidence_ledger.length > 0 && (
                          <div className="space-y-2">
                            <h4 className="text-xs font-bold uppercase tracking-wider text-gray-400">
                              Phase 12 Evidence Ledger (Observed vs Inferred Claims)
                            </h4>
                            <div className="space-y-1.5">
                              {submissionResult.evaluation.evidence_ledger.map((ev, i) => (
                                <div
                                  key={i}
                                  className="p-2.5 bg-gray-950 border border-gray-800 rounded-lg text-xs space-y-1 font-mono"
                                >
                                  <div className="flex items-center justify-between">
                                    <span className="text-gray-200 font-semibold">{ev.claim}</span>
                                    <span
                                      className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                                        ev.classification === 'OBSERVED'
                                          ? 'bg-emerald-900/40 text-emerald-300'
                                          : 'bg-indigo-900/40 text-indigo-300'
                                      }`}
                                    >
                                      {ev.classification}
                                    </span>
                                  </div>
                                  <div className="text-gray-400 text-[11px] font-sans">
                                    {ev.evidence}
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                    </>
                  )}
                </div>
              )}

              {/* TERMINAL STDOUT/STDERR */}
              {bottomTab === 'terminal' && (
                <div className="p-3 bg-black rounded-lg font-mono text-xs text-gray-300 space-y-2 min-h-[160px] border border-gray-800">
                  <div className="text-gray-500 font-bold border-b border-gray-900 pb-1">
                    Process Sandbox Console Output
                  </div>
                  {executionResult?.stdout ? (
                    <div>
                      <span className="text-emerald-400 block font-semibold mb-1">STDOUT:</span>
                      <pre className="text-gray-200 whitespace-pre-wrap">{executionResult.stdout}</pre>
                    </div>
                  ) : null}
                  {executionResult?.stderr ? (
                    <div>
                      <span className="text-rose-400 block font-semibold mb-1">STDERR:</span>
                      <pre className="text-rose-300 whitespace-pre-wrap">{executionResult.stderr}</pre>
                    </div>
                  ) : null}
                  {!executionResult?.stdout && !executionResult?.stderr && (
                    <div className="text-gray-600 italic">No output captured from execution stdout/stderr.</div>
                  )}
                </div>
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
