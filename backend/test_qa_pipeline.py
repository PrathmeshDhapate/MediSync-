import json
from app.services.qa import answer_question

question = (
    "Which rare genetic variant has been associated with increased "
    "Alzheimer's disease risk, and what is its proposed effect?"
)

result = answer_question(question=question)

print("\n===== RETRIEVED CHUNKS =====")

for chunk, title, rrf_score, semantic_distance in result["retrieved_chunks"]:
    print(f"\nChunk ID: {chunk.id}")
    print(f"Paper: {title}")
    print(f"RRF Score: {rrf_score}")
    print(f"Semantic Distance: {semantic_distance}")
    print(f"Content:\n{chunk.content}")
    print("-" * 80)

print(json.dumps(result, indent=2, default=str))

from app.models.paper_chunk import PaperChunk
from app.database import SessionLocal

db = SessionLocal()

try:
    chunk = db.query(PaperChunk).filter(
        PaperChunk.id == 19
    ).first()

    if chunk:
        print("\n===== GOLD RELEVANT CHUNK 19 =====")
        print(chunk.content)
    else:
        print("Chunk 19 not found")

finally:
    db.close()