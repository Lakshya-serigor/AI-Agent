# 🛠️ Manual Tasks to Complete the Shared Thread Platform

This document outlines all tasks that require manual intervention to fully deploy and operate the Shared Thread Platform in production.

---

## 📋 Table of Contents

1. [Pre-Deployment Tasks](#pre-deployment-tasks)
2. [Environment Configuration](#environment-configuration)
3. [Database Setup](#database-setup)
4. [External Service Integration](#external-service-integration)
5. [Security Configuration](#security-configuration)
6. [CI/CD Pipeline Setup](#cicd-pipeline-setup)
7. [Frontend Implementation](#frontend-implementation)
8. [Testing Requirements](#testing-requirements)
9. [Monitoring & Observability](#monitoring--observability)
10. [Documentation Tasks](#documentation-tasks)
11. [Post-Deployment Tasks](#post-deployment-tasks)

---

## 1. Pre-Deployment Tasks

### 1.1 Domain & DNS Configuration
- [ ] **Purchase/Configure Domain Name**
  - Register domain (e.g., `yourdomain.com`)
  - Configure DNS A records to point to your server IP
  - Configure DNS records for subdomains if needed (`api.`, `ws.`)

- [ ] **SSL Certificate Setup**
  ```bash
  # Option 1: Let's Encrypt with Certbot
  sudo certbot certonly --webroot -w /var/www/certbot -d yourdomain.com
  
  # Option 2: Use your SSL provider's certificate
  # Place certificates in nginx/ssl/
  ```

- [ ] **Update nginx.conf**
  - Replace `your-domain.com` with your actual domain
  - Update SSL certificate paths

### 1.2 Server Provisioning
- [ ] **Provision Production Server(s)**
  - Recommended: 4 CPU cores, 8GB RAM minimum
  - Install Docker and Docker Compose
  - Configure firewall (ports 80, 443)
  - Set up SSH key-based authentication

- [ ] **Set up Docker Registry Access**
  ```bash
  # Login to GitHub Container Registry
  echo $GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin
  ```

---

## 2. Environment Configuration

### 2.1 Create Production Environment File
- [ ] **Copy and configure .env file**
  ```bash
  cp .env.template .env.production
  ```

- [ ] **Configure Required Variables**

  | Variable | Action Required |
  |----------|-----------------|
  | `DATABASE_URL` | Set production PostgreSQL connection string |
  | `SECRET_KEY` | Generate secure random key: `openssl rand -hex 32` |
  | `OPENAI_API_KEY` | Add your OpenAI API key from https://platform.openai.com |
  | `REDIS_URL` | Set production Redis connection string |
  | `CORS_ORIGINS` | Add your frontend domain(s) |
  | `SENTRY_DSN` | Add Sentry DSN for error tracking |

### 2.2 Secrets Management
- [ ] **Set up GitHub Secrets for CI/CD**
  
  Go to Repository → Settings → Secrets → Actions and add:
  
  | Secret Name | Description |
  |-------------|-------------|
  | `DOCKERHUB_USERNAME` | Docker Hub username |
  | `DOCKERHUB_TOKEN` | Docker Hub access token |
  | `PRODUCTION_HOST` | Production server IP/hostname |
  | `PRODUCTION_SSH_KEY` | SSH private key for deployment |
  | `STAGING_HOST` | Staging server IP/hostname |
  | `STAGING_SSH_KEY` | SSH private key for staging |

- [ ] **Consider using a secrets manager**
  - AWS Secrets Manager
  - HashiCorp Vault
  - Azure Key Vault

---

## 3. Database Setup

### 3.1 PostgreSQL Configuration
- [ ] **Set up production PostgreSQL**
  - Option 1: Managed service (AWS RDS, Azure PostgreSQL, Supabase)
  - Option 2: Self-hosted with backups configured

- [ ] **Enable pgvector extension**
  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
  ```

- [ ] **Run database migrations**
  ```bash
  # Using Alembic (recommended)
  alembic upgrade head
  
  # Or using init.sql
  psql -h hostname -U user -d database -f backend/db/init.sql
  ```

- [ ] **Configure database backups**
  ```bash
  # Example daily backup cron job
  0 2 * * * pg_dump -U user database > /backups/db_$(date +\%Y\%m\%d).sql
  ```

### 3.2 Redis Configuration
- [ ] **Set up production Redis**
  - Option 1: Managed service (AWS ElastiCache, Redis Cloud)
  - Option 2: Self-hosted with persistence enabled

- [ ] **Configure Redis persistence**
  ```conf
  # redis.conf
  appendonly yes
  appendfsync everysec
  ```

---

## 4. External Service Integration

### 4.1 OpenAI API Setup
- [ ] **Get OpenAI API Key**
  1. Go to https://platform.openai.com/api-keys
  2. Create new API key
  3. Set usage limits and billing alerts

- [ ] **Configure rate limits**
  - Set appropriate `AGENT_MAX_TOKENS_PER_MINUTE` based on your tier
  - Set `AGENT_MAX_REQUESTS_PER_MINUTE` based on your tier

### 4.2 Email Service (Optional)
- [ ] **Set up email provider**
  - SendGrid, AWS SES, or SMTP server
  - Configure for notifications and alerts

### 4.3 File Storage (Optional)
- [ ] **Set up object storage for artifacts**
  ```python
  # If implementing file uploads, configure:
  AWS_ACCESS_KEY_ID=xxx
  AWS_SECRET_ACCESS_KEY=xxx
  AWS_S3_BUCKET=your-bucket
  ```

---

## 5. Security Configuration

### 5.1 Re-enable Authentication
The project currently has authentication disabled for development. To enable:

- [ ] **Implement authentication service**
  ```python
  # backend/app/core/auth.py - Create this file
  from fastapi import Depends, HTTPException, status
  from fastapi.security import OAuth2PasswordBearer
  import jwt
  
  oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
  
  async def get_current_user(token: str = Depends(oauth2_scheme)):
      # Implement JWT validation
      # Return user from database
      pass
  ```

- [ ] **Update API endpoints to require authentication**
  ```python
  # Replace Mock user dependency with real auth
  # In each router file, change:
  # current_user = {"email": "dev@serigor.com", "id": "..."}
  # To:
  # current_user = Depends(get_current_user)
  ```

- [ ] **Choose authentication method**
  - [ ] JWT with refresh tokens
  - [ ] OAuth2 (Google, GitHub, etc.)
  - [ ] SAML for enterprise SSO
  - [ ] Auth0/Clerk for managed auth

### 5.2 API Security
- [ ] **Set up API rate limiting per user**
  ```python
  # Update rate_limit.py to use user ID instead of IP
  ```

- [ ] **Enable CORS properly**
  ```python
  CORS_ORIGINS=["https://yourdomain.com"]
  ```

- [ ] **Review and update security headers**
  ```python
  # In middleware.py, update CSP policy
  content_security_policy = "default-src 'self'; ..."
  ```

---

## 6. CI/CD Pipeline Setup

### 6.1 GitHub Actions Configuration
- [ ] **Enable GitHub Actions for the repository**
  - Go to Repository → Actions → Enable workflows

- [ ] **Configure branch protection**
  - Require PR reviews before merging
  - Require status checks to pass

- [ ] **Set up deployment environments**
  - Create `staging` and `production` environments
  - Add environment-specific secrets
  - Configure required reviewers for production

### 6.2 Container Registry
- [ ] **Create GitHub Container Registry access**
  ```bash
  # The CI/CD pipeline uses ghcr.io by default
  # Alternatively, configure Docker Hub
  ```

---

## 7. Frontend Implementation

> ⚠️ **The frontend is NOT implemented in this project. You need to build it separately.**

### 7.1 Recommended Tech Stack
- **Framework**: Next.js 14+ (App Router)
- **UI Library**: shadcn/ui + Tailwind CSS
- **State Management**: Zustand or React Query
- **Real-time**: Socket.io-client or native WebSocket

### 7.2 Frontend Pages to Implement

| Page | Route | Description |
|------|-------|-------------|
| Landing | `/` | Marketing page |
| Login | `/login` | Authentication |
| Register | `/register` | User registration |
| Dashboard | `/dashboard` | Thread list view |
| Thread View | `/threads/[id]` | Main collaboration view |
| Settings | `/settings` | User preferences |
| Admin | `/admin` | Admin dashboard |

### 7.3 Key Components to Build

- [ ] **Thread Components**
  - ThreadList - Display all accessible threads
  - ThreadCreate - Create new thread modal
  - ThreadHeader - Thread info and actions
  - ThreadMembers - Member management

- [ ] **Message Components**
  - MessageList - Virtual scrolling message list
  - MessageItem - Individual message with avatars
  - MessageInput - Rich text editor with file upload
  - MessageActions - Reply, edit, delete actions

- [ ] **Agent Components**
  - AgentSelector - Choose which agent to invoke
  - AgentResponse - Streaming response display
  - ArtifactViewer - Display code/documents
  - AgentRunHistory - Previous agent interactions

- [ ] **Real-time Integration**
  ```typescript
  // Example WebSocket connection
  const ws = new WebSocket(`wss://api.domain.com/ws/threads/${threadId}`);
  
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    // Handle: new_message, message_updated, member_joined, etc.
  };
  ```

### 7.4 API Integration
- [ ] **Set up API client**
  ```typescript
  // lib/api.ts
  const api = axios.create({
    baseURL: process.env.NEXT_PUBLIC_API_URL,
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  ```

---

## 8. Testing Requirements

### 8.1 Backend Tests to Write

- [ ] **Unit Tests** (`backend/tests/unit/`)
  ```
  tests/
  ├── unit/
  │   ├── test_permissions.py      # RBAC permission checks
  │   ├── test_rate_limit.py       # Rate limiter logic
  │   ├── test_sanitization.py     # Input sanitization
  │   ├── test_embedding.py        # Embedding service (mocked)
  │   └── test_agents.py           # Agent logic (mocked LLM)
  ```

- [ ] **Integration Tests** (`backend/tests/integration/`)
  ```
  tests/
  ├── integration/
  │   ├── test_threads_api.py      # Thread CRUD operations
  │   ├── test_messages_api.py     # Message operations
  │   ├── test_search_api.py       # Search functionality
  │   ├── test_agents_api.py       # Agent invocation
  │   └── test_websocket.py        # Real-time events
  ```

- [ ] **Create conftest.py**
  ```python
  # backend/tests/conftest.py
  import pytest
  from httpx import AsyncClient
  from app.main import app
  
  @pytest.fixture
  async def client():
      async with AsyncClient(app=app, base_url="http://test") as ac:
          yield ac
  
  @pytest.fixture
  async def test_db():
      # Set up test database
      pass
  ```

### 8.2 Test Commands
```bash
# Run all tests
pytest backend/tests/ -v

# Run with coverage
pytest backend/tests/ --cov=app --cov-report=html

# Run specific test file
pytest backend/tests/unit/test_permissions.py -v
```

---

## 9. Monitoring & Observability

### 9.1 Error Tracking
- [ ] **Set up Sentry**
  1. Create account at https://sentry.io
  2. Create new project (Python/FastAPI)
  3. Copy DSN to environment variables
  4. Verify errors are captured

### 9.2 Application Monitoring
- [ ] **Set up Prometheus metrics** (Optional)
  ```python
  # backend/app/core/metrics.py
  from prometheus_client import Counter, Histogram
  
  REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
  REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency')
  ```

- [ ] **Set up Grafana dashboards**
  - API latency dashboard
  - Error rate dashboard
  - Database performance dashboard

### 9.3 Log Aggregation
- [ ] **Set up log aggregation**
  - ELK Stack (Elasticsearch, Logstash, Kibana)
  - Loki + Grafana
  - CloudWatch Logs (AWS)
  - Datadog

### 9.4 Uptime Monitoring
- [ ] **Configure health check monitoring**
  - UptimeRobot
  - Pingdom
  - AWS CloudWatch Synthetics

---

## 10. Documentation Tasks

### 10.1 API Documentation
- [ ] **Review and enhance OpenAPI docs**
  - Add detailed descriptions to all endpoints
  - Add request/response examples
  - Document error responses

- [ ] **Create API usage guide**
  ```markdown
  # API Guide
  ## Authentication
  ## Thread Management
  ## Message Operations
  ## Agent Invocation
  ## Search
  ```

### 10.2 Deployment Documentation
- [ ] **Create runbook for common operations**
  - How to deploy new version
  - How to rollback
  - How to scale services
  - How to handle incidents

### 10.3 Developer Documentation
- [ ] **Create CONTRIBUTING.md**
- [ ] **Document local development setup**
- [ ] **Document architecture decisions**

---

## 11. Post-Deployment Tasks

### 11.1 Initial Launch Checklist
- [ ] Verify all health checks pass
- [ ] Test API endpoints with production data
- [ ] Verify WebSocket connections work
- [ ] Test agent invocations
- [ ] Verify error tracking receives events
- [ ] Load test critical endpoints

### 11.2 Ongoing Maintenance
- [ ] **Set up automated backups verification**
- [ ] **Configure log rotation**
- [ ] **Set up cost monitoring for OpenAI API**
- [ ] **Plan for database scaling**
- [ ] **Document incident response procedures**

### 11.3 Security Audits
- [ ] **Schedule regular dependency updates**
  ```bash
  # Use dependabot or renovate
  pip-audit  # Check for vulnerabilities
  ```
- [ ] **Plan penetration testing**
- [ ] **Review access logs regularly**

---

## 📊 Implementation Priority Matrix

| Priority | Task | Effort | Impact |
|----------|------|--------|--------|
| 🔴 Critical | Enable Authentication | High | Security |
| 🔴 Critical | Configure Production Secrets | Low | Security |
| 🔴 Critical | Set up SSL Certificates | Medium | Security |
| 🟠 High | Write Integration Tests | High | Quality |
| 🟠 High | Build Frontend MVP | Very High | Functionality |
| 🟠 High | Set up Error Tracking | Low | Observability |
| 🟡 Medium | Set up Monitoring | Medium | Observability |
| 🟡 Medium | Write Unit Tests | Medium | Quality |
| 🟢 Low | Enhanced Documentation | Medium | Maintenance |
| 🟢 Low | Performance Optimization | Medium | Performance |

---

## 🚀 Quick Start Deployment

Once all critical tasks are complete, deploy with:

```bash
# 1. Clone and configure
git clone https://github.com/your-org/shared-thread-platform.git
cd shared-thread-platform
cp .env.template .env.production
# Edit .env.production with your values

# 2. Deploy
docker-compose -f docker-compose.prod.yml up -d

# 3. Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# 4. Verify
curl https://yourdomain.com/health
```

---

## 📞 Support & Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org
- **pgvector Docs**: https://github.com/pgvector/pgvector
- **Docker Docs**: https://docs.docker.com
- **OpenAI API Docs**: https://platform.openai.com/docs

---

*Document Version: 1.0*  
*Last Updated: Phase 5 - Production Deployment*
