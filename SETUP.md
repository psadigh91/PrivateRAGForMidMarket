# 🛠️ Development Environment Setup

This guide will help you set up the development environment for AWS Private RAG.

---

## 📋 Prerequisites

### Required Tools

1. **Docker Desktop** (Recommended)
   - Download: https://www.docker.com/products/docker-desktop/
   - Version: 24.0+ 
   - Includes: Docker Engine, Docker Compose

2. **Python** (for local backend development)
   - Version: 3.11+
   - Download: https://www.python.org/downloads/

3. **Node.js** (for local frontend development)
   - Version: 20 LTS
   - Download: https://nodejs.org/
   - Includes: npm

4. **PostgreSQL** (optional for local development)
   - Version: 15+
   - Download: https://www.postgresql.org/download/
   - Alternative: Use Docker Compose

---

## 🚀 Quick Start (Docker - Recommended)

### 1. Install Docker Desktop

```bash
# Visit https://www.docker.com/products/docker-desktop/
# Download and install for macOS
# Launch Docker Desktop and wait for it to start
```

### 2. Clone and Start Services

```bash
# Navigate to project
cd /Users/psadigh/Desktop/PS/aws-private-rag

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Check service health
docker-compose ps
```

### 3. Initialize Database

```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create admin user
docker-compose exec backend python scripts/create_admin.py \
  --email admin@example.com \
  --password Admin123! \
  --first-name Admin \
  --last-name User
```

### 4. Pull Ollama Model

```bash
# Download Llama 3.1 8B (this will take several minutes)
docker-compose exec ollama ollama pull llama3.1:8b

# Verify model is available
docker-compose exec ollama ollama list
```

### 5. Access Services

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Qdrant Dashboard**: http://localhost:6333/dashboard

---

## 🔧 Alternative Setup (Native/Local)

If you prefer to run services natively without Docker:

### 1. Install Homebrew (macOS Package Manager)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 2. Install Required Tools

```bash
# Install PostgreSQL
brew install postgresql@15
brew services start postgresql@15

# Install Node.js
brew install node@20

# Install Python (if not already installed)
brew install python@3.11

# Verify installations
python3 --version   # Should be 3.11+
node --version      # Should be 20.x
psql --version      # Should be 15.x
```

### 3. Set Up PostgreSQL Database

```bash
# Create database user
psql postgres -c "CREATE USER privaterag WITH PASSWORD 'devpassword';"

# Create database
psql postgres -c "CREATE DATABASE private_rag OWNER privaterag;"

# Grant privileges
psql postgres -c "GRANT ALL PRIVILEGES ON DATABASE private_rag TO privaterag;"
```

### 4. Set Up Backend

```bash
cd backend

# Create .env file
cp .env.example .env

# Edit .env to use local PostgreSQL
nano .env
# Change DATABASE_URL to: postgresql://privaterag:devpassword@localhost:5432/private_rag

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Create admin user
python scripts/create_admin.py \
  --email admin@example.com \
  --password Admin123! \
  --first-name Admin \
  --last-name User

# Start backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Set Up Frontend

```bash
# In a new terminal
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 6. Set Up Ollama (Local LLM)

```bash
# Option A: Install via Homebrew
brew install ollama

# Start Ollama service
ollama serve &

# Pull model
ollama pull llama3.1:8b

# Option B: Download from https://ollama.ai/download
```

### 7. Set Up Qdrant (Vector Database)

```bash
# Option A: Use Docker (easiest)
docker run -p 6333:6333 -p 6334:6334 \
  -v $(pwd)/qdrant_storage:/qdrant/storage \
  qdrant/qdrant

# Option B: Download binary from https://github.com/qdrant/qdrant/releases
```

---

## 🔍 Verification Steps

### 1. Check Backend Health

```bash
curl http://localhost:8000/health
# Expected: {"status": "healthy", ...}
```

### 2. Test API Authentication

```bash
# Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!",
    "first_name": "Test",
    "last_name": "User"
  }'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!"
  }'
# Save the access_token from response
```

### 3. Check Frontend

