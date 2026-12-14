
from sqlalchemy import text
from app.database import engine


def retrieve_sections(paper_id: int):
    query = text("""
        SELECT
            section_name,
            COUNT(*) AS total_chunks,
            LENGTH(
                STRING_AGG(content, E'\\n\\n' ORDER BY chunk_index)
            ) AS total_characters,
            STRING_AGG(content, E'\\n\\n' ORDER BY chunk_index)
                AS combined_content
        FROM paper_chunks
        WHERE paper_id = :paper_id
          AND parent_chunk_id IS NULL
        GROUP BY section_name
        ORDER BY MIN(chunk_index);
    """)

    with engine.connect() as connection:
        results = connection.execute(
            query, {"paper_id": paper_id}
        ).fetchall()

    return [
        {
            "section_name": row.section_name,
            "total_chunks": row.total_chunks,
            "total_characters": row.total_characters,
            "content": row.combined_content
        }
        for row in results
    ]


def create_batches(sections: list, target_characters: int = 7000):
    batches = []
    current_batch = []
    current_characters = 0

    for section in sections:
        section_size = section["total_characters"]

        if (
            current_batch
            and current_characters + section_size > target_characters
        ):
            batches.append(current_batch)
            current_batch = []
            current_characters = 0

        current_batch.append(section)
        current_characters += section_size

    if current_batch:
        batches.append(current_batch)

    return batches


def combine_batch_content(batch: list) -> str:
    combined_content = ""

    for section in batch:
        combined_content += (
            f"\n\nSECTION: {section['section_name']}\n"
            f"{section['content']}"
        )

    return combined_content
