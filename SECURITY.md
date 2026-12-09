# Security Policy & Architecture Guide

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Phase**: Phase 19 Production Release  

---

## 1. Security Overview

Security is a foundational pillar of the AI Interview Intelligence Platform. The system is engineered to protect candidate personal information, evaluation records, and host infrastructure against unauthorized access, data exfiltration, and arbitrary code execution.

---

## 2. Threat Model & Defensive Controls

```mermaid
flowchart TD
    Threat1["Prompt Injection / Jailbreak"] --> Defense1["RAG Prompt Safety Guard + Regex Filter"]
    Threat2["Malicious Code Execution / Sandbox Escape"] --> Defense2["Docker Container Isolation (--network none, --read-only, --cap-drop=ALL)"]
    Threat3["IDOR / Cross-User Data Tampering"] --> Defense3["SQLAlchemy User Session UUID Binding on All Queries"]
    Threat4["SQL Injection"] --> Defense4["SQLAlchemy Core Parameterized ORM (Zero String Interpolation)"]
    Threat5["Credential / Token Exfiltration"] --> Defense5["JSONLogFormatter Automatic Token Scrubbing + AWS Secrets Manager"]
```

---

## 3. Vulnerability Mitigation Matrix

| Vulnerability Domain | Risk Level | Defensive Implementation | Verified By |
|:---|:---:|:---|:---|
| **Arbitrary Code Execution** | **CRITICAL** | Ephemeral Docker containers with `--network none`, `--read-only`, non-root user (UID 1001), 256MB memory cap, 0.5 CPU cap, and `--cap-drop=ALL`. | `tests/test_coding_interview_system.py`, `tests/test_phase18_security_performance.py` |
| **Insecure Direct Object Reference (IDOR)** | **HIGH** | Every interview session, resume, audio turn, and coaching profile lookup strictly validates `user_id == current_user.id`. | `tests/test_phase18_security_performance.py` |
| **SQL Injection (SQLi)** | **HIGH** | 100% of database queries execute through SQLAlchemy Core async ORM with parameterized variable bindings. Zero raw string queries. | Pytest suite across all models |
| **Cross-Site Scripting (XSS)** | **MEDIUM** | React JSX auto-escapes all dynamic candidate text; Nginx enforces strict `Content-Security-Policy`. | `frontend/nginx.conf`, browser QA |
| **Prompt Injection / Data Leakage** | **MEDIUM** | `PromptSafetyGuard` scans incoming candidate interview answers for system prompt override attempts, test case extraction, and API key exfiltration patterns. | `app/services/rag/prompt_safety.py` |
| **Information Leakage** | **LOW** | Centralized FastAPI exception handlers map unhandled internal errors to standardized `APIResponse` payloads without stack traces or SQL errors. | `app/core/errors.py` |

---

## 4. IAM Least-Privilege Policy

ECS tasks run under two distinct IAM roles:
1. **ECS Task Execution Role (`ecsTaskExecutionRole`)**:
   - `ecr:GetAuthorizationToken`, `ecr:BatchCheckLayerAvailability`, `ecr:GetDownloadUrlForLayer`, `ecr:BatchGetImage`
   - `logs:CreateLogStream`, `logs:PutLogEvents`
   - `secretsmanager:GetSecretValue` (scoped strictly to `production/ai-interview-platform*`)
2. **ECS Task Role (`aiInterviewBackendTaskRole`)**:
   - `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` (scoped strictly to `arn:aws:s3:::production-ai-interview-assets-*/*`)
   - `kms:Decrypt`, `kms:GenerateDataKey` (scoped strictly to the platform KMS key)
   - Zero EC2, IAM, or administrative privileges.

---

## 5. Reporting a Security Vulnerability

If you discover a security vulnerability within this project, please report it via our responsible disclosure process:
- **Email**: `security@ai-interview-intelligence.com`
- Please provide detailed steps to reproduce, sample payloads, and affected endpoints.
- We acknowledge reports within **24 hours** and aim to provide patches within **72 hours** for critical issues.
