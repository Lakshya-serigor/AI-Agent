# Agentic Project Assistant - Implementation Guide
**Demo Version with Analyzer + Engineer Agents**

---

## Executive Summary

### What We're Building
An AI-powered system that automatically creates new projects at Serigor. Instead of spending days setting up folders, writing boilerplate code, and configuring files, developers can describe what they want in plain English and get a complete, working project in minutes.

### The Problem
Right now, creating a new backend service takes **3-5 days** because developers need to:
- Set up project folders and files manually
- Write repetitive FastAPI code (routes, database models, services)
- Configure Docker, databases, and CI/CD pipelines
- Search through old projects to find similar patterns
- Make sure everything follows company standards

### Our Solution
Two AI agents working together:
1. **Analyzer Agent** - Understands what you want to build and finds similar past projects
2. **Engineer Agent** - Generates all the code and files automatically

### Demo Scope
For this demo, we're building a simplified version to prove the concept works:
- ✅ Analyzer Agent (requirement understanding)
- ✅ Engineer Agent (code generation)
- ✅ API endpoints to test it
- ✅ Vector search for finding similar projects
- ❌ Architecture diagrams (Phase 2)
- ❌ Full DevOps configs (Phase 2)
- ❌ Web interface (Phase 2)

---

## How It Works

### Simple 4-Step Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  Step 1: Developer Describes Project                           │
│  "Build a FastAPI service to calculate Maryland state taxes"   │
│                                                                 │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  Step 2: ANALYZER AGENT                                         │
│  • Understands: "This is a tax calculation service"            │
│  • Searches: Finds "Jersey City Tax Processor" (similar)       │
│  • Decides: "Use FastAPI + PostgreSQL + async patterns"        │
│                                                                 │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  Step 3: ENGINEER AGENT                                         │
│  • Picks template: FastAPI microservice                        │
│  • Generates files:                                            │
│    - main.py (FastAPI app)                                     │
│    - routes/tax.py (tax calculation endpoints)                 │
│    - models/tax_record.py (database tables)                    │
│    - services/calculator.py (tax logic)                        │
│    - tests/ (unit tests)                                       │
│    - Dockerfile (containerization)                             │
│                                                                 │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  Step 4: Developer Gets Complete Project                       │
│  • 12+ files ready to use                                      │
│  • Code follows Serigor standards                              │
│  • Can run immediately with Docker                             │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## System Architecture

### Components Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        DEVELOPER                                  │
│                  (Uses API or Swagger UI)                        │
└───────────────────────────┬──────────────────────────────────────┘
                            │
                            │ HTTP Request
                            │
                            ▼
┌────────────────────────────────────────────────────────────────┐
│                                                                │
│                      FASTAPI SERVER                            │
│                  (API Endpoints + Logic)                       │
│                                                                │
└─────┬──────────────────┬──────────────────┬───────────────────┘
      │                  │                  │
      │                  │                  │
      ▼                  ▼                  ▼
┌─────────────┐  ┌──────────────┐  ┌─────────────────┐
│ PostgreSQL  │  │ Vector DB    │  │   LLM Gateway   │
│             │  │              │  │                 │
│ (Stores     │  │ (Searches    │  │ (OpenAI/Claude/ │
│  projects   │  │  similar     │  │  Gemini API)    │
│  and logs)  │  │  docs)       │  │                 │
└─────────────┘  └──────────────┘  └─────────────────┘
```

### What Each Component Does

| Component | Technology | What It Does |
|-----------|-----------|--------------|
| **API Server** | FastAPI | Receives requests from developers, coordinates agents |
| **PostgreSQL** | Database | Stores project information and execution logs |
| **Vector Search** | Weaviate or pgvector | Finds similar documents by meaning (not just keywords) |
| **LLM Gateway** | OpenAI/Claude/Gemini | The "brain" - understands requirements and generates code |
| **Redis** | Cache | Stores temporary data to speed things up |

---

## The Two Agents

### Analyzer Agent: The "Understanding" Agent

**What it does:** Takes your description and figures out what you really need.

**Input (What you tell it):**
```
Title: "Maryland Tax Calculation Service"

