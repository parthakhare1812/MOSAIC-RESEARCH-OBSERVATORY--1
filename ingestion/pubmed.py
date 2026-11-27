
from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Iterable

import httpx
from sqlalchemy.orm import Session

from config.settings import settings
from database.models import Publication

logger = logging.getLogger(__name__)

NCT_PATTERN = re.compile(r"NCT\d{8}", re.IGNORECASE)


def extract_nct_ids(text: str) -> list[str]:
    return sorted({
        value.upper()
        for value in NCT_PATTERN.findall(text or "")
    })


def _element_text(element: ET.Element | None) -> str:
    if element is None:
        return ""

    return " ".join(
        part.strip()
        for part in element.itertext()
        if part.strip()
    )


def parse_pubmed_xml(xml_text: str) -> list[dict[str, Any]]:
    """Parse PubMed EFetch XML into normalized publication records."""
    root = ET.fromstring(xml_text)
    output: list[dict[str, Any]] = []

    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID", default="").strip()
        article_node = article.find(".//Article")

        title_node = (
            article_node.find("ArticleTitle")
            if article_node is not None
            else None
        )
        title = _element_text(title_node)

        abstract_parts = []

        for part in article.findall(".//Abstract/AbstractText"):
            label = part.attrib.get("Label", "")
            value = _element_text(part)

            if value:
                abstract_parts.append(
                    f"{label}: {value}" if label else value
                )

        authors = []

        for author in article.findall(".//AuthorList/Author"):
            collective = author.findtext("CollectiveName")

            if collective:
                authors.append(collective)
                continue

            name = " ".join(
                value
                for value in [
                    author.findtext("ForeName", ""),
                    author.findtext("LastName", ""),
                ]
                if value
            ).strip()

            if name:
                authors.append(name)

        journal = article.findtext(".//Journal/Title", default="")
        pubdate_node = article.find(".//JournalIssue/PubDate")
        publication_date = _element_text(pubdate_node)

        doi = ""

        for identifier in article.findall(".//ArticleId"):
            if identifier.attrib.get("IdType", "").lower() == "doi":
                doi = (identifier.text or "").strip()
                break

        abstract = " ".join(abstract_parts)
        combined_text = f"{title} {abstract}"

        if not pmid:
            continue

        output.append({
            "pmid": pmid,
            "title": title,
            "abstract": abstract,
            "publication_date": publication_date,
            "doi": doi,
            "authors": authors,
            "journal": journal,
            "trial_ids_mentioned": extract_nct_ids(combined_text),
            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "raw_record": {
                "xml": ET.tostring(article, encoding="unicode"),
            },
        })

    return output


def _common_params() -> dict[str, str]:
    common = {
        "db": "pubmed",
        "tool": settings.ncbi_tool,
    }

    if settings.ncbi_email:
        common["email"] = settings.ncbi_email

    if settings.ncbi_api_key:
        common["api_key"] = settings.ncbi_api_key

    return common


def _fetch_query(
    client: httpx.Client,
    query: str,
    max_records: int,
) -> dict[str, Any]:
    """Run one ESearch/EFetch sequence and return its provenance."""
    if not query or not query.strip():
        raise ValueError("PubMed query cannot be empty.")

    normalized_query = query.strip()
    retrieved_at = datetime.now(timezone.utc).isoformat()
    common = _common_params()
    requested_limit = min(max(max_records, 1), 5000)

    search_response = client.get(
        f"{settings.pubmed_base_url.rstrip('/')}/esearch.fcgi",
        params={
            **common,
            "term": normalized_query,
            "retmax": requested_limit,
            "retmode": "json",
            "usehistory": "n",
        },
    )
    search_response.raise_for_status()

    search_data = search_response.json().get("esearchresult", {})
    pmids = search_data.get("idlist", [])
    reported_count = int(search_data.get("count", 0) or 0)

    records: list[dict[str, Any]] = []

    if pmids:
        fetch_response = client.get(
            f"{settings.pubmed_base_url.rstrip('/')}/efetch.fcgi",
            params={
                **common,
                "id": ",".join(pmids),
                "rettype": "abstract",
                "retmode": "xml",
            },
        )
        fetch_response.raise_for_status()
        records = parse_pubmed_xml(fetch_response.text)

    return {
        "query": normalized_query,
        "retrieved_at": retrieved_at,
        "reported_result_count": reported_count,
        "returned_pmid_count": len(pmids),
        "fetched_record_count": len(records),
        "pmids": pmids,
        "records": records,
    }


def fetch_pubmed_queries(
    queries: Iterable[str],
    max_records_per_query: int = 50,
) -> dict[str, Any]:
    """
    Execute several PubMed searches, deduplicate publications by PMID,
    and preserve per-query retrieval provenance.
    """
    unique_queries = list(dict.fromkeys(
        query.strip()
        for query in queries
        if query and query.strip()
    ))

    if not unique_queries:
        raise ValueError("At least one non-empty PubMed query is required.")

    query_runs: list[dict[str, Any]] = []
    publications_by_pmid: dict[str, dict[str, Any]] = {}

    with httpx.Client(
        timeout=60.0,
        follow_redirects=True,
        headers={"User-Agent": "MOSAIC-local-research-tool/1.0"},
    ) as client:
        for query in unique_queries:
            run = _fetch_query(
                client,
                query,
                max_records_per_query,
            )

            query_runs.append({
                key: value
                for key, value in run.items()
                if key != "records"
            })

            for record in run["records"]:
                pmid = record["pmid"]

                if pmid not in publications_by_pmid:
                    publications_by_pmid[pmid] = deepcopy(record)
                    publications_by_pmid[pmid]["raw_record"][
                        "_mosaic_search_provenance"
                    ] = {
                        "queries": [],
                        "retrievals": [],
                    }

                provenance = publications_by_pmid[pmid]["raw_record"][
                    "_mosaic_search_provenance"
                ]

                provenance["queries"].append(query)
                provenance["retrievals"].append({
                    "query": query,
                    "retrieved_at": run["retrieved_at"],
                })

    return {
        "source": "PubMed",
        "search_started_at": (
            query_runs[0]["retrieved_at"] if query_runs else None
        ),
        "search_completed_at": datetime.now(timezone.utc).isoformat(),
        "query_runs": query_runs,
        "unique_publication_count": len(publications_by_pmid),
        "publications": list(publications_by_pmid.values()),
    }


def fetch_pubmed(
    query: str,
    max_records: int = 50,
) -> list[dict[str, Any]]:
    """Backward-compatible single-query PubMed fetch."""
    result = fetch_pubmed_queries(
        [query],
        max_records_per_query=max_records,
    )

    return result["publications"]


def upsert_publications(
    db: Session,
    records: list[dict[str, Any]],
) -> int:
    """Insert or update publications without discarding search provenance."""
    count = 0

    try:
        for original_item in records:
            item = deepcopy(original_item)
            pmid = item["pmid"]

            publication = db.get(Publication, pmid)

            if publication is None:
                publication = Publication(pmid=pmid)
                db.add(publication)

            for key, value in item.items():
                setattr(publication, key, value)

            count += 1

        db.commit()
        return count

    except Exception:
        db.rollback()
        logger.exception("PubMed publication upsert failed")
        raise


def ingest_pubmed(
    db: Session,
    query: str,
    max_records: int = 50,
) -> int:
    return upsert_publications(
        db,
        fetch_pubmed(query, max_records),
    )
