-- Initialize PostgreSQL with pgvector extension
-- This script runs automatically when the container starts

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE thread_visibility AS ENUM ('internal', 'private', 'public');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE thread_status AS ENUM ('active', 'archived', 'locked');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE member_role AS ENUM ('owner', 'admin', 'member', 'viewer');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE author_type AS ENUM ('human', 'agent', 'system');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE message_privacy AS ENUM ('shared', 'private', 'restricted');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE agent_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Threads table
CREATE TABLE IF NOT EXISTS threads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    visibility VARCHAR(20) DEFAULT 'internal',
    status VARCHAR(20) DEFAULT 'active',
    created_by VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'::jsonb,
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    ) STORED
);

-- Thread members table
CREATE TABLE IF NOT EXISTS thread_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    user_email VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    added_by VARCHAR(255),
    added_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (thread_id, user_email)
);

-- Messages table with vector embedding support
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    author_type VARCHAR(20) NOT NULL DEFAULT 'human',
    author_id VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    content_type VARCHAR(20) DEFAULT 'markdown',
    parent_message_id UUID REFERENCES messages(id),
    privacy VARCHAR(20) DEFAULT 'shared',
    visible_to VARCHAR(255)[],
    created_at TIMESTAMPTZ DEFAULT NOW(),
    edited_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'::jsonb,
    embedding VECTOR(1536)
);

-- Agent runs table
CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    agent_name VARCHAR(100) NOT NULL,
    trigger_type VARCHAR(50) NOT NULL DEFAULT 'manual',
    triggered_by VARCHAR(255),
    input_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb,
    output_summary JSONB,
    output_message_ids UUID[],
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    error_message TEXT,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    tokens_used INTEGER,
    cost_estimate NUMERIC(10,4),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Artifacts table (for files, code snippets, etc.)
CREATE TABLE IF NOT EXISTS artifacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    agent_run_id UUID REFERENCES agent_runs(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    artifact_type VARCHAR(50) NOT NULL,
    content TEXT,
    file_path VARCHAR(500),
    file_size INTEGER,
    mime_type VARCHAR(100),
    created_by VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Users table (for caching user info)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    avatar_url VARCHAR(500),
    is_active BOOLEAN DEFAULT true,
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Audit logs table (for compliance and debugging)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    action VARCHAR(100) NOT NULL,
    level VARCHAR(20) NOT NULL DEFAULT 'info',
    actor_email VARCHAR(255) NOT NULL,
    actor_ip VARCHAR(45),
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(255),
    thread_id UUID,
    details JSONB DEFAULT '{}'::jsonb,
    outcome VARCHAR(20) NOT NULL DEFAULT 'success',
    duration_ms INTEGER,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_threads_search ON threads USING GIN (search_vector);
CREATE INDEX IF NOT EXISTS idx_threads_created_by ON threads (created_by);
CREATE INDEX IF NOT EXISTS idx_threads_status ON threads (status) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_threads_created_at ON threads (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_thread_members_thread ON thread_members (thread_id);
CREATE INDEX IF NOT EXISTS idx_thread_members_user ON thread_members (user_email);

CREATE INDEX IF NOT EXISTS idx_messages_thread ON messages (thread_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_author ON messages (author_id);
CREATE INDEX IF NOT EXISTS idx_messages_parent ON messages (parent_message_id) WHERE parent_message_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_messages_embedding ON messages USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_agent_runs_thread ON agent_runs (thread_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_runs_status ON agent_runs (status);

CREATE INDEX IF NOT EXISTS idx_artifacts_thread ON artifacts (thread_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_message ON artifacts (message_id) WHERE message_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs (timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON audit_logs (actor_email, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs (action, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_thread ON audit_logs (thread_id, timestamp DESC) WHERE thread_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource ON audit_logs (resource_type, resource_id);

-- Function for semantic search
CREATE OR REPLACE FUNCTION search_thread_messages(
    p_thread_id UUID,
    p_query_embedding VECTOR(1536),
    p_limit INT DEFAULT 10
)
RETURNS TABLE (
    message_id UUID,
    content TEXT,
    author_id VARCHAR,
    author_type VARCHAR,
    created_at TIMESTAMPTZ,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        m.id,
        m.content,
        m.author_id,
        m.author_type,
        m.created_at,
        1 - (m.embedding <=> p_query_embedding) AS similarity
    FROM messages m
    WHERE m.thread_id = p_thread_id
      AND m.deleted_at IS NULL
      AND m.embedding IS NOT NULL
    ORDER BY m.embedding <=> p_query_embedding
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- Function to update thread's updated_at timestamp
CREATE OR REPLACE FUNCTION update_thread_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE threads SET updated_at = NOW() WHERE id = NEW.thread_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update thread timestamp on new message
DROP TRIGGER IF EXISTS trigger_update_thread_on_message ON messages;
CREATE TRIGGER trigger_update_thread_on_message
    AFTER INSERT ON messages
    FOR EACH ROW
    EXECUTE FUNCTION update_thread_timestamp();

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;

-- Insert sample data for testing
INSERT INTO users (email, name) VALUES
    ('admin@serigor.com', 'System Admin'),
    ('lakshya@serigor.com', 'Lakshya Singh')
ON CONFLICT (email) DO NOTHING;

COMMIT;
