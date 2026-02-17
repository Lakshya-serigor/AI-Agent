# Alembic Database Migrations

This directory contains Alembic database migrations for the Shared Thread Platform.

## Setup

1. Install Alembic:
```bash
pip install alembic
```

2. Initialize (already done):
```bash
alembic init alembic
```

## Running Migrations

### Development
```bash
# Apply all migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Rollback all migrations
alembic downgrade base
```

### Production
```bash
# With production database URL
DATABASE_URL=postgresql://user:pass@host:5432/db alembic upgrade head
```

## Creating Migrations

### Auto-generate from models
```bash
alembic revision --autogenerate -m "description of changes"
```

### Manual migration
```bash
alembic revision -m "description of changes"
```

## Current Migrations

| Version | Description |
|---------|-------------|
| `001_initial_schema` | Initial database schema with all tables |

## Notes

- Always review auto-generated migrations before applying
- Test migrations on a copy of production data first
- Keep migrations small and focused
