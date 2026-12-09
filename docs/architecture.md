# System Architecture Specification

## AI Interview Intelligence & Coaching Platform

**Document Status:** Approved Architecture Blueprint  
**Phase:** Phase 0 — Master Planning & Specification  
**Classification:** Technical Architecture Document (TAD)  

---

## 1. High-Level System Architecture

The AI Interview Intelligence platform is designed on a **clean, layered, decoupled architecture** enforcing strict separation of concerns. The platform prevents the common antipattern of monolithic route handlers or direct LLM-to-frontend coupling.

```mermaid
graph TB
    subgraph Client Tier ["Client Tier (Browser / React SPA)"]
        UI[React 18 + TypeScript + Tailwind CSS]
        State[Zustand / React Query State Management]
        Monaco[Monaco Code Editor]
        AudioClient[Web Audio API / MediaRecorder]
        UI --> State
        UI --> Monaco
        UI --> AudioClient
    end

    subgraph Gateway ["Transport & Security Gateway"]
        HTTPS[HTTPS REST API]
        WSS[WSS WebSocket Connection]
    end

    subgraph Backend Tier ["Backend Tier (FastAPI Async Server)"]
        subgraph APILayer ["API Routing & Validation Layer"]
            AuthRoutes["/api/v1/auth"]
            ProfileRoutes["/api/v1/profile"]
            ResumeRoutes["/api/v1/resumes"]
            JobRoutes["/api/v1/jobs"]
            SkillRoutes["/api/v1/skills"]
            InterviewRoutes["/api/v1/interviews"]
            EvalRoutes["/api/v1/evaluations"]
            AnalyticsRoutes["/api/v1/analytics"]
            RoadmapRoutes["/api/v1/roadmaps"]
            CodingRoutes["/api/v1/coding (Adv)"]
            VoiceRoutes["/api/v1/voice (Adv)"]
        end

        subgraph ServiceLayer ["Business Logic & Service Layer"]
            AuthSvc[Auth Service]
            ProfileSvc[Profile Service]
            ResumeSvc[Resume Service]
            JobSvc[Job Service]
            SkillSvc[Skill Gap Service]
            InterviewSvc[Interview Orchestrator Service]
            EvalSvc[Evaluation & Scoring Service]
            AnalyticsSvc[Analytics Service]
            RoadmapSvc[Roadmap Service]
            SandboxSvc[Coding Sandbox Service]
            VoiceSvc[Voice Processing Service]
        end

        subgraph AILayer ["AI & Intelligence Engine"]
            ContextBuilder[Context & Prompt Builder]
            LLMOrchestrator[Model Provider Abstraction Layer]
            SchemaValidator[Structured Output Parser & Validator]
            ScoringEngine[Deterministic Mathematical Scoring Engine]
            RAGEngine[RAG Grounding & Retrieval Engine]
        end
    end

    subgraph IsolationTier ["Execution Sandbox Tier (Advanced)"]
        DockerHost[Isolated Container Worker]
        Firewall[No-Network / Memory / CPU Jails]
    end

    subgraph DataTier ["Persistence & Storage Tier"]
        Postgres[(PostgreSQL 16 Relational DB)]
        VectorDB[(pgvector / Dense Embedding Index)]
        LocalStorage[(Encrypted Local / S3 Object Storage)]
    end

    Client Tier --> Gateway
    HTTPS --> APILayer
    WSS --> APILayer

    APILayer --> ServiceLayer
    ServiceLayer --> AILayer
    ServiceLayer --> Postgres
    ServiceLayer --> LocalStorage
    SandboxSvc --> IsolationTier
    RAGEngine --> VectorDB
```

---

## 2. Layered Architectural Decomposition

### 2.1 Layer Responsibilities & Boundaries

