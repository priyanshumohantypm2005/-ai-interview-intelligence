# API Specification & Contract Blueprint

## AI Interview Intelligence & Coaching Platform

**Document Status:** Approved Architecture Blueprint  
**Phase:** Phase 0 — Master Planning & Specification  
**Classification:** REST & WebSocket API Specification (OpenAPI Contract)  

---

## 1. Global API Standards & Conventions

### 1.1 Base URL & Versioning
- **Base Path:** `/api/v1`
- **Protocol:** HTTPS (Production) / HTTP (Local Dev)
- **Realtime Protocols:** WSS / WS

### 1.2 Headers & Content Negotiation
- **Standard Request Header:** `Content-Type: application/json`
- **File Upload Request Header:** `Content-Type: multipart/form-data`
- **Authentication Header:** `Authorization: Bearer <access_token>`

### 1.3 Standard Response Formats

#### Standard Success Envelope
```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```

#### Standard Error Envelope
```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Interview session with ID 'uuid' does not exist.",
    "details": {},
    "timestamp": "2026-08-24T12:00:00Z"
  }
}
```

#### Standard Paginated Envelope
```json
{
  "success": true,
  "data": {
    "items": [],
    "total": 42,
    "page": 1,
    "page_size": 10,
    "total_pages": 5
  }
}
```

---

## 2. API Endpoint Groups Overview

```
/api/v1
├── /auth            (Authentication & Token Management)
├── /profile         (Candidate Profile Management)
├── /resumes         (Resume Upload, Parsing & Structured Intelligence)
├── /jobs            (Job Description Parsing & Requirement Extraction)
├── /skills          (Skill Canonicalization & Gap Analysis Engine)
├── /interviews      (Interview Generation, Session Flow & Answer Ingestion)
├── /evaluations     (Multi-dimensional Grading & Mathematical Scoring)
├── /analytics       (Performance Metrics, Readiness & Longitudinal Trends)
├── /roadmaps        (Personalized Learning Roadmaps & Milestone Tracking)
├── /coding [Adv]    (Sandboxed Code Execution & Test Evaluation)
└── /voice [Adv]     (WebSocket Audio Stream Coordination)
```

---

## 3. Detailed Endpoint Contracts

### 3.1 Authentication (`/api/v1/auth`)

#### `POST /api/v1/auth/register`
- **Auth Required:** No
- **Purpose:** Register a new candidate account.
- **Request Body:**
  ```json
  {
    "email": "candidate@example.com",
    "password": "StrongPassword123!",
    "full_name": "Alex Mercer"
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "success": true,
    "data": {
      "user_id": "8f8c4e5e-63f2-4f36-a192-564ec5a86d2b",
      "email": "candidate@example.com",
      "role": "candidate",
      "access_token": "eyJhbGciOi...",
      "token_type": "bearer",
      "expires_in": 3600
    }
  }
  ```
- **Errors:** `400 Bad Request` (Email already registered, weak password), `422 Unprocessable Entity`.

#### `POST /api/v1/auth/login`
- **Auth Required:** No
- **Purpose:** Authenticate user and issue JWT access token.
- **Request Body:**
  ```json
  {
    "email": "candidate@example.com",
    "password": "StrongPassword123!"
  }
  ```
- **Response (200 OK):** JWT token pair + user profile summary.
- **Errors:** `401 Unauthorized` (Invalid credentials), `429 Too Many Requests` (Rate limit exceeded).

#### `GET /api/v1/auth/me`
- **Auth Required:** Yes (`Bearer`)
- **Purpose:** Return current authenticated user details and active session status.
- **Response (200 OK):** User ID, email, role, profile status.

---

### 3.2 Candidate Profile (`/api/v1/profile`)

#### `GET /api/v1/profile`
- **Auth Required:** Yes
- **Purpose:** Retrieve the candidate's biographical profile, target roles, and links.
- **Response (200 OK):** Profile details, experience level, target roles.

#### `PUT /api/v1/profile`
- **Auth Required:** Yes
- **Purpose:** Update candidate profile information.
- **Request Body:**
  ```json
  {
    "full_name": "Alex Mercer",
    "phone": "+1-555-0199",
    "target_role": "Backend Engineer (Python / Go)",
    "experience_level": "entry",
    "github_url": "https://github.com/alexmercer",
    "linkedin_url": "https://linkedin.com/in/alexmercer"
  }
  ```
