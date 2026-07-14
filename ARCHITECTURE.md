# 🏗️ AWS Private RAG - Architecture Documentation

**Version:** 1.0.0  
**Last Updated:** July 13, 2026

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Component Architecture](#component-architecture)
3. [Data Flow](#data-flow)
4. [Security Architecture](#security-architecture)
5. [Deployment Architecture](#deployment-architecture)
6. [Database Schema](#database-schema)
7. [API Design](#api-design)
8. [Performance Considerations](#performance-considerations)

---

## System Overview

AWS Private RAG is a privacy-first document intelligence platform built on AWS serverless architecture. The system processes documents, generates embeddings, and enables semantic search with LLM-powered answers—all without sending data to external APIs.

### Core Principles

1. **Privacy First** - All data stays in customer's AWS VPC
2. **Open Source** - Full transparency and audit ability
3. **Production-Ready** - Enterprise features from day one
4. **Cost-Effective** - Serverless where possible, spot instances for compute
5. **Compliance-Ready** - HIPAA/SOC 2 capable architecture

---

## Component Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Client Browser                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Next.js 14 Frontend (React)                             │  │
│  │  - Server Components (RSC)                               │  │
│  │  - Client Components (interactive UI)                    │  │
│  │  - React Query (state management)                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTPS / WebSocket
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  AWS Application Load Balancer                                  │
│  - SSL/TLS Termination (ACM Certificate)                        │
│  - Health Checks                                                │
│  - WAF (Web Application Firewall)                               │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┴────────────────┐
        │                                  │
        ▼                                  ▼
┌────────────────────┐          ┌────────────────────┐
│  ECS Fargate       │          │  ECS Fargate       │
│  (Next.js SSR)     │          │  (FastAPI)         │
│                    │          │                    │
│  - Static Assets   │          │  - REST API        │
│  - Server Rendering│          │  - WebSocket       │
│  - API Proxy       │          │  - RAG Pipeline    │
└────────────────────┘          └─────────┬──────────┘
                                          │
                    ┌─────────────────────┼─────────────────────┐
                    │                     │                     │
                    ▼                     ▼                     ▼
         ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
         │  Amazon RDS      │  │  Qdrant          │  │  Ollama          │
         │  (PostgreSQL)    │  │  (Vector DB)     │  │  (LLM Inference) │
         │                  │  │                  │  │                  │
         │  - User data     │  │  - Embeddings    │  │  - Llama 3.1 8B  │
         │  - Metadata      │  │  - Vector search │  │  - or 70B (GPU)  │
         │  - Audit logs    │  │  - EFS backed    │  │  - EC2 Spot      │
         └──────────────────┘  └──────────────────┘  └──────────────────┘
                    │
                    ▼
         ┌──────────────────┐
         │  Amazon S3       │
         │  (Private)       │
         │                  │
         │  - Documents     │
         │  - Chunks        │
         │  - Backups       │
         │  - Encrypted     │
         └──────────────────┘
```

### Technology Stack Rationale

| Component | Technology | Why? |
|-----------|------------|------|
| **Frontend** | Next.js 14 | Server Components reduce client bundle, excellent DX |
| **Backend** | FastAPI | High performance, async by default, automatic OpenAPI docs |
| **Database** | PostgreSQL | ACID compliance, JSON support, mature ecosystem |
| **Vector DB** | Qdrant | Open source, fast, Rust-based performance |
| **LLM** | Llama 3.1 | Open source, no API costs, privacy-preserving |
| **Orchestration** | LangChain | Industry standard for RAG, extensive integrations |
| **Compute** | ECS Fargate | Serverless containers, easy scaling, no server management |
| **IaC** | AWS CDK | TypeScript-based, type-safe, reusable constructs |

---

## Data Flow

### Document Processing Pipeline

```
1. Upload
   User uploads file → Frontend → Presigned S3 URL → Direct upload to S3
   
2. Processing Trigger
   S3 Event → SQS Queue → Backend Worker picks up job
   
3. Text Extraction
   Worker downloads from S3 → Extract text:
   - PDF: PyPDF2 + pdfplumber
   - DOCX: python-docx
   - Images: AWS Textract OCR
   - CSV/XLSX: pandas
   
4. Chunking
   Text → LangChain RecursiveCharacterTextSplitter
   - Chunk size: 500 tokens
   - Overlap: 50 tokens
   - Preserves semantic boundaries (paragraphs, sentences)
   
5. Embedding Generation
   Each chunk → sentence-transformers/all-MiniLM-L6-v2
   - 384-dimensional vectors
   - ~50ms per chunk on CPU
   - Batched for efficiency (32 chunks at a time)
   
6. Vector Storage
   Embeddings + metadata → Qdrant
   Metadata includes:
   - document_id, chunk_id, page_number
   - user_id, workspace_id
   - created_at, file_name
   
7. Metadata Storage
   Document record → PostgreSQL
   - Status: processing → ready
   - Chunk count, file size, MIME type
   - Searchable via full-text search
   
8. Notification
   Job complete → WebSocket → Frontend updates UI
```

### Query Pipeline

```
1. User Query
   User types question → Frontend → POST /api/query
   
2. Query Embedding
   Question → same embedding model → 384-dim vector
   
3. Vector Search
   Query vector → Qdrant.search(top_k=5)
   Returns: 5 most similar chunks with scores
   
4. Reranking (Optional)
   Top 10 retrieved → CrossEncoder reranker → Top 5 final
   Improves relevance at cost of latency (+200ms)
   
5. Context Assembly
   Retrieved chunks → Format into prompt:
   ```
   You are a helpful AI assistant. Answer based on the context below.
   
   Context:
   [Chunk 1 from doc.pdf, page 3]
   ...
   [Chunk 2 from doc.pdf, page 5]
   ...
   
   Question: {user_question}
   
   Answer:
   ```
   
6. LLM Inference
   Prompt → Ollama (Llama 3.1) → Streamed response
   Streaming: tokens sent as generated (better UX)
   
7. Citation Extraction
   Parse LLM response → Extract chunk IDs referenced
   → Fetch original text + page numbers
   
8. Response Delivery
   Answer + Citations → WebSocket → Frontend
   Frontend highlights cited text in document viewer
   
9. Logging
   Query, response, latency, sources → PostgreSQL audit log
```

### Conversation Memory

```
1. First Query: No history, fresh context
2. Follow-up Query:
   - Last N messages (default N=5) retrieved from DB
   - Appended to prompt as conversation history
   - Recent queries embedded and used for semantic follow-up detection
3. Context Window Management:
   - Track total tokens in conversation
   - If approaching limit (8K for Llama 3.1 8B):
     - Summarize older messages with LLM
     - Keep recent N messages verbatim
```

---

## Security Architecture

### Defense in Depth

```
Layer 1: Network
├─ Private VPC with public/private subnets
├─ Security groups: deny all except required ports
├─ Network ACLs: additional layer
└─ No direct internet access for data services

Layer 2: Application
├─ WAF rules: SQLi, XSS, rate limiting
├─ Input validation: Pydantic schemas
├─ Output encoding: prevent injection attacks
└─ JWT authentication: signed tokens, short expiry

Layer 3: Data
├─ Encryption at rest: S3 (SSE-S3), RDS (AES-256), EFS
├─ Encryption in transit: TLS 1.3 everywhere
├─ Database-level encryption: pgcrypto for sensitive fields
└─ Key management: AWS KMS

Layer 4: Access Control
├─ IAM roles: least privilege per service
├─ Cognito: user authentication + MFA
├─ RBAC: role-based permissions (admin, editor, viewer)
└─ Workspace isolation: data scoped to workspace

Layer 5: Monitoring
├─ CloudWatch Logs: all API requests logged
├─ Audit trail: who accessed what, when
├─ Anomaly detection: ML-based unusual activity alerts
└─ SIEM integration: export logs to Splunk/Datadog
```

### Threat Model

| Threat | Mitigation |
|--------|----------|
| **Data Breach** | Encryption at rest, private VPC, no external API calls |
| **Unauthorized Access** | Cognito MFA, JWT, RBAC, workspace isolation |
| **Prompt Injection** | Input sanitization, output encoding, separate instruction/data |
| **Model Extraction** | Model runs in private network, no direct access |
| **DoS Attack** | WAF rate limiting, auto-scaling, Fargate quotas |
| **Insider Threat** | Audit logs, least privilege, data access monitoring |

### Compliance Mappings

**HIPAA:**
- ✅ Encryption at rest and in transit
- ✅ Access controls (RBAC + audit logs)
- ✅ Data retention policies
- ✅ BAA-capable AWS services only
- ⚠️ Requires: AWS HIPAA eligibility form + BAA

**SOC 2 Type II:**
- ✅ Security: Encryption, access controls
- ✅ Availability: Multi-AZ, backups
- ✅ Processing Integrity: Input validation
- ✅ Confidentiality: Private VPC, no external sharing
- ⚠️ Requires: Audit firm engagement

---

## Deployment Architecture

### Serverless Mode (CPU, $65/month)

```
┌─────────────────────────────────────────┐
│  AWS Account (us-west-2)               │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  ECS Fargate (1 task)             │ │
│  │  ├─ Next.js (0.25 vCPU, 512MB)    │ │
│  │  ├─ FastAPI (0.25 vCPU, 512MB)    │ │
│  │  ├─ Ollama (0.5 vCPU, 1GB)        │ │
│  │  └─ Qdrant (0.25 vCPU, 512MB)     │ │
│  └───────────────────────────────────┘ │
│                                         │
│  RDS (db.t4g.micro): $12/month         │
│  S3 (50GB): $1.15/month                │
│  EFS (10GB): $3/month                  │
│  ALB: $18/month                        │
│  Data transfer: ~$5/month              │
└─────────────────────────────────────────┘
Total: ~$65/month
```

### GPU Mode (70B model, $356/month)

```
┌─────────────────────────────────────────┐
│  AWS Account (us-west-2)               │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  ECS Fargate (2 tasks)            │ │
│  │  ├─ Next.js + FastAPI + Qdrant    │ │
│  │  │  (2 vCPU, 4GB RAM)             │ │
│  └───────────────────────────────────┘ │
│                │                        │
│                └──────────┐             │
│  ┌─────────────────────────▼─────────┐ │
│  │  EC2 g5.xlarge Spot Instance      │ │
│  │  ├─ 4 vCPU, 16GB RAM              │ │
│  │  ├─ 1x NVIDIA A10G GPU (24GB)     │ │
│  │  ├─ Ollama (Llama 3.1 70B)        │ │
│  │  └─ Spot pricing: ~$0.30/hr       │ │
│  └───────────────────────────────────┘ │
│                                         │
│  RDS (db.t4g.small): $24/month         │
│  S3 (500GB): $12/month                 │
│  EFS (100GB): $30/month                │
│  ALB: $18/month                        │
│  Data transfer: ~$20/month             │
│  EC2 Spot: ~$220/month                 │
└─────────────────────────────────────────┘
Total: ~$356/month
```

### Multi-AZ Production (HA, $1,200/month)

```
Region: us-west-2
├─ AZ1 (us-west-2a)
│  ├─ ECS Tasks: 2x Fargate
│  └─ RDS Primary
│
├─ AZ2 (us-west-2b)
│  ├─ ECS Tasks: 2x Fargate
│  └─ RDS Standby (Multi-AZ)
│
└─ AZ3 (us-west-2c)
   └─ ECS Tasks: 2x Fargate

Auto-scaling:
  Min: 2 tasks
  Max: 10 tasks
  Target: 70% CPU utilization
```

---

## Database Schema

### PostgreSQL Tables

```sql
-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_superuser BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login_at TIMESTAMP,
    mfa_enabled BOOLEAN DEFAULT FALSE,
    mfa_secret VARCHAR(32)
);

-- Workspaces
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    owner_id UUID REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    storage_quota_gb INTEGER DEFAULT 10,
    storage_used_gb DECIMAL(10,2) DEFAULT 0
);

-- Workspace Members
CREATE TABLE workspace_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(20) CHECK (role IN ('admin', 'editor', 'viewer')),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(workspace_id, user_id)
);

-- Documents
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    uploaded_by UUID REFERENCES users(id),
    filename VARCHAR(255) NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    s3_key VARCHAR(500) NOT NULL,
    status VARCHAR(20) CHECK (status IN ('uploading', 'processing', 'ready', 'failed')),
    chunk_count INTEGER DEFAULT 0,
    page_count INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    deleted_at TIMESTAMP,
    metadata JSONB,
    embedding_model VARCHAR(100),
    INDEX idx_workspace (workspace_id),
    INDEX idx_status (status),
    INDEX idx_created (created_at DESC)
);

-- Conversations
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    message_count INTEGER DEFAULT 0
);

-- Messages
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    sources JSONB,  -- [{document_id, chunk_id, page, text, score}]
    tokens_used INTEGER,
    latency_ms INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_conversation (conversation_id, created_at DESC)
);

-- Audit Logs
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    workspace_id UUID REFERENCES workspaces(id),
    action VARCHAR(50) NOT NULL,  -- 'document.upload', 'query.execute', etc.
    resource_type VARCHAR(50),
    resource_id UUID,
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_user (user_id, created_at DESC),
    INDEX idx_workspace (workspace_id, created_at DESC),
    INDEX idx_action (action, created_at DESC)
);
```

### Qdrant Collections

```python
# Collection: document_chunks
{
    "collection_name": "document_chunks",
    "vectors": {
        "size": 384,  # all-MiniLM-L6-v2 dimension
        "distance": "Cosine"
    },
    "payload_schema": {
        "document_id": "keyword",  # UUID
        "chunk_id": "keyword",     # UUID
        "text": "text",            # Original text
        "page_number": "integer",
        "chunk_index": "integer",
        "workspace_id": "keyword",
        "user_id": "keyword",
        "filename": "text",
        "created_at": "datetime"
    }
}
```

---

## API Design

### RESTful Endpoints

```
Authentication:
POST   /api/auth/register
POST   /api/auth/login
POST   /api/auth/refresh
POST   /api/auth/logout

