from langgraph.graph import StateGraph, START, END

from app.services.rag_graph.state import RAGState
from app.services.rag_graph.nodes import (
    retrieve_node,
    generate_node,
    validation_node,
)

def route_after_retrieval(state: RAGState):
    if not state["retrieved_chunks"]:
        return "fallback"

    return "generate"

def fallback_node(state: RAGState):
    return {
        "answer": "I couldn't find relevant scientific evidence to answer this question.",
        "claims": [],
        "citations": [],
        "citation_validation": {
            "used_citations": [],
            "invalid_citations": [],
            "is_valid": True,
        },
        "claim_validation": {},
        "retrieved_chunks": [],
    }


builder = StateGraph(RAGState)

builder.add_node("retrieve", retrieve_node)
builder.add_node("generate", generate_node)
builder.add_node("validate", validation_node)
builder.add_node("fallback", fallback_node)

builder.add_edge(START, "retrieve")

builder.add_conditional_edges(
    "retrieve",
    route_after_retrieval,
    {
        "generate": "generate",
        "fallback": "fallback",
    },
)

builder.add_edge("generate", "validate")
builder.add_edge("validate", END)
builder.add_edge("fallback", END)

rag_graph = builder.compile()