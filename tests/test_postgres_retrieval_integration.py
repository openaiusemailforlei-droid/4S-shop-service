from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.knowledge.service import KnowledgeService
from app.skills.retriever import SkillRetriever


DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="TEST_DATABASE_URL is required for PostgreSQL/pgvector integration tests",
)

TENANT_A = "11111111-1111-4111-8111-111111111111"
TENANT_B = "22222222-2222-4222-8222-222222222222"


@pytest.fixture
async def db_session():
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    async with engine.begin() as connection:
        await connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        await connection.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS registry")
        await connection.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS knowledge")
        await connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS registry.skill_definition (
                skill_id uuid PRIMARY KEY,
                skill_key text NOT NULL UNIQUE,
                domain text NOT NULL,
                name text NOT NULL,
                description text NOT NULL,
                keywords text[] NOT NULL DEFAULT '{}',
                required_permissions text[] NOT NULL DEFAULT '{}',
                risk_level text NOT NULL DEFAULT 'R0',
                current_version integer,
                status text NOT NULL DEFAULT 'PUBLISHED',
                embedding vector(1536)
            )
            """
        )
        await connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS knowledge.document (
                document_id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL,
                domain text NOT NULL,
                title text NOT NULL,
                status text NOT NULL DEFAULT 'ACTIVE',
                source_name text,
                source_type text NOT NULL DEFAULT 'LEGACY',
                authority text,
                owner text,
                source_uri text,
                trust_level text NOT NULL DEFAULT 'UNVERIFIED',
                verified_at timestamptz,
                valid_from timestamptz,
                valid_to timestamptz,
                version_no integer NOT NULL DEFAULT 1,
                lifecycle_status text NOT NULL DEFAULT 'PUBLISHED',
                supersedes_document_id uuid
            )
            """
        )
        await connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS knowledge.document_lifecycle_history (
                history_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id uuid NOT NULL,
                document_id uuid NOT NULL REFERENCES knowledge.document(document_id)
                    ON DELETE CASCADE,
                from_status text,
                to_status text NOT NULL,
                changed_by text,
                changed_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )
        await connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS knowledge.document_chunk (
                chunk_id uuid PRIMARY KEY,
                document_id uuid NOT NULL REFERENCES knowledge.document(document_id)
                    ON DELETE CASCADE,
                tenant_id uuid NOT NULL,
                domain text NOT NULL,
                chunk_index integer NOT NULL,
                content text NOT NULL,
                embedding vector(1536),
                created_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )
        await connection.exec_driver_sql("TRUNCATE registry.skill_definition CASCADE")
        await connection.exec_driver_sql("TRUNCATE knowledge.document_lifecycle_history CASCADE")
        await connection.exec_driver_sql("TRUNCATE knowledge.document_chunk CASCADE")
        await connection.exec_driver_sql("TRUNCATE knowledge.document CASCADE")
        await connection.exec_driver_sql(
            """
            INSERT INTO registry.skill_definition(
                skill_id, skill_key, domain, name, description, keywords,
                required_permissions, risk_level, current_version, status
            ) VALUES
              ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
               'aftersales.brake_inspection', 'aftersales', 'Brake inspection',
               'Inspect brake pads and discs', ARRAY['brake','inspection'],
               ARRAY['aftersales.read'], 'R0', 1, 'PUBLISHED'),
              ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
               'sales.vehicle_search', 'sales', 'Vehicle search',
               'Search available vehicles', ARRAY['vehicle','inventory'],
               ARRAY['sales.read'], 'R0', 1, 'PUBLISHED'),
              ('cccccccc-cccc-4ccc-8ccc-cccccccccccc',
               'aftersales.private_skill', 'aftersales', 'Private brake workflow',
               'Restricted brake workflow', ARRAY['brake'],
               ARRAY['aftersales.admin'], 'R1', 1, 'PUBLISHED')
            """
        )
        await connection.exec_driver_sql(
            """
            INSERT INTO knowledge.document(document_id, tenant_id, domain, title, status, content_hash)
            VALUES
              ('dddddddd-dddd-4ddd-8ddd-dddddddddddd',
               '11111111-1111-4111-8111-111111111111',
               'aftersales', 'Brake service manual', 'ACTIVE', md5('Brake service manual')),
              ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
               '22222222-2222-4222-8222-222222222222',
               'aftersales', 'Other tenant brake manual', 'ACTIVE', md5('Other tenant brake manual')),
              ('ffffffff-ffff-4fff-8fff-ffffffffffff',
               '11111111-1111-4111-8111-111111111111',
               'sales', 'Vehicle sales guide', 'ACTIVE', md5('Vehicle sales guide')),
              ('abababab-abab-4aba-8aba-abababababab',
               '11111111-1111-4111-8111-111111111111',
               'aftersales', 'Unapproved brake draft', 'ACTIVE', md5('Unapproved brake draft'))
            """
        )
        await connection.exec_driver_sql(
            """
            UPDATE knowledge.document
            SET lifecycle_status='REVIEW'
            WHERE document_id='abababab-abab-4aba-8aba-abababababab'
            """
        )
        await connection.exec_driver_sql(
            """
            INSERT INTO knowledge.document_chunk(
                chunk_id, document_id, tenant_id, domain, chunk_index, content
            ) VALUES
              ('12121212-1212-4212-8212-121212121212',
               'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
               '11111111-1111-4111-8111-111111111111',
               'aftersales', 0, 'Brake inspection checks pad thickness and disc wear.'),
              ('23232323-2323-4232-8232-232323232323',
               'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
               '22222222-2222-4222-8222-222222222222',
               'aftersales', 0, 'Brake inspection information for another tenant.'),
              ('34343434-3434-4343-8343-343434343434',
               'ffffffff-ffff-4fff-8fff-ffffffffffff',
               '11111111-1111-4111-8111-111111111111',
               'sales', 0, 'Vehicle sales and customer quotation information.'),
              ('45454545-4545-4545-8545-454545454545',
               'abababab-abab-4aba-8aba-abababababab',
               '11111111-1111-4111-8111-111111111111',
               'aftersales', 0, 'Brake inspection draft content must not be retrieved.')
            """
        )

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_postgres_hybrid_retrieval_enforces_tenant_domain_and_permissions(db_session):
    knowledge = KnowledgeService(db_session)
    knowledge_results = await knowledge.search(
        tenant_id=TENANT_A,
        query="brake inspection",
        domain="aftersales",
        limit=10,
    )
    assert [item["chunk_id"] for item in knowledge_results] == [
        "12121212-1212-4212-8212-121212121212"
    ]
    assert knowledge_results[0]["title"] == "Brake service manual"
    assert knowledge_results[0]["trust_level"] == "UNVERIFIED"
    assert knowledge_results[0]["lifecycle_status"] == "PUBLISHED"

    skills = SkillRetriever(db_session)
    skill_results = await skills.search(
        query="brake inspection",
        domain="aftersales",
        permissions={"aftersales.read"},
        limit=10,
    )
    assert [item["skill_key"] for item in skill_results] == [
        "aftersales.brake_inspection"
    ]
    assert all(item["domain"] == "aftersales" for item in skill_results)