Documents:
POST   /api/documents                  # Upload
GET    /api/documents                  # List (paginated)
GET    /api/documents/{id}            # Get single
DELETE /api/documents/{id}            # Soft delete
GET    /api/documents/{id}/download   # Download original

Query:
POST   /api/query                     # Ask question
GET    /api/conversations             # List conversations
GET    /api/conversations/{id}        # Get conversation history
DELETE /api/conversations/{id}        # Delete conversation

Workspaces:
POST   /api/workspaces                # Create
GET    /api/workspaces                # List
GET    /api/workspaces/{id}           # Get single
PUT    /api/workspaces/{id}           # Update
DELETE /api/workspaces/{id}           # Delete
POST   /api/workspaces/{id}/members   # Add member
DELETE /api/workspaces/{id}/members/{user_id}  # Remove member

Admin:
GET    /api/admin/stats               # System stats
GET    /api/admin/users               # List users
GET    /api/admin/audit-logs          # Audit trail

Health:
GET    /health                        # Health check
GET    /health/detailed              # Detailed component health
```

### WebSocket Endpoints

```
WS /api/ws/query
  → Client: {"query": "...", "conversation_id": "..."}
  ← Server: {"type": "token", "content": "word"}
  ← Server: {"type": "source", "document_id": "...", "page": 3}
  ← Server: {"type": "done", "total_tokens": 245}