Description: "I need a FastAPI service that calculates Maryland state taxes 
for payroll. It should handle different income brackets and deductions."

Preferences: 
- Framework: FastAPI
- Database: PostgreSQL
```

**How it works:**
1. **Understands the request** using AI
   - This is a tax calculation service
   - Needs to be a backend API
   - Medium complexity (not simple CRUD, not super complex)

2. **Searches for similar projects** in our database
   - Finds "Jersey City Tax Processor" (92% match)
   - Finds "Payroll Tax Engine" (85% match)
   - Finds relevant architecture documents

3. **Decides on technical approach**
   - Use FastAPI (as requested)
   - PostgreSQL for storing calculation history
   - Async processing for better performance
   - Include Redis for caching tax brackets

**Output (What it produces):**
```
ANALYSIS SUMMARY
================

Project Type: Backend Microservice
Domain: Tax Calculation
Complexity: Medium

Key Requirements:
• Handle 5,000 calculations per day
• Response time under 100ms
• Must integrate with existing payroll API
• Need high accuracy for Maryland tax rules

Recommended Technologies:
• Python + FastAPI (as requested)
• PostgreSQL (for history and audit trail)
• Redis (for caching tax bracket data)

Similar Projects Found:
✓ Jersey City Tax Processor (92% similar)
  → Has Maryland-specific logic
  → Good async pattern examples
  
✓ Payroll Tax Engine (85% similar)
  → Bracket calculation logic
  → Test cases we can reuse

Relevant Documents:
• Architecture Pattern: Microservice Pattern
• Design Doc: Tax Calculation Best Practices
• Template: fastapi-microservice-starter
```

---

### Engineer Agent: The "Builder" Agent

**What it does:** Takes the Analyzer's summary and generates actual code.

**Input:** The Analyzer's summary (shown above)

**How it works:**
1. **Picks the right template**
   - FastAPI microservice template matches requirements
   - Includes async support (needed for performance)
   - Has database connection setup

2. **Customizes the template**
   - Adds Maryland tax calculation logic
   - Creates database tables for tax records
   - Generates API endpoints for tax calculation

3. **Writes all the files**
   - Complete project structure
   - Working code (not placeholders)
   - Tests included
   - Docker configuration

**Output (What it creates):**
```
PROJECT: maryland-tax-service/
================================

📁 app/
  ├── 📄 main.py                    ✓ FastAPI application setup
  ├── 📄 config.py                  ✓ Database URLs, API keys
  │
  ├── 📁 routes/
  │   ├── 📄 tax.py                 ✓ Tax calculation endpoints
  │   └── 📄 health.py              ✓ Health check endpoint
  │
  ├── 📁 models/
  │   ├── 📄 tax_record.py          ✓ Database table definitions
  │   └── 📄 taxpayer.py            ✓ Taxpayer information model
  │
  ├── 📁 services/
  │   ├── 📄 tax_calculator.py      ✓ Maryland tax calculation logic
  │   └── 📄 bracket_loader.py      ✓ Load tax brackets from Redis
  │
  └── 📁 tests/
      ├── 📄 test_calculator.py     ✓ Unit tests for tax logic
      └── 📄 test_api.py            ✓ API endpoint tests

📁 Generated Files Summary:
  • 12 Python files
  • 4 test files
  • 1 Dockerfile
  • 1 docker-compose.yml
  • 1 README.md with setup instructions

✓ All code follows Serigor standards
✓ Includes error handling
✓ Database migrations included
✓ Ready to run with: docker-compose up
```

**Key File Example - What the code looks like:**

```python
# app/routes/tax.py - Generated by Engineer Agent

from fastapi import APIRouter, Depends
from app.services.tax_calculator import TaxCalculator
from app.models.tax_record import TaxRecord

