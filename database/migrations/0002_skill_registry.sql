ALTER TABLE registry.skill_definition
    ADD COLUMN IF NOT EXISTS keywords TEXT[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS examples JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS required_permissions TEXT[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS risk_level VARCHAR(8) NOT NULL DEFAULT 'R0';

ALTER TABLE registry.skill_version
    ADD COLUMN IF NOT EXISTS definition_content TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS changelog TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS status VARCHAR(24) NOT NULL DEFAULT 'DRAFT',
    ADD COLUMN IF NOT EXISTS created_by UUID;

CREATE TABLE IF NOT EXISTS registry.skill_dependency (
    skill_id UUID NOT NULL REFERENCES registry.skill_definition(skill_id) ON DELETE CASCADE,
    depends_on_skill_id UUID NOT NULL REFERENCES registry.skill_definition(skill_id) ON DELETE RESTRICT,
    required BOOLEAN NOT NULL DEFAULT true,
    min_version INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (skill_id, depends_on_skill_id),
    CONSTRAINT ck_skill_dependency_not_self CHECK (skill_id <> depends_on_skill_id)
);

CREATE INDEX IF NOT EXISTS ix_skill_keywords ON registry.skill_definition USING GIN (keywords);
CREATE INDEX IF NOT EXISTS ix_skill_dependency_target ON registry.skill_dependency(depends_on_skill_id);
CREATE INDEX IF NOT EXISTS ix_skill_version_status ON registry.skill_version(skill_id, status, version DESC);

COMMENT ON TABLE registry.skill_definition IS 'Skill logical identity and searchable catalog metadata';
COMMENT ON TABLE registry.skill_version IS 'Immutable versioned Skill definition content and schemas';
COMMENT ON TABLE registry.skill_dependency IS 'Directed dependencies between Skills';
