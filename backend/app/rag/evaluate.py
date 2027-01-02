import asyncio

from app.rag.evaluation import (
    evaluate_case,
    aggregate_metrics
)
from app.rag.config import RAG_DEFAULT_TOP_K
from app.rag.evaluation_cases import BASELINE_COUNT, EVALUATION_CASES
from app.rag.retriever import DocumentationRetriever


def print_metrics(title, scores):
    print(f"\n========== {title} ({len(scores)} queries) ==========")

    for name, value in aggregate_metrics(scores).items():
        print(f"{name.replace('_at_k', f'@{RAG_DEFAULT_TOP_K}')}: {value:.4f}")


async def run_evaluation():
    retriever = DocumentationRetriever()
    scores = []

    for case in EVALUATION_CASES:
        print(f"\n--- {case['name']} ---")

        results = await retriever.retrieve(case["query"])

        score = evaluate_case(
            results,
            case["relevant_sources"],
            k=RAG_DEFAULT_TOP_K
        )
        scores.append(score)

        for rank, source in enumerate(score["retrieved_sources"], 1):
            relevant = source["source_url"] in case["relevant_sources"]

            print(
                f"{rank}. {source['source_title']} "
                f"| distance={source['distance']:.4f} "
                f"| relevant={relevant}"
            )

    print_metrics("ORIGINAL CASES", scores[:BASELINE_COUNT])
    print_metrics("ALL CASES", scores)


if __name__ == "__main__":
    asyncio.run(run_evaluation())
