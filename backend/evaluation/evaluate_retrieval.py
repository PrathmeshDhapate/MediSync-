
import json
import math
from pathlib import Path

from app.services.retrieval import (
    retrieve_similar_chunks,
    retrieve_keyword_chunks,
    retrieve_hybrid_chunks,
    retrieve_bm25_chunks,
    retrieve_semantic_bm25_hybrid_chunks
)

DATASET_PATH = Path(__file__).parent / "golden_dataset_v1.json"
TOP_K = 3


def load_golden_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def precision_at_k(retrieved_ids, relevant_ids, k):
    retrieved_top_k = retrieved_ids[:k]

    relevant_retrieved = sum(
        1 for chunk_id in retrieved_top_k
        if chunk_id in relevant_ids
    )

    return relevant_retrieved / k


def recall_at_k(retrieved_ids, relevant_ids, k):
    if not relevant_ids:
        return 0.0

    retrieved_top_k = retrieved_ids[:k]

    relevant_retrieved = sum(
        1 for chunk_id in retrieved_top_k
        if chunk_id in relevant_ids
    )

    return relevant_retrieved / len(relevant_ids)


def dcg_at_k(retrieved_ids, relevance, k):
    score = 0.0

    for rank, chunk_id in enumerate(retrieved_ids[:k], start=1):
        grade = relevance.get(str(chunk_id), 0)
        gain = (2 ** grade) - 1
        discount = math.log2(rank + 1)

        score += gain / discount

    return score


def ndcg_at_k(retrieved_ids, relevance, k):
    actual_dcg = dcg_at_k(retrieved_ids, relevance, k)

    ideal_grades = sorted(
        relevance.values(),
        reverse=True
    )[:k]

    ideal_ids = [str(i) for i in range(len(ideal_grades))]

    ideal_relevance = {
        str(i): grade
        for i, grade in enumerate(ideal_grades)
    }

    ideal_dcg = dcg_at_k(ideal_ids, ideal_relevance, k)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg

def evaluate_method(dataset, method):
    results = []

    for question in dataset["questions"]:
        query = question["query"]
        relevance = question["relevance"]

        retrieved_ids = run_retriever(query, method)

        relevant_ids = [
            int(chunk_id)
            for chunk_id, score in relevance.items()
            if score > 0
        ]

        precision = precision_at_k(retrieved_ids, relevant_ids, TOP_K)
        recall = recall_at_k(retrieved_ids, relevant_ids, TOP_K)
        ndcg = ndcg_at_k(
            retrieved_ids,
            relevance,
            TOP_K
        )

        print(
            f"{question['id']} | "
            f"Retrieved: {retrieved_ids} | "
            f"Relevant: {relevant_ids} | "
            f"P@3: {precision:.2f} | "
            f"R@3: {recall:.2f}"
            f"NDCG@3: {ndcg:.2f} | "
        )

        results.append({
            "question_id": question["id"],
            "retrieved_ids": retrieved_ids,
            "precision": precision,
            "recall": recall,
            "ndcg": ndcg
        })

    return results

def run_retriever(query, method):
    if method == "semantic":
        results = retrieve_similar_chunks(query, top_k=TOP_K)

    elif method == "keyword":
        results = retrieve_keyword_chunks(query, top_k=TOP_K)

    elif method == "hybrid":
        results = retrieve_hybrid_chunks(query, top_k=TOP_K)

    elif method == "bm25":
        results = retrieve_bm25_chunks(query, top_k=TOP_K)

    elif method == "semantic_bm25_hybrid":
        results = retrieve_semantic_bm25_hybrid_chunks(
            query,
            top_k=TOP_K,
        )

    else:
        raise ValueError(f"Unknown retrieval method: {method}")

    return [result[0].id for result in results]

if __name__ == "__main__":
    dataset = load_golden_dataset()

    methods = [
        "semantic",
        "keyword",
        "bm25",
        "hybrid",
        "semantic_bm25_hybrid",
    ]

    for method in methods:
        results = evaluate_method(dataset, method)

        avg_precision = sum(
            result["precision"] for result in results
        ) / len(results)

        avg_recall = sum(
            result["recall"] for result in results
        ) / len(results)

        avg_ndcg = sum(
            result["ndcg"] for result in results
        ) / len(results)

        print(f"\n--- {method.upper()} RETRIEVAL ---")
        print(f"Average Precision@{TOP_K}: {avg_precision:.4f}")
        print(f"Average Recall@{TOP_K}: {avg_recall:.4f}")
        print(f"Average NDCG@{TOP_K}: {avg_ndcg:.4f}")