@pytest.mark.asyncio
async def test_publishing_new_source_version_expires_previous_and_audits(db_session):
    await db_session.execute(
        text(
            """
            INSERT INTO knowledge.document(
                document_id, tenant_id, domain, title, status, source_uri, content_hash,
                version_no, lifecycle_status
            ) VALUES
              ('abababab-abab-4aba-8aba-abababababac',
               CAST(:tenant AS uuid), 'aftersales', 'Brake manual v1', 'ACTIVE',
               'https://docs.example/brake-manual', md5('Brake manual v1'), 1, 'PUBLISHED'),
              ('abababab-abab-4aba-8aba-abababababad',
               CAST(:tenant AS uuid), 'aftersales', 'Brake manual v2', 'ACTIVE',
               'https://docs.example/brake-manual', md5('Brake manual v2'), 2, 'REVIEW')
            """
        ),
        {"tenant": TENANT_A},
    )
    await db_session.commit()

    service = KnowledgeService(db_session)
    updated = await service.publish_document(
        TENANT_A,
        "abababab-abab-4aba-8aba-abababababad",
        "PUBLISHED",
        changed_by="integration-test",
    )
    assert updated is True

    states = (
        await db_session.execute(
            __import__("sqlalchemy").text(
                """
                SELECT title, lifecycle_status
                FROM knowledge.document
                WHERE tenant_id=CAST(:tenant AS uuid)
                  AND source_uri='https://docs.example/brake-manual'
                ORDER BY version_no
                """
            ),
            {"tenant": TENANT_A},
        )
    ).all()
    assert [(row[0], row[1]) for row in states] == [
        ("Brake manual v1", "EXPIRED"),
        ("Brake manual v2", "PUBLISHED"),
    ]

    history = (
        await db_session.execute(
            __import__("sqlalchemy").text(
                """
                SELECT from_status, to_status, changed_by
                FROM knowledge.document_lifecycle_history
                WHERE tenant_id=CAST(:tenant AS uuid)
                ORDER BY changed_at, history_id
                """
            ),
            {"tenant": TENANT_A},
        )
    ).all()
    assert ("PUBLISHED", "EXPIRED", "integration-test") in [
        (row[0], row[1], row[2]) for row in history
    ]
    assert ("REVIEW", "PUBLISHED", "integration-test") in [
        (row[0], row[1], row[2]) for row in history
    ]


@pytest.mark.asyncio
async def test_ingestion_rejects_cross_tenant_superseded_document(db_session):
    service = KnowledgeService(db_session)
    with pytest.raises(ValueError, match="same tenant, domain and source_uri"):
        await service.ingest_text(
            tenant_id=TENANT_A,
            domain="aftersales",
            title="Invalid cross-tenant successor",
            content="A new service manual version with distinct content.",
            source_uri="https://docs.example/other-tenant-manual",
            version_no=2,
            supersedes_document_id="eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
        )
