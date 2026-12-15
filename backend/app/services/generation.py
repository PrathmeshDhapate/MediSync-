from google import genai
from google.genai import types
import os
from pathlib import Path
import json

from dotenv import load_dotenv

from app.prompts.answer_prompt import ANSWER_PROMPT
from app.prompts.claim_validation_prompt import CLAIM_VALIDATION_PROMPT

env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not configured")

client = genai.Client(api_key=api_key)

def build_context(retrieved_chunks): # This is for the gemini model when we r sending
    context_parts = []

    for index, (chunk, title, rrf_score,semantic_distance) in enumerate(
        retrieved_chunks,
        start=1,
    ):
        context_part = f"""
Citation ID: [S{index}]
Paper ID: {chunk.paper_id}
Chunk ID: {chunk.id}
Paper Title: {title}

Scientific Evidence:
{chunk.content}
"""
        context_parts.append(context_part)

    return "\n\n---\n\n".join(context_parts)


def generate_answer(question: str, retrieved_chunks):
    context = build_context(retrieved_chunks)

    prompt = ANSWER_PROMPT.format(
        question=question,
        context=context,
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )

    result = json.loads(response.text)

    return result


def build_citation_metadata(retrieved_chunks): #This is for the user in the frontend
    citations = []

    for index, (chunk, title, rrf_score,semantic_distance) in enumerate(
        retrieved_chunks,
        start=1,
    ):
        citations.append({
            "citation_id": f"S{index}",
            "paper_id": chunk.paper_id,
            "chunk_id": chunk.id,
            "paper_title": title,
        })

    return citations