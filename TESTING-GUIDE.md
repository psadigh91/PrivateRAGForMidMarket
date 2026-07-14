# 🧪 AWS Private RAG - Testing Guide

**Last Updated:** July 14, 2026  
**Purpose:** Comprehensive testing checklist for local and production environments

---

## 📋 Pre-Testing Checklist

### Required Software

- [ ] **Docker Desktop** installed and running
- [ ] **Python 3.11+** installed (`python3 --version`)
- [ ] **Node.js 20+** installed (`node --version`)
- [ ] **Git** installed
- [ ] **PostgreSQL CLI** (optional, for debugging)

### Installation Commands

```bash
# macOS (Homebrew)
brew install docker python@3.11 node@20

# Or download directly:
# Docker: https://docker.com/products/docker-desktop/
# Node: https://nodejs.org/
```

---

## 🚀 Phase 1: Infrastructure Testing

### Step 1.1: Start Docker Services

```bash
cd /Users/psadigh/Desktop/PS/aws-private-rag

# Start all services
docker-compose up -d

# Check status (all should be "Up" and "healthy")
docker-compose ps

# View logs
docker-compose logs -f
```

**Expected Output:**
```
NAME                     STATUS              PORTS
private-rag-postgres     Up (healthy)        0.0.0.0:5432->5432/tcp
private-rag-qdrant       Up (healthy)        0.0.0.0:6333-6334->6333-6334/tcp
private-rag-ollama       Up (healthy)        0.0.0.0:11434->11434/tcp
private-rag-backend      Up (healthy)        0.0.0.0:8000->8000/tcp
private-rag-frontend     Up                  0.0.0.0:3000->3000/tcp
```

### Step 1.2: Check Service Health

```bash
# PostgreSQL
docker-compose exec postgres psql -U privaterag -c "SELECT 1"

# Qdrant
curl http://localhost:6333/health

# Ollama
curl http://localhost:11434/api/version

# Backend
curl http://localhost:8000/health

# Frontend (after it starts)
curl http://localhost:3000
```

### Step 1.3: Initialize Database

```bash
# Run migrations
docker-compose exec backend alembic revision --autogenerate -m "Initial schema"
docker-compose exec backend alembic upgrade head

# Verify tables created
docker-compose exec postgres psql -U privaterag -d private_rag -c "\dt"
```

**Expected Tables:**
- users
- workspaces
- workspace_members
- documents
- conversations
- messages
- audit_logs

### Step 1.4: Pull Ollama Model

```bash
# Pull Llama 3.1 8B (this will take 5-10 minutes)
docker-compose exec ollama ollama pull llama3.1:8b

# Verify model is available
docker-compose exec ollama ollama list
```

**Expected Output:**
```
NAME                ID              SIZE
llama3.1:8b         abc123...       4.7 GB
```

### Step 1.5: Run Automated Test Script

```bash
./test-setup.sh
```

This will test all components and API endpoints.

---

## 🔐 Phase 2: Authentication Testing

### Step 2.1: Create Admin User

```bash
docker-compose exec backend python scripts/create_admin.py \
  --email admin@example.com \
  --password Admin123! \
  --first-name Admin \
  --last-name User
```

### Step 2.2: Test User Registration (API)

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!",
    "first_name": "Test",
    "last_name": "User"
  }'
```

**Expected Response:**
```json
{
  "id": "uuid-here",
  "email": "test@example.com",
  "first_name": "Test",
  "last_name": "User",
  "role": "user",
  "is_active": true,
  "created_at": "2026-07-14T..."
}
```

### Step 2.3: Test Login (API)

```bash
# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!"
  }'

# Save the access_token from response
export TOKEN="<access_token_from_response>"
```

### Step 2.4: Test Protected Endpoint

```bash
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer $TOKEN"
```

### Step 2.5: Test Frontend Auth

1. Open browser: http://localhost:3000
2. Click "Get Started" or "Sign in"
3. Register with email/password
4. Should redirect to /dashboard
5. Verify user name appears in nav
6. Click "Sign out"
7. Should redirect to /login

---

## 📄 Phase 3: Document Management Testing

### Step 3.1: Create Workspace (API)

```bash
curl -X POST http://localhost:8000/api/v1/workspaces \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Workspace",
    "description": "Testing document upload",
    "storage_quota_gb": 10
  }'