router = APIRouter(prefix="/tax", tags=["tax"])

@router.post("/calculate")
async def calculate_tax(
    salary: float,
    deductions: float = 0,
    calculator: TaxCalculator = Depends()
):
    """Calculate Maryland state income tax"""
    result = await calculator.calculate_maryland_tax(
        gross_income=salary,
        deductions=deductions
    )
    
    # Save calculation history
    await TaxRecord.create(
        gross_income=salary,
        tax_amount=result.total_tax,
        effective_rate=result.effective_rate
    )
    
    return {
        "gross_income": salary,
        "taxable_income": result.taxable_income,
        "total_tax": result.total_tax,
        "effective_rate": result.effective_rate,
        "breakdown": result.bracket_breakdown
    }
```

---

## Project Structure

### Complete Directory Layout

```
serigor-ai-agent/
│
├── 📁 app/                           # Main application code
│   ├── 📄 main.py                    # FastAPI entry point
│   ├── 📄 config.py                  # Settings (DB URLs, API keys)
│   │
│   ├── 📁 api/                       # API layer
│   │   ├── 📄 routes.py              # HTTP endpoints
│   │   └── 📄 schemas.py             # Request/response models
│   │
│   ├── 📁 agents/                    # The two AI agents
│   │   ├── 📄 base_agent.py          # Common agent interface
│   │   ├── 📄 analyzer_agent.py      # Analyzer implementation
│   │   └── 📄 engineer_agent.py      # Engineer implementation
│   │
│   ├── 📁 retrievers/                # Search functionality
│   │   └── 📄 vectordb.py            # Vector search wrapper
│   │
│   ├── 📁 generators/                # Code generation
│   │   ├── 📄 code_generator.py      # Main generation logic
│   │   └── 📄 template_loader.py     # Template management
│   │
│   ├── 📁 llm/                       # LLM integration
│   │   ├── 📄 llm_client.py          # API wrapper (OpenAI/Claude)
│   │   └── 📄 prompts.py             # System prompts for agents
│   │
│   └── 📁 storage/                   # Database layer
│       ├── 📄 postgres.py            # Database connection
│       ├── 📄 models.py              # Table definitions
│       └── 📄 repositories.py        # Database operations
│
├── 📁 data/                          # Knowledge base
│   ├── 📁 documents/                 # Architecture docs, patterns
│   │   ├── architecture/
│   │   ├── patterns/
│   │   ├── decisions/
│   │   └── standards/
│   │
│   └── 📁 templates/                 # Code templates
│       ├── fastapi-microservice/
│       ├── async-worker/
│       └── batch-processor/
│
├── 📁 scripts/                       # Utility scripts
│   ├── 📄 ingest_documents.py        # Index docs to vector DB
│   └── 📄 migrate_db.py              # Database setup
│
├── 📁 tests/                         # Test suite
│   ├── 📁 unit/                      # Unit tests
│   │   ├── test_analyzer_agent.py
│   │   └── test_engineer_agent.py
│   │
│   └── 📁 integration/               # Integration tests
│       └── test_api.py
│
├── 📄 docker-compose.yml             # Local development setup
├── 📄 Dockerfile                     # Container image
├── 📄 requirements.txt               # Python dependencies
└── 📄 README.md                      # Project documentation
```

---

## Database Design

### Three Simple Tables

**1. Projects Table**
Stores information about each generated project

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID | Unique project ID |
| title | Text | Project name |
| description | Text | What the project does |
| status | Text | "generated", "in_progress", "completed" |
| created_by | Text | Developer email |
| created_at | Timestamp | When it was created |

**2. Agent Executions Table**
Logs what each agent did (for debugging)

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID | Unique execution ID |
| project_id | UUID | Which project this was for |
| agent_name | Text | "AnalyzerAgent" or "EngineerAgent" |
| input_data | JSON | What the agent received |
| output_data | JSON | What the agent produced |
| execution_time_ms | Number | How long it took |
| status | Text | "success" or "error" |
| created_at | Timestamp | When it ran |

**3. Documents Table**
Stores architecture docs, patterns, templates

| Column | Type | Purpose |
|--------|------|---------|
| id | UUID | Unique document ID |
| title | Text | Document title |
| content | Text | Full document text |
| doc_type | Text | "architecture", "pattern", "template" |
| metadata | JSON | Tags, author, date, etc. |
| created_at | Timestamp | When it was added |

---

## API Design

### Single Main Endpoint (Demo Version)

**Endpoint:** `POST /api/v1/projects/create_with_ai`

**What you send:**
```json
{
  "title": "Maryland Tax Service",
  "description": "Build a FastAPI service to calculate Maryland state taxes for payroll",
  "preferences": {
    "framework": "FastAPI",
    "database": "PostgreSQL",
    "include_tests": true
  },
  "user_email": "lakshya@serigor.com"
}
```

**What you get back:**
```json
{
  "project_id": "abc-123-def",
  "status": "generated",
  "created_at": "2026-02-05T21:30:00Z",
  
  "summary": {
    "project_type": "Backend Microservice",
    "complexity": "Medium",
    "files_generated": 12,
    "estimated_time_saved": "32 hours"
  },
  
  "analyzer_findings": {
    "similar_projects": [
      "Jersey City Tax Processor (92% match)",
      "Payroll Tax Engine (85% match)"
    ],
    "recommended_stack": "FastAPI + PostgreSQL + Redis"
  },
  
  "generated_files": [
    "app/main.py",
    "app/routes/tax.py",
    "app/models/tax_record.py",
    "app/services/tax_calculator.py",
    "tests/test_calculator.py",
    "Dockerfile",
    "docker-compose.yml",
    "README.md"
  ]
}
```

### Additional Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/projects/{id}` | GET | Get project details |
| `/api/v1/projects/{id}/files` | GET | Download generated files |
| `/api/v1/health` | GET | Check if system is running |

