# 🏗️ AWS Private RAG - Complete Build Guide (Weeks 1-11)

**Project Goal:** Build a production-ready, privacy-first RAG platform deployable to AWS

**Total Timeline:** 11 weeks  
**Your Skills:** Next.js, TypeScript, AWS CDK (from ChainRank)  
**New Skills:** Python FastAPI, ML ops, vector databases  

---

## 📊 Progress Tracker

| Week | Phase | Status | Deliverable |
|------|-------|--------|-------------|
| 1 | Local Dev Environment | ⏳ In Progress | Docker Compose working locally |
| 2 | AWS CDK Stacks | 🔲 Not Started | All 5 stacks deployable |
| 3 | CI/CD Pipeline | 🔲 Not Started | GitHub Actions automated |
| 4 | Document Processing | 🔲 Not Started | Upload → Embed → Store |
| 5 | Search & Chat | 🔲 Not Started | Query → LLM → Response |
| 6 | User Management | 🔲 Not Started | Auth + RBAC working |
| 7 | Analytics | 🔲 Not Started | Admin dashboard live |
| 8 | Compliance & Security | 🔲 Not Started | Audit logs + PII detection |
| 9 | Developer Experience | 🔲 Not Started | API docs + SDK |
| 10 | Documentation | 🔲 Not Started | Complete docs site |
| 11 | Testing & QA | 🔲 Not Started | 80%+ coverage, load tested |

---

## Week 1: Local Development Environment ⏳

**Goal:** Full stack running with `docker-compose up`

### Day 1-2: Backend Setup (Python FastAPI)

#### File Structure
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Settings (Pydantic BaseSettings)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py          # Dependency injection
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py      # Login, register endpoints
│   │   │   ├── documents.py # Upload, list, delete
│   │   │   ├── query.py     # Query endpoint
│   │   │   └── workspaces.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py      # JWT, password hashing
│   │   └── database.py      # SQLAlchemy setup
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py          # SQLAlchemy models
│   │   ├── document.py
│   │   └── workspace.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py          # Pydantic schemas
│   │   ├── document.py
│   │   └── query.py
│   └── services/
│       ├── __init__.py
│       ├── document_processor.py  # Text extraction
│       ├── embedding_service.py   # Generate embeddings
│       ├── vector_store.py        # Qdrant operations
│       └── llm_service.py         # Ollama integration
├── tests/
├── alembic/                 # DB migrations
├── requirements.txt
├── Dockerfile
└── pyproject.toml
```

#### Key Files to Create

**`backend/requirements.txt`:**
```txt
# Web Framework
fastapi==0.110.0
uvicorn[standard]==0.27.1
python-multipart==0.0.9

# Database
sqlalchemy==2.0.27
alembic==1.13.1
psycopg2-binary==2.9.9
asyncpg==0.29.0

# Authentication
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9

# AI/ML
langchain==0.1.10
qdrant-client==1.7.3
sentence-transformers==2.5.1
torch==2.2.0
transformers==4.37.2

# Document Processing
pypdf2==3.0.1
python-docx==1.1.0
pandas==2.2.0
openpyxl==3.1.2

# AWS
boto3==1.34.44
botocore==1.34.44

# Utilities
pydantic==2.6.1
pydantic-settings==2.1.0
httpx==0.26.0
tenacity==8.2.3
```

**`backend/app/main.py`:**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, documents, query, workspaces
from app.core.config import settings

app = FastAPI(
    title="AWS Private RAG API",
    description="Privacy-first RAG platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(query.router, prefix="/api/v1/query", tags=["query"])
app.include_router(workspaces.router, prefix="/api/v1/workspaces", tags=["workspaces"])

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/health/detailed")
async def detailed_health():
    # Check database, Qdrant, Ollama
    return {
        "api": "healthy",
        "database": "healthy",
        "vector_db": "healthy",
        "llm": "healthy"
    }
```

