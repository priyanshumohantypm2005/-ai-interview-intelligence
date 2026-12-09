# Production Architecture & Operations Manual

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Phase**: Phase 19 Production Release  
**Version**: 1.0.0 (Release Candidate)  

---

## 1. System Architecture Overview

The platform operates as a multi-tier cloud-native application on AWS:

```
[Internet]
    │
    ▼ HTTPS / WSS
[AWS Application Load Balancer]
    ├── (Port 80) ──> [ECS Fargate: Frontend Web (Nginx Alpine)] ──> React SPA Assets
    └── (Port 8000) ─> [ECS Fargate: Backend API (FastAPI)]
                            ├── Asyncpg / SQLAlchemy ──> [Amazon RDS PostgreSQL 16 (Multi-AZ)]
                            ├── S3 SDK (Boto3) ─────────> [Amazon S3 (Encrypted Assets Bucket)]
                            ├── Secrets Manager ────────> [Database Credentials & JWT Keys]
                            ├── JSON Logs & Insights ───> [Amazon CloudWatch]
                            └── Sandbox Execution ──────> [Isolated Container Runner]
```

---

## 2. Production Baseline Configurations

### Backend API:
- **Framework**: FastAPI (Python 3.13)
- **ASGI Server**: Uvicorn with multi-worker process manager
- **Database Pooling**: Asyncpg connection pool (`pool_size=20`, `max_overflow=10`, `timeout=30s`, `recycle=1800s`)
- **Authentication**: JWT (HS256) with 60-minute expiration, Bcrypt password hashing (work factor 12)
- **CORS**: Strict domain whitelisting (no wildcard origins)

### Frontend Web:
- **Framework**: React 18 + TypeScript + Vite
- **Web Server**: Nginx Alpine with gzip compression and strict CSP/HSTS headers
- **Routing**: SPA HTML5 history routing with automatic index fallback

### Code Execution Isolation (Phase 15 & 19):
- **Container Isolation**: Untrusted candidate code runs in ephemeral Alpine containers with `--network none`, `--read-only`, `--memory 256m`, `--cpus 0.5`, non-root user (UID 1001), and all Linux capabilities dropped (`--cap-drop=ALL`).
- **Timeouts**: Enforced 4.0-second execution hard kill.
- **Output Limit**: 30,000 bytes maximum buffer to prevent memory exhaustion attacks.

---

## 3. Auto-Scaling Policies & Capacity Planning

### API Service Auto-Scaling (ECS Target Tracking):
- **Target Metric**: `ECSServiceAverageCPUUtilization` = 70%
- **Target Metric**: `ALBRequestCountPerTarget` = 1,000 requests/minute
- **Scale Out**: Add 2 tasks when threshold exceeded for 60 seconds (up to maximum 10 tasks)
- **Scale In**: Cooldown period of 300 seconds before terminating idle tasks

### Database Connection Capacity:
- Formula: `Max_Connections = (Instance_RAM_MB / 10)`
- For `db.t4g.medium` (4096 MB RAM): ~400 connections maximum.
- Each API task allocates 20 pool connections + 10 overflow = 30 connections max.
- Supports up to 10 concurrent API tasks without connection pool exhaustion.

---

## 4. Routine Operations & Maintenance

### Zero-Downtime Rolling Deployment:
- ECS deployments use `minimumHealthyPercent = 100` and `maximumPercent = 200`.
- New container tasks must pass 2 consecutive health checks on `/health/live` before older tasks are drained and terminated.

### Database Maintenance Window:
- Scheduled weekly on **Sunday 03:00–04:00 UTC**.
- Routine minor engine version updates, OS patching, and parameter group updates apply automatically during this window with standby-first failover.
