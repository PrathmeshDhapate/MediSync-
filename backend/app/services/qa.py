from app.services.rag_graph.workflow import rag_graph


def answer_question(
    question: str,
    paper_id: int | None = None,
):
    initial_state = {
        "question": question,
        "paper_id": paper_id,
    }

    result = rag_graph.invoke(initial_state)

    return {
        "answer": result["answer"],
        "claims": result["claims"],
        "citations": result["citations"],
        "citation_validation": result["citation_validation"],
        "claim_validation": result["claim_validation"],
        "retrieved_chunks": result["retrieved_chunks"],
    }