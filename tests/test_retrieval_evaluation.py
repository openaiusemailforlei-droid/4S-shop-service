import pytest

from app.retrieval.evaluation import evaluate_dataset, evaluate_query


def test_recall_mrr_and_ndcg_are_calculated():
    result = evaluate_query(
        ["irrelevant", "relevant-b", "relevant-a"],
        {"relevant-a", "relevant-b"},
        (1, 3),
    )
    assert result["recall_at_1"] == 0.0
    assert result["recall_at_3"] == 1.0
    assert result["mrr_at_3"] == 0.5
    assert 0.0 < result["ndcg_at_3"] < 1.0


def test_duplicate_retrieval_ids_do_not_inflate_metrics():
    result = evaluate_query(["a", "a", "b"], {"a", "b"}, (2,))
    assert result["recall_at_2"] == 1.0
    assert result["mrr_at_2"] == 1.0


def test_dataset_returns_macro_averages():
    result = evaluate_dataset(
        [
            {"retrieved_ids": ["a"], "relevant_ids": ["a"]},
            {"retrieved_ids": ["x"], "relevant_ids": ["b"]},
        ],
        (1,),
    )
    assert result["query_count"] == 2
    assert result["metrics"]["recall_at_1"] == 0.5
    assert len(result["per_query"]) == 2


def test_evaluation_rejects_empty_gold_set_and_invalid_k():
    with pytest.raises(ValueError, match="at least one relevant"):
        evaluate_query(["a"], [], (1,))
    with pytest.raises(ValueError, match="positive"):
        evaluate_query(["a"], ["a"], (0,))