```
┌────────────────────────────────────────────────────────────┐
│ 1. API Route Layer (FastAPI)                               │
│    • Request validation (Pydantic v2 schemas)              │
│    • Authentication & Authorization enforcement            │
│    • Rate limiting & HTTP status code mapping              │
│    • NO business logic, NO direct SQL queries              │
└────────────────────────────┬───────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────┐
│ 2. Service Layer (Domain Logic)                            │
│    • Pure Python business logic orchestration              │
│    • Transaction lifecycle management                      │
│    • Inter-service communication & workflow coordination   │
│    • Invocation of AI engines and data persistence         │
└────────────────────────────┬───────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────┐
│ 3. AI & Intelligence Layer                                 │
│    • Prompt template compilation & versioning              │
│    • LLM provider agnostic interfaces (OpenAI / Gemini)    │
│    • Structured JSON schema enforcement & retry loops      │
│    • Grounding retrieval and RAG context injection         │
│    • Deterministic scoring computation                     │
└────────────────────────────┬───────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────┐
│ 4. Data Access Layer (SQLAlchemy 2.0 Async ORM)            │
│    • Typed entity models and repositories                  │
│    • Query optimization, eager loading, indexing           │
│    • Safe parameterized SQL execution                      │
└────────────────────────────────────────────────────────────┘
```

---

## 3. Frontend Architecture (React + TypeScript)

### 3.1 Directory Structure & Organization
```
frontend/
├── src/
│   ├── assets/              # Static branding, vector graphics, icons
│   ├── components/          # Reusable UI component library
│   │   ├── common/          # Buttons, Modals, Badges, Tooltips, Loaders
│   │   ├── layout/          # Navbar, Sidebar, PageContainer, Footer
│   │   ├── forms/           # InputField, FileUpload, SelectDropdown
│   │   ├── interview/       # ChatBubble, QuestionCard, Timer, CodeEditor
│   │   ├── evaluation/      # ScoreCard, RadarChart, BreakdownTable
│   │   └── roadmap/         # MilestoneCard, StepTimeline, CheckboxTree
│   ├── pages/               # Route-level page views
│   │   ├── LandingPage.tsx
│   │   ├── LoginPage.tsx
│   │   ├── RegisterPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── ProfilePage.tsx
│   │   ├── ResumeUploadPage.tsx
│   │   ├── JobAnalysisPage.tsx
│   │   ├── SkillGapPage.tsx
│   │   ├── InterviewSetupPage.tsx
│   │   ├── TextInterviewPage.tsx
│   │   ├── CodingInterviewPage.tsx
│   │   ├── VoiceInterviewPage.tsx
│   │   ├── EvaluationReportPage.tsx
│   │   ├── RoadmapPage.tsx
│   │   └── AnalyticsPage.tsx
│   ├── hooks/               # Custom React hooks (useAuth, useInterview, useTimer)
│   ├── context/             # Global contexts (AuthContext, ThemeContext)
│   ├── services/            # Axios/Fetch HTTP and WebSocket client wrappers
│   │   ├── api.ts           # Central Axios instance with JWT interceptors
│   │   ├── authService.ts
│   │   ├── resumeService.ts
│   │   ├── interviewService.ts
│   │   └── analyticsService.ts
│   ├── types/               # TypeScript interfaces matching backend Pydantic models
│   │   ├── auth.ts
│   │   ├── profile.ts
│   │   ├── interview.ts
│   │   ├── evaluation.ts
│   │   └── roadmap.ts
│   ├── utils/               # Formatting, date helpers, scoring math helpers
│   ├── App.tsx              # React Router configuration & route guards
│   └── main.tsx             # Application bootstrap
```

### 3.2 Key Frontend Technical Decisions
1. **TypeScript Strict Mode:** Enforces 100% type safety across API contracts, eliminating runtime type errors.
2. **React Query (`@tanstack/react-query`):** Handles server-state caching, optimistic updates, background refetching, and query invalidation.
3. **Zustand:** Provides lightweight, boilerplate-free state management for active interview session state, timers, and editor settings.
4. **Tailwind CSS & Design Tokens:** Clean utility-based design system with standard typography, slate/indigo dark mode, smooth transitions, and high visual polish.
5. **Recharts:** High-performance SVG-based charts for performance radar graphs, score progress over time, and weakness distribution.

---

## 4. Backend Architecture (FastAPI + Async Python)

