# Local Development & Environment Setup Guide

## AI Interview Intelligence & Coaching Platform

**Document Status:** Active Development Guide  
**Phase:** Phase 3 — PostgreSQL + SQLAlchemy + Alembic Database Foundation  
**Classification:** Developer Operations Manual  

---

## 1. Prerequisites

Before configuring the project locally, verify the following tools are installed on your host system:

| Tool | Minimum Version | Verified Version | Purpose |
|---|---|---|---|
| **Python** | 3.11+ | Python 3.13.7 | Backend runtime & async environment |
| **Node.js** | 18+ | Node.js v26.4.0 | Frontend JavaScript runtime |
| **npm** | 9+ | npm 11.17.0 | Node package manager |
| **PostgreSQL** | 16+ | PostgreSQL 16 (or Docker) | Relational database & vector extensions |
| **Docker** | Optional | Docker Compose v2 | Containerized local PostgreSQL instance |

---

## 2. Backend & Database Package Layout (Phase 3 Foundation)

The backend follows a clean, modular structure strictly separating routing, business logic, persistence models, session lifecycles, configuration, schemas, and migrations:

```
backend/
├── alembic/                    # Alembic Database Migrations
│   ├── versions/               # Deterministic Migration Scripts
│   │   └── 2026_08_24_0001-0001_initial_schema.py # Initial 16 core entities
│   ├── env.py                  # Async migration execution & model discovery
│   └── script.py.mako          # Revision template
├── alembic.ini                 # Alembic configuration
├── app/
│   ├── api/                    # API Routing Layer
│   │   ├── v1/                 # Version 1 Namespace
│   │   │   ├── health.py       # Health, liveness, and readiness endpoints
│   │   │   └── router.py       # V1 aggregated router
│   │   └── router.py           # Root API router mounting /api/v1
│   ├── core/                   # Framework Core Modules
│   │   ├── config.py           # Pydantic BaseSettings (.env loading, DB URLs, pool config)
│   │   ├── errors.py           # Centralized exception handlers & error envelopes
│   │   ├── exceptions.py       # Domain exception hierarchy (AppException, NotFoundError, etc.)
│   │   ├── logging.py          # Structured Python standard logging
│   │   └── middleware.py       # RequestIDMiddleware & security middleware
│   ├── db/                     # Database Foundation (SQLAlchemy 2.x + asyncpg)
│   │   ├── models/             # All 16 Domain Entity Models
│   │   │   ├── answer.py       # Candidate answers
│   │   │   ├── candidate_skill.py # Candidate demonstrated skills
│   │   │   ├── coding_submission.py # Code submission history
│   │   │   ├── evaluation.py   # Multi-dimensional scoring results
│   │   │   ├── interview.py    # Interview session metadata
│   │   │   ├── job.py          # Target job descriptions
│   │   │   ├── job_skill.py    # Required/preferred job skills
│   │   │   ├── profile.py      # Candidate career profile
│   │   │   ├── progress.py     # Longitudinal readiness tracking
│   │   │   ├── question.py     # Interview questions & rubrics
│   │   │   ├── resume.py       # Uploaded resumes & parsed artifacts
│   │   │   ├── roadmap.py      # Personalized learning roadmaps
│   │   │   ├── roadmap_item.py # Roadmap milestones & tasks
│   │   │   ├── skill.py        # Canonical skill taxonomy
│   │   │   ├── skill_gap.py    # Match classification & rationale
│   │   │   ├── user.py         # User identity & account state
│   │   │   └── __init__.py     # Complete model exports
│   │   ├── base.py             # DeclarativeBase, UUIDPrimaryKeyMixin, TimestampMixin
│   │   ├── dependencies.py     # get_db() route dependency
│   │   ├── session.py          # AsyncEngine, async_sessionmaker, transaction manager
│   │   ├── types.py            # Cross-dialect GUID, JSON_VARIANT, and domain Enums
│   │   └── __init__.py
│   ├── dependencies/           # Reusable Route Dependencies
│   │   └── common.py           # Settings, RequestID, and service dependencies
│   ├── schemas/                # Pydantic v2 Request / Response Schemas
│   │   ├── common.py           # Standardized APIResponse, ErrorDetail, ErrorResponse
│   │   └── health.py           # HealthResponse, LivenessResponse, ReadinessResponse
│   ├── services/               # Business Logic Layer
│   │   └── health_service.py   # Health diagnostics & database readiness probe
│   ├── __init__.py
│   └── main.py                 # Application factory (create_app), lifespan, middleware
├── tests/                      # Automated Test Suite (Pytest)
│   ├── test_alembic.py         # Alembic configuration & migration chain tests
│   ├── test_config.py          # Configuration loading & validation tests
│   ├── test_database_crud.py   # End-to-end CRUD & cascade tests across all 16 entities
│   ├── test_database_health.py # Database readiness diagnostic probe tests
│   ├── test_database_models.py # Table metadata, PK, FK, index, constraint tests
│   ├── test_database_session.py # Engine creation & transaction rollback tests
│   ├── test_errors.py          # Exception handling & error envelope tests
│   ├── test_health.py          # API v1 health, live, ready tests
│   ├── test_main.py            # Backward compatibility root & health tests
│   └── test_middleware.py      # RequestID & CORS middleware tests
├── pyproject.toml              # Dependencies & tool configuration (Ruff, Pytest)
└── .venv/                      # Local virtual environment (Git-ignored)
```

