
from app.services.retrieval import retrieve_semantic_fts_hybrid_chunks

from app.services.generation import (
    generate_answer,
    build_citation_metadata,
)

from app.services.rag_graph.state import RAGState

from app.services.rag_graph.validation import (
    validate_citations,
    build_claim_evidence,
    validate_claims_batch,
)


def retrieve_node(state: RAGState):
    retrieved_chunks = retrieve_semantic_fts_hybrid_chunks(
        query=state["question"],
        top_k=3,
        paper_id=state["paper_id"],
    )

    return {
        "retrieved_chunks": retrieved_chunks
    }


def generate_node(state: RAGState):
    generation_result = generate_answer(
        question=state["question"],
        retrieved_chunks=state["retrieved_chunks"],
    )

    return {
        "answer": generation_result["answer"],
        "claims": generation_result["claims"],
    }


def validation_node(state: RAGState):
    citations = build_citation_metadata(
        state["retrieved_chunks"]
    )

    citation_validation = validate_citations(
        answer=state["answer"],
        citations=citations,
    )

    mapped_claims = build_claim_evidence(
        claims=state["claims"],
        retrieved_chunks=state["retrieved_chunks"],
    )

    claim_validation = validate_claims_batch(mapped_claims)

    return {
        "citations": citations,
        "citation_validation": citation_validation,
        "claim_validation": claim_validation,
    }
