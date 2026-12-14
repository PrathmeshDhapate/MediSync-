from typing import TypedDict, Any


class RAGState(TypedDict):
    # User input
    question: str
    paper_id: int | None

    # Retrieval output
    retrieved_chunks: list[Any]

    # Generation output
    answer: str
    claims: list[dict]

    # Citation output
    citations: list[dict]
    citation_validation: dict

    # Claim validation output
    claim_validation: dict