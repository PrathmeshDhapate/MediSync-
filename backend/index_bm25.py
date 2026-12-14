
from sqlalchemy import select, text

from app.database import SessionLocal, ParadeDBSessionLocal
from app.models import PaperChunk, Paper


def index_bm25_chunks():
    # Step 1: Fetch current child chunks from Supabase
    with SessionLocal() as db:
        chunks = db.execute(
            select(
                PaperChunk.id,
                Paper.title,
                PaperChunk.content,
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(PaperChunk.parent_chunk_id.is_not(None))
            .order_by(PaperChunk.id)
        ).all()

    print(f"Found {len(chunks)} child chunks in Supabase.")

    if not chunks:
        print("No child chunks found. Nothing to index.")
        return

    # Step 2: Prepare records for ParadeDB
    records = [
        {
            "chunk_id": chunk.id,
            "paper_title": chunk.title,
            "content": chunk.content,
        }
        for chunk in chunks
    ]

    # Step 3: Insert records into ParadeDB
    with ParadeDBSessionLocal() as db:
        db.execute(
            text("""
                INSERT INTO experimental_chunks
                    (chunk_id, paper_title, content)
                VALUES
                    (:chunk_id, :paper_title, :content)
                ON CONFLICT (chunk_id)
                DO UPDATE SET
                    paper_title = EXCLUDED.paper_title,
                    content = EXCLUDED.content
            """),
            records,
        )

        db.commit()

    print(f"Successfully indexed {len(records)} chunks in ParadeDB.")


if __name__ == "__main__":
    index_bm25_chunks()
