# 🚀 Local Setup Guide

This guide will help you set up the Shared Thread Platform on your local machine for development.

## Prerequisites

Before you begin, ensure you have the following installed:

- **Git** - [Download](https://git-scm.com/downloads)
- **Docker Desktop** - [Download](https://www.docker.com/products/docker-desktop/)
- **Node.js 18+** - [Download](https://nodejs.org/) (for frontend development)
- **Python 3.11+** - [Download](https://www.python.org/downloads/) (for backend development)

## Quick Start (Docker - Recommended)

The fastest way to get started is using Docker Compose:

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd AI-Agent_Serigor
```

### 2. Configure Environment Variables

Copy the example environment file and update it:

```bash
# Copy example env file
cp .env.example .env

# Edit the .env file with your settings
notepad .env  # Windows
# or
nano .env     # Linux/Mac
```

**Required environment variables:**

```env
# OpenAI API Key (required for AI agents)
OPENAI_API_KEY=sk-your-openai-api-key

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-secure-password
POSTGRES_DB=shared_thread

# Redis
REDIS_URL=redis://redis:6379

# Security
SECRET_KEY=your-super-secret-key-at-least-32-chars
```

### 3. Start the Services

```bash
# Build and start all services
docker-compose up -d --build

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### 5. Stop the Services

```bash
docker-compose down

# To also remove volumes (database data):
docker-compose down -v
```

---

## Manual Setup (Development)

For development, you may want to run services individually.

### Backend Setup

#### 1. Create Python Virtual Environment

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

#### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 3. Setup Database

Option A: Using Docker for PostgreSQL only:

```bash
docker run -d \
  --name postgres-dev \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=shared_thread \
  -p 5432:5432 \
  pgvector/pgvector:pg16
```

Option B: Using Docker for Redis only:

```bash
docker run -d \
  --name redis-dev \
  -p 6379:6379 \
  redis:7-alpine
```

#### 4. Configure Backend Environment

```bash
# Create .env file in backend directory
cp .env.example .env

# Edit with your settings
```

**Backend .env example:**

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/shared_thread

# Redis
REDIS_URL=redis://localhost:6379

# OpenAI
OPENAI_API_KEY=sk-your-api-key

# Security
SECRET_KEY=your-super-secret-key-at-least-32-chars
AUTH_ENABLED=true

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=true
```

#### 5. Run Database Migrations

```bash
# Initialize Alembic (if not done)
alembic init alembic

# Run migrations
alembic upgrade head
```

#### 6. Start Backend Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

### Frontend Setup

#### 1. Navigate to Frontend Directory

```bash
cd frontend
```

#### 2. Install Dependencies

```bash
npm install
```

#### 3. Configure Environment

```bash
# Copy example env file
cp .env.example .env.local

# Edit with your settings
```

**.env.local example:**

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

#### 4. Start Development Server

```bash
npm run dev
```

The frontend will be available at http://localhost:3000

---

## Running Tests

### Backend Tests

```bash
cd backend

# Activate virtual environment
.\venv\Scripts\activate  # Windows
source venv/bin/activate # Linux/Mac

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/test_auth.py -v
```

### Frontend Tests (if configured)

```bash
cd frontend

# Run tests
npm test

# Run tests in watch mode
npm run test:watch
```

---

## Project Structure

```
AI-Agent_Serigor/
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   ├── core/          # Core config, auth, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── services/      # Business logic
│   │   └── main.py        # FastAPI app entry
│   ├── alembic/           # Database migrations
│   ├── tests/             # Test files
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   ├── lib/           # Utilities, API client, store
│   │   └── types/         # TypeScript types
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

## Common Issues & Solutions

### Issue: Docker containers won't start

**Solution:**
```bash
# Check if ports are in use
netstat -an | findstr "8000 3000 5432 6379"

# Stop conflicting services or change ports in docker-compose.yml
```

### Issue: Database connection refused

**Solution:**
```bash
# Ensure PostgreSQL container is running
docker ps

# Check PostgreSQL logs
docker logs postgres-dev
```

### Issue: OpenAI API errors

**Solution:**
- Verify your API key is correct
- Check your OpenAI API quota/billing
- Ensure the API key has access to the models used

### Issue: Frontend can't connect to backend

**Solution:**
- Verify backend is running on port 8000
- Check CORS settings in backend
- Verify `NEXT_PUBLIC_API_URL` in frontend `.env.local`

### Issue: Permission denied on Windows

**Solution:**
```bash
# Run PowerShell as Administrator
# Or enable Developer Mode in Windows Settings
```

---

## Development Workflow

1. **Start services**: `docker-compose up -d`
2. **Make changes** to code
3. **Hot reload**: Backend and frontend auto-reload on changes
4. **Run tests**: `pytest` for backend, `npm test` for frontend
5. **Stop services**: `docker-compose down`

---

## Next Steps

- [EC2 Deployment Guide](./EC2_DEPLOYMENT.md) - Deploy to AWS
- [API Documentation](./docs/API.md) - API reference
- [Contributing Guide](./CONTRIBUTING.md) - How to contribute
