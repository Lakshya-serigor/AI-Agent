# Shared Thread Platform

A multi-user collaboration platform with AI agents as first-class participants. Build permanent, searchable conversation threads where humans and AI work together.

## 🌟 Features

- **Multi-User Threads** - Collaborative conversation spaces with role-based access
- **AI Agents** - Specialized agents for coding, research, analysis, and general assistance
- **Semantic Search** - Find relevant content using keyword, semantic, or hybrid search
- **Real-Time Collaboration** - WebSocket-powered live updates
- **Artifact Generation** - Agents generate code, documents, and other artifacts
- **Security** - RBAC permissions, rate limiting, audit logging, input sanitization

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENTS                               │
│         Web App (Next.js) / Mobile / API Consumers          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      NGINX (Load Balancer)                  │
│                   SSL Termination, Rate Limiting            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │  REST API   │ │  WebSocket  │ │   Agent System      │   │
│  │  Endpoints  │ │  Real-time  │ │ (Orchestrator+LLM)  │   │
│  └─────────────┘ └─────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
       ┌──────────┐    ┌──────────┐    ┌──────────┐
       │PostgreSQL│    │  Redis   │    │ OpenAI   │
       │+pgvector │    │  Cache   │    │   API    │
       └──────────┘    └──────────┘    └──────────┘
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- OpenAI API key (optional, has mock fallback)

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/shared-thread-platform.git
   cd shared-thread-platform
   ```

2. **Configure environment**
   ```bash
   cp .env.template .env
   # Edit .env with your settings (OpenAI key, etc.)
   ```

3. **Start with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Run migrations**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **Access the API**
   - API: http://localhost:8000
   - Docs: http://localhost:8000/docs
   - Health: http://localhost:8000/health

### Local Development (without Docker)

```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Setup Python environment
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

## 📁 Project Structure

```
shared-thread-platform/
├── backend/
│   ├── app/
│   │   ├── api/           # API route handlers
│   │   ├── agents/        # AI agent implementations
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── websocket/     # Real-time handlers
│   ├── alembic/           # Database migrations
│   ├── tests/             # Test suite
│   └── requirements.txt
├── nginx/                 # Reverse proxy config
├── docs/                  # Documentation
├── docker-compose.yml     # Development setup
├── docker-compose.prod.yml # Production setup
└── .github/workflows/     # CI/CD pipeline
```

## 🤖 AI Agents

| Agent | Capabilities | Use Case |
|-------|--------------|----------|
| **Assistant** | General assistance, summarization | Default for general queries |
| **Engineer** | Code generation, code review | Software development tasks |
| **Analyzer** | Code analysis, debugging | Finding issues and improvements |
| **Researcher** | Research, information synthesis | Learning and exploration |

### Invoking an Agent

```bash
curl -X POST http://localhost:8000/api/v1/threads/{thread_id}/agents/invoke \
  -H "Content-Type: application/json" \
  -d '{"message": "Write a Python function to sort a list", "agent": "engineer"}'
```

## 🔒 Security

- **Authentication**: JWT-based (currently disabled for development)
- **Authorization**: Role-based access control (Owner, Admin, Member, Viewer)
- **Rate Limiting**: Token bucket algorithm with per-user limits
- **Input Sanitization**: HTML/XSS prevention with Bleach
- **Audit Logging**: All actions logged for compliance

## 📊 API Documentation

See [docs/API.md](docs/API.md) for complete API documentation.

**Quick Links:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

## 🧪 Testing

```bash
# Run all tests
cd backend
pytest

# With coverage
pytest --cov=app --cov-report=html

# Run specific tests
pytest tests/unit/ -v
pytest tests/integration/ -v
```

## 🚢 Deployment

### Production Deployment

```bash
# Configure production environment
cp .env.template .env.production
# Edit with production values

# Deploy with Docker Compose
docker-compose -f docker-compose.prod.yml up -d

# Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

See [MANUAL_TASKS.md](MANUAL_TASKS.md) for complete deployment checklist.

## 🔧 Configuration

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379` |
| `OPENAI_API_KEY` | OpenAI API key | (mock if not set) |
| `AUTH_ENABLED` | Enable authentication | `false` |
| `DEBUG` | Debug mode | `false` |

See [.env.template](.env.template) for all options.

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

```bash
# Setup development environment
pip install -r requirements-dev.txt

# Run linters
ruff check .
black --check .

# Run tests
pytest
```

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

## 📞 Support

- **Documentation**: [docs/](docs/)
- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