- **Response (200 OK):** Updated profile record.

---

### 3.3 Resumes & Candidate Intelligence (`/api/v1/resumes`)

#### `POST /api/v1/resumes/upload`
- **Auth Required:** Yes
- **Purpose:** Upload, validate, parse, and extract structured candidate intelligence from a resume.
- **Request:** `multipart/form-data` with field `file` (`.pdf` or `.docx`, max 5MB).
- **Response (201 Created):**
  ```json
  {
    "success": true,
    "data": {
      "resume_id": "c7a84091-628d-4ad4-b15a-dfae72cf711d",
      "filename": "Alex_Mercer_Resume.pdf",
      "parsed_summary": {
        "education": [{"degree": "B.Tech Computer Science", "institution": "XYZ University", "year": 2026}],
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "React"],
        "projects": [{"title": "Distributed Task Queue", "tech_stack": ["Python", "Redis", "FastAPI"]}],
        "work_experience": []
      }
    }
  }
  ```
- **Errors:** `400 Bad Request` (Invalid file type/corrupt file), `413 Payload Too Large` (>5MB).

#### `GET /api/v1/resumes`
- **Auth Required:** Yes
- **Purpose:** List all uploaded resumes for the current user.

#### `GET /api/v1/resumes/{resume_id}`
- **Auth Required:** Yes
- **Purpose:** Retrieve parsed details and raw text of a specific resume.

#### `DELETE /api/v1/resumes/{resume_id}`
- **Auth Required:** Yes
- **Purpose:** Delete a resume and its local storage file.

---

### 3.4 Job Descriptions & Intelligence (`/api/v1/jobs`)

#### `POST /api/v1/jobs/analyze`
- **Auth Required:** Yes
- **Purpose:** Ingest, parse, and extract structured role expectations from raw job description text.
- **Request Body:**
  ```json
  {
    "title": "Junior Backend Engineer",
    "company": "Stripe",
    "seniority_level": "entry",
    "raw_description": "We are seeking a backend engineer proficient in Python, SQL, REST APIs..."
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "success": true,
    "data": {
      "job_id": "d1e2f3a4-b5c6-7d8e-9f0a-1b2c3d4e5f6a",
      "title": "Junior Backend Engineer",
      "extracted_skills": {
        "required": ["Python", "PostgreSQL", "REST APIs", "Git"],
        "preferred": ["Docker", "Redis", "Kafka"]
      },
      "responsibilities": ["Design clean APIs", "Optimize database queries"]
    }
  }
  ```

#### `GET /api/v1/jobs`
- **Auth Required:** Yes
- **Purpose:** List saved target job descriptions.

---

### 3.5 Skill Gap Intelligence (`/api/v1/skills`)

#### `POST /api/v1/skills/gap-analysis`
- **Auth Required:** Yes
- **Purpose:** Compare candidate resume skills against job requirements and generate a 4-tier gap report.
- **Request Body:**
  ```json
  {
    "resume_id": "c7a84091-628d-4ad4-b15a-dfae72cf711d",
    "job_id": "d1e2f3a4-b5c6-7d8e-9f0a-1b2c3d4e5f6a"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "success": true,
    "data": {
      "match_score": 78.5,
      "skill_breakdown": [
        {
          "skill": "Python",
          "classification": "strong",
          "evidence": "Built 2 production-grade backend projects with Python and FastAPI."
        },
        {
          "skill": "PostgreSQL",
          "classification": "moderate",
          "evidence": "Mentioned in resume; basic schema design evident."
        },
        {
          "skill": "Docker",
          "classification": "weak",
          "evidence": "Listed under tools but no project details demonstrating containerization."
        },
        {
          "skill": "Kafka",
          "classification": "missing",
          "evidence": "Required in job description, not found in candidate profile."
        }
      ]
    }
  }
  ```

---

### 3.6 Interview Generation & Sessions (`/api/v1/interviews`)

