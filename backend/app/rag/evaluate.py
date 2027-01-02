import asyncio

from app.rag.evaluation import (
    evaluate_case,
    aggregate_metrics
)
from app.rag.evaluation_cases import EVALUATION_CASES
from app.rag.retriever import DocumentationRetriever


SOURCE_K = 5
CHUNK_CANDIDATES = 146


async def run_evaluation():
    retriever = DocumentationRetriever()
    scores = []

    print("\n========== PyTraceAI RAG EVALUATION ==========\n")

    for case in EVALUATION_CASES:
        print(f"\n--- {case['name']} ---")

        results = await retriever.retrieve(
            case["query"],
            top_k=CHUNK_CANDIDATES
        )

        score = evaluate_case(
            results,
            case["relevant_sources"],
            k=SOURCE_K
        )

        scores.append(score)

        for rank, source in enumerate(
            score["retrieved_sources"], 1
        ):
            relevant = (
                source["source_url"] in case["relevant_sources"]
            )

            print(
                f"{rank}. {source['source_title']} "
                f"| distance={source['distance']:.4f} "
                f"| relevant={relevant}"
            )

        print(
            f"Precision@5: {score['precision_at_k']:.3f}"
        )
        print(
            f"Recall@5: {score['recall_at_k']:.3f}"
        )
        print(
            f"Hit@5: {score['hit_at_k']}"
        )
        print(
            f"Reciprocal Rank: {score['reciprocal_rank']:.3f}"
        )

    metrics = aggregate_metrics(scores)

    print("\n========== AGGREGATE RESULTS ==========")

    for name, value in metrics.items():
        print(f"{name}: {value:.4f}")

    print(f"\nQueries evaluated: {len(scores)}")


if __name__ == "__main__":
    asyncio.run(run_evaluation())