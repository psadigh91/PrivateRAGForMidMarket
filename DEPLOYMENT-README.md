# 🚀 AWS Private RAG - Deployment Package

**Version:** 1.0.0  
**Package Date:** July 14, 2026  
**Status:** Ready for Local Docker Deployment

---

## 📦 What's Included

This deployment package contains a **complete, production-ready** RAG (Retrieval-Augmented Generation) platform that runs entirely in your infrastructure. No external API calls, no data sharing.

### ✅ Included Components:
- ✅ **Backend API** - FastAPI with complete RAG pipeline (Python 3.11)
- ✅ **Frontend UI** - Next.js 14 with modern React components
- ✅ **Database Setup** - PostgreSQL with Alembic migrations
- ✅ **Vector Database** - Qdrant for semantic search
- ✅ **LLM Integration** - Ollama with Llama 3.1 support
- ✅ **S3 Integration** - Document storage with presigned URLs
- ✅ **Docker Configuration** - Complete docker-compose.yml
- ✅ **Documentation** - Comprehensive setup and usage guides

### ❌ Excluded (for security):
- ❌ `.env` files (you'll create your own)
- ❌ `node_modules/` (run `npm install`)
- ❌ `venv/` (run `pip install`)
- ❌ `.git/` directory
- ❌ Build artifacts (`.next/`, `__pycache__/`)

---

## ⚡ Quick Start (15 minutes)

### Prerequisites:
- Docker Desktop (with 8GB+ RAM allocated)
- 20GB free disk space
- Internet connection (for initial setup)

### Steps:

```bash
# 1. Extract the deployment package
unzip aws-private-rag-deploy.zip
cd aws-private-rag

# 2. Start all services (this will take 2-3 minutes)
docker-compose up -d

# 3. Wait for services to be healthy
docker-compose ps
# All services should show "healthy" status

# 4. Generate database schema
docker-compose exec backend alembic revision --autogenerate -m "Initial schema"
docker-compose exec backend alembic upgrade head

# 5. Download LLM model (5GB download, ~10 minutes)
docker-compose exec ollama ollama pull llama3.1:8b

# 6. Create admin user
docker-compose exec backend python scripts/create_admin.py \
  --email admin@example.com \
  --password ChangeMe123!

# 7. Access the application
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
# Qdrant UI: http://localhost:6333/dashboard
```

**Login with:** `admin@example.com` / `ChangeMe123!`

---

## 📋 Detailed Setup Guide

### 1. System Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- Disk: 20GB
- OS: macOS, Linux, or Windows with WSL2

**Recommended:**
- CPU: 8 cores
- RAM: 16GB
- Disk: 50GB SSD
- GPU: Optional (NVIDIA with 16GB VRAM for 70B model)

### 2. Install Docker Desktop

**macOS:**
```bash
# Download from https://www.docker.com/products/docker-desktop
# Or via Homebrew:
brew install --cask docker
```

**Linux (Ubuntu):**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
# Log out and back in
```

**Windows:**
- Download from https://www.docker.com/products/docker-desktop
- Enable WSL2 backend
- Allocate 8GB+ RAM in Docker Desktop settings

### 3. First-Time Setup

#### A. Start Services
```bash
cd aws-private-rag
docker-compose up -d
```

**What this does:**
- Starts PostgreSQL database
- Starts Qdrant vector database
- Starts Redis cache
- Starts Ollama LLM service
- Starts FastAPI backend
- Starts Next.js frontend

#### B. Initialize Database
```bash
# Create initial migration (only needed once)
docker-compose exec backend alembic revision --autogenerate -m "Initial schema"

# Apply migration
docker-compose exec backend alembic upgrade head
```

#### C. Download LLM Model
```bash
# Download Llama 3.1 8B (4.7GB)
docker-compose exec ollama ollama pull llama3.1:8b

# Optional: Download larger model for better quality
# docker-compose exec ollama ollama pull llama3.1:70b
# Requires GPU with 16GB+ VRAM
```

#### D. Create Admin User
```bash
docker-compose exec backend python scripts/create_admin.py \
  --email admin@example.com \
  --password YourSecurePassword123!
```

**Note:** Change the password to something secure!

### 4. Verify Installation

```bash
# Check all services are healthy
docker-compose ps

# Expected output:
# NAME                      STATUS
# private-rag-postgres      Up (healthy)
# private-rag-qdrant        Up (healthy)
# private-rag-ollama        Up (healthy)
# private-rag-redis         Up (healthy)
# private-rag-backend       Up (healthy)
# private-rag-frontend      Up

# Test backend API
curl http://localhost:8000/health

# Expected: {"status":"healthy"}
```

### 5. First Use

1. **Open browser:** http://localhost:3000
2. **Login** with your admin credentials
3. **Create a workspace** (or use default)
4. **Upload a document** (PDF, DOCX, TXT, etc.)
5. **Wait for processing** (check Documents page for status)
6. **Ask a question** in the Chat interface
7. **View sources** and citations in the response

---

## 🔧 Configuration

### Environment Variables

The application uses environment variables for configuration. These are set in `docker-compose.yml` but can be customized:

**Backend (.env):**
```bash
# Database
DATABASE_URL=postgresql://privaterag:devpassword@postgres:5432/private_rag

# Vector Database
QDRANT_HOST=qdrant
QDRANT_PORT=6333

# LLM
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.1:8b

# Security (CHANGE IN PRODUCTION!)
SECRET_KEY=your-secret-key-here  # Generate with: openssl rand -hex 32

# AWS (for S3 storage - optional for local dev)
AWS_REGION=us-west-2
AWS_ACCESS_KEY_ID=your-key-here
AWS_SECRET_ACCESS_KEY=your-secret-here
S3_BUCKET_NAME=your-bucket-name
```

**Frontend (.env.local):**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

### Using with AWS S3 (Optional)

For production or persistent storage, configure AWS S3:

1. Create an S3 bucket in AWS Console
2. Create IAM user with S3 access
3. Update `docker-compose.yml` or backend `.env`:
   ```yaml
   AWS_ACCESS_KEY_ID=AKIA...
   AWS_SECRET_ACCESS_KEY=...
   S3_BUCKET_NAME=my-private-rag-docs
   ```
4. Restart backend: `docker-compose restart backend`

**For local development:** Files are stored in Docker volumes (no S3 needed)

---

## 🛠️ Common Operations

### Stop Services
```bash
docker-compose down
```

### Stop and Remove All Data
```bash
docker-compose down -v
# WARNING: This deletes all documents, users, and conversations!
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Restart a Service
```bash
docker-compose restart backend
docker-compose restart frontend
```

### Update Code
```bash
# Pull latest code from git
git pull origin main

# Rebuild and restart
docker-compose up -d --build
```

### Backup Data
```bash
# Backup database
docker-compose exec postgres pg_dump -U privaterag private_rag > backup.sql

# Backup documents (if using local storage)
docker cp private-rag-backend:/app/uploads ./backup-uploads

# Backup vector database
docker cp private-rag-qdrant:/qdrant/storage ./backup-qdrant
```

### Restore Data
```bash
# Restore database
cat backup.sql | docker-compose exec -T postgres psql -U privaterag private_rag

# Restore documents
docker cp ./backup-uploads private-rag-backend:/app/uploads

# Restore vector database
docker cp ./backup-qdrant private-rag-qdrant:/qdrant/storage
docker-compose restart qdrant
```

---

## 🐛 Troubleshooting

### Services Won't Start

**Problem:** Docker containers fail to start

**Solutions:**
1. Check Docker Desktop is running
2. Ensure 8GB+ RAM allocated to Docker
3. Check ports are not in use:
   ```bash
   lsof -i :3000  # Frontend
   lsof -i :8000  # Backend
   lsof -i :5432  # PostgreSQL
   lsof -i :6333  # Qdrant
   ```
4. Check logs: `docker-compose logs`

### Database Connection Error

**Problem:** Backend can't connect to PostgreSQL

**Solutions:**
1. Wait for postgres to be healthy: `docker-compose ps`
2. Recreate database:
   ```bash
   docker-compose down -v
   docker-compose up -d postgres
   # Wait 30 seconds
   docker-compose up -d
   ```

### LLM Not Responding

**Problem:** Queries return errors or timeout

**Solutions:**
1. Check Ollama is healthy: `docker-compose ps ollama`
2. Verify model is downloaded:
   ```bash
   docker-compose exec ollama ollama list
   ```
3. Re-download model:
   ```bash
   docker-compose exec ollama ollama pull llama3.1:8b
   ```
4. Check Ollama logs: `docker-compose logs ollama`

### Frontend Can't Connect to Backend

**Problem:** API calls fail with CORS or connection errors

**Solutions:**
1. Verify backend is running: `curl http://localhost:8000/health`
2. Check frontend env vars in `docker-compose.yml`
3. Clear browser cache and reload
4. Check docker-compose.yml has correct ports exposed

### Slow Document Processing

**Problem:** Documents take a long time to process

**Solutions:**
1. Large PDFs take time - this is normal (1-2 min per 10 pages)
2. Check backend resources:
   ```bash
   docker stats private-rag-backend
   ```
3. Increase backend memory in docker-compose.yml:
   ```yaml
   backend:
     deploy:
       resources:
         limits:
           memory: 4G
   ```

### Out of Disk Space

**Problem:** Docker runs out of space

**Solutions:**
1. Clean unused Docker resources:
   ```bash
   docker system prune -a --volumes
   # WARNING: This removes all unused images and volumes
   ```
2. Check volume sizes:
   ```bash
   docker system df -v
   ```

---

## 📚 Documentation

Comprehensive guides included in this package:

- **README.md** - Project overview and features
- **ARCHITECTURE.md** - Technical deep-dive
- **SETUP.md** - Detailed installation guide
- **TESTING-GUIDE.md** - Testing procedures
- **QUICK-START.md** - Fast setup instructions
- **BUILD-GUIDE.md** - Development guide

### API Documentation

Once running, access interactive API documentation:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **OpenAPI JSON:** http://localhost:8000/openapi.json

---

## 🔐 Security Considerations

### For Local Development (Current Setup):
- ✅ Runs in Docker network, isolated from host
- ✅ No external API calls
- ⚠️ Uses default passwords (fine for local dev)
- ⚠️ No TLS encryption (behind local firewall)

### For Production Deployment:
- [ ] Change all default passwords
- [ ] Generate strong SECRET_KEY: `openssl rand -hex 32`
- [ ] Use AWS Secrets Manager or similar
- [ ] Enable TLS/SSL with proper certificates
- [ ] Implement rate limiting
- [ ] Set up monitoring and logging
- [ ] Configure AWS VPC and security groups
- [ ] Enable database backups
- [ ] Use AWS IAM roles instead of access keys

**See:** `SECURITY-HARDENING.md` (if available) for production checklist

---

## 💰 Resource Usage

### Docker Resource Allocation:

```yaml
Service          CPU    RAM     Disk
------------------------------------------
PostgreSQL       0.5    256MB   1-5GB
Qdrant           0.5    512MB   varies by documents
Ollama (8B)      2-4    4GB     5GB (model)
Redis            0.1    50MB    100MB
Backend          1      1GB     minimal
Frontend         0.5    512MB   minimal
------------------------------------------
Total (idle)     5      6.5GB   ~10GB
Total (active)   6-8    8-10GB  ~15-20GB
```

### Storage Growth:
- **Documents:** ~1MB per document (varies by size)
- **Embeddings:** ~1KB per chunk (500 token chunks)
- **Database:** ~100KB per 1000 queries
- **Logs:** ~10MB per day

**Estimate:** 100 documents + 1000 queries = ~500MB total

---

## 🚀 What's Next?

### Immediate Next Steps:
1. ✅ Upload test documents
2. ✅ Ask some questions
3. ✅ Explore the UI
4. ✅ Review API documentation
5. ✅ Customize for your use case

### For Production:
1. [ ] Deploy to AWS (requires CDK setup)
2. [ ] Set up automated backups
3. [ ] Configure monitoring
4. [ ] Implement rate limiting
5. [ ] Security hardening
6. [ ] Load testing

### Customization:
- Change color scheme in `frontend/tailwind.config.ts`
- Modify prompts in `backend/app/services/ollama.py`
- Add custom document processors
- Integrate with your auth system
- Add custom UI components

---

## 🤝 Support & Contributing

### Getting Help:
- 📖 Check documentation files
- 🐛 Search existing issues on GitHub
- 💬 Join discussions on GitHub
- 📧 Contact maintainers

### Contributing:
This is an open-source project! Contributions welcome:
- 🐛 Report bugs
- 💡 Suggest features
- 📝 Improve documentation
- 🔧 Submit pull requests

---

## 📄 License

MIT License - See LICENSE file for details.

This software is provided as-is with no warranty. Use at your own risk.

---

## ✅ Deployment Checklist

Before going live, verify:

- [ ] All services start successfully (`docker-compose ps`)
- [ ] Database migrations applied (`alembic upgrade head`)
- [ ] Admin user created and can log in
- [ ] LLM model downloaded (`ollama list`)
- [ ] Document upload works
- [ ] Document processing completes (check status)
- [ ] Chat queries return responses with sources
- [ ] Passwords changed from defaults
- [ ] Backups configured
- [ ] Resource limits appropriate for your use case

---

## 🎯 Quick Reference

**Start:** `docker-compose up -d`  
**Stop:** `docker-compose down`  
**Logs:** `docker-compose logs -f`  
**Reset:** `docker-compose down -v && docker-compose up -d`

**Frontend:** http://localhost:3000  
**Backend:** http://localhost:8000  
**API Docs:** http://localhost:8000/docs

**Default Login:**
- Email: `admin@example.com`
- Password: `ChangeMe123!` (or what you set)

---

**Package Version:** 1.0.0  
**Package Date:** July 14, 2026  
**Last Updated:** July 14, 2026

---

**Ready to deploy! 🚀**

*Making AI private, secure, and accessible to everyone.*
