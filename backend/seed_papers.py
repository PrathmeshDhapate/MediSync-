from sqlalchemy import select,or_
from datetime import date, datetime
import httpx
import re
import xml.etree.ElementTree as ET
from collections import Counter
import tiktoken

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.database import SessionLocal
from app.models import Paper,PaperChunk

PUBMED_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

PMIDS = [
    "27025652",
    "32830336",
    "36620941",
    "37155564",
    "39000011",
]

TOKENIZER = tiktoken.get_encoding("cl100k_base")

parent_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    encoding_name="cl100k_base",
    chunk_size=1000,
    chunk_overlap=0,
)

child_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    encoding_name="cl100k_base",
    chunk_size=350,
    chunk_overlap=50,
)


def create_parent_chunks(sections):
    parent_chunks = []

    for section in sections:
        section_name = section["section_name"]
        section_text = section["content"]

        chunks = parent_splitter.split_text(section_text)

        for chunk in chunks:
            parent_chunks.append({
                "section_name": section_name,
                "content": chunk,
                "token_count": len(TOKENIZER.encode(chunk)),
            })

    return parent_chunks

def create_child_chunks(parent_chunks):
    child_chunks = []

    for parent_index, parent in enumerate(parent_chunks):
        chunks = child_splitter.split_text(parent["content"])

        for chunk in chunks:
            child_chunks.append({
                "parent_index": parent_index,
                "section_name": parent["section_name"],
                "content": chunk,
                "token_count": len(TOKENIZER.encode(chunk)),
            })

    return child_chunks

def save_parent_chunks(db, paper_id, parent_chunks):
    saved_parents = []

    for index, parent in enumerate(parent_chunks):
        db_parent = PaperChunk(
            paper_id=paper_id,
            chunk_index=index,
            parent_chunk_id=None,
            section_name=parent["section_name"],
            content=parent["content"],
            token_count=parent["token_count"],
            embedding=None,
        )

        db.add(db_parent)
        saved_parents.append(db_parent)

    db.flush()

    return saved_parents

def save_child_chunks(db, paper_id, child_chunks, saved_parents, start_index):
    saved_children = []

    for index, child in enumerate(child_chunks):
        parent = saved_parents[child["parent_index"]]

        db_child = PaperChunk(
            paper_id=paper_id,
            chunk_index=start_index + index,
            parent_chunk_id=parent.id,
            section_name=child["section_name"],
            content=child["content"],
            token_count=child["token_count"],
        )

        db.add(db_child)
        saved_children.append(db_child)

    db.flush()

    return saved_children


def save_paper_chunks(db, paper_id, parent_chunks, child_chunks):

    existing_chunks = db.scalar(
        select(PaperChunk.id)
        .where(PaperChunk.paper_id == paper_id)
        .limit(1)
    )

    if existing_chunks:
        raise RuntimeError(
            f"Chunks already exist for paper_id={paper_id}. "
            "Skipping insertion to prevent duplicates."
        )

    saved_parents = save_parent_chunks(
        db,
        paper_id,
        parent_chunks,
    )

    saved_children = save_child_chunks(
        db,
        paper_id,
        child_chunks,
        saved_parents,
        start_index=len(parent_chunks),
    )

    return saved_parents, saved_children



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


PMC_OAI_URL = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/"


def fetch_pmc_full_text(pmcid):
    numeric_id = pmcid.removeprefix("PMC")

    params = {
        "verb": "GetRecord",
        "identifier": f"oai:pubmedcentral.nih.gov:{numeric_id}",
        "metadataPrefix": "pmc",
    }

    response = httpx.get(
        PMC_OAI_URL,
        params=params,
        headers={"Accept-Encoding": "gzip, deflate"},
        timeout=30.0,
    )

    response.raise_for_status()

    root = ET.fromstring(response.content)

    # Check whether PMC returned an OAI-PMH error.
    error = next(
        (
            element
            for element in root.iter()
            if element.tag.split("}")[-1] == "error"
        ),
        None,
    )

    if error is not None:
        raise RuntimeError(
            f"PMC error for {pmcid}: {error.text}"
        )

    # Find the JATS article inside the OAI-PMH response.
    article = next(
        (
            element
            for element in root.iter()
            if element.tag.split("}")[-1] == "article"
        ),
        None,
    )

    if article is None:
        raise RuntimeError(
            f"No JATS article returned for {pmcid}"
        )

    print(f"Successfully retrieved JATS XML for {pmcid}")

    return article



def extract_jats_sections(article):
    sections = []

    body = next(
        (
            element
            for element in article.iter()
            if element.tag.split("}")[-1] == "body"
        ),
        None,
    )

    if body is None:
        raise RuntimeError("No article body found in JATS XML.")

    def process_section(section, parent_path=""):

        title_element = next(
            (
                child
                for child in section
                if child.tag.split("}")[-1] == "title"
            ),
            None,
        )

        title = extract_clean_text(title_element) or "UNTITLED"

        section_path = (
            f"{parent_path} > {title}"
            if parent_path
            else title
        )

        paragraphs = []

        for child in section:
            if child.tag.split("}")[-1] == "p":
                text = extract_clean_text(child)

                if text:
                    paragraphs.append(text)

        if paragraphs:
            sections.append({
                "section_name": section_path,
                "content": "\n\n".join(paragraphs),
            })

        # Process nested subsections.
        for child in section:
            if child.tag.split("}")[-1] == "sec":
                process_section(child, section_path)

    # Process top-level sections.
    for child in body:
        if child.tag.split("}")[-1] == "sec":
            process_section(child)

    return sections


