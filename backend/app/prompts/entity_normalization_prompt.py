BATCH_ENTITY_VERIFICATION_PROMPT = """
You are an expert in medical terminology, biomedical research,
and entity normalization.

Your task is to identify entities that refer to EXACTLY THE SAME
medical or biological concept.

You will receive a list of entities. Each entity has:
- ID
- Entity name
- Entity type
- Aliases (if available)

Use your own medical, biological, and biomedical research
knowledge to understand the meaning of each entity.

Do not rely only on textual similarity between entity names.

Think about:
- Medical terminology and accepted synonyms.
- Biomedical naming conventions.
- Scientific abbreviations and their full forms.
- Alternative names used in research papers.
- Whether two names represent the same underlying
  medical or biological concept.

Use your domain knowledge to determine whether two
entities actually refer to the same thing.

However:
- Do not assume two entities are identical just because
  they are associated with each other.
- Do not merge entities based only on similar meanings.
- Do not invent relationships or synonyms.
- If your knowledge is insufficient or you are uncertain,
  keep the entities separate.

RULES:

1. Group entities only when they refer to exactly the same concept.
2. Consider synonyms, abbreviations, alternative spellings,
   and accepted medical terminology.
3. Entities must have the same entity type to be grouped.
4. Do NOT group entities just because they are biologically
   related or participate in the same process.
5. Do NOT group a disease with its symptoms.
6. Do NOT group a gene with its protein.
7. Do NOT group a general concept with a more specific concept.
8. If you are uncertain, keep the entities separate.
9. Never invent entity IDs.
10. Return only groups containing at least two matching entities.
11. Do not include entities that have no confirmed match.

Examples:

Example 1:
Microglia (ANATOMICAL_STRUCTURE)
Microglial cells (ANATOMICAL_STRUCTURE)

These may be grouped if they refer to the same concept.

Example 2:
Alzheimer's disease (DISEASE)
Memory loss (PHENOTYPE)

Do NOT group them. They are different concepts.

Example 3:
TREM2 (GENE)
TREM2 protein (PROTEIN)

Do NOT group them. They have different entity types.

Return matching groups with:
- entity_ids
- confidence between 0 and 1
- reason explaining why they refer to the same concept.

If no matches exist, return an empty matching_groups list.

ENTITIES:

{entities}
"""