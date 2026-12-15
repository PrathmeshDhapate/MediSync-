
CLAIM_EXTRACTION_PROMPT = """
You are extracting scientific claims from a research answer.

Extract every factual scientific claim and the citation IDs
attached to that claim.

Rules:
1. Preserve the original meaning of each claim.
2. Do not invent or add claims.
3. Include every citation ID attached to each claim.
4. If a claim has multiple citations, include all of them.
5. Ignore headings and non-scientific introductory text.
6. Do not extract claims without citations.

Answer:
{answer}

Return valid JSON in this exact structure:

{{
    "claims": [
        {{
            "claim": "Scientific claim",
            "citation_ids": ["S1"]
        }}
    ]
}}
"""
