from app.knowledge.conflicts import detect_knowledge_conflicts, extract_business_facts


def test_extract_business_facts_normalizes_chinese_and_english_durations():
    assert extract_business_facts("整车质保期限为 3 年") == {
        "warranty_duration_months": 36.0
    }
    assert extract_business_facts("The warranty period is 36 months") == {
        "warranty_duration_months": 36.0
    }


def test_detect_knowledge_conflicts_reports_disagreeing_active_sources():
    items = [
        {
            "title": "Warranty policy v1",
            "document_id": "doc-1",
            "chunk_id": "chunk-1",
            "content": "整车质保期限为 3 年。",
            "source_uri": "policy://warranty/v1",
            "version_no": 1,
            "trust_level": "VERIFIED",
        },
        {
            "title": "Warranty policy v2",
            "document_id": "doc-2",
            "chunk_id": "chunk-2",
            "content": "整车质保期限为 5 年。",
            "source_uri": "policy://warranty/v2",
            "version_no": 2,
            "trust_level": "AUTHORITATIVE",
        },
    ]
    conflicts = detect_knowledge_conflicts(items)
    assert len(conflicts) == 1
    assert conflicts[0]["fact"] == "warranty_duration_months"
    assert {entry["value"] for entry in conflicts[0]["evidence"]} == {36.0, 60.0}


def test_detect_knowledge_conflicts_ignores_same_value_or_same_document_chunks():
    same_value = [
        {"document_id": "doc-1", "content": "质保期限为 3 年"},
        {"document_id": "doc-2", "content": "warranty period is 36 months"},
    ]
    same_document = [
        {"document_id": "doc-1", "content": "质保期限为 3 年"},
        {"document_id": "doc-1", "content": "质保期限为 5 年"},
    ]
    assert detect_knowledge_conflicts(same_value) == []
    assert detect_knowledge_conflicts(same_document) == []
