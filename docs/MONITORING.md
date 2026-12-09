# Production Monitoring, Observability & Alerting Guide

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Phase**: Phase 19 Production Release  

---

## 1. Observability Architecture

```mermaid
flowchart LR
    subgraph Compute["ECS Fargate Tasks"]
        API["FastAPI API (Port 8000)"]
        Web["Nginx Web (Port 80)"]
    end

    subgraph AWS["Amazon CloudWatch"]
        CWLogs["CloudWatch Logs (/ecs/ai-interview-*)"]
        Metrics["CloudWatch Metrics & Alarms"]
        Dashboards["Operations Dashboard"]
    end

    subgraph Alerts["Alert Routing"]
        SNS["Amazon SNS (Ops-Alerts-Topic)"]
        PagerDuty["PagerDuty / Slack / Email"]
    end

    API -->|JSON Formatted Logs| CWLogs
    Web -->|Access & Error Logs| CWLogs
    API -->|CloudWatch Container Insights| Metrics
    Metrics -->|Threshold Breached| SNS
    SNS --> PagerDuty
    Metrics --> Dashboards
```

---

## 2. CloudWatch Alarm Definitions & Thresholds

| Alarm Name | Metric Name | Namespace | Threshold | Evaluation Period | Severity | Action |
|:---|:---|:---|:---:|:---:|:---:|:---|
| **ALB-High-5xx-Rate** | `HTTPCode_Target_5XX_Count` | `AWS/ApplicationELB` | `> 1% of total requests` | 2 x 1-minute periods | **CRITICAL** | Page On-Call, Trigger auto-rollback if deploying |
| **API-High-Latency-P95** | `TargetResponseTime` | `AWS/ApplicationELB` | `p95 > 500 ms` | 3 x 1-minute periods | **HIGH** | Scale out ECS API tasks |
| **ECS-High-CPU-Utilization** | `CPUUtilization` | `AWS/ECS` | `> 80%` | 3 x 1-minute periods | **MEDIUM** | Auto-scale ECS tasks (desired count + 2) |
| **ECS-High-Memory-Utilization** | `MemoryUtilization` | `AWS/ECS` | `> 85%` | 2 x 1-minute periods | **HIGH** | Alert engineering team, check for memory leaks |
| **RDS-High-CPU-Utilization** | `CPUUtilization` | `AWS/RDS` | `> 80%` | 5 x 1-minute periods | **HIGH** | Investigate slow queries, connection pool saturation |
| **RDS-Low-Freeable-Memory** | `FreeableMemory` | `AWS/RDS` | `< 512 MB` | 2 x 1-minute periods | **HIGH** | Review database connection count and buffer cache |
| **RDS-Low-Storage-Space** | `FreeStorageSpace` | `AWS/RDS` | `< 10 GB` | 1 x 5-minute period | **CRITICAL** | RDS auto-expands storage; alert if cap approached |
| **Sandbox-Timeout-Spike** | `ExecutionTimeouts` | `AIInterview/Application` | `> 10 in 5 min` | 1 x 5-minute period | **MEDIUM** | Inspect candidate submissions for infinite loops |
| **Voice-Session-Drop-Rate** | `WebSocketDisconnects` | `AIInterview/Application` | `> 5% of sessions` | 2 x 5-minute periods | **MEDIUM** | Verify network jitter and STT/TTS gateway latency |

---

## 3. Log Aggregation & JSON Formatting

Production containers output log messages using `JSONLogFormatter` in [backend/app/core/logging.py](file:///c:/Users/priya/OneDrive/Desktop/PROJECTS/ai-interview-intelligence/backend/app/core/logging.py).

### Sample CloudWatch Log Event:
```json
{
  "timestamp": "2026-09-11T05:40:05Z",
  "level": "INFO",
  "logger": "ai_interview_intelligence",
  "message": "Interview session created successfully: 169073e8-a8d4-4ee6-98f5-857ea34af773",
  "source": "interviews.py:78",
  "request_id": "req-98f5-857ea34af773"
}
```

### Security Log Scrubbing Rules:
- Authorization tokens (`Bearer ...`) are automatically masked as `Bearer [REDACTED_TOKEN]`.
- JSON keys matching `password`, `secret`, `api_key`, or `token` have their string values masked as `"[REDACTED]"`.
- Raw candidate code submissions and system API keys are never written to standard application logs.

---

## 4. Health & Liveness Probe Protocol

| Endpoint | HTTP Method | Probe Type | Purpose | Container Action on Failure |
|:---|:---:|:---:|:---|:---|
| `/health/live` | `GET` | **Liveness** | Verifies FastAPI event loop is responsive | ECS / Docker restarts container after 3 failed probes (20s interval). |
| `/health/ready` | `GET` | **Readiness** | Verifies PostgreSQL DB connectivity, connection pool, and storage initialization | ALB stops routing traffic to the unhealthy target until healthy. |
| `/healthz` | `GET` | **Web Liveness** | Verifies Nginx reverse proxy is responsive | ALB target group health check. |

---

## 5. Operations Dashboard Specification

A unified CloudWatch dashboard `AI-Interview-Platform-Overview` displays:
1. **Traffic & Latency**: Requests/sec, P50, P95, P99 target response time.
2. **Error Rates**: 4xx and 5xx response counts over time.
3. **Container Metrics**: CPU and Memory utilization per ECS service.
4. **Database Diagnostics**: Active database connections, CPU utilization, replication lag.
5. **Business & AI Metrics**: Active mock interview sessions, code executions/min, voice interview turns/min, coaching analyses generated.