EXCLUDED_SECTIONS = {
    "references",
    "acknowledgements",
    "acknowledgments",
    "conflict of interest",
    "conflicts of interest",
    "author contributions",
    "funding",
    "funding information",
    "supplementary materials",
}



def extract_jats_license(article):
    license_element = next(
        (
            element
            for element in article.iter()
            if element.tag.split("}")[-1] == "license"
        ),
        None,
    )

    if license_element is None:
        return {
            "license_type": None,
            "license_url": None,
            "license_verified": False,
            "redistribution_allowed": None,
        }

    license_text = " ".join(
        "".join(license_element.itertext()).split()
    )

    license_url = license_element.get(
        "{http://www.w3.org/1999/xlink}href"
    )

    if not license_url:
        match = re.search(
            r"https?://creativecommons\.org/licenses/[a-z-]+/[0-9.]+",
            license_text,
            re.IGNORECASE,
        )

        if match:
            license_url = match.group(0)

    license_type = None

    if license_url:
        normalized_url = license_url.lower().rstrip("/")

        if normalized_url.endswith("/by/4.0"):
            license_type = "CC BY 4.0"
        elif normalized_url.endswith("/by-nc/4.0"):
            license_type = "CC BY-NC 4.0"
        elif normalized_url.endswith("/by-sa/4.0"):
            license_type = "CC BY-SA 4.0"
        elif normalized_url.endswith("/by/3.0"):
            license_type = "CC BY 3.0"

    return {
        "license_type": license_type,
        "license_url": license_url,
        "license_verified": bool(license_type),
        "redistribution_allowed": (
            True if license_type in {
                "CC BY 4.0", "CC BY 3.0", "CC BY-SA 4.0"
            }
            else False if license_type == "CC BY-NC 4.0"
            else None
        ),
    }



def filter_jats_sections(sections):
    filtered_sections = []

    for section in sections:
        section_name = section["section_name"]

        # Get the final heading in the hierarchy.
        heading = section_name.split(">")[-1].strip().lower()

        if heading in EXCLUDED_SECTIONS:
            continue

        filtered_sections.append({
            "section_name": section["section_name"],
            "content": clean_section_text(section["content"]),
        })

    return filtered_sections


def clean_section_text(text):
    if not text:
        return ""

    # Normalize whitespace.
    text = re.sub(r"\s+", " ", text)

    # Remove spaces before punctuation.
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)

    return text.strip()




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

def seed_papers(target_pmid=None):
    root = fetch_pubmed_records()
    papers_data = extract_paper_data(root)

    if target_pmid:
        papers_data = [
            paper for paper in papers_data
            if paper["pmid"] == target_pmid
        ]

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

    # Step 1: Seed paper metadata from PubMed.
    seed_papers()

    # Step 2: Test licence extraction for all five PMC papers.
    test_pmcids = [
        "PMC4888851",
        "PMC7560206",
        "PMC9906389",
        "PMC10328077",
        "PMC11241648",
    ]

    


if __name__ == "__main__":

    # 1. Ensure all five paper records exist.
    seed_papers()

    # 2. Process the five licensed papers.
    pmcids = [
        "PMC4888851",
        "PMC7560206",
        "PMC9906389",
        "PMC10328077",
        "PMC11241648",
    ]

    for pmcid in pmcids:
        print(f"\n{'=' * 60}")
        print(f"Processing {pmcid}")
        print(f"{'=' * 60}")

        try:
            # Retrieve and extract the full-text article.
            article = fetch_pmc_full_text(pmcid)

            sections = extract_jats_sections(article)
            sections = filter_jats_sections(sections)

            print(f"Filtered sections: {len(sections)}")

            # Generate hierarchical chunks.
            parent_chunks = create_parent_chunks(sections)
            child_chunks = create_child_chunks(parent_chunks)

            print(f"Parent chunks: {len(parent_chunks)}")
            print(f"Child chunks: {len(child_chunks)}")

            with SessionLocal() as db:

                # Find the corresponding paper record.
                paper = db.scalar(
                    select(Paper).where(Paper.pmcid == pmcid)
                )

                if paper is None:
                    raise RuntimeError(f"Paper not found: {pmcid}")

                # Verify licence metadata before storing content.
                if not (
                    paper.license_verified
                    and paper.license_type == "CC BY 4.0"
                    and paper.redistribution_allowed is True
                ):
                    raise RuntimeError(
                        f"Licence check failed for {pmcid}"
                    )

                # Skip papers that already have chunks.
                existing_chunk = db.scalar(
                    select(PaperChunk.id)
                    .where(PaperChunk.paper_id == paper.id)
                    .limit(1)
                )

                if existing_chunk is not None:
                    print(
                        f"Skipping {pmcid}: chunks already exist."
                    )
                    continue

                # Insert parents and children.
                saved_parents, saved_children = save_paper_chunks(
                    db,
                    paper.id,
                    parent_chunks,
                    child_chunks,
                )

                db.commit()

                print(f"Successfully inserted {pmcid}")
                print(f"Saved parents: {len(saved_parents)}")
                print(f"Saved children: {len(saved_children)}")

        except Exception as e:
            print(f"FAILED: {pmcid}")
            print(f"Error: {e}")
            continue

    print("\nPaper chunk ingestion process completed!")

