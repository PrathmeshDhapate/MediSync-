import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from dataclasses import dataclass, field
from pydantic import BaseModel
from google.genai import types
import json
from app.services import graph_store

from pydantic import BaseModel, Field

from app.prompts.entity_normalization_prompt import BATCH_ENTITY_VERIFICATION_PROMPT

env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path)

api_key = os.getenv("GEMINI_API_KEY_2")


if not api_key:
   raise RuntimeError("GEMINI_API_KEY_2 is not configured")

client = genai.Client(api_key=api_key)

@dataclass
class NormalizedEntity:
    canonical_name: str
    entity_type: str
    aliases: set[str] = field(default_factory=set)
    chunk_contexts: dict[str, str] = field(default_factory=dict)

class EntityMatchGroup(BaseModel):
    entity_ids: list[str] = Field(
        description="IDs of entities that refer to the same concept"
    )
    confidence: float = Field(ge=0, le=1)
    reason: str

class BatchEntityMatchResponse(BaseModel):
    matching_groups: list[EntityMatchGroup]



def normalize_text(text: str) -> str:
    return " ".join(text.strip().lower().split())


def find_or_create_entity(
    extracted_entity,
    chunk_id: str,
    chunk_content: str,
):
    entity_name = extracted_entity.name.strip()
    entity_type = extracted_entity.entity_type

    normalized_name = normalize_text(entity_name)
    entity_key = (normalized_name, entity_type)

    if entity_key in graph_store.normalized_entities:
        existing_entity = graph_store.normalized_entities[entity_key]

        if entity_name != existing_entity.canonical_name:
            existing_entity.aliases.add(entity_name)

        existing_entity.chunk_contexts[chunk_id] = chunk_content

        return existing_entity

    new_entity = NormalizedEntity(
        canonical_name=entity_name,
        entity_type=entity_type,
        chunk_contexts={chunk_id: chunk_content},
    )

    graph_store.normalized_entities[entity_key] = new_entity

    return new_entity



def verify_entities_batch(
    entities: list[NormalizedEntity],
) -> BatchEntityMatchResponse:

    if not entities:
        return BatchEntityMatchResponse(matching_groups=[])

    # Assign a unique ID to every entity
    entity_data = []

    for index, entity in enumerate(entities, start=1):
        entity_data.append({
            "id": f"E{index}",
            "canonical_name": entity.canonical_name,
            "entity_type": entity.entity_type,
            "aliases": sorted(entity.aliases),
        })

    # Convert entities into JSON for the prompt
    entities_json = json.dumps(
        entity_data,
        indent=2,
        ensure_ascii=False,
    )

    prompt = BATCH_ENTITY_VERIFICATION_PROMPT.format(
        entities=entities_json
    )

    # One Gemini API request for all entities
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=BatchEntityMatchResponse,
        ),
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    result = BatchEntityMatchResponse.model_validate_json(
        response.text
    )

    # Validate Gemini's returned entity IDs
    valid_ids = {item["id"] for item in entity_data}
    entity_types = {
        item["id"]: item["entity_type"]
        for item in entity_data
    }

    used_ids = set()

    for group in result.matching_groups:

        if len(group.entity_ids) < 2:
            raise ValueError("A matching group must contain at least 2 entities")

        if len(group.entity_ids) != len(set(group.entity_ids)):
            raise ValueError("Duplicate IDs found inside a matching group")

        for entity_id in group.entity_ids:

            if entity_id not in valid_ids:
                raise ValueError(f"Unknown entity ID: {entity_id}")

            if entity_id in used_ids:
                raise ValueError(
                    f"Entity ID appears in multiple groups: {entity_id}"
                )

            used_ids.add(entity_id)

        # Prevent matching different entity types
        group_types = {
            entity_types[entity_id]
            for entity_id in group.entity_ids
        }

        if len(group_types) != 1:
            raise ValueError(
                "Gemini grouped entities with different entity types"
            )

    return result




def merge_verified_entities(
    entities: list[NormalizedEntity],
    result: BatchEntityMatchResponse,
    confidence_threshold: float = 0.85,
) -> None:

    # Map Gemini IDs to actual entity objects
    entity_map = {
        f"E{index}": entity
        for index, entity in enumerate(entities, start=1)
    }

    for group in result.matching_groups:

        # Ignore low-confidence matches
        if group.confidence < confidence_threshold:
            print(
                f"Skipping group due to low confidence: "
                f"{group.entity_ids}"
            )
            continue

        # Get actual entities from the IDs
        matched_entities = [
            entity_map[entity_id]
            for entity_id in group.entity_ids
        ]

        # First entity becomes the canonical entity
        canonical_entity = matched_entities[0]

        for duplicate_entity in matched_entities[1:]:

            # Preserve duplicate canonical name as an alias
            if (
                duplicate_entity.canonical_name
                != canonical_entity.canonical_name
            ):
                canonical_entity.aliases.add(
                    duplicate_entity.canonical_name
                )

            # Preserve all existing aliases
            canonical_entity.aliases.update(
                duplicate_entity.aliases
            )

            # Preserve all associated chunk contexts
            canonical_entity.chunk_contexts.update(
                duplicate_entity.chunk_contexts
            )

            # Remove duplicate entity from global store
            duplicate_key = (
                normalize_text(duplicate_entity.canonical_name),
                duplicate_entity.entity_type,
            )

            graph_store.normalized_entities.pop(
                duplicate_key,
                None,
            )

        print(
            f"Merged into: {canonical_entity.canonical_name}"
        )
