# Render Production Deployment Audit

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Milestone**: Live Production Deployment (Render Free-Tier Edition)  
**Date**: 2026-09-12  
**Governing Baseline**: Phases 0–19 Complete (333 / 333 passing tests)  

---

## 1. Current Architecture Overview

The existing production baseline codified in Phase 19 was structured around AWS services:
- **Web / Ingress**: AWS Application Load Balancer routing `/api/*` to FastAPI backend and `/*` to React/Nginx frontend.
- **Compute**: AWS ECS Fargate running multi-stage Docker containers (`python:3.13-slim` backend and `nginx:1.25-alpine` frontend).
- **Database**: AWS RDS PostgreSQL 16 Multi-AZ with KMS encryption.
- **Storage**: Amazon S3 private bucket with SSE-KMS encryption and presigned URLs.
- **Secrets**: AWS Secrets Manager dynamically resolving secrets at runtime.
- **Code Execution Sandbox**: Docker-isolated container runner (`ai-interview-sandbox:latest` with `--network none`, `--read-only`, `--tmpfs /tmp`, `--memory 256m`, `--cpus 0.5`, `--cap-drop=ALL`).

Since the user does not have an AWS account, this deployment replaces the AWS target with **Render** using maximum available **Free-tier resources**.

---

## 2. AWS-Only Components (To Be Decommissioned / Bypassed)

The following components are specific to AWS and will **not** be deployed on Render:
1. `infra/aws/cloudformation-template.yaml` (AWS VPC, Subnets, NAT Gateway, RDS Multi-AZ, ALB, ECS Cluster).
2. `infra/aws/ecs-task-backend.json` & `infra/aws/ecs-task-frontend.json` (ECS Fargate Task Definitions).
3. `.github/workflows/cd.yml` (ECR push & ECS deployment via AWS OIDC).
4. AWS Secrets Manager dynamic reference strings (`{{resolve:secretsmanager:...}}`).
5. AWS KMS Customer Managed Keys (`aws:kms`).
6. AWS Route 53 & ACM automation.

*Note*: These files remain in the repository as architectural and historical documentation, but are deactivated for active live deployment.

---

## 3. Components 100% Reusable on Render

1. **FastAPI Application Core** (`backend/app/main.py`):
   - Fully portable ASGI application running on Uvicorn.
   - Centralized exception handling, RequestID middleware, and Pydantic validation.
2. **Database Models & Alembic Migrations** (`backend/app/db/` and `backend/alembic/`):
   - SQLAlchemy 2.0 AsyncEngine and Alembic migration chain (`0001_initial_schema`, `0002_add_last_login_at`).
   - Standard PostgreSQL 16 schema compatibility.
3. **Authentication & Authorization** (`backend/app/core/security.py`):
   - Stateless JWT tokens (HS256) and Bcrypt password hashing.
4. **Health & Readiness Probes** (`backend/app/services/health_service.py`):
   - `/health`, `/api/v1/health/live`, and `/api/v1/health/ready`.
5. **React 18 / TypeScript SPA** (`frontend/src/`):
   - Vite-compiled static bundle (`dist/`), compatible with Render Static Sites.
6. **AI Intelligence Engines**:
   - Resume intelligence, JD intelligence, skill gap analysis, question generation, evaluation engine, RAG pipeline, communication coaching.

---

## 4. Components Requiring Modification for Render

| Component | AWS Baseline | Render Free Baseline | Required Modification |
|:---|:---|:---|:---|
| **Port Binding** | Fixed port `8000` | Dynamic `$PORT` assigned by Render | Ensure startup command uses `--port $PORT` and backend settings respect `PORT` |
| **Database URL** | AWS RDS endpoint | Render PostgreSQL connection URL | Ensure `Settings.normalize_database_url` handles Render's internal URL and SSL requirements |
| **Frontend Ingress** | ALB reverse-proxy (same origin) | Separate Render domains (`.onrender.com`) | Configure `VITE_API_URL` during frontend build and add frontend URL to `CORS_ORIGINS` |
| **Object Storage** | Amazon S3 with SSE-KMS | Local ephemeral filesystem on Render Free | Set `STORAGE_BACKEND="local"`; document persistence limitations |
| **Coding Sandbox** | Docker-in-Docker / daemon | Render Web Services lack Docker socket | Strictly prevent unsafe host execution; document sandbox isolation boundary |
| **SPA Routing** | Nginx `try_files` | Render Static Site Rewrites | Configure Render redirect/rewrite rule: `/* -> /index.html` (200 Rewrite) |

---

## 5. Free-Tier Compatibility Matrix

