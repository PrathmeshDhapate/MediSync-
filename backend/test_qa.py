import json

from app.services.qa import answer_question

from app.services.rag_graph.validation import (
    build_claim_evidence,
    validate_citations,
    validate_claims_batch,
)

from app.services.retrieval import (
    retrieve_semantic_fts_hybrid_chunks,
    retrieve_similar_chunks,
    retrieve_keyword_chunks,
    reciprocal_rank_fusion,
)

from app.database import SessionLocal
from app.models.paper_chunk import PaperChunk

def test_qa():
    question = "What is the role of TREM2 in Alzheimer's disease?"

    result = answer_question(question)

    print("\n========== FINAL RETRIEVED PARENT CHUNKS ==========")

    for chunk, title, rrf_score, semantic_distance in result.get("retrieved_chunks", []):
        print({
            "chunk_id": chunk.id,
            "parent_chunk_id": chunk.parent_chunk_id,
            "paper_id": chunk.paper_id,
            "paper_title": title,
            "rrf_score": round(rrf_score, 6),
            "semantic_distance": semantic_distance,
        })

    print("\nResearch Question:")
    print(question)

    print("\nGenerated Answer:")
    print(result["answer"])

    print("\nCitations:")
    for citation in result["citations"]:
        print(f"Citation ID: [{citation['citation_id']}]")
        print(f"Paper ID: {citation['paper_id']}")
        print(f"Chunk ID: {citation['chunk_id']}")
        print(f"Paper Title: {citation['paper_title']}")
        print("-" * 50)

    print("\nCitation Validation:")
    print(result["citation_validation"])

    paper_ids = {
    citation["paper_id"]
        for citation in result["citations"]
    }

    print("\nGlobal Retrieval Verification:")
    print(f"Retrieved paper IDs: {paper_ids}")
    print(f"Number of unique papers: {len(paper_ids)}")

    assert len(paper_ids) > 1, (
        "Global retrieval did not retrieve evidence "
        "from multiple papers."
    )

def test_claim_evidence_mapping():
    question = "What is the role of TREM2 in Alzheimer's disease?"

    result = answer_question(question)

    mapped_claims = build_claim_evidence(
        claims=result["claims"],
        retrieved_chunks=result["retrieved_chunks"],
    )

    print("\nCLAIM EVIDENCE MAPPING:")

    for item in mapped_claims:
        print(f"\nClaim {item['claim_id']}: {item['claim']}")

        for source in item["sources"]:
            print(
                source["citation_id"],
                source["paper_title"],
                f"Chunk ID: {source['chunk_id']}",
            )
            print("Evidence:", source["evidence"])

    assert len(mapped_claims) == len(result["claims"])

    for item in mapped_claims:
        assert len(item["sources"]) > 0, (
            f"Claim {item['claim_id']} has no mapped evidence."
        )

def test_claim_support():
    claims_with_evidence = [
        {
            "claim_id": 1,
            "claim": "TREM2 is not expressed on microglia.",
            "sources": [
                {
                    "citation_id": "[S1]",
                    "paper_id": 1,
                    "chunk_id": 1,
                    "paper_title": "TREM2 Research",
                    "evidence": """
                    TREM2 is a receptor expressed on microglia
                    and plays an important role in microglial function.
                    """,
                }
            ],
            "missing_citation_ids": [],
        }
    ]

    result = validate_claims_batch(claims_with_evidence)

    print("\nClaim-Level Validation:")
    print(result)

    assert len(result) > 0

def test_trem2_claim_validation():
    result = answer_question(
        "What is the role of TREM2 in Alzheimer's disease?"
    )

    print("Number of claims:", len(result["claims"]))
    print("\nGENERATED CLAIMS:")

    for i, claim in enumerate(result["claims"], start=1):
        print(f"{i}. {claim['claim']}")
        print("Citations:", claim["citation_ids"])

    print("\nBATCH VALIDATION:")
    print(json.dumps(result["claim_validation"], indent=2))

def test_structured_answer():
    question = "What is the role of TREM2 in Alzheimer's disease?"

    result = answer_question(question)

    print("\nGenerated Answer:")
    print(result["answer"])

    print("\nExtracted Claims:")
    print(result["claims"])

    print("\nCitation Validation:")
    print(result["citation_validation"])

    assert isinstance(result["answer"], str)
    assert isinstance(result["claims"], list)

def test_cross_paper_question():
    question = (
        "How do TREM2 genetic mutations affect microglial function, "
        "and how does TREM2 processing influence its signaling?"
    )

    result = answer_question(question)

    print("\nCross-Paper Research Question:")
    print(question)

    print("\nGenerated Answer:")
    print(result["answer"])

    print("\nCitations:")
    for citation in result["citations"]:
        print(
            citation["citation_id"],
            citation["paper_id"],
            citation["paper_title"],
        )

