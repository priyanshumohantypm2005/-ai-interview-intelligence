# Requirements Specification

## AI Interview Intelligence & Coaching Platform

**Document Status:** Approved Architecture Blueprint  
**Phase:** Phase 0 — Master Planning & Specification  
**Classification:** Technical Requirements Document (TRD)  

---

## 1. Problem Statement

Technical interview preparation today suffers from three fundamental structural flaws:

1. **Generic, One-Size-Fits-All Content:** Existing platforms offer static problem sets and generic mock interviews that disregard the candidate's unique resume, target job description (JD), and specific skill gaps. Candidates waste time practicing irrelevant material or miss company-specific nuances.
2. **Superficial Feedback & Chatbot Hallucination:** Mainstream AI interview tools act as shallow conversational chatbots. They lack structured evaluation rubrics, provide vague compliments ("good job!"), or produce hallucinated scoring without grounded evidence, actionable breakdown, or reproducible grading.
3. **No Continuous Intelligence Loop:** Traditional preparation is episodic. Performance in one mock interview does not dynamically feed into future sessions, leaving candidates without an evolving diagnosis of strengths, weaknesses, or an adaptive, personalized learning roadmap.

---

## 2. Target Users & Stakeholders

| User Persona | Profile & Needs | Primary Goal |
|---|---|---|
| **Undergraduate / Fresh Graduate (e.g., Final Year B.Tech)** | Strong foundational theory, minimal production experience, unsure of resume alignment with entry-level job descriptions. | Identify resume gaps, practice core CS fundamentals + DSA + projects, gain confidence through realistic mock interviews. |
| **Early to Mid-Career Software Engineer** | Transitioning roles or preparing for specialized technical tracks (Full-Stack, Backend, AI/ML, DevOps). | Focus on specific skill gaps against target JDs, practice advanced system design/behavioral/coding topics, receive structured scoring. |
| **Technical Interviewer / Academic Evaluator** | Reviewing candidate performance or evaluating platform rigor during FYP defenses. | Audit objective scoring metrics, review grounded feedback rubrics, inspect candidate progression analytics. |

---

## 3. Product Vision & Value Proposition

The **AI Interview Intelligence & Coaching Platform** is an end-to-end, adaptive interview preparation ecosystem that maintains an **evolving, longitudinal understanding of the candidate**.

Unlike generic LLM wrappers, the platform operates as a multi-stage cognitive intelligence engine:
```
Candidate Profile + Resume + Target Job Description
                     ↓
          Skill Gap Intelligence
                     ↓
         Personalized Interview Plan
                     ↓
          Multi-Modal Interview Session
                     ↓
     Deterministic + AI Scoring & Evaluation
                     ↓
      Weakness Diagnosis & Personalized Roadmap
                     ↓
        Continuous Adaptive Feedback Loop
```

---

## 4. Functional Requirements (FR)

Requirements are categorized by major system modules and prioritized across lifecycle tiers:
- **[MVP]**: Phase 0 to Phase 14 core capabilities.
- **[ADVANCED]**: Phase 15 to Phase 17 multimodal and execution capabilities.
- **[FUTURE]**: Post-Phase 19 enterprise extensions.

---

### Module A — User Management & Identity
- **FR-A01 [MVP]:** User registration with email, password, and profile metadata.
- **FR-A02 [MVP]:** Secure password hashing using Argon2id / bcrypt with salt.
- **FR-A03 [MVP]:** JWT-based authentication (short-lived access tokens + secure refresh token rotation).
- **FR-A04 [MVP]:** Role-based authorization & strict resource ownership verification.
- **FR-A05 [MVP]:** Profile management (contact info, education, target roles, experience level, preferences).
- **FR-A06 [MVP]:** Account settings, security session revocation, and data export/deletion.

---

