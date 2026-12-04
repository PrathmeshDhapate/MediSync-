# The edited code here is from line 38 and we have basically tried websearch_ts_vector because
# facing problems with generic keyword interrupting the keyword retrieval part.
# We have to proceed by checking BM25 eligibility with BM25 extension with
# Supabase and postgresql

from sqlalchemy import select, func,text
from pgvector.sqlalchemy import Vector

from app.database import SessionLocal,ParadeDBSessionLocal
from app.models import PaperChunk, Paper
from app.services.embedding import generate_query_embedding

SEMANTIC_DISTANCE_THRESHOLD = 0.35

def retrieve_similar_chunks(query: str, top_k: int = 3):
    query_embedding = generate_query_embedding(query)

    distance = PaperChunk.embedding.cosine_distance(query_embedding)

    with SessionLocal() as db:
        results = db.execute(
            select(
                PaperChunk,
                Paper.title,
                distance.label("distance"),
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(PaperChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(top_k)
        ).all()

        return results

def retrieve_keyword_chunks(query: str, top_k: int = 3):
    search_vector = func.to_tsvector(
        "english",
        PaperChunk.content,
    )

    search_terms = query.split()

    or_query = " OR ".join(search_terms)

    search_query = func.websearch_to_tsquery(
        "english",
        or_query,
    )

    rank = func.ts_rank_cd(
        search_vector,
        search_query,
    )

    with SessionLocal() as db:
        results = db.execute(
            select(
                PaperChunk,
                Paper.title,
                rank.label("rank"),
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(
                search_vector.op("@@")(search_query),
            )
            .order_by(rank.desc())
            .limit(top_k)
        ).all()

        print("Results inside function:", results)
        return results

def retrieve_bm25_chunks(query: str, top_k: int = 3):
    # Step 1: Retrieve ranked chunk IDs from ParadeDB
    with ParadeDBSessionLocal() as db:
        results = db.execute(
            text("""
                SELECT
                    chunk_id,
                    pdb.score(chunk_id) AS score
                FROM experimental_chunks
                WHERE content ||| :query
                ORDER BY score DESC
                LIMIT :top_k
            """),
            {
                "query": query,
                "top_k": top_k,
            },
        ).all()

    if not results:
        return []

    # Preserve BM25 ranking
    ranked_ids = [
        (row.chunk_id, row.score)
        for row in results
    ]

    chunk_ids = [chunk_id for chunk_id, score in ranked_ids]

    # Step 2: Fetch actual chunks from Supabase
    with SessionLocal() as db:
        supabase_results = db.execute(
            select(PaperChunk, Paper.title)
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(PaperChunk.id.in_(chunk_ids))
        ).all()

        chunk_map = {
            chunk.id: (chunk, title)
            for chunk, title in supabase_results
        }

    # Step 3: Reconstruct results in BM25 ranking order
    ranked_results = []

    for chunk_id, score in ranked_ids:
        if chunk_id in chunk_map:
            chunk, title = chunk_map[chunk_id]

            ranked_results.append(
                (chunk, title, score)
            )

    return ranked_results

def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    k: int = 60,
):
    fused_scores = {}
    chunk_data = {}

    for rank, result in enumerate(semantic_results, start=1):
        chunk, title, distance = result

        chunk_id = chunk.id

        if chunk_id not in fused_scores:
            fused_scores[chunk_id] = 0.0
            chunk_data[chunk_id] = {
                "chunk": chunk,
                "title": title,
                "semantic_distance": distance,
            }

        fused_scores[chunk_id] += 1 / (k + rank)

    for rank, result in enumerate(keyword_results, start=1):
        chunk, title, score = result

        chunk_id = chunk.id

        if chunk_id not in fused_scores:
            fused_scores[chunk_id] = 0.0
            chunk_data[chunk_id] = {
                "chunk": chunk,
                "title": title,
                "semantic_distance": None,
            }

        fused_scores[chunk_id] += 1 / (k + rank)

    ranked_chunks = sorted(
        fused_scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    return [
        (
            chunk_data[chunk_id]["chunk"],
            chunk_data[chunk_id]["title"],
            score,
            chunk_data[chunk_id]["semantic_distance"],
        )
        for chunk_id, score in ranked_chunks
    ]

def retrieve_hybrid_chunks(
    query: str,
    top_k: int = 3,
    candidate_k: int = 10,
):
    semantic_results = retrieve_similar_chunks(
        query,
        top_k=candidate_k,
    )

    keyword_results = retrieve_keyword_chunks(
        query,
        top_k=candidate_k,
    )

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results,
    )

    return fused_results[:top_k]

def retrieve_semantic_bm25_hybrid_chunks(
    query: str,
    top_k: int = 3,
    candidate_k: int = 10,
):
    semantic_results = retrieve_similar_chunks(
        query,
        top_k=candidate_k,
    )

    bm25_results = retrieve_bm25_chunks(
        query,
        top_k=candidate_k,
    )

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        bm25_results,
    )

    return fused_results[:top_k]