| Render Resource | Plan | Capabilities | Constraints |
|:---|:---:|:---|:---|
| **Render Static Site** (Frontend) | **Free** | Unlimited bandwidth (up to 100GB/mo), automated SSL, global CDN, custom domains | None affecting this platform |
| **Render Web Service** (Backend) | **Free** | 0.1 CPU, 512 MB RAM, HTTPS enabled, Git push auto-deploy | **Spins down after 15 minutes of inactivity**; ~50s cold start on first request; 750 free instance hours/month |
| **Render PostgreSQL** (Database) | **Free** | 1 GB SSD storage, PostgreSQL 16, up to 97 concurrent connections, SSL enabled | **Expires after 30 days on Free tier**; must be recreated or upgraded if long-term persistence is needed |

*Memory Footprint Assessment*:
FastAPI backend baseline RSS is ~110 MB, well within the 512 MB Free tier ceiling.

---

## 6. Security Risks & Mitigations

1. **Insecure Coding Fallback Risk**:
   - *Risk*: Without Docker daemon access on Render Free, executing candidate code on the host could allow arbitrary code execution.
   - *Mitigation*: **Never silently downgrade to unisolated subprocess execution in production**. When `SANDBOX_MODE="docker"` is set, any attempt to run code without Docker will explicitly error with a secure message.
2. **CORS Misconfiguration Risk**:
   - *Risk*: Static site and API reside on distinct `.onrender.com` subdomains.
   - *Mitigation*: Backend `CORS_ORIGINS` must be explicitly configured with the exact Render Frontend URL (`https://<app-name>.onrender.com`).
3. **Secret Exposure Risk**:
   - *Risk*: Committing `.env` or baking secrets into client JS.
   - *Mitigation*: Client build only receives public `VITE_API_URL`. All sensitive keys (`JWT_SECRET_KEY`, `DATABASE_URL`) are strictly injected via Render Environment Variables.

---

## 7. Storage Limitations

- Render Web Services on the Free tier use an **ephemeral disk**.
- When the backend service restarts, redeploys, or spins down due to inactivity, all files in `/app/data` are reset.
- *Impact on Application*: Uploaded resume text is immediately extracted into PostgreSQL during candidate upload, so resume intelligence remains functional. However, raw original PDF/DOCX files will not persist permanently across container recycles unless connected to external S3-compatible storage.
- *Decision*: Set `STORAGE_BACKEND="local"` for zero-cost operation and document this ephemeral behavior in `RENDER_DEPLOYMENT_LIMITATIONS.md`.

---

## 8. Database Limitations

- Render Free PostgreSQL provides **1 GB storage** and **97 maximum connections**.
- The platform's SQLAlchemy connection pool is configured with `pool_size=10, max_overflow=5`, which safely consumes < 15% of Render's connection capacity.
- Render Free databases have a **30-day lifecycle limit**. For continuous production use beyond 30 days, Render requires upgrading the database or exporting/importing snapshots.

---

## 9. Coding Sandbox Limitations

- Render Free Web Service containers do not provide access to the host Docker daemon (`/var/run/docker.sock`).
- Standard multi-tenant container isolation (Phase 15/19 `ai-interview-sandbox:latest`) cannot be spawned inside a standard Render container.
- *Governance Decision*: In adherence to **Rule 12 and Rule 13**, we **do not silently replace container sandbox isolation with unsafe host execution**. The platform will preserve the Docker sandbox contract and report the feature status transparently.

---

## 10. Required Environment Variables

### Backend Web Service (Render Environment):
```ini
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
LOG_FORMAT=json
PORT=10000
DATABASE_URL=postgresql+asyncpg://<internal-render-postgres-url>
JWT_SECRET_KEY=<generate_secure_random_32_bytes_hex>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=https://<frontend-service-name>.onrender.com
STORAGE_BACKEND=local
SANDBOX_MODE=docker
CODE_EXECUTION_ENABLED=true
AI_PROVIDER=auto
```

### Frontend Static Site (Render Build Environment):
```ini
VITE_API_URL=https://<backend-service-name>.onrender.com
```

---

## 11. Deployment Order

```mermaid
graph TD
    A[Step 1: Provision Render PostgreSQL] --> B[Step 2: Provision Render Backend Web Service]
    B --> C[Step 3: Run Alembic Database Migrations]
    B --> D[Step 4: Verify Backend Health /health/ready]
    D --> E[Step 5: Deploy Frontend Static Site with VITE_API_URL]
    E --> F[Step 6: Update Backend CORS_ORIGINS with Frontend URL]
    F --> G[Step 7: Execute Production Smoke Tests]
```

---

## 12. Rollback Plan

1. **Frontend Static Site**:
   - Render automatically retains immutable snapshots of every build. Reverting to a previous build takes 1 click in the Render Dashboard under **Deploys -> Revert to this deploy**.
2. **Backend Web Service**:
   - Render preserves past build artifacts. Select any previous successful deployment in **Deploys** and click **Revert**.
3. **Database**:
   - Alembic down-revisions (`alembic downgrade -1`) can be run if necessary, or a PostgreSQL `pg_dump` snapshot restored.