WS /api/ws/processing
  → Client: {"document_id": "..."}
  ← Server: {"status": "extracting", "progress": 30}
  ← Server: {"status": "embedding", "progress": 60}
  ← Server: {"status": "ready", "progress": 100}
```

---

## Performance Considerations

### Latency Targets

| Operation | Target | Acceptable |
|-----------|--------|------------|
| Document upload (presigned URL) | <100ms | <500ms |
| Text extraction (per page) | <50ms | <200ms |
| Embedding (per chunk) | <50ms | <100ms |
| Vector search (top-5) | <50ms | <100ms |
| LLM inference (first token) | <500ms | <2s |
| LLM inference (tokens/sec) | >20 | >10 |
| End-to-end query | <3s | <5s |

### Optimization Strategies

**1. Caching:**
```
- Redis for frequent queries (same question in 5 min window)
- CloudFront for static assets
- Browser cache for embeddings of user's docs
```

**2. Batch Processing:**
```
- Embed chunks in batches of 32
- Process multiple documents in parallel (max 5)
- Bulk insert into Qdrant
```

**3. Connection Pooling:**
```
- PostgreSQL: 20 connections per backend instance
- Qdrant: HTTP/2 multiplexing
- S3: boto3 connection reuse
```

**4. Model Optimization:**
```
- Quantize LLM to 4-bit (GPTQ) for 2x speedup
- Use Flash Attention 2 for longer contexts
- Batch multiple queries if latency allows
```

**5. Database Indexing:**
```sql
-- Key indexes (already in schema above)
CREATE INDEX idx_documents_workspace ON documents(workspace_id, created_at DESC);
CREATE INDEX idx_messages_conversation ON messages(conversation_id, created_at DESC);
CREATE INDEX idx_audit_user ON audit_logs(user_id, created_at DESC);