---

## Implementation Timeline

### 5-Week Roadmap

#### Week 1-2: Foundation (Infrastructure Setup)

**Goal:** Get basic system running

**Tasks:**
- [ ] Set up FastAPI project structure
- [ ] Install and configure PostgreSQL
- [ ] Set up vector database (Weaviate or pgvector)
- [ ] Create Docker Compose for local development
- [ ] Create database tables
- [ ] Build simple health check endpoint
- [ ] Write script to load documents into vector DB

**Deliverables:**
✓ FastAPI server running locally
✓ Database with tables created
✓ Can search documents in vector DB
✓ Docker Compose working

---

#### Week 2-3: Analyzer Agent

**Goal:** Agent that understands requirements and finds similar projects

**Tasks:**
- [ ] Define what Analyzer Agent should output (the summary format)
- [ ] Build vector search wrapper
- [ ] Write system prompt for Analyzer Agent
- [ ] Connect to LLM API (OpenAI/Claude)
- [ ] Implement Analyzer logic:
  - Parse user's request
  - Search vector database
  - Create structured summary
- [ ] Add error handling and logging
- [ ] Write unit tests

**Deliverables:**
✓ Working Analyzer Agent
✓ Can search and find similar documents
✓ Produces clear analysis summary
✓ Tests passing

**Test Scenario:**
```
Input: "Build a tax calculation API"
Expected Output: Finds tax-related projects, recommends FastAPI + PostgreSQL
```

---

#### Week 3-4: Engineer Agent

**Goal:** Agent that generates complete project code

**Tasks:**
- [ ] Create FastAPI microservice templates
- [ ] Build template loader (reads templates from disk)
- [ ] Build code generator:
  - Select right template
  - Fill in project-specific details
  - Generate custom code using LLM
- [ ] Implement Engineer Agent:
  - Read Analyzer's summary
  - Call code generator
  - Create all project files
- [ ] Add file writing capability
- [ ] Write unit tests

