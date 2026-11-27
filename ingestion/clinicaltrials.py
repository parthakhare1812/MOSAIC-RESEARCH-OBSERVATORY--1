
from __future__ import annotations

import logging
import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from config.settings import settings
from database.models import Sponsor, Trial

logger = logging.getLogger(__name__)

NCT_PATTERN = re.compile(r"^NCT\d{8}$", re.IGNORECASE)


def _date_value(module: dict[str, Any], key: str) -> str:
    value = module.get(key) or {}
    return str(value.get("date", "")) if isinstance(value, dict) else str(value)


def _first_available_date(module: dict[str, Any], keys: list[str]) -> str:
    for key in keys:
        value = _date_value(module, key)
        if value:
            return value
    return ""


def normalize_trial(study: dict[str, Any]) -> dict[str, Any]:
    """Normalize one ClinicalTrials.gov API v2 study record."""
    protocol = study.get("protocolSection") or {}
    ident = protocol.get("identificationModule") or {}
    status = protocol.get("statusModule") or {}
    design = protocol.get("designModule") or {}
    sponsor_module = protocol.get("sponsorCollaboratorsModule") or {}
    conditions_module = protocol.get("conditionsModule") or {}
    interventions_module = protocol.get("armsInterventionsModule") or {}
    outcomes_module = protocol.get("outcomesModule") or {}

    sponsor = sponsor_module.get("leadSponsor") or {}
    primary_outcomes = outcomes_module.get("primaryOutcomes") or []
    interventions = interventions_module.get("interventions") or []

    nct_id = str(ident.get("nctId") or "").upper()
    has_results_observed = "hasResults" in study
    results_value = study.get("hasResults")

    raw_record = deepcopy(study)
    raw_record["_mosaic_metadata"] = {
        "results_status_known": has_results_observed,
        "results_posted_observed": (
            bool(results_value) if has_results_observed else None
        ),
        "normalized_at": datetime.now(timezone.utc).isoformat(),
        "normalization_version": "2.0",
    }

    last_updated = _first_available_date(
        status,
        [
            "studyLastUpdatePostDateStruct",
            "studyLastUpdateSubmitDate",
            "studyFirstPostDateStruct",
        ],
    )

    return {
        "nct_id": nct_id,
        "title": (
            ident.get("briefTitle")
            or ident.get("officialTitle")
            or "Untitled study"
        ),
        "brief_summary": (
            protocol.get("descriptionModule") or {}
        ).get("briefSummary", ""),
        "overall_status": status.get("overallStatus", "UNKNOWN"),
        "study_type": design.get("studyType", ""),
        "phase": design.get("phases") or [],
        "sponsor_name": sponsor.get("name", ""),
        "sponsor_type": sponsor.get("class", ""),
        "start_date": _date_value(status, "startDateStruct"),
        "primary_completion_date": _date_value(
            status, "primaryCompletionDateStruct"
        ),
        "completion_date": _date_value(status, "completionDateStruct"),
        "results_posted": bool(results_value) if has_results_observed else False,
        "conditions": conditions_module.get("conditions") or [],
        "interventions": [
            item.get("name", "")
            for item in interventions
            if item.get("name")
        ],
        "primary_outcomes": [
            item.get("measure", "")
            for item in primary_outcomes
            if item.get("measure")
        ],
        "adverse_events": (
            (study.get("resultsSection") or {}).get("adverseEventsModule") or {}
        ),
        "source_url": (
            f"https://clinicaltrials.gov/study/{nct_id}" if nct_id else ""
        ),
        "source_updated_at": last_updated,
        "raw_record": raw_record,
    }


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=45.0,
        follow_redirects=True,
        headers={"User-Agent": "MOSAIC-local-research-tool/1.0"},
    )


def fetch_trials(
    query: str,
    page_size: int = 50,
    max_pages: int = 2,
) -> list[dict[str, Any]]:
    """Fetch paginated studies from the public ClinicalTrials.gov API."""
    if not query or not query.strip():
        raise ValueError("ClinicalTrials.gov query cannot be empty.")

    records: list[dict[str, Any]] = []
    page_token = None

    with _client() as client:
        for _ in range(max(1, max_pages)):
            params: dict[str, Any] = {
                "query.term": query.strip(),
                "pageSize": min(max(page_size, 1), 100),
                "format": "json",
            }

            if page_token:
                params["pageToken"] = page_token

            response = client.get(
                f"{settings.clinicaltrials_base_url.rstrip('/')}/studies",
                params=params,
            )
            response.raise_for_status()
            payload = response.json()

            for study in payload.get("studies", []):
                normalized = normalize_trial(study)
                if normalized["nct_id"]:
                    records.append(normalized)

            page_token = payload.get("nextPageToken")
            if not page_token:
                break

    return records


def fetch_trial_by_nct(nct_id: str) -> dict[str, Any]:
    """Fetch and normalize one current registry record by its NCT identifier."""
    normalized_id = (nct_id or "").strip().upper()

    if not NCT_PATTERN.fullmatch(normalized_id):
        raise ValueError("A valid NCT identifier such as NCT01234567 is required.")

    with _client() as client:
        response = client.get(
            f"{settings.clinicaltrials_base_url.rstrip('/')}/studies/{normalized_id}",
            params={"format": "json"},
        )
        response.raise_for_status()
        study = response.json()

    record = normalize_trial(study)

    if record["nct_id"] != normalized_id:
        raise ValueError(
            f"Registry response identifier did not match {normalized_id}."
        )

    record["raw_record"].setdefault("_mosaic_metadata", {})
    record["raw_record"]["_mosaic_metadata"]["verification_retrieved_at"] = (
        datetime.now(timezone.utc).isoformat()
    )

    return record


def upsert_trials(db: Session, records: list[dict[str, Any]]) -> int:
    """Insert or update normalized trials and their sponsor records."""
    count = 0

    try:
        for original_item in records:
            item = deepcopy(original_item)

            sponsor_name = item.pop("sponsor_name", "")
            sponsor_type = item.pop("sponsor_type", "")
            sponsor_id = None

            if sponsor_name:
                sponsor = (
                    db.query(Sponsor)
                    .filter(Sponsor.name == sponsor_name)
                    .one_or_none()
                )

                if sponsor is None:
                    sponsor = Sponsor(
                        name=sponsor_name,
                        sponsor_type=sponsor_type,
                    )
                    db.add(sponsor)
                    db.flush()

                sponsor_id = sponsor.id

            trial = db.get(Trial, item["nct_id"])

            if trial is None:
                trial = Trial(nct_id=item["nct_id"])
                db.add(trial)

            for key, value in item.items():
                setattr(trial, key, value)

            trial.sponsor_id = sponsor_id
            count += 1

        db.commit()
        return count

    except Exception:
        db.rollback()
        logger.exception("ClinicalTrials.gov trial upsert failed")
        raise


def ingest_trials(
    db: Session,
    query: str,
    page_size: int = 50,
    max_pages: int = 2,
) -> int:
    records = fetch_trials(query, page_size, max_pages)
    return upsert_trials(db, records)