```bash
# Visit http://localhost:3000
# Should see landing page
```

### 4. Check Qdrant

```bash
curl http://localhost:6333/health
# Expected: {"status": "ok"}
```

### 5. Check Ollama

```bash
curl http://localhost:11434/api/version
# Expected: {"version": "..."}
```

---

## 🐛 Troubleshooting

### Docker Issues

**Problem**: Docker Compose fails to start
```bash
# Check Docker is running
docker info

# View detailed logs
docker-compose logs backend

# Restart services
docker-compose down
docker-compose up -d
```

**Problem**: Port already in use
```bash
# Find process using port 8000
lsof -ti:8000

# Kill the process
kill -9 $(lsof -ti:8000)
```

### Backend Issues

**Problem**: Database connection failed
```bash
# Check PostgreSQL is running
docker-compose ps postgres
# Or for native: brew services list | grep postgresql

# Test connection
psql postgresql://privaterag:devpassword@localhost:5432/private_rag -c "SELECT 1;"
```

**Problem**: Alembic migration errors
```bash
# Reset database (WARNING: deletes all data)
docker-compose down -v
docker-compose up -d

# Or for native PostgreSQL
psql postgres -c "DROP DATABASE private_rag;"
psql postgres -c "CREATE DATABASE private_rag OWNER privaterag;"
alembic upgrade head
```

### Frontend Issues

**Problem**: npm install fails
```bash
# Clear cache
npm cache clean --force
rm -rf node_modules package-lock.json

# Reinstall
npm install
```

**Problem**: API connection refused
```bash
# Check backend is running
curl http://localhost:8000/health

# Check NEXT_PUBLIC_API_URL in frontend/.env
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/.env.local
```

### Ollama Issues

**Problem**: Model download is slow
```bash
# Models are 4-5GB, download can take 10-30 minutes on slow connections
# Check progress
docker-compose logs -f ollama
```

**Problem**: Out of memory
```bash
# Llama 3.1 8B requires ~8GB RAM
# For smaller RAM, use a smaller model:
docker-compose exec ollama ollama pull llama3.1:3b
```

---

## 📦 Service Ports Reference

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3000 | http://localhost:3000 |
| Backend API | 8000 | http://localhost:8000 |
| API Docs | 8000 | http://localhost:8000/docs |
| PostgreSQL | 5432 | postgresql://localhost:5432 |
| Qdrant | 6333 | http://localhost:6333 |
| Qdrant gRPC | 6334 | - |
| Ollama | 11434 | http://localhost:11434 |

---

## 🔐 Default Credentials

### Database
- **User**: privaterag
- **Password**: devpassword
- **Database**: private_rag

### Admin User (after running create_admin.py)
- **Email**: admin@example.com
- **Password**: Admin123!

**⚠️ IMPORTANT**: Change these credentials before deploying to production!

---

## 🧹 Cleanup

### Stop Services
```bash
# Docker
docker-compose down

# Keep volumes (preserves data)
docker-compose down

# Remove volumes (deletes data)
docker-compose down -v
```

### Remove Everything
```bash
# Remove containers, volumes, and images
docker-compose down -v --rmi all

# Remove local virtual environment
rm -rf backend/venv

# Remove node_modules
rm -rf frontend/node_modules
```

---

## 📚 Next Steps

After setup is complete:

1. ✅ Verify all services are running
2. ✅ Test API endpoints with Swagger UI
3. ✅ Test frontend login flow
4. 📖 Read [ARCHITECTURE.md](./ARCHITECTURE.md) for system design
5. 📖 Read [BUILD-GUIDE.md](./BUILD-GUIDE.md) for development plan
6. 🔨 Start implementing features from [PROJECT-STATUS.md](./PROJECT-STATUS.md)

---

## 🆘 Getting Help

- **Documentation**: Check docs/ folder
- **Architecture**: Read ARCHITECTURE.md
- **Issues**: Check GitHub Issues (when public)
- **Logs**: `docker-compose logs -f <service>`

---

**Last Updated**: July 14, 2026  
**Maintainer**: Pejman Sadigh