### 4.1 Target Directory Layout
```
backend/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── auth.py
│   │   │   │   ├── profile.py
│   │   │   │   ├── resumes.py
│   │   │   │   ├── jobs.py
│   │   │   │   ├── skills.py
│   │   │   │   ├── interviews.py
│   │   │   │   ├── evaluations.py
│   │   │   │   ├── analytics.py
│   │   │   │   ├── roadmaps.py
│   │   │   │   ├── coding.py       # [Advanced]
│   │   │   │   └── voice.py        # [Advanced]
│   │   │   └── router.py           # API v1 central router aggregation
│   │   └── deps.py                 # Dependency injection (DB session, current_user)
│   ├── core/
│   │   ├── config.py               # Pydantic BaseSettings (.env loading)
│   │   ├── security.py             # JWT token creation/verification, password hashing
│   │   ├── exceptions.py           # Custom application domain exceptions
│   │   └── logging.py              # Structured JSON logging configuration
│   ├── db/
│   │   ├── base.py                 # SQLAlchemy declarative Base class
│   │   └── session.py              # Async engine and sessionmaker configuration
│   ├── models/                     # SQLAlchemy ORM database models
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── resume.py
│   │   ├── job.py
│   │   ├── skill.py
│   │   ├── interview.py
│   │   ├── question.py
│   │   ├── answer.py
│   │   ├── evaluation.py
│   │   ├── roadmap.py
│   │   └── progress.py
│   ├── schemas/                    # Pydantic request, response, and LLM schemas
│   │   ├── auth.py
│   │   ├── profile.py
│   │   ├── resume.py
│   │   ├── job.py
│   │   ├── skill.py
│   │   ├── interview.py
│   │   ├── evaluation.py
│   │   └── roadmap.py
│   ├── services/                   # Business logic layer
│   │   ├── auth_service.py
│   │   ├── profile_service.py
│   │   ├── resume_service.py
│   │   ├── job_service.py
│   │   ├── skill_service.py
│   │   ├── interview_service.py
│   │   ├── evaluation_service.py
│   │   ├── analytics_service.py
│   │   ├── roadmap_service.py
│   │   ├── coding_service.py       # [Advanced]
│   │   └── voice_service.py        # [Advanced]
│   ├── ai/                         # AI & LLM orchestration subsystem
│   │   ├── providers/              # Model provider abstraction
│   │   │   ├── base.py             # Abstract Base LLM Client
│   │   │   ├── openai_provider.py
│   │   │   └── gemini_provider.py
│   │   ├── prompts/                # Versioned prompt templates
│   │   │   ├── resume_prompts.py
│   │   │   ├── job_prompts.py
│   │   │   ├── interview_prompts.py
│   │   │   ├── evaluation_prompts.py
│   │   │   └── roadmap_prompts.py
│   │   ├── extractors/             # Document & text parsing
│   │   │   ├── pdf_extractor.py
│   │   │   └── docx_extractor.py
│   │   ├── rag/                    # Grounded knowledge retrieval
│   │   │   ├── embeddings.py
│   │   │   ├── vector_store.py
│   │   │   └── retriever.py
│   │   └── scoring/                # Deterministic mathematical calculation
│   │       └── score_calculator.py
│   └── main.py                     # FastAPI application bootstrap & middleware
├── alembic/                        # Database migration scripts
├── tests/                          # Automated unit, service, and API tests
├── pyproject.toml
└── requirements.txt
```

---

## 5. End-to-End Data & Intelligence Workflows

### 5.1 Resume Ingestion & Intelligence Pipeline
```mermaid
sequenceDiagram
    autonumber
    actor Candidate as Candidate (Browser)
    participant API as FastAPI /api/v1/resumes
    participant ResumeSvc as ResumeService
    participant Extractor as PyMuPDF / docx Parser
    participant LLM as LLM Structured Extractor
    participant DB as PostgreSQL

    Candidate->>API: Upload File (PDF/DOCX) + Auth Bearer
    API->>ResumeSvc: Validate file size (≤5MB), MIME type & magic bytes
    ResumeSvc->>Extractor: Extract raw text & structural layout
    Extractor-->>ResumeSvc: Cleaned raw text representation
    ResumeSvc->>LLM: Ingest text + Request CandidateProfileSchema (JSON)
    LLM-->>ResumeSvc: Structured JSON (Skills, Work Experience, Projects, Education)
    ResumeSvc->>ResumeSvc: Canonicalize skills against Master Tech Taxonomy
    ResumeSvc->>DB: Persist Resume, CandidateSkills, Projects, Education records
    DB-->>ResumeSvc: Entity IDs & Timestamps
    ResumeSvc-->>API: Structured Candidate Intelligence Representation
    API-->>Candidate: 201 Created + Resume Intelligence Overview
```

