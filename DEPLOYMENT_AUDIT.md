# Production Deployment Audit: AI Interview Intelligence Platform

**Audit Date**: 2026-09-11  
**Target Milestone**: Live AWS Production Deployment  
**Governing Baseline**: Phases 0–19 Complete (100% Phase Completion, 333 passing tests)  

---

## 1. Current AWS Architecture

The platform architecture codified in Phase 19 is a multi-tier, highly available, secure cloud topology:

- **Ingress Tier**: AWS Application Load Balancer (ALB) provisioned across two public subnets in two Availability Zones (`us-east-1a`, `us-east-1b`), terminating external HTTP/HTTPS traffic.
- **Routing**:
  - `/api/*` and `/health/*` forwarded to Backend Target Group (`BackendTargetGroup`, port 8000).
  - `/*` forwarded to Frontend Target Group (`FrontendTargetGroup`, port 80).
- **Compute Tier**: Amazon ECS Fargate cluster hosting two containerized services:
  - `ai-interview-backend-prod`: FastAPI (Python 3.13 slim), unprivileged user `appuser` (`UID 10001`), JSON logging with automatic credential scrubbing.
  - `ai-interview-frontend-prod`: Nginx 1.25 Alpine runtime serving compiled React 18 / Vite SPA bundle, non-root user `nginx` (`UID 101`), hardened security headers (`CSP`, `HSTS`, `X-Frame-Options`).
- **Sandbox Isolation (Phase 15/19)**: Coding interview execution runs in transient `ai-interview-sandbox:latest` containers (`--network none`, `--read-only`, `--tmpfs /tmp`, `--memory 256m`, `--cpus 0.5`, `--cap-drop=ALL`, `UID 1001`).
- **Database Tier**: Amazon RDS PostgreSQL 16 Multi-AZ instance (`db.t4g.medium`) located strictly in private subnets, encrypted at rest via AWS KMS CMK, automated 30-day backups, and 5-minute Point-in-Time Recovery (PITR).
- **Storage Tier**: Amazon S3 private bucket with strict `BlockPublicAccess`, server-side KMS encryption (`aws:kms`), lifecycle cleanup on temporary artifacts, and presigned URL access.
- **Secrets Management**: AWS Secrets Manager storing database credentials and JWT secret keys, injected into ECS tasks at launch.

---

## 2. Required AWS Resources

| Resource Type | Resource Identifier / Name | Configuration Details |
|:---|:---|:---|
| **VPC** | `production-ai-interview-vpc` | CIDR `10.0.0.0/16`, DNS hostnames and support enabled |
| **Subnets (Public)** | `production-public-subnet-1`, `production-public-subnet-2` | `10.0.1.0/24`, `10.0.2.0/24` in 2 AZs with IGW |
| **Subnets (Private)** | `production-private-subnet-1`, `production-private-subnet-2` | `10.0.10.0/24`, `10.0.11.0/24` in 2 AZs with NAT Gateway |
| **Internet Gateway** | `production-igw` | Attached to VPC |
| **NAT Gateway** | `production-nat-gw-1` | Single EIP in `PublicSubnet1` routing outbound private traffic |
| **Security Groups** | `ALBSecurityGroup`, `ECSSecurityGroup`, `DatabaseSecurityGroup` | ALB allows 80/443 from internet; ECS allows 80/8000 from ALB only; DB allows 5432 from ECS only |
| **KMS Key** | `KMSKey` | Customer Managed Key with automated key rotation |
| **Secrets Manager** | `production/ai-interview-platform` | Stores master DB password, JWT secret key, and S3 bucket name |
| **RDS Instance** | `PostgresDB` | PostgreSQL 16, Multi-AZ, 50GB gp3 storage (max 200GB autoscaling), private DB subnet group |
| **S3 Bucket** | `production-ai-interview-assets-<ACCOUNT_ID>` | Private bucket, KMS encrypted, BlockPublicAcls=true |
| **ECS Cluster** | `production-ai-interview-cluster` | Fargate cluster with Container Insights enabled |
| **ALB** | `production-interview-alb` | Internet-facing ALB with public subnets and ALB security group |
| **Target Groups** | `production-api-tg`, `production-web-tg` | Port 8000 (`/health/live`) and Port 80 (`/healthz`) |
| **ECR Repositories** | `ai-interview-backend`, `ai-interview-frontend`, `ai-interview-sandbox` | Tagged with Git SHA and `latest`, vulnerability scanning enabled |
| **IAM Roles** | `ecsTaskExecutionRole`, `aiInterviewBackendTaskRole`, `aiInterviewFrontendTaskRole` | Least-privilege roles for CloudWatch logs, ECR pull, Secrets Manager read, and S3 access |

---

