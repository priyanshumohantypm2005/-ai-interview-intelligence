# Render Free-Tier Deployment Limitations & Sandbox Governance

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Milestone**: Render Free-Tier Production Release  
**Date**: 2026-09-12  

---

## 1. Code Execution Sandbox Governance (CRITICAL SECURITY MANDATE)

### The Constraint:
Render Web Services (specifically on the Free tier) execute inside containerized microVMs that do **not** provide access to the host Docker daemon socket (`/var/run/docker.sock`). Therefore, launching nested Docker containers (`docker run --network none ai-interview-sandbox:latest`) is not supported inside standard Render Web Service instances.

### Governance Rules Applied (Rules 11, 12, and 13):
1. **Zero Silent Fallback**: The platform **does NOT silently downgrade** production coding execution to un-isolated host subprocess execution.
2. **Preserved Container Sandbox**: The Docker container isolation engine in `backend/app/services/coding/sandbox.py` remains active and intact.
3. **Explicit Behavior**:
   - In production (`SANDBOX_MODE="docker"`), any code submission attempt made in an environment where Docker is unavailable will fail safely with:
     ```json
     {
       "status": "error",
       "error": "Docker daemon is not accessible. Production sandbox requires Docker to guarantee multi-tenant isolation. Silent fallback to host execution is prohibited by security policy."
     }
     ```
   - If an organization wants to allow non-isolated code execution for internal demos or development only, `SANDBOX_MODE` must be explicitly configured to `development_subprocess`. The platform emits prominent log warnings and returns `"disclaimer": "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED"`.
   - Alternatively, setting `CODE_EXECUTION_ENABLED=false` disables the coding submission endpoint entirely while keeping all coding problem descriptions, starter code, and test case viewing active.

---

## 2. Ephemeral Storage Limitations

### The Constraint:
Render Free Web Services feature an **ephemeral filesystem**. When a service is restarted, redeployed, or auto-spinned down after 15 minutes of inactivity, any files saved to the local container disk (e.g. `/app/data/uploads`) are discarded.

### Application Impact & Design:
1. **Resume Text is Safe**: During resume upload, the parsing service (`ResumeIntelligenceService`) immediately extracts raw text, candidate skills, experience years, and section headers directly into the PostgreSQL database. This parsed data **persists permanently** in Render PostgreSQL across all restarts.
2. **Raw File Persistence**: Raw PDF/DOCX binary files uploaded with `STORAGE_BACKEND="local"` are stored ephemerally. They are accessible during the active session but will not survive a service restart.
3. **Upgrade Path**: If long-term binary file persistence is required, configure an S3-compatible object store (e.g., AWS S3, Cloudflare R2, or Backblaze B2) by providing `STORAGE_BACKEND="s3"`, `S3_BUCKET_NAME`, and S3 API credentials.

---

## 3. Web Service Cold Starts & Inactivity

### The Constraint:
Render Free Web Services spin down to zero instances after **15 minutes of inactivity**.

### Application Impact:
- **First Request Latency**: The first HTTP request after inactivity takes approximately **45 to 60 seconds** while Render spins up the container.
- **Frontend User Experience**: The React SPA remains instantly loaded via Render Static Site CDN, but initial API calls (such as `/health` or login) will take longer during cold start. The UI provides loading spinners and retry mechanisms.
- **Subsequent Requests**: Once warm, response times for API routes average **15 ms to 45 ms**.

---

## 4. Render PostgreSQL Free Tier (30-Day Expiration)

### The Constraint:
Render Free PostgreSQL databases expire **30 days** after creation.

### Application Impact:
- Ideal for testing, staging, demos, and initial production verification.
- To maintain indefinite production uptime, the database should either be upgraded to Render Starter ($7/month) or database snapshots exported using `pg_dump` before the 30-day window closes.
- Maximum concurrent connections are limited to 97 (the platform's asyncpg pool is conservatively configured to 10 connections, consuming only ~10% of this limit).
