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



def retrieve_similar_chunks(
    query: str,
    top_k: int = 3,
    query_embedding: list[float] | None = None,
    paper_id: int | None = None,
):
    if query_embedding is None:
        query_embedding = generate_query_embedding(query)

    distance = PaperChunk.embedding.cosine_distance(query_embedding)

    filters = [
        PaperChunk.embedding.is_not(None),
        PaperChunk.parent_chunk_id.is_not(None),
    ]

    if paper_id is not None:
        filters.append(PaperChunk.paper_id == paper_id)

    with SessionLocal() as db:
        results = db.execute(
            select(
                PaperChunk,
                Paper.title,
                distance.label("distance"),
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(*filters)
            .order_by(distance)
            .limit(top_k)
        ).all()

        return results


def retrieve_keyword_chunks(
    query: str,
    top_k: int = 3,
    paper_id: int | None = None,
):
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

    rank = func.ts_rank_cd(search_vector, search_query)

    filters = [
        PaperChunk.parent_chunk_id.is_not(None),
        search_vector.op("@@")(search_query),
    ]

    if paper_id is not None:
        filters.append(PaperChunk.paper_id == paper_id)

    with SessionLocal() as db:
        results = db.execute(
            select(
                PaperChunk,
                Paper.title,
                rank.label("rank"),
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(*filters)
            .order_by(rank.desc())
            .limit(top_k)
        ).all()

        return results


def retrieve_semantic_fts_hybrid_chunks(
    query: str,
    top_k: int = 3,
    candidate_k: int = 10,
    query_embedding: list[float] | None = None,
    paper_id: int | None = None,
):
    """
    Hybrid retrieval using Semantic Search + PostgreSQL FTS.
    Combines rankings using Reciprocal Rank Fusion (RRF).
    """

    if query_embedding is None:
        query_embedding = generate_query_embedding(query)

    # Step 1: Semantic retrieval
    semantic_results = retrieve_similar_chunks(
        query,
        top_k=candidate_k,
        query_embedding=query_embedding,
        paper_id=paper_id,
    )

    # Step 2: PostgreSQL FTS retrieval
    fts_results = retrieve_keyword_chunks(
        query,
        top_k=candidate_k,
        paper_id=paper_id,
    )

    # Step 3: Fuse both rankings using RRF
    fused_results = reciprocal_rank_fusion(
        semantic_results,
        fts_results,
    )

    # Step 4: Expand child chunks into unique parent chunks
    expanded_results = expand_to_parent_chunks(
        fused_results
    )

    # Step 5: Return top parent chunks
    return expanded_results[:top_k]


def retrieve_bm25_chunks(query: str, top_k: int = 3):
    # Step 1: Retrieve ranked child chunk IDs from ParadeDB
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

    # Step 2: Preserve BM25 ranking
    ranked_ids = [
        (row.chunk_id, row.score)
        for row in results
    ]

    chunk_ids = [chunk_id for chunk_id, score in ranked_ids]

    # Step 3: Fetch canonical chunks from Supabase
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

    # Step 4: Restore original BM25 ranking
    ranked_results = []

    for chunk_id, score in ranked_ids:
        if chunk_id in chunk_map:
            chunk, title = chunk_map[chunk_id]

            ranked_results.append(
                (chunk, title, score)
            )

    return ranked_results



def retrieve_semantic_bm25_hybrid_chunks(
    query: str,
    top_k: int = 3,
    candidate_k: int = 10,
    query_embedding: list[float] | None = None,
):
    if query_embedding is None:
        query_embedding = generate_query_embedding(query)

    semantic_results = retrieve_similar_chunks(
        query,
        top_k=candidate_k,
        query_embedding=query_embedding,
    )

    bm25_results = retrieve_bm25_chunks(
        query,
        top_k=candidate_k,
    )

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        bm25_results,
    )

    expanded_results = expand_to_parent_chunks(
        fused_results
    )

    return expanded_results[:top_k]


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


def expand_to_parent_chunks(fused_results):
    """
    Replace retrieved child chunks with their parent chunks.
    Preserve RRF ranking and remove duplicate parents.
    """

    expanded_results = []
    seen_parent_ids = set()

    with SessionLocal() as db:
        for chunk, title, rrf_score, semantic_distance in fused_results:

            # Get the parent ID of the retrieved child
            parent_id = chunk.parent_chunk_id

            if parent_id is None:
                continue

            # Skip if this parent was already included
            if parent_id in seen_parent_ids:
                continue

            # Fetch the parent chunk
            parent_chunk = db.get(PaperChunk, parent_id)

            if parent_chunk is None:
                continue

            seen_parent_ids.add(parent_id)

            expanded_results.append(
                (
                    parent_chunk,
                    title,
                    rrf_score,
                    semantic_distance,
                )
            )

    return expanded_results


def convert_to_parent_chunks(results):
    """
    Convert retrieved child chunks into unique parent chunks.
    Preserve the original retrieval ranking.
    """

    expanded_results = []
    seen_parent_ids = set()

    with SessionLocal() as db:
        for chunk, title, score in results:

            parent_id = chunk.parent_chunk_id

            if parent_id is None:
                continue

            if parent_id in seen_parent_ids:
                continue

            parent_chunk = db.get(PaperChunk, parent_id)

            if parent_chunk is None:
                continue

            seen_parent_ids.add(parent_id)

            expanded_results.append(
                (parent_chunk, title, score)
            )

    return expanded_results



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