**Deliverables:**
✓ Working Engineer Agent
✓ Generates complete projects
✓ Templates working correctly
✓ Tests passing

**Test Scenario:**
```
Input: Analyzer summary for "tax service"
Expected Output: 12+ files with working FastAPI code
```

---

#### Week 4: Integration & Orchestration

**Goal:** Connect everything together

**Tasks:**
- [ ] Build orchestrator:
  - Create project record in database
  - Run Analyzer Agent
  - Run Engineer Agent
  - Update project status
- [ ] Implement API endpoint `/projects/create_with_ai`
- [ ] Add comprehensive logging
- [ ] Handle errors gracefully
- [ ] Write integration tests (end-to-end)

**Deliverables:**
✓ Complete system working end-to-end
✓ API endpoint functional
✓ Can create projects via API
✓ All tests passing

---

#### Week 5: Testing & Demo Preparation

**Goal:** Polish for demo presentation

**Tasks:**
- [ ] Create 3 demo scenarios:
  1. Maryland Tax Service
  2. Payroll Report API
  3. Document Processing Service
- [ ] Test all scenarios thoroughly
- [ ] Fix any bugs found
- [ ] Prepare demo presentation
- [ ] Update Swagger API documentation
- [ ] Record demo video
- [ ] Create before/after comparison

**Deliverables:**
✓ 3 working demo scenarios
✓ Presentation slides ready
✓ Demo video recorded
✓ Documentation complete

---

## Technology Stack

### Core Technologies

| Component | Technology | Version | Why We Chose It |
|-----------|-----------|---------|-----------------|
| **Backend** | FastAPI | 0.109+ | Fast, modern, async support |
| **Web Server** | Uvicorn | 0.27+ | ASGI server for FastAPI |
| **Database** | PostgreSQL | 15 | Most reliable, has JSONB |
| **ORM** | SQLAlchemy | 2.0+ | Industry standard |
| **Validation** | Pydantic | 2.5+ | Type-safe validation |
| **Cache** | Redis | 7 | Fast in-memory cache |
| **Vector DB** | Weaviate or pgvector | Latest | Semantic search |
| **LLM** | OpenAI/Claude/Gemini | Latest | Code generation |
| **Testing** | Pytest | 7.4+ | Python standard |

### Python Dependencies

```txt
# requirements.txt
fastapi==0.109.0              # API framework
uvicorn==0.27.0               # Web server
sqlalchemy==2.0.23            # Database ORM
pydantic==2.5.0               # Validation
pydantic-settings==2.1.0      # Configuration
psycopg2-binary==2.9.9        # PostgreSQL driver
redis==5.0.1                  # Cache client
weaviate-client==3.26.0       # Vector DB client
openai==1.3.5                 # OpenAI API
pytest==7.4.3                 # Testing
pytest-asyncio==0.21.1        # Async testing
```

---

## Budget & Cost Analysis

### Development Phase (5 Weeks)

| Item | Cost | Notes |
|------|------|-------|
| Developer Time | ₹0 | Using internal team (Lakshya + 1 more) |
| LLM API Testing | ₹5,000 | OpenAI/Claude for development |
| Cloud Infrastructure | ₹0 | Running locally with Docker |
| **Total** | **₹5,000** | Very low upfront cost |

---

### Monthly Operational Costs (After Demo)

**Scenario: 20 projects generated per month**

| Item | Cost Range | Notes |
|------|-----------|-------|
| LLM API Usage | ₹15,000 - ₹40,000 | Depends on model choice (GPT-4 vs GPT-4o-mini) |
| Cloud Hosting | ₹8,000 - ₹15,000 | Railway or AWS for API server |
| PostgreSQL (Managed) | ₹4,000 - ₹8,000 | Database hosting |
| Redis (Managed) | ₹2,000 - ₹4,000 | Cache hosting |
| Weaviate Cloud | ₹0 - ₹8,000 | Free tier available, paid for scale |
| Monitoring | ₹0 - ₹4,000 | Basic free tier sufficient |
| **Monthly Total** | **₹29,000 - ₹79,000** | Upper end if using GPT-4 heavily |

