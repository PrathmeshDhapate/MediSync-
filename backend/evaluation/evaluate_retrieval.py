
import json
from pathlib import Path

from app.services.retrieval import (
    retrieve_similar_chunks,
    retrieve_keyword_chunks,
    retrieve_hybrid_chunks,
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
    retrieved_top_k = retrieved_ids[:k]

    relevant_retrieved = sum(
        1 for chunk_id in retrieved_top_k
        if chunk_id in relevant_ids
    )

    return relevant_retrieved / len(relevant_ids)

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

        print(
            f"{question['id']} | "
            f"Retrieved: {retrieved_ids} | "
            f"Relevant: {relevant_ids} | "
            f"P@3: {precision:.2f} | "
            f"R@3: {recall:.2f}"
        )

        results.append({
            "question_id": question["id"],
            "retrieved_ids": retrieved_ids,
            "precision": precision,
            "recall": recall,
        })

    return results

def run_retriever(query, method):
    if method == "semantic":
        results = retrieve_similar_chunks(query, top_k=TOP_K)

    elif method == "keyword":
        results = retrieve_keyword_chunks(query, top_k=TOP_K)

    elif method == "hybrid":
        results = retrieve_hybrid_chunks(query, top_k=TOP_K)

    else:
        raise ValueError(f"Unknown retrieval method: {method}")

    return [result[0].id for result in results]

if __name__ == "__main__":
    dataset = load_golden_dataset()

    methods = ["semantic", "keyword", "hybrid"]

    for method in methods:
        results = evaluate_method(dataset, method)

        avg_precision = sum(
            result["precision"] for result in results
        ) / len(results)

        avg_recall = sum(
            result["recall"] for result in results
        ) / len(results)

        print(f"\n--- {method.upper()} RETRIEVAL ---")
        print(f"Average Precision@{TOP_K}: {avg_precision:.4f}")
        print(f"Average Recall@{TOP_K}: {avg_recall:.4f}")
