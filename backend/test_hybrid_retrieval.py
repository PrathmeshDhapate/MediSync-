
from app.services.retrieval import retrieve_semantic_bm25_hybrid_chunks

query = "What role does TREM2 play in Alzheimer's disease?"

results = retrieve_semantic_bm25_hybrid_chunks(
    query=query,
    top_k=3,
    candidate_k=10,
)

seen_parent_ids = set()

for rank, (chunk, title, rrf_score, semantic_distance) in enumerate(results, start=1):
    print(f"\nRank: {rank}")
    print(f"Parent Chunk ID: {chunk.id}")
    print(f"Parent ID: {chunk.parent_chunk_id}")
    print(f"Section: {chunk.section_name}")
    print(f"Paper: {title}")
    print(f"RRF Score: {rrf_score}")
    print(f"Content length: {len(chunk.content)}")

    assert chunk.parent_chunk_id is None
    assert chunk.id not in seen_parent_ids

    seen_parent_ids.add(chunk.id)

print("\nParent expansion test passed!")
