# Render Environment Variables Reference Guide

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Deployment**: Render Production Environment  
**Date**: 2026-09-12  

This document defines every environment variable recognized by the application when deployed on Render, categorized by service, scope, lifecycle, and sensitivity.

---

## 1. Backend Web Service (`ai-interview-backend`)

| Variable Name | Required? | Sensitivity | Lifecycle | Default / Example Value | Description |
|:---|:---:|:---:|:---:|:---|:---|
| `ENVIRONMENT` | **Required** | Public | Runtime | `production` | Declares active environment mode (`development`, `staging`, `production`). |
| `DEBUG` | **Required** | Public | Runtime | `false` | Disables debug logs, interactive docs, and verbose tracebacks. Must be `false` in production. |
| `STRICT_PRODUCTION_VALIDATION` | Optional | Public | Runtime | `true` | When true, causes backend startup to immediately halt if insecure placeholder secrets are detected. |
| `PORT` | **Required** | Public | Runtime | *Set by Render* (e.g. `10000`) | Dynamic port assigned to the Web Service container by Render. Backend automatically binds to `0.0.0.0:$PORT`. |
| `DATABASE_URL` | **Required** | **SECRET** | Runtime | `postgresql+asyncpg://ai_admin:pass@dpg-xxx-a:5432/ai_interview_intelligence` | PostgreSQL connection string. Use Render's **Internal Database URL** for zero-cost, private communication. |
| `JWT_SECRET_KEY` | **Required** | **SECRET** | Runtime | `[Generate 64-char random hex]` | Master secret key used to sign and verify HS256 candidate authentication tokens. |
| `JWT_ALGORITHM` | Optional | Public | Runtime | `HS256` | Cryptographic signature algorithm for JWTs. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Optional | Public | Runtime | `60` | Token expiration duration before requiring re-authentication. |
| `CORS_ORIGINS` | **Required** | Public | Runtime | `https://ai-interview-frontend.onrender.com` | Comma-separated list of allowed web client origins permitted to access API resources. |
| `STORAGE_BACKEND` | Optional | Public | Runtime | `local` | Storage driver (`local` or `s3`). On Render Free, set to `local` (ephemeral). |
| `SANDBOX_MODE` | **Required** | Public | Runtime | `docker` | Code execution mode (`docker` for isolated containers, `development_subprocess` for non-isolated dev). |
| `CODE_EXECUTION_ENABLED` | Optional | Public | Runtime | `true` | Toggle for code challenge execution subsystem. |
| `LOG_LEVEL` | Optional | Public | Runtime | `INFO` | Logging verbosity threshold (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `LOG_FORMAT` | Optional | Public | Runtime | `json` | Formats stdout logs as structured JSON with automatic credential scrubbing. |
| `AI_PROVIDER` | Optional | Public | Runtime | `auto` | AI evaluation engine (`auto`, `openai`, `gemini`, `deterministic`). Defaults to deterministic scoring when keys are unset. |
| `OPENAI_API_KEY` | Optional | **SECRET** | Runtime | `sk-...` | Optional API key for OpenAI GPT models. |
| `GEMINI_API_KEY` | Optional | **SECRET** | Runtime | `AIza...` | Optional API key for Google Gemini models. |

---

## 2. Frontend Static Site (`ai-interview-frontend`)

| Variable Name | Required? | Sensitivity | Lifecycle | Default / Example Value | Description |
|:---|:---:|:---:|:---:|:---|:---|
| `VITE_API_URL` | **Required** | Public | **Build-Time** | `https://ai-interview-backend.onrender.com` | Full HTTPS URL of the deployed Render Backend Web Service. Baked into the compiled JS bundle at build time. |

> [!WARNING]
> **Build-Time vs Runtime Warning**:
> In Vite applications, `VITE_*` variables are embedded into JavaScript files at **build time**. If you change `VITE_API_URL` in the Render dashboard, you must trigger a **Manual Deploy -> Clear build cache & deploy** for the change to take effect on the static site.

---

## 3. How to Configure in Render Dashboard

### Backend Web Service:
1. Navigate to **Dashboard -> Your Backend Web Service -> Environment**.
2. Click **Add Environment Variable**.
3. Add the variables listed in Section 1.
4. For `DATABASE_URL`, copy the **Internal Database URL** from your Render PostgreSQL instance.
5. Click **Save Changes**.

### Frontend Static Site:
1. Navigate to **Dashboard -> Your Frontend Static Site -> Environment**.
2. Click **Add Environment Variable**.
3. Set Key: `VITE_API_URL`, Value: `https://<your-backend-name>.onrender.com`.
4. Click **Save Changes** and trigger a deploy.