**`backend/Dockerfile`:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Day 3-4: Frontend Setup (Next.js 14)

#### File Structure
```
frontend/
├── app/
│   ├── layout.tsx
│   ├── page.tsx           # Landing page
│   ├── (auth)/
│   │   ├── login/
│   │   │   └── page.tsx
│   │   └── register/
│   │       └── page.tsx
│   ├── (dashboard)/
│   │   ├── layout.tsx
│   │   ├── documents/
│   │   │   └── page.tsx
│   │   ├── chat/
│   │   │   └── page.tsx
│   │   └── settings/
│   │       └── page.tsx
│   └── api/              # API routes (if needed)
├── components/
│   ├── ui/               # shadcn/ui components
│   ├── documents/
│   │   ├── upload-zone.tsx
│   │   ├── document-list.tsx
│   │   └── document-card.tsx
│   └── chat/
│       ├── chat-interface.tsx
│       ├── message-list.tsx
│       └── message-input.tsx
├── lib/
│   ├── api/
│   │   ├── client.ts     # Axios/fetch wrapper
│   │   ├── documents.ts
│   │   ├── query.ts
│   │   └── auth.ts
│   ├── hooks/
│   │   ├── use-documents.ts
│   │   ├── use-chat.ts
│   │   └── use-auth.ts
│   └── utils.ts
├── types/
│   └── index.ts
├── public/
├── package.json
├── tsconfig.json
├── tailwind.config.ts
└── next.config.mjs
```

**`frontend/package.json`:**
```json
{
  "name": "aws-private-rag-frontend",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint"
  },
  "dependencies": {
    "next": "14.2.3",
    "react": "18.3.1",
    "react-dom": "18.3.1",
    "@tanstack/react-query": "5.40.0",
    "axios": "1.7.2",
    "zustand": "4.5.2",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.1",
    "lucide-react": "^0.378.0",
    "tailwind-merge": "^2.3.0",
    "tailwindcss-animate": "^1.0.7"
  },
  "devDependencies": {
    "@types/node": "20.14.2",
    "@types/react": "18.3.3",
    "@types/react-dom": "18.3.0",
    "typescript": "5.4.5",
    "tailwindcss": "3.4.3",
    "postcss": "8.4.38",
    "autoprefixer": "10.4.19",
    "eslint": "8.57.0",
    "eslint-config-next": "14.2.3"
  }
}
```

**`frontend/Dockerfile.dev`:**
```dockerfile
FROM node:20-alpine

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci

# Copy source
COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev"]
```

### Day 5: Database Schema & Migrations

**`backend/alembic/versions/001_initial_schema.py`:**
```python
"""Initial schema

Revision ID: 001
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

def upgrade():
    # Users table
    op.create_table(
        'users',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('first_name', sa.String(100)),
        sa.Column('last_name', sa.String(100)),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('is_superuser', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, server_default=sa.text('now()'), onupdate=sa.text('now()')),
    )
    
    # Workspaces table
    op.create_table(
        'workspaces',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('owner_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE')),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('now()')),
        sa.Column('storage_quota_gb', sa.Integer, default=10),
        sa.Column('storage_used_gb', sa.Numeric(10, 2), default=0),
    )
    
    # Documents table
    op.create_table(
        'documents',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('workspace_id', UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE')),
        sa.Column('uploaded_by', UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('file_size', sa.BigInteger, nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=False),
        sa.Column('s3_key', sa.String(500), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('chunk_count', sa.Integer, default=0),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('now()')),
        sa.Column('metadata', JSONB),
    )
    
    # Create indexes
    op.create_index('idx_documents_workspace', 'documents', ['workspace_id', 'created_at'])
    op.create_index('idx_documents_status', 'documents', ['status'])

def downgrade():
    op.drop_index('idx_documents_status')
    op.drop_index('idx_documents_workspace')
    op.drop_table('documents')
    op.drop_table('workspaces')
    op.drop_table('users')
```