---

## 3. Database Setup (PostgreSQL 16)

### 3.1 Option A: Local Docker Compose (Recommended)

To run a dedicated PostgreSQL 16 container with persistent volumes:

```bash
# Start PostgreSQL 16 container in background
docker compose up -d

# Verify container health
docker compose ps

# View database logs
docker compose logs -f postgres

# Stop database container
docker compose down
```

### 3.2 Option B: Host-Installed PostgreSQL

If running PostgreSQL natively without Docker:
1. Ensure PostgreSQL 16+ service is active on port `5432`.
2. Create the platform database:
   ```sql
   CREATE DATABASE ai_interview_intelligence;
   ```
3. Set your connection URL in `.env`:
   ```ini
   DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/ai_interview_intelligence
   ```

---

## 4. Alembic Migration Commands

All database schema evolutions are managed strictly via Alembic:

```bash
# Navigate to backend directory
cd backend

# Apply all pending migrations to current head
alembic upgrade head

# Inspect current migration version applied to database
alembic current

# View migration history
alembic history --verbose

# Roll back the most recent migration
alembic downgrade -1

# Generate a new autogenerated revision after modifying models
alembic revision --autogenerate -m "describe_schema_change"
```

---

## 5. Environment Variable Configuration

Copy the example environment template to create a local `.env` file at the repository root:
```bash
cp .env.example .env
```

Key configuration variables:
- `DATABASE_URL`: Primary asynchronous database connection string (`postgresql+asyncpg://...`)
- `DATABASE_POOL_SIZE`: Connection pool capacity (default: `20`)
- `DATABASE_MAX_OVERFLOW`: Max overflow connections beyond pool size (default: `10`)
- `DATABASE_POOL_TIMEOUT`: Connection timeout in seconds (default: `30`)
- `DATABASE_POOL_RECYCLE`: Connection recycle interval in seconds (default: `1800`)
- `DATABASE_ECHO`: Enable SQL query stdout logging in development (default: `false`)
- `APP_NAME`, `ENVIRONMENT`, `DEBUG`, `CORS_ORIGINS`, `LOG_LEVEL`

> **Security Rule:** Never commit `.env` or sensitive API credentials to version control. The root `.gitignore` strictly excludes `.env` and `.env.*` files.

---

## 6. Backend Execution & Code Quality

### 6.1 Run Automated Tests

```bash
# Activate virtual environment
cd backend
.venv\Scripts\Activate.ps1   # (or source .venv/bin/activate on Unix)

# Run full test suite (29 tests)
pytest -v
```

### 6.2 Code Formatting & Linting (Ruff)

```bash
# Verify code formatting and lint rules
ruff check .
ruff format --check .

# Auto-format and auto-fix
ruff format .
ruff check --fix .
```

### 6.3 Run End-to-End Verification Script

```bash
# From project root:
backend\.venv\Scripts\python.exe scripts\verify_backend.py
```

### 6.4 Start FastAPI Development Server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 7. Verified API Endpoints

| Endpoint | Method | Purpose | Response Schema |
|---|---|---|---|
| `/` | `GET` | Service metadata (Phase 1 compatibility) | JSON info payload |
| `/health` | `GET` | Health check (Phase 1 compatibility) | `{"status": "ok"}` |
| `/api/v1/health` | `GET` | Comprehensive health overview & metadata | `HealthResponse` |
| `/api/v1/health/live` | `GET` | Kubernetes / container liveness probe | `LivenessResponse` |
| `/api/v1/health/ready` | `GET` | Subsystem traffic readiness probe (includes DB) | `ReadinessResponse` |
| `/docs` | `GET` | Interactive Swagger / OpenAPI documentation | Swagger UI |
| `/redoc` | `GET` | ReDoc API documentation | ReDoc UI |

---

## 8. Frontend Setup & Verification

```bash
# Navigate to frontend directory
cd frontend

# Install Node dependencies
npm install

# Type check & production build
npm run build

# Start local development server
npm run dev
```
- Frontend Local URL: `http://localhost:5173/`