---

### 5.2 Dynamic Interview Generation & Turn Execution Pipeline
```mermaid
sequenceDiagram
    autonumber
    actor Candidate as Candidate
    participant Session as TextInterviewPage
    participant API as FastAPI /api/v1/interviews
    participant IntSvc as InterviewService
    participant CtxBuilder as AI Context Builder
    participant LLM as LLM Orchestrator
    participant DB as PostgreSQL

    Candidate->>API: POST /interviews/generate (Job ID, Resume ID, Difficulty, Type)
    API->>IntSvc: Assemble contextual profile
    IntSvc->>DB: Fetch Candidate Skills, Target Job Skills, Skill Gaps, History
    DB-->>IntSvc: Historical weak areas & candidate context
    IntSvc->>CtxBuilder: Build grounded prompt (Targeting weak areas & JD skills)
    CtxBuilder->>LLM: Generate structured QuestionPlanSchema
    LLM-->>IntSvc: Validated Questions (Technical, Behavioral, Project Deep-dive)
    IntSvc->>DB: Save Interview Session & Initial Question records
    IntSvc-->>API: Interview Session Initialized
    API-->>Session: 200 OK + Question 1 Payload

    loop Interview Conversation Turn
        Candidate->>Session: Types & submits Answer for Question N
        Session->>API: POST /interviews/{id}/questions/{q_id}/answer
        API->>IntSvc: Process Candidate Answer
        IntSvc->>DB: Store Answer text & timestamp
        IntSvc->>CtxBuilder: Build Follow-up / Next Question Context
        CtxBuilder->>LLM: Evaluate need for follow-up or fetch next question
        LLM-->>IntSvc: Next Question / Follow-up Payload
        IntSvc-->>API: Return next active question
        API-->>Session: 200 OK + Next Question
    end
```

---

### 5.3 AI Evaluation & Mathematical Scoring Pipeline
```mermaid
sequenceDiagram
    autonumber
    actor Candidate as Candidate
    participant API as FastAPI /api/v1/evaluations
    participant EvalSvc as EvaluationService
    participant LLM as LLM Evaluator
    participant MathEngine as Deterministic Score Calculator
    participant RoadmapSvc as RoadmapService
    participant DB as PostgreSQL

    Candidate->>API: POST /evaluations/submit/{interview_id}
    API->>EvalSvc: Trigger Comprehensive Session Evaluation
    EvalSvc->>DB: Fetch all Questions, Answers, Job Spec, Candidate Profile
    DB-->>EvalSvc: Complete Interview Transcript & Context

    loop For each Question & Answer Pair
        EvalSvc->>LLM: Ingest (Question, Context, Candidate Answer, Ideal Rubric)
        LLM-->>EvalSvc: Structured Criteria Scores (Correctness, Depth, Relevance, Problem Solving, Communication: 0-100) + Evidence Quotes + Missing Concepts
    end

    EvalSvc->>MathEngine: Calculate Weighted Scores per Question & Session Overall: (Score = 0.30*Corr + 0.20*Depth + 0.20*Rel + 0.15*PS + 0.15*Comm)
    MathEngine-->>EvalSvc: Validated Numerical Scores (Zero LLM math hallucination)
    EvalSvc->>DB: Persist Evaluation, QuestionScore, Weakness records
    EvalSvc->>RoadmapSvc: Ingest Identified Weaknesses & Gaps
    RoadmapSvc->>LLM: Generate Tailored Study Roadmap with Milestones
    LLM-->>RoadmapSvc: Structured RoadmapSchema JSON
    RoadmapSvc->>DB: Persist Roadmap & RoadmapItem records
    EvalSvc-->>API: Complete Evaluation & Score Report
    API-->>Candidate: 200 OK + Comprehensive Analytics Report
```