### Day 6-7: Integration & Testing

**Testing Docker Compose:**
```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Test API
curl http://localhost:8000/health

# Test Frontend
open http://localhost:3000

# Run migrations
docker-compose exec backend alembic upgrade head

# Pull Llama model
docker-compose exec ollama ollama pull llama3.1:8b
```

**Verification Checklist:**
- [ ] PostgreSQL accepting connections
- [ ] Qdrant UI accessible at http://localhost:6333/dashboard
- [ ] Ollama model downloaded and working
- [ ] Backend API docs at http://localhost:8000/docs
- [ ] Frontend loads at http://localhost:3000
- [ ] Database migrations run successfully

---

## Week 2: AWS CDK Stacks 🔲

**Goal:** Deploy infrastructure to AWS with `cdk deploy --all`

### CDK Project Structure
```
infrastructure/
├── bin/
│   └── infrastructure.ts    # CDK app entry point
├── lib/
│   ├── network-stack.ts     # VPC, subnets, security groups
│   ├── data-stack.ts        # RDS, S3, EFS
│   ├── compute-stack.ts     # ECS Fargate, EC2 (optional)
│   ├── auth-stack.ts        # Cognito
│   └── monitoring-stack.ts  # CloudWatch, alarms
├── test/
├── cdk.json
├── package.json
└── tsconfig.json
```

### Stack Dependencies
```
NetworkStack (VPC)
    ↓
DataStack (RDS, S3, EFS)
    ↓
AuthStack (Cognito)
    ↓
ComputeStack (ECS, EC2)
    ↓
MonitoringStack (CloudWatch)
```

### Key CDK Code

**`infrastructure/lib/network-stack.ts`:**
```typescript
import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import { Construct } from 'constructs';

export class NetworkStack extends cdk.Stack {
  public readonly vpc: ec2.Vpc;
  public readonly albSecurityGroup: ec2.SecurityGroup;
  public readonly ecsSecurityGroup: ec2.SecurityGroup;
  public readonly rdsSecurityGroup: ec2.SecurityGroup;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // VPC with public and private subnets
    this.vpc = new ec2.Vpc(this, 'PrivateRAGVPC', {
      maxAzs: 2,
      natGateways: 1,
      subnetConfiguration: [
        {
          name: 'Public',
          subnetType: ec2.SubnetType.PUBLIC,
          cidrMask: 24,
        },
        {
          name: 'Private',
          subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS,
          cidrMask: 24,
        },
      ],
    });

    // Security Groups
    this.albSecurityGroup = new ec2.SecurityGroup(this, 'ALBSecurityGroup', {
      vpc: this.vpc,
      description: 'Security group for Application Load Balancer',
      allowAllOutbound: true,
    });
    this.albSecurityGroup.addIngressRule(
      ec2.Peer.anyIpv4(),
      ec2.Port.tcp(443),
      'Allow HTTPS from internet'
    );

    this.ecsSecurityGroup = new ec2.SecurityGroup(this, 'ECSSecurityGroup', {
      vpc: this.vpc,
      description: 'Security group for ECS tasks',
    });
    this.ecsSecurityGroup.addIngressRule(
      this.albSecurityGroup,
      ec2.Port.allTraffic(),
      'Allow traffic from ALB'
    );

    this.rdsSecurityGroup = new ec2.SecurityGroup(this, 'RDSSecurityGroup', {
      vpc: this.vpc,
      description: 'Security group for RDS',
    });
    this.rdsSecurityGroup.addIngressRule(
      this.ecsSecurityGroup,
      ec2.Port.tcp(5432),
      'Allow PostgreSQL from ECS'
    );
  }
}
```