# Save workspace_id from response
export WORKSPACE_ID="<workspace_id_from_response>"
```

### Step 3.2: Test Document Upload (UI)

1. Navigate to http://localhost:3000/dashboard/documents
2. Click "Upload Documents"
3. Drag & drop a PDF file (or use test file)
4. Verify upload progress
5. Document should appear in list with "Processing" status
6. Wait for status to change to "Ready"
7. Verify chunk_count > 0

### Step 3.3: Create Test Document

Create a simple test PDF:

```bash
# Create test text file
cat > /tmp/test-document.txt << 'EOF'
# AWS Private RAG Test Document

## Introduction
AWS Private RAG is a privacy-first document intelligence platform.

## Features
- Document upload and processing
- Vector embeddings for semantic search
- AI-powered question answering
- Complete data privacy (no external APIs)

## Architecture
The system uses:
- FastAPI for the backend
- PostgreSQL for metadata
- Qdrant for vector storage
- Ollama with Llama 3.1 for generation
- Next.js for the frontend

## Conclusion
This is a test document for validating the RAG pipeline.
EOF

# Test with this file
```

### Step 3.4: Upload Document (API)

```bash
# Get upload URL
UPLOAD_RESPONSE=$(curl -X POST http://localhost:8000/api/v1/documents \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"workspace_id\": \"$WORKSPACE_ID\",
    \"filename\": \"test-document.txt\",
    \"mime_type\": \"text/plain\",
    \"size_bytes\": 500
  }")

echo "$UPLOAD_RESPONSE"
DOCUMENT_ID=$(echo "$UPLOAD_RESPONSE" | jq -r '.document_id')
UPLOAD_URL=$(echo "$UPLOAD_RESPONSE" | jq -r '.upload_url')

# Upload file to presigned URL (if S3 configured)
# Or just wait for backend to process

# Check document status
curl -X GET "http://localhost:8000/api/v1/documents/$DOCUMENT_ID" \
  -H "Authorization: Bearer $TOKEN"
```

### Step 3.5: Verify Document Processing

Check backend logs for processing:

```bash
docker-compose logs -f backend | grep "Processing document"
```

**Expected Log Output:**
```
Processing document abc-123...
Step 1/3: Extracting and chunking text...
Step 2/3: Generating embeddings for 10 chunks...
Step 3/3: Storing in vector database...
✅ Document processed successfully: 10 chunks
```

### Step 3.6: Verify Qdrant Storage

```bash
# Check Qdrant collection
curl http://localhost:6333/collections/document_chunks

# Should show points_count > 0
```

---

## 💬 Phase 4: RAG Query Testing

### Step 4.1: Test Query (API)

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": \"What is AWS Private RAG?\",
    \"workspace_id\": \"$WORKSPACE_ID\",
    \"top_k\": 5,
    \"include_sources\": true
  }"
```

**Expected Response:**
```json
{
  "answer": "AWS Private RAG is a privacy-first document intelligence platform...",
  "sources": [
    {
      "document_id": "...",
      "chunk_id": "...",
      "score": 0.89,
      "text": "AWS Private RAG is a privacy-first...",
      "page_number": null
    }
  ],
  "conversation_id": "...",
  "message_id": "...",
  "processing_time_ms": 3456
}
```

### Step 4.2: Test Chat Interface (UI)

1. Navigate to http://localhost:3000/dashboard/chat
2. Type: "What is AWS Private RAG?"
3. Click "Send"
4. Watch for streaming response (or loading indicator)
5. Verify answer appears
6. Check if sources are displayed below
7. Ask follow-up: "What are the key features?"
8. Verify conversation continues

### Step 4.3: Test Multiple Queries

Test various query types:

- **Factual:** "What database does the system use?"
- **List:** "List all features mentioned in the document"
- **Comparison:** "What's the difference between Qdrant and PostgreSQL?"
- **Not in document:** "What is the capital of France?"

**Expected Behavior:**
- Factual queries should return accurate answers
- Lists should be formatted properly
- Comparisons should synthesize from context
- Off-topic queries should say "I couldn't find relevant information"

---

## 🔍 Phase 5: Integration Testing

### Test 5.1: End-to-End Flow

Complete flow from registration to query:

1. ✅ Register new user
2. ✅ Login
3. ✅ Create workspace
4. ✅ Upload document (PDF or TXT)
5. ✅ Wait for processing
6. ✅ Ask question
7. ✅ Receive answer with sources
8. ✅ Delete document
9. ✅ Logout

### Test 5.2: Multi-User Testing

Test workspace isolation:

1. Create User A and User B
2. User A creates Workspace 1 and uploads Doc A
3. User B creates Workspace 2 and uploads Doc B
4. User A queries → should only see Doc A results
5. User B queries → should only see Doc B results
6. Workspaces should be isolated

