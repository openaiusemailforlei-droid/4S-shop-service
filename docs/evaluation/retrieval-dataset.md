# Retrieval evaluation dataset protocol

This directory defines the annotation contract for retrieval evaluation. The repository does not contain a production-labelled 4S dataset yet. Do not interpret example/template rows as measured relevance or accuracy.

## Dataset format

Store one JSON object per line (JSONL):

```json
{
  "case_id": "aftersales-brake-001",
  "domain": "aftersales",
  "query": "How do I inspect brake pad wear?",
  "relevant_ids": ["<knowledge-chunk-id>"],
  "notes": "Labelled by an aftersales subject-matter expert"
}
```

- `case_id`: stable unique identifier.
- `domain`: one business domain, such as vehicle_sales, aftersales, customer, parts, finance, or operations.
- `query`: realistic user question, including business vocabulary and common paraphrases.
- `relevant_ids`: one or more chunk IDs or Skill keys judged relevant to answering the query. Empty gold sets are invalid.
- `notes`: optional annotation rationale; do not put personal customer data here.

## Annotation rules

1. Have at least two domain reviewers label a sample independently for high-risk areas such as repair safety, warranty, finance and refund policy.
2. Mark a result relevant only when it materially supports the requested answer or task step. Topical similarity alone is insufficient.
3. Include hard negatives: similar vehicle models, outdated policy versions, other domains, and content from another tenant.
4. Split train/tuning and holdout queries by intent or source document, not by randomly duplicating paraphrases across splits.
5. Record corpus snapshot, embedding model, reranker model, retrieval configuration and evaluation date with each report.
6. Report metrics separately by domain and risk category; never hide a critical-domain regression behind a global average.

## Metrics

Use `app.retrieval.evaluation.evaluate_dataset` to calculate macro-averaged Recall@K, MRR@K and NDCG@K from retrieved IDs and expert-labelled relevant IDs. The current implementation uses binary relevance. Graded relevance can be added when the annotation workflow supports consistent multi-level labels.

## PostgreSQL integration coverage

The CI pipeline runs the real KnowledgeService and SkillRetriever SQL against PostgreSQL 16 with pgvector. The integration test verifies domain and tenant filtering for knowledge chunks and domain plus permission filtering for Skills. It is a database contract test, not a retrieval-quality benchmark; benchmark metrics require a separately curated labelled corpus.
