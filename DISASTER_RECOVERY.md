# Disaster Recovery & Business Continuity Plan

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Phase**: Phase 19 Production Release  
**Last Updated**: 2026-09-11  

---

## 1. Objectives & SLA Targets

- **RTO (Recovery Time Objective)**: **< 30 minutes** for complete platform restoration in a secondary AWS region.
- **RPO (Recovery Point Objective)**: **< 5 minutes** of maximum allowable data loss.
- **Availability Target**: **99.9% uptime** (~43 minutes allowable downtime per month).

---

## 2. Component Disaster Scenarios & Mitigation Strategies

```mermaid
flowchart TD
    subgraph Scenarios["Failure Scenarios"]
        S1["AZ Outage (Zone Failure)"]
        S2["Database Corruption / Accidental Deletion"]
        S3["Container Crash / Bad Release"]
        S4["Data Center / Region Disaster"]
    end

    subgraph Mitigations["Automated & Runbook Mitigations"]
        M1["RDS Multi-AZ Auto-Failover (< 60s)"]
        M2["RDS Point-in-Time Recovery (PITR - 5 min RPO)"]
        M3["ECS Automated Rollback on Unhealthy Target"]
        M4["CloudFormation Multi-Region Deployment + S3 CRR"]
    end

    S1 --> M1
    S2 --> M2
    S3 --> M3
    S4 --> M4
```

---

## 3. Database Recovery Procedures

### A. Automatic Multi-AZ Failover (Zero Operator Action Required)
Amazon RDS PostgreSQL operates in a Multi-AZ configuration across two Availability Zones (`PrivateSubnet1` and `PrivateSubnet2`).
- If the primary database hardware or availability zone fails, Amazon RDS automatically initiates a failover to the synchronized standby replica.
- Failover typically completes within **60 to 120 seconds**.
- The database DNS endpoint remains identical; application connections in the pool automatically reconnect.

### B. Point-in-Time Recovery (PITR) Runbook
Use this procedure if accidental data deletion or schema corruption occurs:
1. Open the Amazon RDS Console or execute the AWS CLI:
   ```bash
   aws rds restore-db-instance-to-point-in-time \
       --source-db-instance-identifier production-ai-interview-db \
       --target-db-instance-identifier production-ai-interview-db-restored \
       --restore-time 2026-09-11T10:30:00.000Z \
       --db-subnet-group-name production-db-subnet-group \
       --vpc-security-group-ids sg-0123456789abcdef0
   ```
2. Verify data integrity on the restored instance.
3. Update the `DATABASE_URL` in AWS Secrets Manager to point to the restored DB endpoint.
4. Trigger an ECS service rolling update to pick up the restored database connection:
   ```bash
   aws ecs update-service \
       --cluster production-ai-interview-cluster \
       --service production-api-service \
       --force-new-deployment
   ```

---

## 4. Application Rollback Runbook (Zero-Downtime Reversion)

If a bad deployment causes elevated error rates or breaks backward compatibility:

### Fast Rollback via AWS CLI:
```bash
# 1. Retrieve the previous known-good task definition revision
PREV_REVISION=$(aws ecs describe-services \
    --cluster production-ai-interview-cluster \
    --services production-api-service \
    --query "services[0].deployments[?status=='INACTIVE'].taskDefinition" \
    --output text | tail -n 1)

# 2. Update service to use previous revision
aws ecs update-service \
    --cluster production-ai-interview-cluster \
    --service production-api-service \
    --task-definition "$PREV_REVISION"

# 3. Repeat for Web frontend if needed
aws ecs update-service \
    --cluster production-ai-interview-cluster \
    --service production-web-service \
    --task-definition ai-interview-frontend-prod:PREVIOUS_REVISION
```

---

## 5. Storage (S3) Durability & Recovery

- **S3 Versioning**: Enabled on `AssetsBucket` to protect against accidental overwrite or deletion of uploaded candidate resumes or audio recordings.
- **Lifecycle Policies**: Temporary files in `temp/` prefix expire automatically after 7 days to prevent unnecessary storage inflation.
- **Cross-Region Replication (CRR)**: For enterprise disaster recovery, S3 objects can be asynchronously replicated to a secondary region (e.g. `us-west-2`).

---

## 6. Incident Escalation & Response Matrix

| Severity Level | Definition | Response Time | Incident Lead | Communication Channel |
|:---|:---|:---:|:---|:---|
| **SEV-1 (Critical)** | Core interview APIs down, database unreachable, widespread 5xx errors | **< 15 minutes** | Principal Architect / On-Call SRE | `#incident-sev1` Slack / PagerDuty |
| **SEV-2 (Major)** | Degradation in specific subsystem (e.g. code sandbox timing out, voice websocket jitter) | **< 1 hour** | Lead Backend Engineer | `#incident-ops` Slack |
| **SEV-3 (Minor)** | Non-blocking UI glitch, reporting delay, metric reporting latency | **< 4 hours** | Senior Full-Stack Engineer | JIRA / GitHub Issues |
