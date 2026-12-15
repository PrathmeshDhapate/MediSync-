import json
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal
from app.models import PaperChunk, Paper


OUTPUT_PATH = Path(__file__).parent / "parent_chunks_for_eval.json"


def export_parent_chunks():
    with SessionLocal() as db:
        results = db.execute(
            select(
                PaperChunk.id,
                PaperChunk.paper_id,
                Paper.title,
                PaperChunk.section_name,
                PaperChunk.content,
            )
            .join(Paper, PaperChunk.paper_id == Paper.id)
            .where(PaperChunk.parent_chunk_id.is_(None))
            .order_by(PaperChunk.id)
        ).all()

    chunks = [
        {
            "chunk_id": row.id,
            "paper_id": row.paper_id,
            "paper_title": row.title,
            "section_name": row.section_name,
            "content": row.content,
        }
        for row in results
    ]

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=2, ensure_ascii=False)

    print(f"Exported {len(chunks)} parent chunks.")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    export_parent_chunks()