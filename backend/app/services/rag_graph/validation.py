import re
import json
from app.services.generation import client
from google.genai import types
from app.prompts.claim_validation_prompt import BATCH_CLAIM_VALIDATION_PROMPT


def validate_citations(answer: str, citations: list[dict]):
    matches = re.findall(r"\[S\d+(?:,\s*S\d+)*\]", answer)

    used_citations = set()

    for match in matches:
        citation_ids = match.strip("[]").split(",")

        for citation_id in citation_ids:
            used_citations.add(f"[{citation_id.strip()}]")

    valid_citations = {
        f"[{citation['citation_id']}]"
        for citation in citations
    }

    invalid_citations = used_citations - valid_citations

    return {
        "used_citations": sorted(used_citations),
        "invalid_citations": sorted(invalid_citations),
        "is_valid": len(invalid_citations) == 0,
    }

def validate_claims_batch(claims_with_evidence):
    prompt = BATCH_CLAIM_VALIDATION_PROMPT.format(
        claims_with_evidence=json.dumps(
            claims_with_evidence,
            ensure_ascii=False,
            indent=2,
        )
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )

    return json.loads(response.text)

def build_claim_evidence(claims, retrieved_chunks):
    # Map each citation ID to its actual retrieved research chunk.
    evidence_by_citation = {}

    for index, (chunk, title, rrf_score, semantic_distance) in enumerate(
        retrieved_chunks, start=1
    ):
        citation_id = f"S{index}"

        evidence_by_citation[citation_id] = {
            "paper_id": chunk.paper_id,
            "chunk_id": chunk.id,
            "paper_title": title,
            "evidence": chunk.content,
        }

    # Attach the corresponding evidence to every generated claim.
    claims_with_evidence = []

    for claim_index, claim_item in enumerate(claims, start=1):
        sources = []
        missing_citation_ids = []

        for citation_id in claim_item["citation_ids"]:
            source = evidence_by_citation.get(citation_id)

            if source:
                sources.append({
                    "citation_id": f"[{citation_id}]",
                    **source,
                })
            else:
                missing_citation_ids.append(citation_id)

        claims_with_evidence.append({
            "claim_id": claim_index,
            "claim": claim_item["claim"],
            "sources": sources,
            "missing_citation_ids": missing_citation_ids,
        })

    return claims_with_evidence