### Module B — Candidate Intelligence & Resume Ingestion
- **FR-B01 [MVP]:** Secure upload of candidate resumes in PDF (`.pdf`) and DOCX (`.docx`) formats.
- **FR-B02 [MVP]:** File validation (MIME-type sniffing, magic byte checks, size restriction ≤ 5 MB).
- **FR-B03 [MVP]:** Deterministic text and layout extraction using PyMuPDF (`fitz`) and `python-docx`.
- **FR-B04 [MVP]:** Section detection (Education, Work Experience, Projects, Technical Skills, Certifications, Achievements).
- **FR-B05 [MVP]:** Structured entity extraction using validated schema parsing (Pydantic).
- **FR-B06 [MVP]:** Skill canonicalization and normalization against a standard tech taxonomy.
- **FR-B07 [MVP]:** Extraction of project scopes, tech stacks, quantifiable achievements, and experience timelines.

---

### Module C — Job Intelligence & Role Parsing
- **FR-C01 [MVP]:** Input of target Job Descriptions (JD) via raw text pasting or structured input.
- **FR-C02 [MVP]:** Extraction of target role metadata (Title, Seniority Level, Industry, Domain).
- **FR-C03 [MVP]:** Extraction and separation of **Required (Mandatory)** skills vs. **Preferred (Nice-to-have)** skills.
- **FR-C04 [MVP]:** Extraction of core technical responsibilities, tools, frameworks, and database expectations.
- **FR-C05 [MVP]:** Normalization of job skills to enable deterministic matching against candidate skills.

---

### Module D — Skill Gap Intelligence
- **FR-D01 [MVP]:** Multi-tier comparison between Candidate Skills and Job Description Requirements:
  1. *Exact string matching* against normalized skill ontology.
  2. *Semantic similarity* matching via dense embeddings.
  3. *Contextual LLM reasoning* for experience depth verification.
- **FR-D02 [MVP]:** 4-tier skill classification:
  - **Strong:** Explicit candidate evidence matching or exceeding requirement depth.
  - **Moderate:** Demonstrated familiarity or related tech stack; minor depth gap.
  - **Weak:** Superficial mention without substantial project/work application.
  - **Missing:** Required skill entirely absent from candidate profile/resume.
- **FR-D03 [MVP]:** Explainable gap report outlining exact rationale for each categorization with evidence excerpts.

---

### Module E — AI Interview Generation & Orchestration
- **FR-E01 [MVP]:** Dynamic interview plan synthesis combining:
  - Candidate profile & resume projects.
  - Job description requirements.
  - Identified skill gaps (prioritizing Weak and Missing areas).
  - Selected interview type and difficulty level (Junior, Mid, Senior).
  - Historical interview performance and past mistakes.
- **FR-E02 [MVP]:** Category support:
  - Technical Core (DSA, DBMS, OS, CN, OOP, System Design, AI/ML).
  - Programming & Framework-specific concepts.
  - Resume & Project Deep Dives (probing candidate claims).
  - Behavioral & Situational (STAR methodology).
  - Role-specific scenario analysis.
- **FR-E03 [MVP]:** Dynamic contextual follow-up question generation based on candidate answers.
- **FR-E04 [MVP]:** Anti-duplication mechanisms to avoid repeating previously asked questions across sessions.

---

### Module F — Interview Modes
- **FR-F01 [MVP]:** **Text Interview Mode:** Conversational turn-based interface with markdown and code snippet support.
- **FR-F02 [ADVANCED]:** **Coding Interview Mode:** In-browser Monaco editor, multi-language support (Python, Java, C++, JS), test case execution, runtime and memory metrics via isolated sandbox.
- **FR-F03 [ADVANCED]:** **Voice Interview Mode:** Real-time speech-to-text (STT) capture, interview orchestrator turn management, low-latency text-to-speech (TTS) audio streaming.
- **FR-F04 [MVP]:** Mock Interview Mode (full timed end-to-end simulation) and Role-Specific Drills (focused topic drills).

---

### Module G — AI Evaluation & Scoring Engine
- **FR-G01 [MVP]:** Multi-dimensional rubric scoring for every answer:
  - **Correctness (30%)**: Technical precision and factual accuracy.
  - **Technical Depth (20%)**: Understanding of underlying mechanics, trade-offs, edge cases.
  - **Relevance (20%)**: Direct alignment with the specific question asked.
  - **Problem Solving (15%)**: Logical structuring, reasoning process, decomposition.
  - **Communication (15%)**: Clarity, conciseness, structured delivery.