def test_insufficient_evidence_retrieval():
    question = (
        "What is the exact clinical dosage of a drug required "
        "to modify TREM2 activity in Alzheimer's patients?"
    )

    retrieved_chunks = retrieve_semantic_fts_hybrid_chunks(
        query=question,
        top_k=3,
    )

    print("\nInsufficient Evidence Retrieval Check:")
    print(f"Question: {question}")

    for chunk, title, rrf_score, semantic_distance in retrieved_chunks:
        print(f"\nPaper: {title}")
        print(f"Chunk ID: {chunk.id}")
        print(f"Section: {chunk.section_name}")
        print(f"RRF Score: {rrf_score}")
        print(f"Semantic Distance: {semantic_distance}")
        print(f"Content: {chunk.content[:300]}")

def test_batch_claim_validation():
    claims_with_evidence = [
        {
            "claim_id": 1,
            "claim": "TREM2 is principally expressed in microglia.",
            "sources": [
                {
                    "citation_id": "[S1]",
                    "paper_title": "Test research paper",
                    "evidence": (
                        "TREM2 is a type 1 transmembrane receptor "
                        "principally expressed in microglia."
                    ),
                }
            ],
            "missing_citation_ids": [],
        },
        {
            "claim_id": 2,
            "claim": "TREM2 completely cures Alzheimer's disease.",
            "sources": [
                {
                    "citation_id": "[S1]",
                    "paper_title": "Test research paper",
                    "evidence": (
                        "TREM2 is principally expressed in microglia."
                    ),
                }
            ],
            "missing_citation_ids": [],
        },
    ]

    result = validate_claims_batch(claims_with_evidence)

    print("\nBATCH VALIDATION RESULT:")
    print(json.dumps(result, indent=2))

    assert len(result["results"]) == 2

    verdicts = {
        item["claim_id"]: item["verdict"]
        for item in result["results"]
    }

    assert verdicts[1] == "supported"
    assert verdicts[2] == "unsupported"

def test_answer_with_claim_validation():
    question = "What is the role of TREM2 in Alzheimer's disease?"

    result = answer_question(question)

    print("\nANSWER:")
    print(result["answer"])

    print("\nCLAIM VALIDATION:")
    for item in result["claim_validation"]["results"]:
        print(f"\nClaim ID: {item['claim_id']}")
        print(f"Verdict: {item['verdict']}")
        print(f"Reason: {item['reason']}")

    assert len(result["claim_validation"]["results"]) == len(result["claims"])

def test_citation_validation():
    citations = [
        {"citation_id": "S1"},
        {"citation_id": "S2"},
        {"citation_id": "S3"},
    ]

    answer = (
        "TREM2 is expressed on microglia [S2]. "
        "AD risk is associated with TREM2 variants [S1]. "
        "Unsupported claim [S9]."
    )

    result = validate_citations(answer, citations)

    # Verify that citation validation works correctly
    assert result["used_citations"] == ["[S1]", "[S2]", "[S9]"]
    assert result["invalid_citations"] == ["[S9]"]
    assert result["is_valid"] is False

    print("\nIndependent Citation Validation:")
    print(result)


def test_hybrid_child_retrieval():
    from app.services.retrieval import (
        retrieve_similar_chunks,
        retrieve_keyword_chunks,
        reciprocal_rank_fusion,
    )

    question = "What is the role of TREM2 in Alzheimer's disease?"

    # Step 1: Retrieve child candidates independently
    semantic_results = retrieve_similar_chunks(
        query=question,
        top_k=10,
    )

    fts_results = retrieve_keyword_chunks(
        query=question,
        top_k=10,
    )

    print("\n========== SEMANTIC CHILD CANDIDATES ==========")
    for chunk, title, distance in semantic_results:
        print(
            f"Chunk: {chunk.id} | "
            f"Parent: {chunk.parent_chunk_id} | "
            f"Distance: {distance}"
        )

    print("\n========== FTS CHILD CANDIDATES ==========")
    for chunk, title, rank in fts_results:
        print(
            f"Chunk: {chunk.id} | "
            f"Parent: {chunk.parent_chunk_id} | "
            f"Rank: {rank}"
        )

    # Step 2: Verify both retrievers return child chunks
    assert all(
        chunk.parent_chunk_id is not None
        for chunk, _, _ in semantic_results
    ), "Semantic retrieval returned a parent chunk!"

    assert all(
        chunk.parent_chunk_id is not None
        for chunk, _, _ in fts_results
    ), "FTS retrieval returned a parent chunk!"

    # Step 3: Perform RRF and inspect the combined ranking
    fused_results = reciprocal_rank_fusion(
        semantic_results,
        fts_results,
    )

    print("\n========== RRF CHILD RANKING ==========")
    for chunk, title, rrf_score, distance in fused_results:
        print({
            "child_chunk_id": chunk.id,
            "parent_chunk_id": chunk.parent_chunk_id,
            "paper_title": title,
            "rrf_score": round(rrf_score, 6),
        })

    print("\nChild-level hybrid retrieval checks passed!")

