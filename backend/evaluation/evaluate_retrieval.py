
import json
import math
from pathlib import Path

from app.services.retrieval import (
    retrieve_similar_chunks,
    retrieve_bm25_chunks,
    retrieve_keyword_chunks,
    retrieve_semantic_bm25_hybrid_chunks,
    retrieve_semantic_fts_hybrid_chunks,
    convert_to_parent_chunks,
)

from app.services.embedding import generate_query_embedding


DATASET_PATH = Path(__file__).parent / "golden_dataset_v1.json"

TOP_K = 3
CANDIDATE_K = 10


def load_golden_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


# -----------------------------
# Precision and Recall Metrics
# -----------------------------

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


def recall_ceiling_at_k(relevant_ids, k):
    total_relevant = len(relevant_ids)

    if total_relevant == 0:
        return 0.0

    return min(k, total_relevant) / total_relevant


def normalized_recall_at_k(recall, ceiling):
    if ceiling == 0:
        return 0.0

    return recall / ceiling


# -----------------------------
# NDCG Metrics
# -----------------------------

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

    ideal_relevance = {
        str(i): grade
        for i, grade in enumerate(ideal_grades)
    }

    ideal_ids = [
        str(i) for i in range(len(ideal_grades))
    ]

    ideal_dcg = dcg_at_k(
        ideal_ids,
        ideal_relevance,
        k
    )

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


# -----------------------------
# Retrieval Evaluation
# -----------------------------

def evaluate_method(dataset, method):
    results = []

    for question in dataset["questions"]:
        query = question["query"]
        relevance = question["relevance"]

        # Generate query embedding for semantic-based methods
        query_embedding = None

        if method in (
            "semantic",
            "semantic_bm25_hybrid",
            "semantic_fts_hybrid",
        ):
            query_embedding = generate_query_embedding(query)

        # Retrieve up to 10 parent chunks
        retrieved_ids = run_retriever(
            query,
            method,
            query_embedding=query_embedding,
        )

        # Parent chunk IDs with positive relevance grades
        relevant_ids = [
            int(chunk_id)
            for chunk_id, score in relevance.items()
            if score > 0
        ]

        # Existing metrics at K=3
        precision = precision_at_k(
            retrieved_ids,
            relevant_ids,
            TOP_K
        )

        recall = recall_at_k(
            retrieved_ids,
            relevant_ids,
            TOP_K
        )

        ndcg = ndcg_at_k(
            retrieved_ids,
            relevance,
            TOP_K
        )

        # New recall metrics
        recall_ceiling = recall_ceiling_at_k(
            relevant_ids,
            TOP_K
        )

        normalized_recall = normalized_recall_at_k(
            recall,
            recall_ceiling
        )

        recall_10 = recall_at_k(
            retrieved_ids,
            relevant_ids,
            CANDIDATE_K
        )

        print(
            f"{question['id']} | "
            f"Retrieved: {retrieved_ids} | "
            f"Relevant: {relevant_ids} | "
            f"P@3: {precision:.2f} | "
            f"R@3: {recall:.2f} | "
            f"Recall Ceiling@3: {recall_ceiling:.2f} | "
            f"Normalized R@3: {normalized_recall:.2f} | "
            f"R@10: {recall_10:.2f} | "
            f"NDCG@3: {ndcg:.2f}"
        )

        results.append({
            "question_id": question["id"],
            "retrieved_ids": retrieved_ids,
            "precision": precision,
            "recall": recall,
            "recall_ceiling": recall_ceiling,
            "normalized_recall": normalized_recall,
            "recall_10": recall_10,
            "ndcg": ndcg,
        })

    return results


# -----------------------------
# Retrieval Methods
# -----------------------------

def run_retriever(query, method, query_embedding=None):

    if method == "semantic":
        results = retrieve_similar_chunks(
            query,
            top_k=CANDIDATE_K,
            query_embedding=query_embedding,
        )

        results = convert_to_parent_chunks(results)

    elif method == "bm25":
        results = retrieve_bm25_chunks(
            query,
            top_k=CANDIDATE_K,
        )

        results = convert_to_parent_chunks(results)

    elif method == "semantic_bm25_hybrid":
        results = retrieve_semantic_bm25_hybrid_chunks(
            query,
            top_k=CANDIDATE_K,
            candidate_k=CANDIDATE_K,
            query_embedding=query_embedding,
        )

    elif method == "semantic_fts_hybrid":
        results = retrieve_semantic_fts_hybrid_chunks(
            query,
            top_k=CANDIDATE_K,
            candidate_k=CANDIDATE_K,
            query_embedding=query_embedding,
        )

    elif method == "postgresql_fts":
        results = retrieve_keyword_chunks(
            query,
            top_k=CANDIDATE_K,
        )

        results = convert_to_parent_chunks(results)

    else:
        raise ValueError(
            f"Unknown retrieval method: {method}"
        )

    return [
        result[0].id
        for result in results
    ]


# -----------------------------
# Main
# -----------------------------

if __name__ == "__main__":

    dataset = load_golden_dataset()

    print("Dataset file:", DATASET_PATH.resolve())
    print("Q1 relevance:", dataset["questions"][0]["relevance"])

    methods = [
        "semantic",
        "bm25",
        "postgresql_fts",
        "semantic_bm25_hybrid",
        "semantic_fts_hybrid",
    ]

    for method in methods:

        results = evaluate_method(dataset, method)

        avg_precision = sum(
            result["precision"] for result in results
        ) / len(results)

        avg_recall = sum(
            result["recall"] for result in results
        ) / len(results)

        avg_recall_ceiling = sum(
            result["recall_ceiling"] for result in results
        ) / len(results)

        avg_normalized_recall = sum(
            result["normalized_recall"] for result in results
        ) / len(results)

        avg_recall_10 = sum(
            result["recall_10"] for result in results
        ) / len(results)

        avg_ndcg = sum(
            result["ndcg"] for result in results
        ) / len(results)

        print(f"\n--- {method.upper()} RETRIEVAL ---")

        print(f"Average Precision@{TOP_K}: {avg_precision:.4f}")
        print(f"Average Recall@{TOP_K}: {avg_recall:.4f}")
        print(f"Average Recall Ceiling@{TOP_K}: {avg_recall_ceiling:.4f}")
        print(f"Average Normalized Recall@{TOP_K}: {avg_normalized_recall:.4f}")
        print(f"Average Recall@{CANDIDATE_K}: {avg_recall_10:.4f}")
        print(f"Average NDCG@{TOP_K}: {avg_ndcg:.4f}")
