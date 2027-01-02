import pytest

from app.rag.evaluation import (
    rank_unique_sources,
    evaluate_case,
    aggregate_metrics
)


def make_result(url):
    return {
        "source_url": url,
        "source_title": url.split("/")[-1],
        "distance": 0.2
    }


def test_duplicate_sources_are_removed():
    results = [
        make_result("source-a"),
        make_result("source-b"),
        make_result("source-a"),
        make_result("source-c")
    ]

    ranked = rank_unique_sources(results, 5)

    assert len(ranked) == 3
    assert [item["source_url"] for item in ranked] == [
        "source-a",
        "source-b",
        "source-c"
    ]


def test_evaluate_retrieval_metrics():
    results = [
        make_result("source-a"),
        make_result("source-b"),
        make_result("source-b"),
        make_result("source-c"),
        make_result("source-d")
    ]

    score = evaluate_case(
        results,
        relevant_sources=["source-b", "source-d"],
        k=3
    )

    assert score["precision_at_k"] == pytest.approx(1 / 3)
    assert score["recall_at_k"] == pytest.approx(0.5)
    assert score["hit_at_k"] == 1
    assert score["reciprocal_rank"] == pytest.approx(0.5)


def test_no_relevant_source():
    results = [
        make_result("source-a"),
        make_result("source-b")
    ]

    score = evaluate_case(
        results,
        relevant_sources=["source-c"],
        k=3
    )

    assert score["precision_at_k"] == 0
    assert score["recall_at_k"] == 0
    assert score["hit_at_k"] == 0
    assert score["reciprocal_rank"] == 0


def test_aggregate_metrics():
    scores = [
        {
            "precision_at_k": 0.5,
            "recall_at_k": 1.0,
            "hit_at_k": 1,
            "reciprocal_rank": 1.0
        },
        {
            "precision_at_k": 0.0,
            "recall_at_k": 0.0,
            "hit_at_k": 0,
            "reciprocal_rank": 0.0
        }
    ]

    metrics = aggregate_metrics(scores)

    assert metrics["precision_at_k"] == 0.25
    assert metrics["recall_at_k"] == 0.5
    assert metrics["hit_at_k"] == 0.5
    assert metrics["reciprocal_rank"] == 0.5


def test_invalid_k_rejected():
    with pytest.raises(ValueError):
        evaluate_case([], ["source-a"], k=0)


def test_empty_relevant_sources_rejected():
    with pytest.raises(ValueError):
        evaluate_case([], [], k=5)