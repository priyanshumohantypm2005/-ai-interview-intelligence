# Database Blueprint & Data Model Specification

## AI Interview Intelligence & Coaching Platform

**Document Status:** Production Database Foundation  
**Phase:** Phase 3 — PostgreSQL + SQLAlchemy + Alembic Database Foundation (Completed)  
**Classification:** Database Architecture & Schema Specification  
**Implementation State:** IMPLEMENTED IN PHASE 3 (Schema, 16 Models, Alembic Migrations, Session Lifecycle)

---

## 1. Database Technology Selection & Rationale

- **Database Engine:** PostgreSQL 16+
- **ORM / Query Layer:** SQLAlchemy 2.0 (Asyncpg driver)
- **Migration Framework:** Alembic
- **Vector Extension:** `pgvector` (for dense embedding storage in RAG & Semantic Skill Matching)

### Why PostgreSQL?
1. **Strict Relational Integrity:** Enforces ACID transactions across user identities, interview transcripts, and multi-dimensional scoring matrices.
2. **Hybrid JSONB Support:** Stores flexible semi-structured artifacts (e.g., raw parsed resume sections, LLM evaluation evidence blobs, coding test results) alongside strictly typed relational columns.
3. **Advanced Indexing:** Native B-tree, Hash, GIN (for JSONB and text search), and HNSW/IVFFlat (for vector embeddings) within a single unified database instance.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o| profiles : "has one"
    users ||--o{ resumes : "owns"
    users ||--o{ jobs : "analyzes"
    users ||--o{ interviews : "conducts"
    users ||--o{ roadmaps : "follows"
    users ||--o{ progress : "accumulates"

    profiles ||--o{ candidate_skills : "demonstrates"
    skills ||--o{ candidate_skills : "references"
    skills ||--o{ job_skills : "references"

    jobs ||--o{ job_skills : "demands"
    jobs ||--o{ skill_gaps : "compared in"
    resumes ||--o{ skill_gaps : "analyzed in"

    interviews ||--o{ questions : "contains"
    questions ||--o| answers : "receives"
    questions ||--o| evaluations : "graded in"
    interviews ||--o| evaluations : "summarized in"
    interviews ||--o{ coding_submissions : "executes"

    roadmaps ||--o{ roadmap_items : "contains"

    users {
        uuid id PK
        string email UK
        string hashed_password
        string role
        boolean is_active
        boolean is_verified
        datetime created_at
        datetime updated_at
    }

    profiles {
        uuid id PK
        uuid user_id FK,UK
        string full_name
        string phone
        string target_role
        string experience_level
        string github_url
        string linkedin_url
        datetime created_at
        datetime updated_at
    }

    resumes {
        uuid id PK
        uuid user_id FK
        string filename
        string file_path
        string file_format
        int file_size_bytes
        text raw_text
        jsonb parsed_data
        boolean is_primary
        datetime created_at
        datetime updated_at
    }

    skills {
        uuid id PK
        string name UK
        string slug UK
        string category
        jsonb aliases
        datetime created_at
    }

    candidate_skills {
        uuid id PK
        uuid profile_id FK
        uuid skill_id FK
        string proficiency_level
        int years_experience
        string evidence_source
        datetime created_at
    }

    jobs {
        uuid id PK
        uuid user_id FK
        string title
        string company
        string seniority_level
        text raw_description
        jsonb parsed_requirements
        datetime created_at
        datetime updated_at
    }

    job_skills {
        uuid id PK
        uuid job_id FK
        uuid skill_id FK
        string requirement_type
        int min_years_experience
        datetime created_at
    }

    skill_gaps {
        uuid id PK
        uuid user_id FK
        uuid resume_id FK
        uuid job_id FK
        uuid skill_id FK
        string classification
        float match_confidence
        text rationale
        jsonb evidence_excerpts
        datetime created_at
    }

    interviews {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid resume_id FK
        string title
        string interview_mode
        string difficulty_level
        string status
        float overall_score
        int total_duration_seconds
        datetime created_at
        datetime completed_at
    }

    questions {
        uuid id PK
        uuid interview_id FK
        int order_index
        string category
        string topic
        string difficulty
        text question_text
        text context_notes
        text ideal_answer_rubric
        datetime created_at
    }

    answers {
        uuid id PK
        uuid question_id FK,UK
        text candidate_answer
        string audio_recording_url
        text audio_transcript
        int duration_seconds
        datetime submitted_at
    }

    evaluations {
        uuid id PK
        uuid interview_id FK
        uuid question_id FK
        float correctness_score
        float depth_score
        float relevance_score
        float problem_solving_score
        float communication_score
        float final_weighted_score
        text feedback_summary
        jsonb strengths
        jsonb weaknesses
        jsonb missing_points
        text model_answer
        datetime created_at
    }

    roadmaps {
        uuid id PK
        uuid user_id FK
        uuid source_interview_id FK
        string title
        string target_role
        string status
        datetime created_at
        datetime updated_at
    }

    roadmap_items {
        uuid id PK
        uuid roadmap_id FK
        int sequence_order
        string topic
        string skill_category
        string priority
        text description
        jsonb learning_resources
        text practice_prompt
        string status
        datetime completed_at
    }

    progress {
        uuid id PK
        uuid user_id FK
        datetime recorded_date
        float cumulative_readiness_score
        float avg_technical_score
        float avg_communication_score
        float avg_problem_solving_score
        jsonb top_weaknesses
        jsonb top_strengths
        jsonb category_breakdown
        int total_interviews_completed
    }

    coding_submissions {
        uuid id PK
        uuid interview_id FK
        uuid question_id FK
        string language
        text submitted_code
        string status
        float execution_time_ms
        float memory_used_mb
        int test_cases_passed
        int total_test_cases
        jsonb test_results
        datetime submitted_at
    }
```

---

## 3. Detailed Entity Data Dictionaries

### 3.1 `users`
**Purpose:** Core authentication and user account management.  
**Ownership:** Root entity.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `email` | `VARCHAR(255)` | No | None | Unique index, lowercase normalized |
| `hashed_password` | `VARCHAR(255)` | No | None | Argon2id / bcrypt hash string |
| `role` | `VARCHAR(32)` | No | `'candidate'` | Enum: `'candidate'`, `'interviewer'`, `'admin'` |
| `is_active` | `BOOLEAN` | No | `TRUE` | Soft deactivation flag |
| `is_verified` | `BOOLEAN` | No | `FALSE` | Email verification status |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Creation timestamp (UTC) |
| `updated_at` | `TIMESTAMPTZ` | No | `NOW()` | Auto-updated on record modification |

**Indexes & Keys:**
- `pk_users`: Primary Key (`id`)
- `uq_users_email`: Unique Index (`email`)

---

### 3.2 `profiles`
**Purpose:** Biographical and career metadata for a candidate.  
**Ownership:** Owned by `users` (1-to-1 relationship).  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE, UNIQUE) |
| `full_name` | `VARCHAR(128)` | No | None | Candidate full name |
| `phone` | `VARCHAR(32)` | Yes | `NULL` | Optional contact number |
| `target_role` | `VARCHAR(128)` | Yes | `NULL` | e.g. "Full Stack Engineer", "Backend Developer" |
| `experience_level`| `VARCHAR(32)` | No | `'entry'` | Enum: `'entry'`, `'mid'`, `'senior'`, `'lead'` |
| `github_url` | `VARCHAR(255)` | Yes | `NULL` | Profile link |
| `linkedin_url` | `VARCHAR(255)` | Yes | `NULL` | Profile link |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |
| `updated_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

---

### 3.3 `resumes`
**Purpose:** Uploaded resume files, raw text extracts, and structured candidate data extracted via NLP.  
**Ownership:** Owned by `users`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE) |
| `filename` | `VARCHAR(255)` | No | None | Original upload filename (sanitized) |
| `file_path` | `VARCHAR(512)` | No | None | Path on secure disk/object storage |
| `file_format` | `VARCHAR(16)` | No | None | `'pdf'`, `'docx'` |
| `file_size_bytes`| `INTEGER` | No | None | Upload size (max 5,242,880 bytes) |
| `raw_text` | `TEXT` | No | None | Extracted raw text content |
| `parsed_data` | `JSONB` | No | `'{}'` | Validated structured schema (education, work, projects, skills) |
| `is_primary` | `BOOLEAN` | No | `FALSE` | Active resume flag for interviews |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |
| `updated_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

**Indexes:**
- `idx_resumes_user_id`: Index on `(user_id)`
- `idx_resumes_parsed_data_gin`: GIN Index on `parsed_data`

---

### 3.4 `skills` (Master Taxonomy)
**Purpose:** Canonical standard skill dictionary to avoid duplicate spelling / variations.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `name` | `VARCHAR(100)` | No | None | Canonical display name (e.g., "PostgreSQL") |
| `slug` | `VARCHAR(100)` | No | None | Unique URL-safe slug (e.g., "postgresql") |
| `category` | `VARCHAR(64)` | No | `'general'` | e.g. "language", "database", "cloud", "framework" |
| `aliases` | `JSONB` | No | `'[]'` | List of alternative names: `["postgres", "psql"]` |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

---

### 3.5 `jobs`
**Purpose:** Target job descriptions, extracted skill requirements, and role expectations.  
**Ownership:** Owned by `users`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE) |
| `title` | `VARCHAR(128)` | No | None | Target job title (e.g. "Backend Engineer") |
| `company` | `VARCHAR(128)` | Yes | `NULL` | Target company name |
| `seniority_level`| `VARCHAR(32)` | No | `'mid'` | Enum: `'entry'`, `'mid'`, `'senior'`, `'lead'` |
| `raw_description`| `TEXT` | No | None | Full text of job description |
| `parsed_requirements` | `JSONB` | No | `'{}'` | Structured requirements (responsibilities, tech stack) |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |
| `updated_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

---

### 3.6 `skill_gaps`
**Purpose:** Results of comparing candidate capabilities against a specific target job.  
**Ownership:** Tied to `user_id`, `resume_id`, and `job_id`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE) |
| `resume_id` | `UUID` | No | None | Foreign Key -> `resumes.id` (ON DELETE CASCADE) |
| `job_id` | `UUID` | No | None | Foreign Key -> `jobs.id` (ON DELETE CASCADE) |
| `skill_id` | `UUID` | No | None | Foreign Key -> `skills.id` |
| `classification` | `VARCHAR(32)`| No | None | Enum: `'strong'`, `'moderate'`, `'weak'`, `'missing'` |
| `match_confidence`| `FLOAT` | No | `1.0` | Confidence score (0.0 to 1.0) |
| `rationale` | `TEXT` | No | None | Explainable rationale for categorization |
| `evidence_excerpts`| `JSONB` | No | `'[]'` | Direct quotes from resume and job description |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

**Indexes:**
- `idx_skill_gaps_lookup`: Composite Index on `(user_id, resume_id, job_id)`

---

### 3.7 `interviews`
**Purpose:** Top-level session orchestrating an individual mock interview.  
**Ownership:** Owned by `users`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE) |
| `job_id` | `UUID` | Yes | `NULL` | Foreign Key -> `jobs.id` (ON DELETE SET NULL) |
| `resume_id` | `UUID` | Yes | `NULL` | Foreign Key -> `resumes.id` (ON DELETE SET NULL) |
| `title` | `VARCHAR(255)` | No | None | e.g. "Full-Stack Python Mock Interview #3" |
| `interview_mode` | `VARCHAR(32)` | No | `'text'` | Enum: `'text'`, `'coding'`, `'voice'` |
| `difficulty_level`| `VARCHAR(32)` | No | `'medium'` | Enum: `'easy'`, `'medium'`, `'hard'`, `'adaptive'` |
| `status` | `VARCHAR(32)` | No | `'created'` | Enum: `'created'`, `'in_progress'`, `'completed'`, `'abandoned'` |
| `overall_score` | `FLOAT` | Yes | `NULL` | Final weighted mathematical score (0.0 to 100.0) |
| `total_duration_seconds`| `INTEGER` | No | `0` | Elapsed interview duration |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |
| `completed_at` | `TIMESTAMPTZ` | Yes | `NULL` | Completion timestamp |

---

### 3.8 `questions`
**Purpose:** Individual questions generated or assigned for an interview session.  
**Ownership:** Owned by `interviews`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `interview_id` | `UUID` | No | None | Foreign Key -> `interviews.id` (ON DELETE CASCADE) |
| `order_index` | `INTEGER` | No | None | 1-based order within the interview |
| `category` | `VARCHAR(64)` | No | None | e.g. `'technical_core'`, `'project_deep_dive'`, `'dsa'`, `'behavioral'` |
| `topic` | `VARCHAR(100)` | No | None | e.g. "SQL Indexing", "Binary Search", "STAR Leadership" |
| `difficulty` | `VARCHAR(32)` | No | `'medium'` | Enum: `'easy'`, `'medium'`, `'hard'` |
| `question_text` | `TEXT` | No | None | Complete text of question prompt |
| `context_notes` | `TEXT` | Yes | `NULL` | Internal rationale for why this question was selected |
| `ideal_answer_rubric` | `TEXT` | No | None | Grounded reference answer & scoring guidelines |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

**Indexes:**
- `idx_questions_interview_order`: Composite Index on `(interview_id, order_index)`

---

### 3.9 `answers`
**Purpose:** Candidate response submitted for a specific interview question.  
**Ownership:** 1-to-1 with `questions`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `question_id` | `UUID` | No | None | Foreign Key -> `questions.id` (ON DELETE CASCADE, UNIQUE) |
| `candidate_answer`| `TEXT` | No | None | Raw textual answer or transcript |
| `audio_recording_url`| `VARCHAR(512)`| Yes| `NULL` | Optional audio recording file path |
| `audio_transcript` | `TEXT` | Yes | `NULL` | Speech-to-text transcribed raw output |
| `duration_seconds` | `INTEGER` | No | `0` | Time taken to answer this question |
| `submitted_at` | `TIMESTAMPTZ` | No | `NOW()` | Submission timestamp |

---

### 3.10 `evaluations`
**Purpose:** Structured multi-dimensional scoring and qualitative feedback for answers and entire sessions.  
**Ownership:** Linked to `interview_id` and optionally `question_id`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `interview_id` | `UUID` | No | None | Foreign Key -> `interviews.id` (ON DELETE CASCADE) |
| `question_id` | `UUID` | Yes | `NULL` | Foreign Key -> `questions.id` (ON DELETE CASCADE) |
| `correctness_score` | `FLOAT` | No | `0.0` | 0.0 to 100.0 (30% weight) |
| `depth_score` | `FLOAT` | No | `0.0` | 0.0 to 100.0 (20% weight) |
| `relevance_score` | `FLOAT` | No | `0.0` | 0.0 to 100.0 (20% weight) |
| `problem_solving_score`| `FLOAT`| No | `0.0` | 0.0 to 100.0 (15% weight) |
| `communication_score` | `FLOAT`| No | `0.0` | 0.0 to 100.0 (15% weight) |
| `final_weighted_score` | `FLOAT`| No | `0.0` | Deterministically computed final score |
| `feedback_summary` | `TEXT` | No | None | Comprehensive qualitative feedback |
| `strengths` | `JSONB` | No | `'[]'` | List of highlighted strengths |
| `weaknesses` | `JSONB` | No | `'[]'` | List of identified weaknesses |
| `missing_points` | `JSONB` | No | `'[]'` | List of omitted key technical concepts |
| `model_answer` | `TEXT` | No | None | Exemplary model answer for student reference |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | Timestamp (UTC) |

---

### 3.11 `roadmaps` & `roadmap_items`
**Purpose:** Personalized step-by-step learning path synthesized from skill gaps and interview weaknesses.  

**`roadmaps`:**
- `id` (UUID, PK)
- `user_id` (UUID, FK -> `users.id` ON DELETE CASCADE)
- `source_interview_id` (UUID, FK -> `interviews.id` ON DELETE SET NULL)
- `title` (VARCHAR(255))
- `target_role` (VARCHAR(128))
- `status` (VARCHAR(32), default: `'active'`)
- `created_at`, `updated_at` (TIMESTAMPTZ)

**`roadmap_items`:**
- `id` (UUID, PK)
- `roadmap_id` (UUID, FK -> `roadmaps.id` ON DELETE CASCADE)
- `sequence_order` (INTEGER, not null)
- `topic` (VARCHAR(128), not null)
- `skill_category` (VARCHAR(64), not null)
- `priority` (VARCHAR(32), `'high'`, `'medium'`, `'low'`)
- `description` (TEXT, not null)
- `learning_resources` (JSONB, articles/docs/videos)
- `practice_prompt` (TEXT, challenge prompt)
- `status` (VARCHAR(32), `'pending'`, `'in_progress'`, `'completed'`, `'mastered'`)
- `completed_at` (TIMESTAMPTZ, nullable)

---

### 3.12 `progress`
**Purpose:** Longitudinal analytics tracking cumulative readiness, score progression, and recurring mistakes across interviews.  
**Ownership:** Owned by `users`.  

| Column Name | Data Type | Nullable | Default | Constraints / Description |
|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | Primary Key |
| `user_id` | `UUID` | No | None | Foreign Key -> `users.id` (ON DELETE CASCADE) |
| `recorded_date` | `DATE` | No | `CURRENT_DATE` | Date of snapshot |
| `cumulative_readiness_score`| `FLOAT` | No | `0.0` | Rolling average readiness (0-100) |
| `avg_technical_score` | `FLOAT` | No | `0.0` | Average technical correctness & depth |
| `avg_communication_score`| `FLOAT` | No | `0.0` | Average communication clarity |
| `avg_problem_solving_score`| `FLOAT`| No | `0.0` | Average problem solving |
| `top_weaknesses` | `JSONB` | No | `'[]'` | Array of recurring weak topics + counts |
| `top_strengths` | `JSONB` | No | `'[]'` | Array of recurring strong topics + counts |
| `category_breakdown` | `JSONB` | No | `'{}'` | Score breakdown by CS subject/topic |
| `total_interviews_completed`| `INTEGER`| No | `0` | Counter |

---

## 4. Referential Integrity & Deletion Strategy

1. **User Hard Deletion:** Cascades cleanly to `profiles`, `resumes`, `jobs`, `interviews`, `roadmaps`, `progress`, deleting all user data in compliance with privacy/GDPR standards.
2. **Resume/Job Deletion:** Set to `NULL` on associated completed `interviews` (preserving historical evaluation transcripts while dropping raw uploaded files).
3. **Foreign Key Indexing:** Every Foreign Key column in the schema is strictly indexed to prevent sequential table scans during joins and cascade deletions.

---

## 5. Phase Implementation Status

### 5.1 Implemented in Phase 3
- [x] **SQLAlchemy 2.x Declarative Base:** `Base` with standard constraint/index naming conventions (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`).
- [x] **Timezone-Aware Timestamps:** `created_at` and `updated_at` using `DateTime(timezone=True)` with server defaults.
- [x] **UUID Primary Keys:** Platform-independent `GUID` type resolving natively to PostgreSQL `UUID(as_uuid=True)`.
- [x] **Cross-Dialect JSONB:** `JSON_VARIANT` resolving to PostgreSQL `JSONB` in production and `JSON` in test suites.
- [x] **All 16 Core Entity Models:**
  1. `users` (`app.db.models.user.User`)
  2. `profiles` (`app.db.models.profile.Profile`)
  3. `resumes` (`app.db.models.resume.Resume`)
  4. `skills` (`app.db.models.skill.Skill`)
  5. `candidate_skills` (`app.db.models.candidate_skill.CandidateSkill`)
  6. `jobs` (`app.db.models.job.Job`)
  7. `job_skills` (`app.db.models.job_skill.JobSkill`)
  8. `skill_gaps` (`app.db.models.skill_gap.SkillGap`)
  9. `interviews` (`app.db.models.interview.Interview`)
  10. `questions` (`app.db.models.question.Question`)
  11. `answers` (`app.db.models.answer.Answer`)
  12. `evaluations` (`app.db.models.evaluation.Evaluation`)
  13. `coding_submissions` (`app.db.models.coding_submission.CodingSubmission`)
  14. `roadmaps` (`app.db.models.roadmap.Roadmap`)
  15. `roadmap_items` (`app.db.models.roadmap_item.RoadmapItem`)
  16. `progress` (`app.db.models.progress.Progress`)
- [x] **Alembic Migration System:** `alembic.ini`, async `env.py`, initial revision `0001_initial_schema`.
- [x] **Async Session Management:** `create_engine_for_settings`, `async_session_factory`, scoped `get_db()` dependency.
- [x] **Database Diagnostics Probe:** `GET /api/v1/health/ready` database connectivity verification.
- [x] **Local PostgreSQL 16 Environment:** Containerized `docker-compose.yml` with healthchecks.

### 5.2 Planned for Future Phases
- [ ] **Phase 4:** User authentication, password hashing (Argon2id/bcrypt), JWT token issuance.
- [ ] **Phase 7:** Resume upload handling, PDF/DOCX text extraction, LLM parsing.
- [ ] **Phase 8:** Job description scraping, NLP requirement parsing.
- [ ] **Phase 9:** Semantic skill matching & mathematical skill-gap analysis engine.
- [ ] **Phase 10:** Adaptive interview orchestrator & dynamic question generation.
- [ ] **Phase 11:** Deterministic multi-dimensional evaluation calculations.
- [ ] **Phase 14:** `pgvector` dense embedding indexing & RAG semantic search.
- [ ] **Phase 15:** Isolated Docker sandbox execution for coding submissions.

