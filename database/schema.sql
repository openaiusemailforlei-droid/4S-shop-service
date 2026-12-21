CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS iam;
CREATE SCHEMA IF NOT EXISTS registry;
CREATE SCHEMA IF NOT EXISTS agent;
CREATE SCHEMA IF NOT EXISTS knowledge;
CREATE SCHEMA IF NOT EXISTS workflow;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS registry.skill_definition (
    skill_id UUID PRIMARY KEY,
    skill_key VARCHAR(160) NOT NULL UNIQUE,
    domain VARCHAR(80) NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'DRAFT',
    current_version INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_skill_status CHECK (status IN ('DRAFT','TESTING','PUBLISHED','DISABLED','DEPRECATED'))
);

CREATE TABLE IF NOT EXISTS registry.skill_version (
    skill_version_id UUID PRIMARY KEY,
    skill_id UUID NOT NULL REFERENCES registry.skill_definition(skill_id),
    version INTEGER NOT NULL,
    definition_uri TEXT NOT NULL,
    input_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
    output_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (skill_id, version)
);

CREATE TABLE IF NOT EXISTS registry.mcp_server (
    server_id UUID PRIMARY KEY,
    server_key VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    endpoint TEXT,
    transport VARCHAR(30) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'DISABLED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS registry.tool_definition (
    tool_id UUID PRIMARY KEY,
    server_id UUID NOT NULL REFERENCES registry.mcp_server(server_id),
    tool_key VARCHAR(160) NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    input_schema JSONB NOT NULL,
    output_schema JSONB,
    risk_level VARCHAR(8) NOT NULL DEFAULT 'R0',
    side_effect BOOLEAN NOT NULL DEFAULT false,
    status VARCHAR(24) NOT NULL DEFAULT 'DRAFT',
    UNIQUE (server_id, tool_key)
);

CREATE TABLE IF NOT EXISTS registry.skill_tool_mapping (
    skill_id UUID NOT NULL REFERENCES registry.skill_definition(skill_id),
    tool_id UUID NOT NULL REFERENCES registry.tool_definition(tool_id),
    required BOOLEAN NOT NULL DEFAULT true,
    PRIMARY KEY (skill_id, tool_id)
);

CREATE TABLE IF NOT EXISTS agent.agent_session (
    session_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    dealership_id UUID NOT NULL,
    user_id UUID NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_skill_domain_status
    ON registry.skill_definition(domain, status);
CREATE INDEX IF NOT EXISTS ix_tool_server_status
    ON registry.tool_definition(server_id, status);