- **FR-G02 [MVP]:** Hybrid grading architecture:
  - LLM evaluates qualitative criteria and generates structured JSON evidence (points, missing elements, misconceptions).
  - Application layer computes deterministic mathematical weighted scores (preventing LLM arithmetic hallucination).
- **FR-G03 [MVP]:** Structured comprehensive session report with actionable feedback, positive highlights, and ideal answers.

---

### Module H — Analytics & Longitudinal Progress Intelligence
- **FR-H01 [MVP]:** Aggregated metrics dashboard: Overall Readiness Score, Category-specific Scores, Interview History.
- **FR-H02 [MVP]:** Longitudinal tracking: Score progression over time across interview sessions.
- **FR-H03 [MVP]:** Persistent Weakness and Strength Frequency tracking.
- **FR-H04 [MVP]:** Radar chart visualizer for multi-axis competencies (Core CS, System Design, Communication, Problem Solving).

---

### Module I — AI Coaching & Personalized Study Roadmaps
- **FR-I01 [MVP]:** Automatic generation of prioritized action items following interview evaluations.
- **FR-I02 [MVP]:** Step-by-step modular learning roadmap targeting identified skill gaps and repeated mistakes.
- **FR-I03 [MVP]:** Structured roadmap milestones with topic summaries, curated study resources, practice prompts, and verification quizzes.
- **FR-I04 [MVP]:** Roadmap progress tracking (mark items as In Progress, Completed, Mastered).

---

### Module J — Grounded RAG Knowledge Engine
- **FR-J01 [MVP]:** Curated knowledge repository covering CS fundamentals (DSA, OS, DBMS, CN, OOP, System Design, SQL).
- **FR-J02 [MVP]:** Chunking, dense vector embeddings, vector retrieval, and reranking.
- **FR-J03 [MVP]:** Grounded question generation and answer verification to eliminate LLM factual hallucinations.

---

### Module K — Secure Coding Sandbox
- **FR-K01 [ADVANCED]:** Multi-language code execution engine (Python, C++, Java, JavaScript).
- **FR-K02 [ADVANCED]:** Sandboxed execution with strict resource limits (cgroups, RAM ≤ 256MB, CPU ≤ 1 core, timeout ≤ 3s, no network, read-only root FS).
- **FR-K03 [ADVANCED]:** Automated public and hidden test case evaluation, diff generation, time/memory profiling.

---

### Module L — Voice & Speech Intelligence
- **FR-L01 [ADVANCED]:** Client-side audio recording and chunk streaming.
- **FR-L02 [ADVANCED]:** Fast Speech-to-Text transcription with confidence scoring.
- **FR-L03 [ADVANCED]:** Natural Text-to-Speech synthesis with interruption handling.

---

### Module M — Communication & Presentation Analysis
- **FR-M01 [ADVANCED]:** Acoustic and linguistic metric extraction: Speaking rate (WPM), pause frequency, filler word count ("um", "uh", "like"), response conciseness.
- **FR-M02 [ADVANCED]:** Presentation signal tracking: Camera framing, face presence, gaze stability.
- **FR-M03 [ADVANCED]:** Strict ethical and scientific boundaries: Explicit disclaimer that presentation metrics measure observable behavioral signals, NOT internal emotion, honesty, or psychological traits.

---

## 5. Non-Functional Requirements (NFR)

