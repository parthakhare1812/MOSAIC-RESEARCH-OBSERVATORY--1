from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from database.models import Publication, Trial, TrialPublication

NCT_PATTERN = re.compile(r"NCT\d{8}", re.IGNORECASE)


def _normalize_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).strip()


class PublicationMatcher:
    """
    Create conservative trial-publication links.

    An explicit NCT identifier or exact normalized trial title can create a
    link. Broad PubMed query retrieval alone never creates a link.
    `verified` means the link has a direct identifier basis; it is not a
    human confirmation or a judgment about research integrity.
    """

    def __init__(self, db: Session):
        self.db = db

    def match_all(self) -> dict[str, int]:
        trials = self.db.query(Trial).all()
        publications = self.db.query(Publication).all()
        by_nct = {trial.nct_id.upper(): trial for trial in trials}
        created = 0
        already_linked = 0
        upgraded = 0

        for publication in publications:
            candidates: dict[str, tuple[Trial, str, float, bool]] = {}
            text = f"{publication.title or ''} {publication.abstract or ''}"
            mentioned = {
                str(value).upper()
                for value in (publication.trial_ids_mentioned or [])
            }
            mentioned.update(value.upper() for value in NCT_PATTERN.findall(text))

            for nct_id in mentioned:
                trial = by_nct.get(nct_id)
                if trial:
                    candidates[trial.nct_id] = (
                        trial, "nct_identifier", 1.0, True
                    )

            if not candidates and publication.title:
                pub_title = _normalize_title(publication.title)
                if len(pub_title) >= 30:
                    for trial in trials:
                        if pub_title == _normalize_title(trial.title):
                            candidates[trial.nct_id] = (
                                trial, "exact_title", 0.90, False
                            )

            for trial, method, confidence, direct_identifier in candidates.values():
                existing = self.db.query(TrialPublication).filter_by(
                    nct_id=trial.nct_id,
                    pmid=publication.pmid,
                ).one_or_none()

                if existing:
                    already_linked += 1
                    if confidence > float(existing.match_confidence or 0):
                        existing.match_method = method
                        existing.match_confidence = confidence
                        existing.verified = direct_identifier
                        upgraded += 1
                    elif direct_identifier and not existing.verified:
                        existing.match_method = method
                        existing.match_confidence = confidence
                        existing.verified = True
                        upgraded += 1
                    continue

                self.db.add(TrialPublication(
                    nct_id=trial.nct_id,
                    pmid=publication.pmid,
                    match_method=method,
                    match_confidence=confidence,
                    verified=direct_identifier,
                ))
                created += 1

        self.db.commit()
        return {
            "created": created,
            "already_linked": already_linked,
            "upgraded": upgraded,
        }

    def publications_for_trial(self, nct_id: str) -> list[Publication]:
        return (
            self.db.query(Publication)
            .join(TrialPublication)
            .filter(TrialPublication.nct_id == nct_id.upper())
            .order_by(TrialPublication.match_confidence.desc())
            .all()
        )
