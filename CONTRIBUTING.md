# Contributing to Shared Thread Platform

Thank you for your interest in contributing to the Shared Thread Platform! This document provides guidelines and instructions for contributing.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Documentation](#documentation)

---

## Code of Conduct

We are committed to providing a welcoming and inclusive environment. Please:

- Be respectful and inclusive
- Use welcoming and inclusive language
- Accept constructive criticism gracefully
- Focus on what is best for the community
- Show empathy towards other community members

---

## Getting Started

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Git
- Node.js 18+ (for frontend development)

### Fork and Clone

1. Fork the repository on GitHub
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR-USERNAME/shared-thread-platform.git
   cd shared-thread-platform
   ```
3. Add upstream remote:
   ```bash
   git remote add upstream https://github.com/ORIGINAL-ORG/shared-thread-platform.git
   ```

---

## Development Setup

### Backend Setup

1. **Start services with Docker:**
   ```bash
   docker-compose up -d postgres redis
   ```

2. **Create virtual environment:**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

4. **Set up environment:**
   ```bash
   cp .env.template .env
   # Edit .env with your settings
   ```

5. **Run migrations:**
   ```bash
   alembic upgrade head
   ```

6. **Start development server:**
   ```bash
   uvicorn app.main:app --reload
   ```

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/unit/test_permissions.py -v

# Integration tests only
pytest tests/integration/ -v
```

---

## Making Changes

### Branch Naming

Use descriptive branch names:

- `feature/add-user-avatars`
- `fix/thread-permission-bug`
- `docs/update-api-docs`
- `refactor/simplify-agent-orchestrator`

### Commit Messages

Follow conventional commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Code style (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance tasks

**Examples:**
```
feat(agents): add support for streaming responses

fix(search): handle empty query gracefully

docs(api): update thread endpoints documentation
```

### Making Your Changes

1. **Create a branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following our coding standards

3. **Run tests:**
   ```bash
   pytest
   ```

4. **Run linters:**
   ```bash
   ruff check .
   black --check .
   ```

5. **Commit your changes:**
   ```bash
   git add .
   git commit -m "feat(scope): description"
   ```

---

## Pull Request Process

### Before Submitting

- [ ] All tests pass
- [ ] Code is formatted with Black
- [ ] Linting passes (Ruff)
- [ ] Documentation is updated if needed
- [ ] Commit messages follow conventions
- [ ] Branch is up to date with main

### Submitting

1. Push your branch:
   ```bash
   git push origin feature/your-feature-name
   ```

2. Create a Pull Request on GitHub

3. Fill out the PR template completely

4. Request review from maintainers

### PR Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe testing performed

## Checklist
- [ ] Tests pass
- [ ] Documentation updated
- [ ] Code follows style guidelines
```

### Review Process

1. At least one maintainer must approve
2. All CI checks must pass
3. Resolve all review comments
4. Squash commits if requested

---

## Coding Standards

### Python (Backend)

**Style:**
- Follow PEP 8
- Use Black for formatting (line length 88)
- Use type hints for all functions
- Maximum function length: ~50 lines

**Example:**
```python
from typing import Optional
from uuid import UUID

async def get_thread_by_id(
    db: AsyncSession,
    thread_id: UUID,
    user_id: UUID
) -> Optional[Thread]:
    """
    Get thread by ID if user has access.
    
    Args:
        db: Database session
        thread_id: Thread UUID
        user_id: User UUID requesting access
        
    Returns:
        Thread if found and user has access, None otherwise
    """
    result = await db.execute(
        select(Thread)
        .where(Thread.id == thread_id)
        .where(Thread.is_active == True)
    )
    return result.scalar_one_or_none()
```

**Imports:**
```python
# Standard library
import asyncio
from datetime import datetime
from typing import Optional, List

# Third party
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

# Local
from app.core.database import get_db
from app.models import Thread
```

### TypeScript (Frontend)

**Style:**
- Use TypeScript strict mode
- Prefer functional components
- Use named exports

**Example:**
```typescript
interface ThreadListProps {
  threads: Thread[];
  onSelect: (thread: Thread) => void;
}

export function ThreadList({ threads, onSelect }: ThreadListProps) {
  return (
    <ul className="space-y-2">
      {threads.map((thread) => (
        <ThreadItem
          key={thread.id}
          thread={thread}
          onClick={() => onSelect(thread)}
        />
      ))}
    </ul>
  );
}
```

---

## Testing Guidelines

### Unit Tests

- Test one thing per test
- Use descriptive test names
- Mock external dependencies

```python
class TestPermissions:
    def test_owner_can_delete_thread(self):
        """Thread owner should have delete permission"""
        checker = PermissionChecker(ThreadRole.OWNER)
        assert checker.has_permission(Permission.THREAD_DELETE) is True
    
    def test_viewer_cannot_create_message(self):
        """Thread viewer should not have message create permission"""
        checker = PermissionChecker(ThreadRole.VIEWER)
        assert checker.has_permission(Permission.MESSAGE_CREATE) is False
```

### Integration Tests

- Test full request/response cycle
- Use test database
- Clean up after tests

```python
@pytest.mark.asyncio
async def test_create_thread(client: AsyncClient):
    """Should create thread via API"""
    response = await client.post(
        "/api/v1/threads",
        json={"title": "Test Thread"}
    )
    
    assert response.status_code == 201
    assert response.json()["title"] == "Test Thread"
```

### Test Coverage

- Aim for >80% coverage
- Cover edge cases
- Test error conditions

---

## Documentation

### Docstrings

Use Google-style docstrings:

```python
def process_message(
    content: str,
    sender_id: UUID,
    thread_id: UUID
) -> Message:
    """
    Process and store a new message.
    
    Args:
        content: Message content text
        sender_id: UUID of message sender
        thread_id: UUID of target thread
        
    Returns:
        Created Message instance
        
    Raises:
        PermissionError: If sender lacks permission
        ValidationError: If content is invalid
    """
```

### API Documentation

- Update OpenAPI descriptions
- Include request/response examples
- Document error responses

### README Updates

- Keep installation instructions current
- Update feature lists
- Include screenshots for UI changes

---

## Getting Help

- **Questions**: Open a Discussion on GitHub
- **Bugs**: Open an Issue with reproduction steps
- **Features**: Open an Issue with use case description

---

## Recognition

Contributors will be recognized in:
- CONTRIBUTORS.md file
- Release notes
- Project documentation

Thank you for contributing! 🎉
