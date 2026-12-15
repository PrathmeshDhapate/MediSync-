
from sqlalchemy import select

from app.database import SessionLocal
from app.models import PaperChunk
from app.services.embedding import (
    generate_document_embedding,
    EMBEDDING_DIMENSIONS,
)

BATCH_LIMIT = 40


def generate_embeddings():
    with SessionLocal() as db:
        processed = 0

        while processed < BATCH_LIMIT:
            chunk = db.scalar(
                select(PaperChunk)
                .where(
                    PaperChunk.parent_chunk_id.is_not(None),
                    PaperChunk.embedding.is_(None),
                )
                .order_by(PaperChunk.id)
                .limit(1)
            )

            if chunk is None:
                print("No more child chunks without embeddings.")
                break

            print(
                f"[{processed + 1}/{BATCH_LIMIT}] "
                f"Generating embedding for chunk {chunk.id}..."
            )

            embedding = generate_document_embedding(
                content=chunk.content,
            )

            if len(embedding) != EMBEDDING_DIMENSIONS:
                raise ValueError(
                    f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
                    f"got {len(embedding)}."
                )

            chunk.embedding = embedding
            db.commit()

            processed += 1

            print(f"Saved embedding for chunk {chunk.id}.")

        print(f"\nCompleted: {processed} embeddings generated.")


if __name__ == "__main__":
    generate_embeddings()