def test_child_parent_content():
    from app.services.retrieval import (
        retrieve_similar_chunks,
        retrieve_keyword_chunks,
        reciprocal_rank_fusion,
    )
    from app.database import SessionLocal
    from app.models import PaperChunk

    question = "What is the role of TREM2 in Alzheimer's disease?"

    semantic = retrieve_similar_chunks(question, top_k=10)
    fts = retrieve_keyword_chunks(question, top_k=10)

    fused = reciprocal_rank_fusion(semantic, fts)

    print("\n========== TOP CHILD-PARENT COMPARISON ==========")

    with SessionLocal() as db:
        seen_parents = set()

        for child, title, score, distance in fused:
            parent_id = child.parent_chunk_id

            if parent_id in seen_parents:
                continue

            seen_parents.add(parent_id)

            parent = db.get(PaperChunk, parent_id)

            if parent is None:
                continue

            print(f"\n{'=' * 70}")
            print(f"Paper: {title}")
            print(f"Child ID: {child.id}")
            print(f"Parent ID: {parent.id}")
            print(f"RRF Score: {score:.6f}")

            print("\nCHILD CONTENT:")
            print(child.content)

            print("\nPARENT CONTENT:")
            print(parent.content)

            if len(seen_parents) == 5:
                break


def test_evaluate_q4_q7_hybrid_retrieval():
    dataset_path = "evaluation/golden_dataset_v1.json"

    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)

    for item in dataset["questions"]:
        if item["id"] not in ["Q4", "Q7"]:
            continue

        query = item["query"]
        relevance = item["relevance"]

        print(f"\n{'=' * 70}")
        print(f"{item['id']}: {query}")
        print("=" * 70)

        results = retrieve_semantic_fts_hybrid_chunks(
            query=query,
            top_k=3,
            candidate_k=10
        )

        for rank, result in enumerate(results, start=1):
            chunk, title, rrf_score, semantic_distance = result

            chunk_id = str(chunk.id)
            grade = relevance.get(chunk_id, "UNJUDGED")

            print(f"\nRank: {rank}")
            print(f"Parent ID: {chunk_id}")
            print(f"Relevance grade: {grade}")
            print(f"RRF score: {rrf_score:.6f}")
            print(f"Semantic distance: {semantic_distance}")
            print(f"Paper: {title}")

        print("\n")

from app.models.paper_chunk import PaperChunk
from app.database import SessionLocal

def inspect_q4_parents():
    db = SessionLocal()

    try:
        for chunk_id in [164, 165, 174]:
            chunk = db.query(PaperChunk).filter(
                PaperChunk.id == chunk_id
            ).first()

            print(f"\n{'=' * 70}")
            print(f"PARENT ID: {chunk.id}")
            print(f"PAPER ID: {chunk.paper_id}")
            print("=" * 70)
            print(chunk.content)

    finally:
        db.close()

def test_evaluate_all_questions_hybrid_retrieval():
    dataset_path = "evaluation/golden_dataset_v1.json"

    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)

    for item in dataset["questions"]:
        query = item["query"]
        relevance = item["relevance"]

        print(f"\n{'=' * 80}")
        print(f"{item['id']}: {query}")
        print("=" * 80)

        results = retrieve_semantic_fts_hybrid_chunks(
            query=query,
            top_k=3,
            candidate_k=10
        )

        for rank, result in enumerate(results, start=1):
            chunk, title, rrf_score, semantic_distance = result

            chunk_id = str(chunk.id)
            grade = relevance.get(chunk_id, "UNJUDGED")

            print(
                f"Rank {rank} | "
                f"Parent: {chunk_id} | "
                f"Paper: {chunk.paper_id} | "
                f"Grade: {grade} | "
                f"RRF: {rrf_score:.6f}"
            )

            print(f"Title: {title}")

from app.services.retrieval import (
    retrieve_similar_chunks,
    retrieve_keyword_chunks,
    reciprocal_rank_fusion,
)


def test_debug_q1_child_retrieval():
    query = (
        "Which rare genetic variant has been associated with "
        "increased Alzheimer's disease risk, and what is its "
        "proposed effect?"
    )

    semantic_results = retrieve_similar_chunks(
        query=query,
        top_k=10
    )

    fts_results = retrieve_keyword_chunks(
        query=query,
        top_k=10
    )

    print("\n========== SEMANTIC CHILD RESULTS ==========")

    for rank, result in enumerate(semantic_results, 1):
        chunk, title, distance = result
        print(
            f"Rank {rank} | Child: {chunk.id} | "
            f"Parent: {chunk.parent_chunk_id} | "
            f"Distance: {distance:.4f}"
        )

    print("\n========== FTS CHILD RESULTS ==========")

    for rank, result in enumerate(fts_results, 1):
        chunk, title, score = result
        print(
            f"Rank {rank} | Child: {chunk.id} | "
            f"Parent: {chunk.parent_chunk_id} | "
            f"Score: {score}"
        )

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        fts_results
    )

    print("\n========== RRF CHILD RESULTS ==========")

    for rank, result in enumerate(fused_results, 1):
        chunk, title, rrf_score, distance = result
        print(
            f"Rank {rank} | Child: {chunk.id} | "
            f"Parent: {chunk.parent_chunk_id} | "
            f"RRF: {rrf_score:.6f}"
        )

if __name__ == "__main__":
    test_debug_q1_child_retrieval()
   