## 3. Required Environment Variables

### Backend API:
- `ENVIRONMENT`: `production`
- `DEBUG`: `false`
- `LOG_LEVEL`: `INFO`
- `LOG_FORMAT`: `json`
- `BACKEND_HOST`: `0.0.0.0`
- `BACKEND_PORT`: `8000`
- `STORAGE_BACKEND`: `s3`
- `S3_BUCKET_NAME`: Name of provisioned S3 assets bucket
- `AWS_REGION`: Deployment region (default `us-east-1`)
- `SANDBOX_MODE`: `docker`
- `SANDBOX_DOCKER_IMAGE`: `ai-interview-sandbox:latest`
- `CODE_EXECUTION_ENABLED`: `true`
- `CODE_EXECUTION_TIMEOUT_SECONDS`: `4.0`
- `CODE_MAX_OUTPUT_BYTES`: `30000`
- `CORS_ORIGINS`: Comma-separated list of allowed origins (e.g. `https://<DOMAIN_OR_ALB_DNS>`)
- `AI_PROVIDER`: `auto` (or `openai` / `gemini` / `deterministic`)

### Frontend Web:
- `VITE_API_URL`: Set to empty string `""` (for same-origin reverse-proxy through ALB) or the public ALB/Domain URL.

---

## 4. Required Secrets

All production secrets must be securely stored in **AWS Secrets Manager** (`production/ai-interview-platform`):

1. **`DATABASE_URL`**:
   - Format: `postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<RDS_ENDPOINT>:5432/ai_interview_intelligence`
   - Generated dynamically or assembled from CloudFormation RDS output and generated master password.
2. **`JWT_SECRET_KEY`**:
   - Cryptographically random 64-character hexadecimal or base64 string (minimum 32 bytes).
   - Enforced by `config.py` in production mode (default placeholder explicitly rejected).
3. **`OPENAI_API_KEY` / `GEMINI_API_KEY` (Optional for live LLM providers)**:
   - Required only if live external AI evaluation is requested instead of deterministic test scoring.

---

## 5. Required Domain Configuration

1. **Custom Domain Path (Recommended)**:
   - Fully qualified domain name (e.g. `interview.yourdomain.com`).
   - ACM Certificate requested in the target region with DNS validation (`*.yourdomain.com` or specific FQDN).
   - Route 53 Alias record pointing `A` record to Application Load Balancer DNS.
2. **Direct ALB DNS Path (Fallback / Initial Validation)**:
   - Uses the AWS-assigned ALB DNS name: `production-interview-alb-<ID>.<REGION>.elb.amazonaws.com`.
   - Enables immediate end-to-end verification over HTTP (port 80) prior to DNS delegation.

---

## 6. Required IAM Permissions

