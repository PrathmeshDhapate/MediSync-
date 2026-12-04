from sqlalchemy import select,or_
from datetime import date, datetime
import httpx
import re
import xml.etree.ElementTree as ET
from collections import Counter

from app.database import SessionLocal
from app.models import Paper

PUBMED_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

PMIDS = [
    "10196523",
    "19734903",
    "23150908",
    "27025652",
    "38821351",
]

def extract_clean_text(element):
    if element is None:
        return None

    text = " ".join(
        part.strip()
        for part in element.itertext()
        if part.strip()
    )

    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)

    return text.strip()

def fetch_pubmed_records():
    params = {
        "db": "pubmed",
        "id": ",".join(PMIDS),
        "retmode": "xml",
        "tool": "medisync",
    }

    response = httpx.get(
        PUBMED_URL,
        params=params,
        timeout=30.0,
    )

    response.raise_for_status()

    root = ET.fromstring(response.content)

    return root


def fetch_pmc_full_text(pmcid):
    url = (
        "https://www.ncbi.nlm.nih.gov/research/bionlp/"
        f"RESTful/pmcoa.cgi/BioC_json/{pmcid}/unicode"
    )

    response = httpx.get(url, timeout=30.0)
    response.raise_for_status()

    article_data = response.json()

    if not article_data:
        print(f"Empty response for {pmcid}")
        return None

    if isinstance(article_data, list):
        article_data = article_data[0]

    documents = article_data.get("documents", [])

    if not documents:
        print(f"No full-text document returned for {pmcid}")
        return None

    document = documents[0]
    passages = document.get("passages", [])

    sampled_types = set()

    for passage in passages:
        infons = passage.get("infons", {})
        passage_type = infons.get("type", "UNKNOWN")

        if passage_type in {
            "table",
            "table_caption",
            "fig_caption",
            "fig_title_caption",
            "footnote",
            "ref",
            "title_1_caption",
        } and passage_type not in sampled_types:

            print(f"\n--- Sample: {passage_type} ---")
            print("Metadata:", infons)
            print("Content:", passage.get("text", "")[:1000])

            sampled_types.add(passage_type)

    #print("\nPassage type distribution:")
    #print(Counter(
    #    passage.get("infons", {}).get("type", "UNKNOWN")
    #    for passage in passages
    #))

    #print("\nSection distribution:")
    #print(Counter(
    #    passage.get("infons", {}).get("section_type", "UNKNOWN")
    #    for passage in passages
    #))

    #print(f"\nFull-text retrieved for: {pmcid}")
    #print(f"Number of passages: {len(passages)}")

    for passage in passages[:20]:
        infons = passage.get("infons", {})

        print("\nPassage type:", infons.get("type"))
        print("Section:", infons.get("section_type"))
        print("Section name:", infons.get("section"))
        print("Text:", passage.get("text", "")[:150])

    return document


def extract_paper_data(root):
    papers = []

    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID")

        title = extract_clean_text(
            article.find(".//ArticleTitle")
        )

        abstract_sections = article.findall(".//Abstract/AbstractText")

        abstract_parts = []

        for section in abstract_sections:
            section_text = extract_clean_text(section)

            if not section_text:
                continue

            label = section.get("Label")

            if label:
                abstract_parts.append(f"{label}: {section_text}")
            else:
                abstract_parts.append(section_text)

        abstract = "\n\n".join(abstract_parts)

        journal = article.findtext(".//Journal/Title")

        
        doi = None
        pmcid = None

        # Only inspect identifiers belonging to this PubMed record,
        # not identifiers inside its reference list.
        article_id_list = article.find("./PubmedData/ArticleIdList")

        if article_id_list is not None:
            for article_id in article_id_list.findall("ArticleId"):
                id_type = article_id.get("IdType")

                if id_type == "doi":
                    doi = article_id.text

                elif id_type == "pmc":
                    pmcid = article_id.text


        papers.append({
            "pmid": pmid,
            "title": title,
            "abstract": abstract or None,
            "doi": doi,
            "journal": journal,
            "publication_date": extract_publication_date(article),
            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "source_type": "pubmed",
            "pmcid": pmcid,
        })

    return papers


def extract_publication_date(article):
    pub_date = article.find(".//JournalIssue/PubDate")

    if pub_date is None:
        return None

    year = pub_date.findtext("Year")
    month = pub_date.findtext("Month")
    day = pub_date.findtext("Day")

    if not all([year, month, day]):
        return None

    try:
        if month.isdigit():
            month_number = int(month)
        else:
            month_number = datetime.strptime(
                month[:3], "%b"
            ).month

        return date(int(year), month_number, int(day))

    except ValueError:
        return None

PMC_OA_URL = "https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi"

def check_pmc_oa(pmcid):
    response = httpx.get(
        PMC_OA_URL,
        params={"id": pmcid},
        timeout=30.0,
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    record = root.find(".//record")

    if record is not None:
        print(
            f"{pmcid} | "
            f"License: {record.get('license')} | "
            f"Package: {record.get('id')}"
        )
    else:
        error = root.find(".//error")
        message = error.text if error is not None else "No OA record found"
        print(f"{pmcid} | {message}")


PMC_OAI_URL = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/"

def inspect_pmc_license(pmcid):
    numeric_id = pmcid.replace("PMC", "")

    params = {
        "verb": "GetRecord",
        "identifier": f"oai:pubmedcentral.nih.gov:{numeric_id}",
        "metadataPrefix": "pmc_fm",
    }

    response = httpx.get(
        PMC_OAI_URL,
        params=params,
        timeout=30.0,
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)

    print(f"\nLicence metadata for {pmcid}:")

    for element in root.iter():
        if element.tag.endswith(("license", "license-p", "permissions")):
            text = " ".join(element.itertext()).strip()
            href = next(
                (
                    value
                    for key, value in element.attrib.items()
                    if key.endswith("href")
                ),
                None,
            )

            print(f"Tag: {element.tag}")
            print(f"Text: {text[:500]}")
            print(f"URL: {href}")


def seed_papers():
    root = fetch_pubmed_records()
    papers_data = extract_paper_data(root)
    for paper in papers_data:
        pmcid = paper["pmcid"]

        if pmcid:
            print(f"\nChecking licence for PMID: {paper['pmid']}")
            inspect_pmc_license(pmcid)

            print(f"\nChecking full text for PMID: {paper['pmid']}")
            document = fetch_pmc_full_text(pmcid)

    for paper in papers_data:
        if not paper["pmid"] or not paper["title"]:
            raise RuntimeError("A paper is missing its PMID or title.")

    print(f"Fetched {len(papers_data)} papers from PubMed.")

    with SessionLocal() as db:
        for paper_data in papers_data:
            conditions = []

            if paper_data["doi"]:
                conditions.append(Paper.doi == paper_data["doi"])

            if paper_data["pmid"]:
                conditions.append(Paper.pmid == paper_data["pmid"])

            existing_paper = None

            if conditions:
                existing_paper = db.scalar(
                    select(Paper).where(or_(*conditions))
                )

            if existing_paper:
                print(f"Already exists: {paper_data['title']}")
                continue

            paper = Paper(**paper_data)
            db.add(paper)

        db.commit()

    print("Paper seeding completed!")


if __name__ == "__main__":
    seed_papers()