#### `POST /api/v1/interviews/generate`
- **Auth Required:** Yes
- **Purpose:** Synthesize a personalized interview session targeting candidate gaps and role requirements.
- **Request Body:**
  ```json
  {
    "job_id": "d1e2f3a4-b5c6-7d8e-9f0a-1b2c3d4e5f6a",
    "resume_id": "c7a84091-628d-4ad4-b15a-dfae72cf711d",
    "interview_mode": "text",
    "difficulty_level": "medium",
    "total_questions": 5
  }
  ```
- **Response (201 Created):** Initialized interview session ID + First Question payload.

#### `GET /api/v1/interviews/{interview_id}`
- **Auth Required:** Yes
- **Purpose:** Retrieve interview session status, list of questions, and progress.

#### `POST /api/v1/interviews/{interview_id}/questions/{question_id}/answer`
- **Auth Required:** Yes
- **Purpose:** Submit candidate answer for an individual question and receive the next question.
- **Request Body:**
  ```json
  {
    "answer_text": "An index in PostgreSQL uses a B-tree structure by default to speed up query retrieval...",
    "duration_seconds": 95
  }
  ```
- **Response (200 OK):** Confirmation of answer saved + Next Question (or `is_complete: true`).

---

### 3.7 AI Evaluation & Scoring (`/api/v1/evaluations`)

#### `POST /api/v1/evaluations/submit/{interview_id}`
- **Auth Required:** Yes
- **Purpose:** Trigger multi-dimensional scoring and comprehensive evaluation for a completed interview.
- **Response (200 OK):**
  ```json
  {
    "success": true,
    "data": {
      "interview_id": "e4f5a6b7-c8d9-0e1f-2a3b-4c5d6e7f8a9b",
      "overall_weighted_score": 82.5,
      "dimension_scores": {
        "correctness": 85.0,
        "technical_depth": 78.0,
        "relevance": 90.0,
        "problem_solving": 80.0,
        "communication": 82.0
      },
      "feedback_summary": "Strong grasp of database indexing principles. Needs deeper explanation of concurrency and lock contention.",
      "strengths": ["Clear explanation of B-tree search complexity", "Good STAR response format"],
      "weaknesses": ["Omitted composite index column ordering rules"],
      "model_answers": []
    }
  }
  ```

---

### 3.8 Analytics & Longitudinal Intelligence (`/api/v1/analytics`)

#### `GET /api/v1/analytics/overview`
- **Auth Required:** Yes
- **Purpose:** Return aggregated candidate readiness metrics, score trends, and weakness distribution.
- **Response (200 OK):** Readiness score, average scores across 5 axes, category radar chart data.

---

### 3.9 Personalized Study Roadmaps (`/api/v1/roadmaps`)

#### `POST /api/v1/roadmaps/generate/{interview_id}`
- **Auth Required:** Yes
- **Purpose:** Generate an actionable, step-by-step study roadmap based on the candidate's latest evaluation.

#### `GET /api/v1/roadmaps/active`
- **Auth Required:** Yes
- **Purpose:** Retrieve the candidate's active roadmap with completed/pending milestones.

#### `PATCH /api/v1/roadmaps/items/{item_id}`
- **Auth Required:** Yes
- **Purpose:** Update status of a roadmap milestone (`'in_progress'`, `'completed'`, `'mastered'`).

---

### 3.10 Advanced Modules (Coding Sandbox & Voice WebSocket)

#### `POST /api/v1/coding/execute` [Advanced - Phase 15]
- **Auth Required:** Yes
- **Purpose:** Execute untrusted candidate code against public/hidden test suites in isolated sandbox.
- **Request Body:** `{ "language": "python", "code": "def twoSum(nums, target): ...", "problem_id": "uuid" }`
- **Response (200 OK):** Status (`Accepted`, `Wrong Answer`, `Time Limit Exceeded`), runtime ms, memory MB, test pass count.

#### `WSS /api/v1/voice/ws/{interview_id}` [Advanced - Phase 16]
- **Auth Required:** Yes (Token in handshake query/header)
- **Protocol:** WebSocket
- **Payloads:**
  - Client -> Server: Binary audio frames (Opus/WebM).
  - Server -> Client: JSON transcript events + Binary TTS audio chunks.
