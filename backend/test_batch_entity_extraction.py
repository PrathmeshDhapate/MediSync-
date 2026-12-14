
import json
import time

from app.services.section_processing import (
    retrieve_sections,
    create_batches,
    combine_batch_content,
)
from app.services.entity_extraction import extract_with_retry


PAPER_ID = 6
TARGET_BATCH_CHARACTERS = 7000
BATCH_LIMIT = 2


def main():
    sections = retrieve_sections(PAPER_ID)
    batches = create_batches(sections, TARGET_BATCH_CHARACTERS)

    selected_batches = batches[:BATCH_LIMIT]

    print(f"Sections retrieved: {len(sections)}")
    print(f"Total batches: {len(batches)}")
    print(f"Batches selected for testing: {len(selected_batches)}")

    results = []

    for index, batch in enumerate(selected_batches, start=1):

        combined_content = combine_batch_content(batch)

        print("\n" + "=" * 60)
        print(f"BATCH {index}/{len(selected_batches)}")
        print("=" * 60)

        for section in batch:
            print(f"- {section['section_name']}")

        try:
            if index > 1:
                time.sleep(13.5)

            response = extract_with_retry(combined_content)
            entities = response.model_dump()["entities"]

            print(f"\nEntities extracted: {len(entities)}")

            for entity in entities:
                print(
                    f"- {entity['name']} "
                    f"({entity['entity_type']}) "
                    f"| Section: {entity['section_name']}"
                )

            results.append({
                "batch_number": index,
                "status": "success",
                "entities": entities
            })

        except Exception as error:
            print(f"Batch failed: {error}")

            results.append({
                "batch_number": index,
                "status": "failed",
                "error": str(error)
            })

    with open(
        "batch_entity_extraction_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    successful = sum(
        result["status"] == "success" for result in results
    )

    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tested batches: {len(selected_batches)}")
    print(f"Successful: {successful}")
    print(f"Failed: {len(results) - successful}")


if __name__ == "__main__":
    main()
