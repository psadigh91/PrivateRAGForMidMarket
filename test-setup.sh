#!/bin/bash

# AWS Private RAG - Setup Validation Script
# This script tests that all components are working correctly

set -e

echo "=============================================="
echo "AWS Private RAG - Setup Validation"
echo "=============================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if a service is responding
check_service() {
    local name=$1
    local url=$2
    local max_attempts=30
    local attempt=0

    echo -n "Checking $name... "

    while [ $attempt -lt $max_attempts ]; do
        if curl -sf "$url" > /dev/null 2>&1; then
            echo -e "${GREEN}✓ OK${NC}"
            return 0
        fi
        attempt=$((attempt + 1))
        sleep 2
    done

    echo -e "${RED}✗ FAILED${NC}"
    return 1
}

# Function to test API endpoint
test_api_endpoint() {
    local name=$1
    local method=$2
    local url=$3
    local data=$4
    local expected_status=$5

    echo -n "Testing $name... "

    if [ -z "$data" ]; then
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$url")
    else
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
            -H "Content-Type: application/json" \
            -d "$data")
    fi

    status_code=$(echo "$response" | tail -n1)

    if [ "$status_code" = "$expected_status" ]; then
        echo -e "${GREEN}✓ OK (Status: $status_code)${NC}"
        return 0
    else
        echo -e "${RED}✗ FAILED (Expected: $expected_status, Got: $status_code)${NC}"
        return 1
    fi
}

echo "1. Checking Docker Services"
echo "=============================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo "Please start Docker Desktop and try again."
    exit 1
fi
echo -e "${GREEN}✓ Docker is running${NC}"

# Check if services are running
services=("postgres" "qdrant" "ollama" "backend" "frontend")
for service in "${services[@]}"; do
    container_name="private-rag-$service"
    if docker ps --format '{{.Names}}' | grep -q "^$container_name$"; then
        echo -e "${GREEN}✓ $service container is running${NC}"
    else
        echo -e "${RED}✗ $service container is not running${NC}"
        echo "Run: docker-compose up -d"
        exit 1
    fi
done

echo ""
echo "2. Checking Service Health"
echo "=============================================="

check_service "PostgreSQL" "postgresql://privaterag:devpassword@localhost:5432/private_rag" || true
check_service "Qdrant" "http://localhost:6333/health"
check_service "Ollama" "http://localhost:11434/api/version"
check_service "Backend" "http://localhost:8000/health"
check_service "Frontend" "http://localhost:3000" || true

echo ""
echo "3. Checking Database Schema"
echo "=============================================="

echo -n "Checking database migrations... "
migration_count=$(docker-compose exec -T backend alembic history 2>/dev/null | wc -l)
if [ "$migration_count" -gt 0 ]; then
    echo -e "${GREEN}✓ Migrations exist${NC}"
else
    echo -e "${YELLOW}⚠ No migrations found${NC}"
    echo "Run: docker-compose exec backend alembic revision --autogenerate -m 'Initial schema'"
    echo "Then: docker-compose exec backend alembic upgrade head"
fi

echo ""
echo "4. Checking Ollama Model"
echo "=============================================="

echo -n "Checking for llama3.1:8b model... "
if docker-compose exec -T ollama ollama list 2>/dev/null | grep -q "llama3.1:8b"; then
    echo -e "${GREEN}✓ Model is installed${NC}"
else
    echo -e "${YELLOW}⚠ Model not found${NC}"
    echo "Run: docker-compose exec ollama ollama pull llama3.1:8b"
fi

echo ""
echo "5. Testing API Endpoints"
echo "=============================================="

# Test health endpoint
test_api_endpoint "Health Check" "GET" "http://localhost:8000/health" "" "200"

# Test detailed health endpoint
test_api_endpoint "Detailed Health" "GET" "http://localhost:8000/health/detailed" "" "200"

# Test user registration
test_api_endpoint "User Registration" "POST" "http://localhost:8000/api/v1/auth/register" \
    '{"email":"test@example.com","password":"Test123!","first_name":"Test","last_name":"User"}' \
    "201"

# Test user login
echo -n "Testing User Login... "
login_response=$(curl -s -w "\n%{http_code}" -X POST "http://localhost:8000/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com","password":"Test123!"}')

login_status=$(echo "$login_response" | tail -n1)
if [ "$login_status" = "200" ]; then
    echo -e "${GREEN}✓ OK${NC}"
    access_token=$(echo "$login_response" | sed '$d' | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
    echo "  Access token obtained: ${access_token:0:20}..."
else
    echo -e "${RED}✗ FAILED (Status: $login_status)${NC}"
fi

# Test authenticated endpoint (if we have a token)
if [ -n "$access_token" ]; then
    echo -n "Testing Authenticated Endpoint (Get Current User)... "
    user_response=$(curl -s -w "\n%{http_code}" -X GET "http://localhost:8000/api/v1/users/me" \
        -H "Authorization: Bearer $access_token")
    user_status=$(echo "$user_response" | tail -n1)

    if [ "$user_status" = "200" ]; then
        echo -e "${GREEN}✓ OK${NC}"
    else
        echo -e "${RED}✗ FAILED (Status: $user_status)${NC}"
    fi
fi

echo ""
echo "6. Frontend Checks"
echo "=============================================="

echo -n "Checking frontend is accessible... "
if curl -sf "http://localhost:3000" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ OK${NC}"
else
    echo -e "${YELLOW}⚠ Frontend not accessible${NC}"
fi

echo ""
echo "=============================================="
echo "Setup Validation Complete!"
echo "=============================================="
echo ""
echo "Service URLs:"
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo "  Qdrant:    http://localhost:6333/dashboard"
echo ""
echo "Next Steps:"
echo "  1. Visit http://localhost:3000 to use the app"
echo "  2. Visit http://localhost:8000/docs for API documentation"
echo "  3. Check PROJECT-STATUS.md for development progress"
echo ""