**Deployment Commands:**
```bash
cd infrastructure
npm install

# Bootstrap (first time)
cdk bootstrap

# Synthesize CloudFormation
cdk synth

# Deploy all stacks
cdk deploy --all --require-approval never

# Or deploy one at a time
cdk deploy NetworkStack
cdk deploy DataStack
cdk deploy AuthStack
cdk deploy ComputeStack
cdk deploy MonitoringStack
```

---

## Week 3: CI/CD Pipeline 🔲

**Goal:** Automated deployments via GitHub Actions

### GitHub Actions Workflow

**`.github/workflows/deploy.yml`:**
```yaml
name: Deploy to AWS

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

env:
  AWS_REGION: us-west-2
  ECR_REPOSITORY_BACKEND: private-rag-backend
  ECR_REPOSITORY_FRONTEND: private-rag-frontend

jobs:
  test-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: |
          cd backend
          pytest --cov=app --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  test-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '20'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      - name: Run tests
        run: |
          cd frontend
          npm test
      - name: Build
        run: |
          cd frontend
          npm run build

  deploy:
    needs: [test-backend, test-frontend]
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Login to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v1
      
      - name: Build and push backend image
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
        run: |
          cd backend
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY_BACKEND:$GITHUB_SHA .
          docker push $ECR_REGISTRY/$ECR_REPOSITORY_BACKEND:$GITHUB_SHA
      
      - name: Build and push frontend image
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
        run: |
          cd frontend
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY_FRONTEND:$GITHUB_SHA .
          docker push $ECR_REGISTRY/$ECR_REPOSITORY_FRONTEND:$GITHUB_SHA
      
      - name: Deploy CDK stacks
        run: |
          cd infrastructure
          npm ci
          npx cdk deploy --all --require-approval never \
            --context backendImageTag=$GITHUB_SHA \
            --context frontendImageTag=$GITHUB_SHA
```

---

## Weeks 4-11: Feature Implementation 🔲

Due to length, here's the **high-level roadmap** for remaining weeks. Each week follows the same pattern:

1. **Design:** Review APIs, schemas, UI mockups
2. **Implement:** Write code (backend → frontend → tests)
3. **Test:** Unit + integration tests
4. **Document:** Update API docs, README
5. **Deploy:** Push to AWS, verify

### Week 4: Document Processing
- PDF/DOCX text extraction
- Chunking with LangChain
- Embedding generation (sentence-transformers)
- Qdrant storage

### Week 5: Search & Chat
- Vector search endpoint
- LLM prompt engineering
- Streaming responses (WebSocket)
- Citation extraction

### Week 6: User Management
- Cognito integration
- JWT middleware
- RBAC implementation
- Workspace management

### Week 7: Analytics
- Usage tracking
- Admin dashboard
- Cost monitoring
- Storage metrics

### Week 8: Compliance & Security
- Audit logs
- PII detection
- Data retention policies
- Security hardening

### Week 9: Developer Experience
- OpenAPI docs auto-generation
- Python SDK (`aws-private-rag-sdk`)
- CLI tool
- Webhook system

### Week 10: Documentation
- Getting started guide
- API reference
- Architecture diagrams
- Video tutorials

### Week 11: Testing & QA
- Unit tests (80%+ coverage)
- Integration tests
- E2E tests (Playwright)
- Load testing (Locust)
- Security scanning (OWASP ZAP)

---

## 🚀 Quick Start (After Week 1 Complete)

```bash
# Clone and start
git clone https://github.com/your-org/aws-private-rag.git
cd aws-private-rag
docker-compose up

# In another terminal, pull LLM
docker-compose exec ollama ollama pull llama3.1:8b

# Run migrations
docker-compose exec backend alembic upgrade head

# Create admin user
docker-compose exec backend python scripts/create_admin.py

# Open browser
open http://localhost:3000
```

---

## 📞 Need Help?

Stuck on a week? Create an issue on GitHub with:
- Week number
- What you're trying to do
- Error message (if any)
- What you've tried

---

**Last Updated:** July 13, 2026  
**Next Review:** Week 6 (mid-project check-in)
