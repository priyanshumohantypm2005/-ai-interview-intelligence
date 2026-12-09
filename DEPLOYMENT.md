# Production Deployment Guide

**Platform**: AI Interview Intelligence & Adaptive Coaching Platform  
**Target Phase**: Phase 19 Production Release  

---

## 1. Local Docker Production Deployment (Self-Hosted)

For on-premise, staging, or self-hosted deployment using Docker Compose:

### Prerequisites:
- Docker Engine 24+ and Docker Compose v2.20+
- Port 80, 8000, and 5432 available on host

### Deployment Steps:
1. **Prepare Environment File**:
   ```bash
   cp .env.example .env.production
   ```
   Configure production values:
   ```ini
   ENVIRONMENT=production
   DEBUG=false
   LOG_FORMAT=json
   JWT_SECRET_KEY=generate_a_random_32_character_secret_here!
   POSTGRES_PASSWORD=strong_random_db_password_here
   CORS_ORIGINS=https://app.yourdomain.com
   ```

2. **Launch Production Stack**:
   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
   ```

3. **Verify Service Health**:
   ```bash
   docker compose -f docker-compose.prod.yml ps
   curl -f http://localhost:8000/health/ready
   curl -f http://localhost/healthz
   ```

4. **Execute Database Migrations**:
   ```bash
   docker compose -f docker-compose.prod.yml exec backend alembic upgrade head
   ```

---

## 2. AWS Cloud Architecture Deployment (ECS Fargate + RDS Multi-AZ)

### Architecture Overview:
- **DNS / TLS**: Amazon Route 53 + AWS Certificate Manager (ACM) TLS 1.3
- **Ingress**: AWS Application Load Balancer (ALB)
- **Compute**: AWS ECS Fargate Tasks (Backend API + Frontend Web)
- **Database**: Amazon RDS PostgreSQL 16 Multi-AZ
- **Storage**: Amazon S3 (Private, SSE-KMS encrypted)
- **Secrets**: AWS Secrets Manager

---

### Step 1: Provision Cloud Infrastructure via CloudFormation
```bash
aws cloudformation create-stack \
    --stack-name ai-interview-platform-prod \
    --template-body file://infra/aws/cloudformation-template.yaml \
    --parameters \
        ParameterKey=EnvironmentName,ParameterValue=production \
        ParameterKey=DomainName,ParameterValue=app.ai-interview-intelligence.com \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM
```
Wait for stack completion:
```bash
aws cloudformation wait stack-create-complete --stack-name ai-interview-platform-prod
```

---

### Step 2: Create Amazon ECR Repositories & Push Images
```bash
# 1. Create repositories
aws ecr create-repository --repository-name ai-interview-backend
aws ecr create-repository --repository-name ai-interview-frontend
aws ecr create-repository --repository-name ai-interview-sandbox

# 2. Authenticate Docker with ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 123456789012.dkr.ecr.us-east-1.amazonaws.com

# 3. Build and Tag Images
docker build -t 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-backend:latest ./backend
docker build -t 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-frontend:latest ./frontend
docker build -t 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-sandbox:latest -f ./backend/Dockerfile.sandbox ./backend

# 4. Push to ECR
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-backend:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-frontend:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-interview-sandbox:latest
```

---

### Step 3: Run Database Migrations in ECS
Run a one-time migration task using ECS Fargate:
```bash
aws ecs run-task \
    --cluster production-ai-interview-cluster \
    --task-definition ai-interview-backend-prod \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-0123456789abcdef0],securityGroups=[sg-0123456789abcdef0],assignPublicIp=ENABLED}" \
    --overrides '{"containerOverrides": [{"name": "api", "command": ["alembic", "upgrade", "head"]}]}'
```

---

### Step 4: Verify Deployment Health
```bash
# Test API readiness via ALB DNS
curl https://api.ai-interview-intelligence.com/health/ready

# Test Frontend HTTP status
curl -I https://app.ai-interview-intelligence.com/
```