---

## 6. Advanced Subsystems Architecture

### 6.1 Secure Coding Sandbox Architecture (Phase 15)
To safeguard the host environment, untrusted candidate code is never executed directly within the API server.

```mermaid
graph LR
    API[FastAPI Coding Endpoint] -->|Submit Code + Language + Tests| Worker[Sandbox Manager]
    Worker -->|Spawn Ephemeral Container| Docker[gVisor / Docker Container Sandbox]
    subgraph Isolated Container Jail
        Docker --> Limits[Resource Limits: 256MB RAM / 1 Core / 3s Timeout]
        Docker --> RootFS[Read-Only Filesystem Mount]
        Docker --> Net[Network Disabled --net=none]
        Docker --> Runner[Code Runner Script]
    end
    Runner -->|Execute Public + Hidden Tests| Output[Stdout / Stderr / Execution Time]
    Output --> Worker
    Worker -->|Parse Results & Diff| API
```

---

### 6.2 Grounded RAG Knowledge Engine (Phase 14)
```mermaid
graph TD
    Docs[CS Fundamentals Corpus: DSA, OS, DBMS, CN, System Design] --> Ingest[Text Chunking & Preprocessing]
    Ingest --> Embed[Text Embeddings Model]
    Embed --> VStore[(pgvector Vector Store)]

    Question[Generated Technical Question] --> QEmbed[Embed Query]
    QEmbed --> VSearch[Similarity Search & Cosine Distance]
    VStore --> VSearch
    VSearch --> Rerank[Rerank & Top-K Context Assembly]
    Rerank --> Prompt[Grounding Context Augmentation]
    Prompt --> Evaluator[LLM Answer Grader]
    Evaluator --> GroundedFeedback[Hallucination-Free Feedback]
```

---

### 6.3 Real-time Voice & Speech Pipeline (Phase 16)
```mermaid
sequenceDiagram
    actor User as Candidate Browser
    participant WSS as WebSocket Handler
    participant VoiceSvc as Voice Processing Service
    participant STT as Whisper / Speech-to-Text Engine
    participant LLM as LLM Orchestrator (Streaming)
    participant TTS as Fast TTS Synthesis Engine

    User->>WSS: Stream Audio Chunks (Opus/PCM WebM)
    WSS->>VoiceSvc: Buffer audio stream
    VoiceSvc->>STT: Transcribe Audio Buffer
    STT-->>VoiceSvc: Final Candidate Transcript
    VoiceSvc->>LLM: Generate Interview Response (Stream tokens)
    loop Token Stream
        LLM-->>VoiceSvc: Sentence Token Chunk
        VoiceSvc->>TTS: Synthesize Audio Chunk (MP3/WAV)
        TTS-->>WSS: Binary Audio Frame
        WSS-->>User: Stream Audio to AudioContext
    end
```

---

## 7. Scalability, Performance & Reliability Strategy

| Component | Architecture Strategy | Failure Mode & Mitigation |
|---|---|---|
| **API Web Tier** | Stateless FastAPI instances running under Uvicorn/Gunicorn behind Nginx reverse proxy. | Horizontal auto-scaling; zero shared in-memory state. |
| **Database Tier** | PostgreSQL with connection pooling (`asyncpg`), indexed foreign keys, optimized query execution. | Connection pool saturation prevented by pool size boundaries (e.g., max 20 connections per worker). |
| **LLM Tier** | Provider abstraction with exponential backoff retries, token usage estimation, and fallback provider switching. | Rate limits handled via queue buffering and automatic retry; circuit breakers prevent API lockups. |
| **Parsing & Heavy AI** | Asynchronous task delegation to avoid blocking the main async event loop. | Worker crash isolation; job failure captured and reported to user with descriptive retry prompt. |
| **Memory & Storage** | Ephemeral file cleanup post-parsing; raw resume files stored securely in isolated storage with signed access URLs. | Local disk bloat eliminated via lifecycle cleanup handlers. |
