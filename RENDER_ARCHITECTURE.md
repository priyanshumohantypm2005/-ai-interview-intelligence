# Render Production Architecture Specification

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Architecture**: Render Free-Tier Production Topology  
**Date**: 2026-09-12  
**Status**: ACTIVE PRODUCTION TARGET (Replaces AWS Live Deployment)  

---

## 1. High-Level Architectural Diagram

```
                              [ Public Users / Browsers ]
                                          │
                                     ( HTTPS 443 )
                                          ▼
                ┌──────────────────────────────────────────────────┐
                │             Render Global Edge & CDN             │
                └─────────────────────────┬────────────────────────┘
                                          │
                   ┌──────────────────────┴──────────────────────┐
                   │                                             │
                   ▼                                             ▼
    [ Render Static Site: Frontend ]              [ Render Web Service: Backend ]
    • Domain: <frontend>.onrender.com             • Domain: <backend>.onrender.com
    • Built via: Vite + React 18 + TS             • Built via: Python 3.13 + FastAPI
    • Assets: /dist (HTML, CSS, JS)               • ASGI: Uvicorn on 0.0.0.0:$PORT
    • SPA Rewrites: /* -> /index.html             • Healthcheck: /api/v1/health/live
    • SSL: Automatic Managed Let's Encrypt        • Plan: Free (512 MB RAM, 0.1 CPU)
                   │                                             │
                   │ (Cross-Origin HTTPS API Requests)           │
                   └────────────────────────────────────────────►│
                                                                 │
                                                                 ▼ (Private Internal Network)
                                                  [ Render Managed PostgreSQL 16 ]
                                                  • Host: dpg-xxxx-a.render.com (Internal)
                                                  • Port: 5432
                                                  • Connection: asyncpg pool (size=10)
                                                  • Migrations: alembic upgrade head
                                                  • Plan: Free (1 GB Storage, 97 Conn)
```

---

## 2. Resource Inventory & Free-Tier Blueprint

### Resource 1: Frontend Static Site (`ai-interview-frontend`)
- **Service Type**: Render Static Site
- **Plan**: Free
- **Root Directory**: `frontend`
- **Build Command**: `npm install && npm run build`
- **Publish Directory**: `dist`
- **Routing Rules**:
  - Type: `Rewrite`
  - Source: `/*`
  - Destination: `/index.html`
- **Build Environment Variables**:
  - `VITE_API_URL`: `https://ai-interview-backend.onrender.com` (dynamically set to your backend service URL)

### Resource 2: Backend Web Service (`ai-interview-backend`)
- **Service Type**: Render Web Service
- **Plan**: Free (512 MB RAM, 0.1 CPU)
- **Environment**: Python 3
- **Root Directory**: `backend`
- **Build Command**: `pip install --upgrade pip && pip install .`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers`
- **Pre-Deploy Command**: `alembic upgrade head`
- **Health Check Path**: `/api/v1/health/live`
- **Runtime Environment Variables**:
  - `ENVIRONMENT`: `production`
  - `DEBUG`: `false`
  - `LOG_FORMAT`: `json`
  - `LOG_LEVEL`: `INFO`
  - `STORAGE_BACKEND`: `local`
  - `SANDBOX_MODE`: `docker`
  - `CORS_ORIGINS`: `https://ai-interview-frontend.onrender.com`
  - `DATABASE_URL`: Linked from Render PostgreSQL (Internal Connection String)
  - `JWT_SECRET_KEY`: High-entropy 64-char hex string (Render Secret)

### Resource 3: Database (`ai-interview-db`)
- **Service Type**: Render PostgreSQL
- **Plan**: Free
- **PostgreSQL Version**: 16
- **Database Name**: `ai_interview_intelligence`
- **Database User**: `ai_admin`
- **Storage**: 1 GB SSD
- **Access Control**: Internal network only for application traffic; SSL required for external administrative connections.

---

## 3. Communication & Ingress Flow

1. **Client Ingress**:
   - Candidate opens `https://<frontend-name>.onrender.com`.
   - Render's edge CDN serves static SPA assets (`index.html`, pre-compressed JS/CSS bundles).
   - Any client-side navigation (e.g. `/interviews/new`, `/dashboard`, `/coaching`) is intercepted by React Router due to the SPA rewrite rule (`/* -> /index.html`).
2. **API Interaction**:
   - The browser initiates HTTPS requests to `https://<backend-name>.onrender.com/api/v1/...`.
   - Backend validates the incoming `Origin` header against `CORS_ORIGINS`.
   - FastAPI middleware tracks the request with a unique `X-Request-ID`.
3. **Database Access**:
   - Backend connects to Render PostgreSQL over Render's private network using `asyncpg`.
   - Connection pool maintains between 5 and 10 persistent connections (`pool_pre_ping=True`), automatically recycling idle connections.
4. **Cold-Start Handling (Free Tier)**:
   - When the backend has received no traffic for 15 minutes, Render spins down the free container.
   - The subsequent incoming request triggers an automatic cold start (~45–60s).
   - The frontend displays appropriate loading/retry indicators to handle initial spin-up latency gracefully.

---

## 4. Why This is the Leanest, Most Cost-Effective Architecture

- **Zero Paid Compute**: Every single component (Static Site, Web Service, Database) operates within Render's Free tier limits ($0/month).
- **No Background Workers Needed**: All interview analysis, scoring heuristics, and report generation run asynchronously within FastAPI request lifecycles.
- **No Redis Dependency**: Session tokens are stateless JWTs, and database connections are pooled in-process via SQLAlchemy asyncpg.
- **Unified Configuration**: All services can be launched synchronously using a declarative `render.yaml` Blueprint.
