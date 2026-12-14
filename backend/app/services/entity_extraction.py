import os
from pathlib import Path
from time import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Literal
from app.prompts.entity_extraction_prompt import ENTITY_EXTRACTION_PROMPT


env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path)

api_key = os.getenv("GEMINI_API_KEY_2")


if not api_key:
   raise RuntimeError("GEMINI_API_KEY_2 is not configured")

client = genai.Client(api_key=api_key)

class ExtractedEntity(BaseModel):
   name: str
   entity_type: Literal[
      "DISEASE",
      "GENE_VARIANT",
      "GENE",
      "PROTEIN",
      "DRUG",
      "TREATMENT",
      "CHEMICAL",
      "BIOLOGICAL_PROCESS",
      "PHENOTYPE",
      "ANATOMICAL_STRUCTURE",
      "OTHER",
   ]
   section_name: str

class EntityExtractionResponse(BaseModel):
   entities: list[ExtractedEntity]



def extract_entities(chunk_content: str) -> EntityExtractionResponse:
    if not chunk_content.strip():
        raise ValueError("Chunk content cannot be empty")

    prompt = ENTITY_EXTRACTION_PROMPT.format(
        chunk_content=chunk_content
    )

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=EntityExtractionResponse,
        ),
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    return EntityExtractionResponse.model_validate_json(response.text)


def extract_with_retry(content: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            return extract_entities(content)

        except Exception as error:
            message = str(error)

            retryable_errors = [
                "503",
                "UNAVAILABLE",
                "429",
                "RESOURCE_EXHAUSTED"
            ]

            if not any(code in message for code in retryable_errors):
                raise

            if attempt == max_retries - 1:
                raise

            wait_time = 5 * (2 ** attempt)

            print(
                f"Temporary Gemini API error: {error}. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)
