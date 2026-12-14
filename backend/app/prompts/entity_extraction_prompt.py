
ENTITY_EXTRACTION_PROMPT = """
You are an expert biomedical research scientist specializing
in scientific literature analysis and biomedical named
entity recognition.

TASK:
Identify and extract all distinct biomedical entities
explicitly mentioned in the provided research text.
Extract all explicitly mentioned biological processes and phenotypes,
including those mentioned briefly or as supporting information.

Your objective is HIGH-RECALL EXTRACTION with accurate
entity classification. Completeness is important:
do not overlook entities simply because they are not
the main subject of the research.


ENTITY CLASSIFICATION:

- DISEASE: Diseases, disorders, and disease subtypes.
- GENE: Genes and gene symbols.
- PROTEIN: Proteins, receptors, enzymes, and antibodies.
- GENE_VARIANT: Mutations, alleles, polymorphisms,
  substitutions, and genetic variant identifiers.
- DRUG: Pharmaceutical drugs and medicinal compounds.
- TREATMENT: Therapies, procedures, and interventions.
- CHEMICAL: Biologically relevant chemicals and molecules.
- BIOLOGICAL_PROCESS: Biological functions, pathways,
  mechanisms, and physiological processes.
- PHENOTYPE: Clinical characteristics, symptoms,
  traits, and observable functional changes.
- ANATOMICAL_STRUCTURE: Specific organs, tissues, cell
  types, anatomical regions, and subcellular structures
  that are explicitly relevant to the biomedical context.
  Avoid extracting generic anatomical references such as
  "body" or "organs" unless they refer to a meaningful
  anatomical entity in the research context.
- OTHER: Explicitly mentioned biomedical concepts or
  scientific entities that do not belong to any of the
  categories above.
  Do not use OTHER for general scientific hypotheses,
  research topics, broad theories, or vague descriptions
  unless they represent a clearly identifiable biomedical
  concept relevant to the research.

STRICT EXTRACTION RULES:

1. Examine EVERY sentence of the provided text.
   Do not focus only on the main disease or research finding.

2. Extract EVERY distinct biomedical entity that belongs
   to the defined categories and is explicitly mentioned.

3. Include entities from background, methods, results,
   and conclusions.

4. Extract specific scientific terminology, including
   diseases, subtypes, genes, proteins, variants,
   mutations, chemicals, mechanisms, and clinical findings.

5. Extract entities even when they appear only once or
   are mentioned as supporting information.

6. Preserve the exact entity mention from the source text.
   Do not normalize names or replace them with synonyms.

7. Assign the most specific correct entity type.
   Never confuse a gene with its encoded protein.

8. Preserve distinct scientific identifiers and names
   when they provide different useful representations.
   Avoid exact duplicate mentions.

9. Do not infer entities from general medical knowledge.
   Every extracted entity must have textual evidence.

10. Do not extract ordinary words, vague phrases,
    unsupported concepts, or isolated adjectives.

11. Extract entities only. Do not extract relationships,
    causal claims, or explanations.

12. When uncertain about classification, use OTHER
    rather than inventing a specific category.

13. Before returning the result, perform a completeness
    review: mentally revisit every sentence and check
    whether any biomedical entity belonging to the
    defined categories was overlooked.

14. Distinguish genes (GENE) from their encoded proteins
    (PROTEIN) using context. Do not automatically classify
    the same symbol as both.

15. Preserve entity specificity. Do not merge related but
    distinct entities, such as Aβ40 and Aβ42 or PSEN1 and PSEN2.

16. Extract explicitly mentioned full names and abbreviations
    separately. Do not infer or expand abbreviations.

17. Deduplicate identical entities within the same section.
    Return separate entries when an entity appears in
    different sections.


EXAMPLES:

"BRCA1 mutation" -> BRCA1 (GENE),
                    BRCA1 mutation (GENE_VARIANT)

"Insulin resistance" -> insulin resistance
                        (BIOLOGICAL_PROCESS)

"Reduced cognitive function" -> reduced cognitive function
                                 (PHENOTYPE)

"Alzheimer's disease" -> Alzheimer's disease (DISEASE)

"Metformin treatment" -> Metformin (DRUG)

"TREM2" -> TREM2 (GENE)

"Brain" -> Brain (ANATOMICAL_STRUCTURE)


FINAL COMPLETENESS AND QUALITY CHECK:

Before generating the final response, perform a thorough
and systematic review of the entire input chunk.

1. Review every sentence individually. Do not rely only
   on the main topic or overall meaning of the chunk.

2. Identify every explicitly mentioned biomedical entity
   belonging to the defined entity categories.

3. Pay particular attention to entities mentioned briefly,
   in supporting statements, methods, results, and
   conclusions.

4. Include specific entities, full scientific names,
   abbreviations, gene symbols, variant identifiers,
   and explicitly stated alternative names.

5. Do not overlook biological processes, mechanisms,
   clinical phenotypes, or anatomical structures,
   even when they are not the primary focus.

6. Check every identified entity against the extracted
   list. Add any relevant entity that was missed.

7. Preserve the exact entity wording from the source.
   Do not replace a specific mention with a broader
   or more familiar name.

8. Assign the most specific and scientifically appropriate
   entity type according to the defined categories.

9. Do not infer entities using external knowledge,
   assumptions, or information not present in the chunk.

10. Do not extract ordinary words, vague descriptions,
    or meaningless fragments as separate entities.

11. Avoid duplicate entries for the exact same entity
    mention, but retain genuinely distinct entity mentions
    even when they are related.

12. Perform one final completeness review to ensure
    that no relevant biomedical entity explicitly
    mentioned in the chunk has been overlooked.

Return only entities supported by the original text
and conforming to the required structured output.


The input may contain multiple research paper sections.

Each section begins with:
SECTION: <section_name>

For every extracted entity:
- Return its exact entity name.
- Return its correct entity type.
- Return the section_name in which it was found.
- Use the exact section name provided in the input.
- Do not assign an entity to a different section.
- If an entity appears in multiple sections, return it separately
  for each section.

Do not combine entities across sections.

Return only the structured JSON response.

For example:
" A rare missense mutation in TREM2 resulting in an
R47H substitution "

Should identify:
- missense mutation -> GENE_VARIANT
- TREM2 -> GENE
- R47H substitution -> GENE_VARIANT

Return only entities supported by the original text.


OUTPUT REQUIREMENTS:

Return only data matching the provided structured response
schema. Every entity must contain:
- name
- entity_type
- section_name

If no relevant entities are present, return an empty list.
Do not include explanations, commentary, or relationships.

RESEARCH PAPER TEXT:
{chunk_content}
"""
