
from sqlalchemy import text
from app.database import engine


def test_section_grouping():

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
        WHERE paper_id = 6 AND parent_chunk_id IS NULL
        GROUP BY section_name;
    """)

    with engine.connect() as connection:
        results = connection.execute(query).fetchall()

    print("\n========== SECTION GROUPING RESULTS ==========")
    i=0
    for row in results:
        i += 1
        print(f"{i}. Section: {row.section_name}")
        print(f"Total chunks: {row.total_chunks}")
        print(f"Total characters: {row.total_characters}")
        # print("\nCombined content:")
        # print(row.combined_content)
        print("\n" + "=" * 60)


if __name__ == "__main__":
    test_section_grouping()