---

### Cost Optimization Tips

**1. Use Cheaper Models for Simple Tasks**
- GPT-4o-mini: ₹12 per 1M tokens
- GPT-4o: ₹400 per 1M tokens
- Savings: 97% cheaper!

**Strategy:** Use mini for Analyzer, full model only for complex Engineer tasks

**2. Cache Frequently Used Results**
- Cache template selections
- Cache similar project searches
- Expected savings: 30-50% reduction in API calls

**3. Self-Host Vector Database**
- Use pgvector (PostgreSQL extension) instead of Weaviate Cloud
- Savings: ₹8,000/month

**4. Rate Limiting**
- Limit to 5 projects per developer per day
- Prevents accidental cost overruns

**Optimized Monthly Cost: ₹15,000 - ₹35,000**

---

## Risk Management

### Potential Risks & Solutions

| Risk | Probability | Impact | How We'll Handle It |
|------|------------|--------|---------------------|
| **LLM generates buggy code** | Medium | High | • Add validation step<br>• Include automated tests<br>• Developer reviews before use |
| **OpenAI API goes down** | Low | High | • Retry with exponential backoff<br>• Fall back to Claude/Gemini<br>• Cache previous results |
| **Costs higher than expected** | Medium | Medium | • Set monthly budget alerts<br>• Use cheaper models<br>• Implement rate limiting<br>• Monitor usage daily |
| **Vector search not accurate** | Medium | Medium | • Improve document quality<br>• Tune search parameters<br>• Add more examples to database |
| **User's requirements unclear** | High | Medium | • Ask clarifying questions<br>• Show preview before generating<br>• Allow refinement iterations |
| **Generated code doesn't run** | Low | High | • Test generation on known scenarios<br>• Include automated tests in output<br>• Validate against templates |

---

## Success Metrics

### Demo Success Criteria (Week 5)

We'll know the demo is successful if:

✅ **Functionality**
- System generates 3 different project types successfully
- All generated code compiles without errors
- Generated projects run with `docker-compose up`

✅ **Quality**
- Analyzer finds relevant documents (>80% relevance score)
- Engineer creates complete projects (10+ files minimum)
- Generated code passes basic linting checks

✅ **Performance**
- End-to-end time: Under 5 minutes per project
- API responds within 30 seconds
- Vector search returns results in under 2 seconds

✅ **Usability**
- Non-technical manager can understand the output
- Generated README explains how to run the project
- Clear error messages if something goes wrong

---

### Long-Term Success Metrics (Post-Demo)

Once deployed to production, we'll track:

**Time Savings**
- Target: Reduce project setup from 5 days to 3 hours (94% reduction)
- Measure: Track time spent on project setup before/after

**Adoption Rate**
- Target: 50% of new projects use the AI agent within 3 months
- Measure: Count of AI-generated vs manually created projects

**User Satisfaction**
- Target: >80% of developers find output useful
- Measure: Post-generation survey (1-5 stars)

**Code Quality**
- Target: Generated code passes all linting and test checks
- Measure: Automated quality checks

**Cost Efficiency**
- Target: <₹10,000 per generated project (including LLM costs)
- Measure: Track LLM API usage and costs

---

## What Happens After Demo

### Phase 2: Full Multi-Agent System

If demo is successful, we'll expand to include:

**New Agents**
1. **Architect Agent**
   - Generates system architecture diagrams
   - Creates design documents
   - Suggests scalability improvements

2. **DevOps Agent**
   - Complete Docker configurations
   - Kubernetes manifests
   - CI/CD pipelines (GitHub Actions)
   - Monitoring and logging setup

3. **Validator Agent**
   - Checks code against Serigor standards
   - Security scanning
   - Performance analysis
   - Suggests improvements