| Dimension | Target Specification |
|---|---|
| **Security** | OWASP Top 10 compliance, Argon2id/bcrypt password hashing, stateless JWT with secure expiry, CORS strict origin validation, parameterized queries (SQLAlchemy ORM), prompt injection sanitization, zero execution of untrusted code on host OS. |
| **Performance** | API response latency (p95) < 250ms for non-LLM endpoints; streaming TTFT (Time to First Token) < 1.2s for LLM interactions; code execution turnaround < 4s. |
| **Reliability** | Graceful degradation on LLM API throttling/failure; automatic retry with exponential backoff; structured fallback outputs; 99.9% uptime target. |
| **Scalability** | Stateless API server design; database connection pooling (asyncpg/SQLAlchemy); asynchronous task queues for heavy parsing and AI orchestration. |
| **Maintainability** | Clean separation of concerns (API routes vs. Service layer vs. AI orchestration vs. Database repositories); strictly typed schemas (Pydantic v2 + TypeScript); modular architecture. |
| **Testability** | Unit test coverage ≥ 80% for core business logic, services, scoring formulas, and deterministic parsers; integration test suites for all API endpoint groups. |
| **Explainability** | Every score, gap classification, and coaching recommendation accompanied by cited textual evidence and breakdown rubrics. |
| **Privacy & GDPR** | User data ownership, single-click data export, hard deletion workflows, no training of public foundational models on private candidate resumes. |
| **Usability & A11y** | WCAG 2.1 AA compliance, keyboard navigability, high-contrast dark/light themes, responsive layout (desktop primary, mobile-friendly dashboard). |

---

## 6. Scope Boundaries & Lifecycle Tiers

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       TIER 1: MVP SCOPE                                 │
│  • User Auth & Profile Management      • Job Description Intelligence   │
│  • Resume Ingestion & Parsing (PDF/DOCX) • Skill Gap Engine (4 Levels)  │
│  • AI Interview Generation (Dynamic)   • Text Interview Engine          │
│  • Hybrid Scoring Rubric (5 Axes)      • Performance Analytics Dashboard│
│  • AI Coaching & Personalized Roadmap  • CS Fundamentals Grounded RAG   │
└─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    TIER 2: ADVANCED SCOPE                               │
│  • Secure Sandboxed Code Execution     • Multi-language Coding Platform │
│  • Full-Duplex Voice Interview (STT/TTS) • Communication Signal Metrics │
│  • Computer Vision Presentation Signals • Multi-Provider Model Switching│
└─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      TIER 3: FUTURE SCOPE                               │
│  • Enterprise Multi-Tenant Recruiter Mode • Live Human Co-Interviewing  │
│  • Peer-to-Peer Mock Exchange            • ATS API Direct Integrations  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 7. End-to-End User Journey

```mermaid
journey
    title Candidate Preparation Lifecycle
    section 1. Onboarding
      Sign up & verify identity: 5: Candidate
      Complete profile & preferences: 4: Candidate
    section 2. Intelligence Ingestion
      Upload Resume (PDF/DOCX): 5: Candidate, Platform
      Parse & extract skills/projects: 5: Platform
      Input Target Job Description: 5: Candidate
      Generate Skill Gap Report: 5: Platform
    section 3. Interview Simulation
      Select Mode & Difficulty: 5: Candidate
      Generate Adaptive Questions: 5: Platform
      Conduct Text/Coding/Voice Interview: 4: Candidate, Platform
    section 4. Assessment & Coaching
      Compute Hybrid Rubric Scores: 5: Platform
      Review Weakness & Evidence Breakdown: 5: Candidate
      Generate Dynamic Study Roadmap: 5: Platform
    section 5. Longitudinal Growth
      Complete Roadmap Milestones: 4: Candidate
      Launch Adaptive Follow-up Interview: 5: Candidate, Platform
```

---

## 8. Success & Acceptance Criteria

1. **Deterministic Scoring Reliability:** Zero arithmetic discrepancies between generated rubric scores and database persistence.
2. **Parsing Accuracy:** Accurate extraction of key sections and skills from standard single and two-column tech resumes (PDF/DOCX) ≥ 90%.
3. **Actionable Feedback:** 100% of generated interview evaluations provide concrete suggestions, specific error citations, and model answers.
4. **Sandboxed Security:** Zero breakout capability or host access from candidate code submissions in the coding environment.
5. **Interview Adaptability:** Demonstrated statistical increase in question allocation toward historical weak topics in consecutive interview sessions.
