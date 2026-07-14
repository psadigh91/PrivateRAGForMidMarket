#!/bin/bash

# AWS Private RAG - Local Development Setup (No Docker)
# This script helps set up the development environment natively

set -e

echo "=============================================="
echo "AWS Private RAG - Local Development Setup"
echo "=============================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check for required tools
echo "1. Checking Prerequisites"
echo "=============================================="

check_tool() {
    local tool=$1
    local install_cmd=$2

    echo -n "Checking for $tool... "
    if command -v "$tool" &> /dev/null; then
        echo -e "${GREEN}✓ Found${NC}"
        return 0
    else
        echo -e "${RED}✗ Not found${NC}"
        if [ -n "$install_cmd" ]; then
            echo "  Install with: $install_cmd"
        fi
        return 1
    fi
}

all_tools_present=true

check_tool "python3" "brew install python@3.11" || all_tools_present=false
check_tool "node" "brew install node@20" || all_tools_present=false
check_tool "npm" "brew install node@20" || all_tools_present=false
check_tool "psql" "brew install postgresql@15" || all_tools_present=false

if [ "$all_tools_present" = false ]; then
    echo ""
    echo -e "${RED}Some required tools are missing.${NC}"
    echo "Please install them and run this script again."
    exit 1
fi

echo ""
echo "2. Setting Up PostgreSQL"
echo "=============================================="

# Check if PostgreSQL is running
if pg_isready -h localhost -p 5432 > /dev/null 2>&1; then
    echo -e "${GREEN}✓ PostgreSQL is running${NC}"
else
    echo -e "${YELLOW}⚠ PostgreSQL is not running${NC}"
    echo "Starting PostgreSQL..."
    brew services start postgresql@15 || true
    sleep 3
fi

# Create database and user
echo "Creating database and user..."
psql postgres -c "CREATE USER privaterag WITH PASSWORD 'devpassword';" 2>/dev/null || echo "  User already exists"
psql postgres -c "CREATE DATABASE private_rag OWNER privaterag;" 2>/dev/null || echo "  Database already exists"
psql postgres -c "GRANT ALL PRIVILEGES ON DATABASE private_rag TO privaterag;" 2>/dev/null || true
echo -e "${GREEN}✓ Database ready${NC}"

echo ""
echo "3. Setting Up Backend"
echo "=============================================="

cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment exists${NC}"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies (this may take a few minutes)..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Update .env for local development
if [ ! -f ".env" ]; then
    cp .env.example .env
fi

# Ensure DATABASE_URL points to localhost
echo "Updating .env for local development..."
sed -i '' 's|DATABASE_URL=.*|DATABASE_URL=postgresql://privaterag:devpassword@localhost:5432/private_rag|' .env
sed -i '' 's|QDRANT_HOST=.*|QDRANT_HOST=localhost|' .env
sed -i '' 's|OLLAMA_BASE_URL=.*|OLLAMA_BASE_URL=http://localhost:11434|' .env
echo -e "${GREEN}✓ Configuration updated${NC}"

# Run migrations
echo "Running database migrations..."
if alembic current 2>/dev/null | grep -q "head"; then
    echo -e "${GREEN}✓ Database is up to date${NC}"
else
    echo "Generating initial migration..."
    alembic revision --autogenerate -m "Initial schema" || echo "Migration already exists"
    echo "Applying migrations..."
    alembic upgrade head
    echo -e "${GREEN}✓ Migrations applied${NC}"
fi

# Create admin user if needed
echo -n "Do you want to create an admin user? (y/n) "
read -r create_admin
if [ "$create_admin" = "y" ]; then
    echo -e "${BLUE}Enter admin details:${NC}"
    read -p "Email: " admin_email
    read -sp "Password: " admin_password
    echo ""
    read -p "First Name: " admin_first_name
    read -p "Last Name: " admin_last_name

    python scripts/create_admin.py \
        --email "$admin_email" \
        --password "$admin_password" \
        --first-name "$admin_first_name" \
        --last-name "$admin_last_name"

    echo -e "${GREEN}✓ Admin user created${NC}"
fi

cd ..

echo ""
echo "4. Setting Up Frontend"
echo "=============================================="

cd frontend

# Install dependencies
if [ ! -d "node_modules" ]; then
    echo "Installing Node.js dependencies (this may take a few minutes)..."
    npm install
    echo -e "${GREEN}✓ Dependencies installed${NC}"
else
    echo -e "${GREEN}✓ Dependencies already installed${NC}"
fi

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo "Creating frontend environment file..."
    cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
EOF
    echo -e "${GREEN}✓ Configuration created${NC}"
else
    echo -e "${GREEN}✓ Configuration exists${NC}"
fi

cd ..

echo ""
echo "=============================================="
echo "Setup Complete!"
echo "=============================================="
echo ""
echo -e "${YELLOW}⚠️  Additional Setup Required:${NC}"
echo ""
echo "1. ${BLUE}Qdrant${NC} (Vector Database):"
echo "   Option A (Docker - Recommended):"
echo "     docker run -d -p 6333:6333 -p 6334:6334 -v \$(pwd)/qdrant_storage:/qdrant/storage qdrant/qdrant"
echo ""
echo "   Option B (Binary):"
echo "     Download from: https://github.com/qdrant/qdrant/releases"
echo ""
echo "2. ${BLUE}Ollama${NC} (LLM):"
echo "   Option A (Homebrew):"
echo "     brew install ollama"
echo "     ollama serve &"
echo "     ollama pull llama3.1:8b"
echo ""
echo "   Option B (Download):"
echo "     Visit: https://ollama.ai/download"
echo ""
echo ""
echo "${GREEN}To start development:${NC}"
echo ""
echo "Terminal 1 (Backend):"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  uvicorn app.main:app --reload"
echo ""
echo "Terminal 2 (Frontend):"
echo "  cd frontend"
echo "  npm run dev"
echo ""
echo "Then visit:"
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo ""