The deploying AWS CLI identity requires permissions across the following AWS services:
- **CloudFormation**: `cloudformation:CreateStack`, `cloudformation:DescribeStacks`, `cloudformation:DescribeStackEvents`, `cloudformation:UpdateStack`, `cloudformation:DeleteStack`, `cloudformation:ValidateTemplate`
- **EC2 / VPC**: `ec2:*Vpc*`, `ec2:*Subnet*`, `ec2:*RouteTable*`, `ec2:*InternetGateway*`, `ec2:*NatGateway*`, `ec2:*SecurityGroup*`, `ec2:*Address*`, `ec2:Describe*`
- **RDS**: `rds:CreateDBInstance`, `rds:CreateDBSubnetGroup`, `rds:DescribeDBInstances`, `rds:ModifyDBInstance`, `rds:ListTagsForResource`
- **S3**: `s3:CreateBucket`, `s3:PutBucketPolicy`, `s3:PutBucketEncryption`, `s3:PutPublicAccessBlock`, `s3:PutLifecycleConfiguration`
- **KMS**: `kms:CreateKey`, `kms:PutKeyPolicy`, `kms:EnableKeyRotation`, `kms:DescribeKey`, `kms:CreateAlias`
- **Secrets Manager**: `secretsmanager:CreateSecret`, `secretsmanager:GetSecretValue`, `secretsmanager:PutSecretValue`, `secretsmanager:DescribeSecret`
- **ECS**: `ecs:CreateCluster`, `ecs:RegisterTaskDefinition`, `ecs:CreateService`, `ecs:UpdateService`, `ecs:Describe*`
- **ECR**: `ecr:CreateRepository`, `ecr:GetAuthorizationToken`, `ecr:BatchCheckLayerAvailability`, `ecr:PutImage`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload`
- **Elastic Load Balancing**: `elasticloadbalancing:CreateLoadBalancer`, `elasticloadbalancing:CreateTargetGroup`, `elasticloadbalancing:CreateListener`, `elasticloadbalancing:Describe*`
- **IAM**: `iam:CreateRole`, `iam:AttachRolePolicy`, `iam:PassRole`, `iam:PutRolePolicy`, `iam:GetRole`
- **CloudWatch Logs**: `logs:CreateLogGroup`, `logs:PutRetentionPolicy`, `logs:DescribeLogGroups`

---

## 7. Current Deployment Blockers & Technical Fixes Required

1. **CloudFormation Template YAML Syntax Issue**:
   - In `infra/aws/cloudformation-template.yaml` line 286:
     ```yaml
     MasterUserPassword: '{{resolve:secretsmanager:' + !Ref AppSecrets + ':SecretString:password}}'
     ```
   - CloudFormation does not support JavaScript string concatenation (`+`). This must be corrected to:
     ```yaml
     MasterUserPassword: !Sub '{{resolve:secretsmanager:${AppSecrets}:SecretString:password}}'
     ```
2. **ECS Task Definitions Account ID Placeholders**:
   - `infra/aws/ecs-task-backend.json` and `infra/aws/ecs-task-frontend.json` reference placeholder account `123456789012`.
   - Must be dynamically updated with the real AWS Account ID retrieved during Step 1.
3. **ECS Task Definitions in CloudFormation**:
   - The CloudFormation template defines the Cluster, ALB, and Target Groups, but the ECS Task Definitions and ECS Services are defined in separate JSON files.
   - For complete orchestration, either the task definitions must be registered via `aws ecs register-task-definition` and services created via `aws ecs create-service`, or incorporated into the CloudFormation template once image URIs are available.
4. **AWS CLI Authentication Verification**:
   - Must execute `aws sts get-caller-identity` to verify if real credentials are present and active on the host machine.
5. **Docker Daemon Availability**:
   - Building the backend, frontend, and sandbox images requires Docker daemon to be running locally.

---

## 8. Local Prerequisites

| Tool | Verification Command | Purpose |
|:---|:---|:---|
| **AWS CLI** | `aws --version` | AWS API interaction, infrastructure provisioning |
| **Docker** | `docker --version` | Container image build and ECR push |
| **Git** | `git --version` | Version control, commit SHA tagging |
| **Node.js** | `node --version` | Frontend asset compilation and verification |
| **npm** | `npm --version` | Frontend package management |
| **Python** | `python --version` | Backend test runner, smoke testing, Alembic |

---

## 9. Deployment Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Op as Operator / CI
    participant AWS as AWS CloudFormation
    participant ECR as Amazon ECR
    participant RDS as Amazon RDS
    participant ECS as Amazon ECS Fargate
    participant ALB as Application Load Balancer

    Op->>Op: Step 1: Verify Local Tools & AWS Auth (STS)
    Op->>Op: Step 2-4: Confirm Region, Validate Account, Prepare Secrets
    Op->>ECR: Step 7-8: Build & Push Images (backend, frontend, sandbox)
    Op->>AWS: Step 9: Deploy CloudFormation (VPC, RDS, S3, KMS, ALB)
    AWS->>RDS: Provision RDS PostgreSQL 16 Multi-AZ
    AWS->>ALB: Provision ALB & Target Groups
    Op->>RDS: Step 11: Run Database Migrations (alembic upgrade head)
    Op->>ECS: Step 13-14: Register Task Defs & Deploy ECS Services
    ECS->>ALB: Register Tasks to Target Groups
    Op->>ALB: Step 15-18: Verify ALB Routing, Healthchecks & Logs
    Op->>ALB: Step 19-25: Run Smoke Tests & Security / Perf Benchmarks
```

---

## 10. Rollback Strategy

1. **ECS Application Rollback**:
   - If an updated container fails readiness probes or crashes, ECS rolling update preserves existing tasks.
   - Rollback command to immediate previous task definition revision:
     ```bash
     aws ecs update-service --cluster production-ai-interview-cluster --service production-api-service --task-definition ai-interview-backend-prod:<PREV_REV>
     ```
2. **CloudFormation Rollback**:
   - If CloudFormation stack creation or update fails, CloudFormation automatically rolls back all newly provisioned resources.
3. **Database Point-in-Time Recovery (PITR)**:
   - Continuous transaction logs retained for 30 days allow restoring the database to any specific minute prior to an incident:
     ```bash
     aws rds restore-db-instance-to-point-in-time \
         --source-db-instance-identifier production-ai-interview-db \
         --target-db-instance-identifier production-ai-interview-db-restored \
         --restore-time <ISO_TIMESTAMP>
     ```
4. **ECR Image Versioning**:
   - Every release image is tagged with the exact immutable Git SHA (`ai-interview-backend:<GIT_SHA>`), ensuring any historical container version can be deployed in under 60 seconds.
