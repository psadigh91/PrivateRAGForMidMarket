# ⚡ Quick Test Guide

**5-Minute Setup + Test**

---

## 🚀 Fast Track (With Docker)

### 1. Prerequisites
```bash
# Install Docker Desktop first
# https://docker.com/products/docker-desktop/
```

### 2. Start Everything
```bash
cd /Users/psadigh/Desktop/PS/aws-private-rag

# Start all services
docker-compose up -d

# Wait 30 seconds for services to start
sleep 30

# Check status
docker-compose ps
```

### 3. Initialize Database
```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create admin user
docker-compose exec backend python scripts/create_admin.py \
  --email admin@test.com \
  --password Admin123! \
  --first-name Admin \
  --last-name User
```

### 4. Pull Ollama Model (Optional - takes 5-10 min)
```bash
docker-compose exec ollama ollama pull llama3.1:8b
```

### 5. Test Access
```bash
# Backend
open http://localhost:8000/docs

# Frontend
open http://localhost:3000
```

---

## ✅ Verification Checklist

### Services Running?
```bash
docker-compose ps

# All should show "Up" or "Up (healthy)"
```

### Backend Healthy?
```bash
curl http://localhost:8000/health

# Should return: {"status": "healthy", ...}
```

### Can Register User?
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!",
    "first_name": "Test",
    "last_name": "User"
  }'

# Should return user object with id
```

### Can Login?
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test123!"
  }'

# Should return tokens
```

### Frontend Working?
```bash
# Open browser: http://localhost:3000
# - Should see landing page
# - Click "Sign in"
# - Login with test@example.com / Test123!
# - Should see dashboard
```

---

## 🐛 Quick Fixes

### Port Already in Use?
```bash
# Kill processes on ports
kill -9 $(lsof -ti:3000)  # Frontend
kill -9 $(lsof -ti:8000)  # Backend
kill -9 $(lsof -ti:5432)  # PostgreSQL
```

### Container Won't Start?
```bash
# Check logs
docker-compose logs backend

# Restart
docker-compose restart backend
```

### Database Issues?
```bash
# Reset database
docker-compose down -v
docker-compose up -d
sleep 30
docker-compose exec backend alembic upgrade head
```

---

## 🧪 Full Test Script

Run automated tests:
```bash
./test-setup.sh
```

This tests:
- ✅ Docker services
- ✅ Service health
- ✅ Database schema
- ✅ Ollama model
- ✅ API endpoints
- ✅ Authentication flow

---

## 📊 Expected Response Times

- Backend startup: ~10 seconds
- Frontend startup: ~20 seconds
- Database migrations: ~5 seconds
- Health check: <100ms
- User registration: ~500ms
- Login: ~300ms
- Query (with Ollama): ~3-5 seconds

---

## 🎯 Success Indicators

### Backend
- [x] Swagger UI loads at /docs
- [x] Health check returns "healthy"
- [x] Can register user
- [x] Can login and get JWT
- [x] Database has 7 tables

### Frontend
- [x] Landing page loads
- [x] Can navigate to /login
- [x] Can register new user
- [x] Redirects to /dashboard
- [x] Shows user name in nav

### Full Stack
- [x] All containers running
- [x] No error logs
- [x] Can complete registration → login → dashboard flow
- [x] Qdrant has collection created

---

## 📞 Need Help?

1. Check `SETUP.md` for detailed installation
2. Check `TESTING-GUIDE.md` for comprehensive tests
3. Check logs: `docker-compose logs -f backend`
4. Check `FINAL-SESSION-SUMMARY.md` for overview

---

**Quick Commands Reference:**

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Logs
docker-compose logs -f backend

# Restart
docker-compose restart backend

# Clean slate
docker-compose down -v && docker-compose up -d
```

---

**Ready in 5 minutes!** ⚡