### Test 5.3: Error Handling

Test error scenarios:

- [ ] Upload unsupported file type
- [ ] Upload file >100MB
- [ ] Query empty workspace (no documents)
- [ ] Invalid login credentials
- [ ] Expired JWT token
- [ ] Network timeout
- [ ] Qdrant connection failure
- [ ] Ollama unavailable

### Test 5.4: Performance Testing

```bash
# Install hey (HTTP load testing)
brew install hey

# Test backend performance
hey -n 100 -c 10 http://localhost:8000/health

# Test query performance
hey -n 10 -c 2 -m POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"test","workspace_id":"'$WORKSPACE_ID'"}' \
  http://localhost:8000/api/v1/query
```

---

## 🐛 Debugging Guide

### Check Backend Logs

```bash
# All backend logs
docker-compose logs backend

# Follow logs in real-time
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend

# Filter for errors
docker-compose logs backend | grep ERROR
```

### Check Database

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U privaterag -d private_rag

# List tables
\dt

# Check users
SELECT id, email, first_name, role FROM users;

# Check documents
SELECT id, original_filename, processing_status, chunk_count FROM documents;

# Exit
\q
```

### Check Qdrant

```bash
# Collection info
curl http://localhost:6333/collections/document_chunks

# Search test (with any embedding)
curl -X POST http://localhost:6333/collections/document_chunks/points/search \
  -H "Content-Type: application/json" \
  -d '{
    "vector": [0.1, 0.2, ...],  # 384 dimensions
    "limit": 5
  }'
```

### Check Ollama

```bash
# Test generation
curl http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3.1:8b",
    "prompt": "Say hello",
    "stream": false
  }'
```

### Frontend Dev Tools

Open browser DevTools (F12):

1. **Console** - Check for JavaScript errors
2. **Network** - Check API calls
3. **Application > Local Storage** - Check tokens
4. **React DevTools** - Check component state

---

## ✅ Test Results Template

Create a file `TEST-RESULTS.md`:

```markdown
# Test Results - [Date]

## Environment
- Docker version: 
- Python version: 
- Node version: 
- OS: 

## Phase 1: Infrastructure
- [ ] All containers started
- [ ] Health checks passing
- [ ] Database migrations applied
- [ ] Ollama model downloaded
- **Status:** ✅ Pass / ❌ Fail

## Phase 2: Authentication
- [ ] User registration works
- [ ] Login returns JWT
- [ ] Protected routes work
- [ ] Frontend auth flow works
- **Status:** ✅ Pass / ❌ Fail

## Phase 3: Document Management
- [ ] Document upload works
- [ ] Processing completes
- [ ] Chunks stored in Qdrant
- [ ] Document list displays
- [ ] Delete works
- **Status:** ✅ Pass / ❌ Fail

## Phase 4: RAG Queries
- [ ] Query returns answer
- [ ] Sources included
- [ ] Chat UI works
- [ ] Streaming displays
- [ ] Answer quality good
- **Status:** ✅ Pass / ❌ Fail

## Phase 5: Integration
- [ ] End-to-end flow works
- [ ] Multi-user isolation works
- [ ] Error handling works
- [ ] Performance acceptable
- **Status:** ✅ Pass / ❌ Fail

## Issues Found
1. [Issue description]
   - **Severity:** High/Medium/Low
   - **Fix:** [How to fix]

## Overall Status
- Tests Passed: X/Y
- Overall: ✅ Pass / ❌ Fail
```

---

## 🚀 Production Testing

Before deploying to AWS:

### Pre-Deployment Checklist

- [ ] All local tests passing
- [ ] Environment variables configured
- [ ] Database migrations reviewed
- [ ] Security settings reviewed
- [ ] CORS origins configured
- [ ] Rate limiting enabled
- [ ] Monitoring configured
- [ ] Backup strategy defined

### Post-Deployment Testing

1. **Smoke Test:** Hit health endpoint
2. **Auth Test:** Register and login
3. **Upload Test:** Upload small document
4. **Query Test:** Execute sample query
5. **Performance Test:** Load test with 10 concurrent users
6. **Monitoring:** Check CloudWatch logs and metrics

---

## 📞 Support

If tests fail, check:

1. **Logs:** `docker-compose logs -f backend`
2. **Documentation:** `SETUP.md`, `ARCHITECTURE.md`
3. **Issues:** Look for known issues in summaries
4. **Health checks:** Run `./test-setup.sh`

---

**Happy Testing!** 🎉