-- Full-text search
CREATE INDEX idx_documents_filename_gin ON documents USING gin(to_tsvector('english', filename));
```

---

## Monitoring & Observability

### Key Metrics

```
Application:
- Query latency (p50, p95, p99)
- Document processing time
- Error rate by endpoint
- Active users (DAU, MAU)

Infrastructure:
- ECS task CPU/memory
- RDS connections
- S3 request count
- Qdrant query latency

Business:
- Documents uploaded per day
- Queries per user per day
- Storage used per workspace
- Cost per query
```

### Alerts

```yaml
Critical:
  - Error rate >5% for 5 minutes
  - API latency p95 >5s for 5 minutes
  - RDS CPU >90% for 5 minutes
  - Disk space <10% remaining

Warning:
  - Error rate >1% for 10 minutes
  - API latency p95 >3s for 10 minutes
  - RDS connections >80% of max
```

---

## Disaster Recovery

### Backup Strategy

```
RDS:
- Automated daily backups (7-day retention)
- Point-in-time recovery enabled
- Manual snapshots before major changes

S3:
- Versioning enabled
- Lifecycle policy: Glacier after 90 days
- Cross-region replication (optional)

Qdrant:
- Daily snapshots to S3
- Restore time: ~10 minutes

PostgreSQL:
- pg_dump nightly to S3
- WAL archiving for PITR
```

### Recovery Time Objectives

| Data Store | RPO | RTO |
|------------|-----|-----|
| RDS | 5 minutes | 30 minutes |
| S3 | 0 (versioned) | Immediate |
| Qdrant | 24 hours | 1 hour |

---

**Document Version:** 1.0.0  
**Last Reviewed:** July 13, 2026  
**Next Review:** October 13, 2026
