def rank_unique_sources(results, k):
    seen = set()
    ranked = []

    for item in results:
        url = item.get("source_url")

        if not url or url in seen:
            continue

        seen.add(url)
        ranked.append(item)

        if len(ranked) == k:
            break

    return ranked


def evaluate_case(results, relevant_sources, k=5):
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer.")

    if not relevant_sources:
        raise ValueError("Relevant sources cannot be empty.")

    ranked = rank_unique_sources(results, k)

    retrieved = [
        item["source_url"] for item in ranked
    ]

    relevant = set(relevant_sources)

    hits = sum(
        1 for url in retrieved if url in relevant
    )

    ranks = [
        index + 1
        for index, url in enumerate(retrieved)
        if url in relevant
    ]

    reciprocal_rank = (
        1 / ranks[0] if ranks else 0.0
    )

    return {
        "precision_at_k": hits / k,
        "recall_at_k": hits / len(relevant),
        "hit_at_k": int(hits > 0),
        "reciprocal_rank": reciprocal_rank,
        "retrieved_sources": ranked
    }


def aggregate_metrics(scores):
    if not scores:
        raise ValueError("No evaluation scores provided.")

    count = len(scores)

    return {
        metric: sum(score[metric] for score in scores) / count
        for metric in (
            "precision_at_k",
            "recall_at_k",
            "hit_at_k",
            "reciprocal_rank"
        )
    }