**New Features**
- **Graph Database**: Model dependencies between services
- **Web UI**: User-friendly interface (not just API)
- **Refinement Loop**: Iterate on generated code
- **Multi-language**: Support Java, Go, JavaScript
- **Team Collaboration**: Multiple developers on one project

**Integration Options**
- GitHub: Auto-create repos with generated code
- Slack: Generate projects via Slack commands
- Jira: Link generated projects to tickets
- VS Code: Extension for in-editor generation

### Phase 3: Advanced Capabilities

- Learn from user feedback (improve over time)
- Generate projects from screenshots/diagrams
- Automated code review and suggestions
- Performance optimization recommendations
- Tech debt detection and fixes

---

## Appendix: Common Terms Explained

**Agent**: A specialized AI component that does one job really well. Like having different experts on a team.

**Vector Database**: A database that understands meaning, not just exact words. If you search for "tax calculation", it finds "income tax processor" because they're similar concepts.

**Embedding**: Converting text into numbers so computers can compare similarity. "Dog" and "Puppy" have similar embeddings.

**LLM (Large Language Model)**: AI like GPT-4, Claude, or Gemini that can understand and generate text/code.

**RAG (Retrieval-Augmented Generation)**: Making AI smarter by first showing it relevant documents before asking it to generate something.

**Template**: A pre-built project structure that can be customized. Like a house blueprint that can be modified.

**Orchestrator**: The coordinator that tells agents when to work and passes information between them.

**API Endpoint**: A URL where you can send requests (like `/projects/create_with_ai`).

---

## Appendix: Demo Scenarios

### Scenario 1: Maryland Tax Service

**User Input:**
"Create a FastAPI service to calculate Maryland state income tax. Accept salary information, calculate tax based on Maryland brackets, return detailed breakdown. Use PostgreSQL for storing calculation history."

**Expected Output:**
- 12+ files
- Tax calculation logic in `services/tax_calculator.py`
- PostgreSQL models for tax_records table
- API endpoints: `/calculate`, `/history/{taxpayer_id}`
- Unit tests with sample calculations
- Docker configuration
- README with setup instructions

**Why This Demo:**
- Relevant to Serigor (payroll/tax domain)
- Shows domain-specific code generation
- Demonstrates database integration
- Realistic complexity

---

### Scenario 2: Document Processing API

**User Input:**
"Build an async FastAPI service that processes PDF documents. Extract text, store in PostgreSQL, support upload and search. Use Celery for background processing."

**Expected Output:**
- FastAPI with file upload endpoint
- Celery task for PDF processing
- PostgreSQL for document storage
- Search endpoint with filters
- Docker Compose with Redis for Celery
- Tests for upload and processing

**Why This Demo:**
- Shows async pattern
- Demonstrates background tasks
- Multi-service setup (API + worker)
- Different domain (documents vs calculations)

---

### Scenario 3: Payroll Report Generator

**User Input:**
"Create a FastAPI service that generates monthly payroll reports. Accept employee IDs, fetch data from existing payroll API, calculate totals, export as CSV and PDF."

**Expected Output:**
- Integration with external API
- Report generation logic
- CSV and PDF export functions
- Scheduled report generation
- API endpoints for manual/scheduled reports
- Tests with mock payroll API

**Why This Demo:**
- Shows external API integration
- File generation (CSV/PDF)
- Scheduled tasks
- Real Serigor use case

---

## Summary

This demo will prove that AI agents can significantly speed up project creation at Serigor. By focusing on just **Analyzer + Engineer agents**, we can:

✅ Show immediate value with minimal complexity
✅ Validate our technical approach
✅ Get developer feedback early
✅ Build confidence in AI-assisted development

**Expected Impact:**
- **Time Savings**: 5 days → 3 hours (94% reduction)
- **Developer Happiness**: Less boring setup, more creative work
- **Consistency**: All projects follow Serigor standards

**Next Step:** Start Week 1 infrastructure setup and aim for working demo in **5 weeks**.
