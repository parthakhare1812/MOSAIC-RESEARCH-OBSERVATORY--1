from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID


class ReportGenerator:
    """Build complete Markdown and JSON investigation reports."""

    REPORT_VERSION = "5.0"

    DISCLAIMER = (
        "MOSAIC findings are research-integrity signals, not determinations of "
        "misconduct. Evidence-quality scores are heuristic assessments of "
        "available evidence and are not probabilities of misconduct. Search "
        "results are limited by the sources, queries, dates and retrieval limits "
        "recorded in this report. Verify original sources and obtain qualified "
        "human review before drawing conclusions."
    )

    @staticmethod
    def _get(obj: Any, key: str, default: Any = None) -> Any:
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    @classmethod
    def _json_safe(cls, value: Any) -> Any:
        """Convert SQLAlchemy values and nested data into JSON-safe values."""
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, (UUID,)):
            return str(value)
        if isinstance(value, dict):
            return {
                str(key): cls._json_safe(item)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple, set)):
            return [cls._json_safe(item) for item in value]
        if hasattr(value, "value"):
            return cls._json_safe(value.value)
        return str(value)

    @staticmethod
    def _as_dict(value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _as_list(value: Any) -> list[Any]:
        return value if isinstance(value, list) else []

    @classmethod
    def _record_dict(cls, record: Any, fields: tuple[str, ...]) -> dict[str, Any]:
        result = {}
        for field in fields:
            value = cls._get(record, field)
            if value is not None:
                result[field] = cls._json_safe(value)
        return result

    @staticmethod
    def _finding_id(record: Any) -> str:
        value = ReportGenerator._get(record, "finding_id", "")
        return str(value) if value is not None else ""

    @staticmethod
    def _audit_finding_id(record: Any) -> str:
        value = ReportGenerator._get(record, "entity_id", "")
        return str(value) if value is not None else ""

    @classmethod
    def _confidence_assessment(cls, evidence_summary: dict[str, Any],
                               stored_confidence: Any) -> dict[str, Any]:
        latest = cls._as_dict(evidence_summary.get("latest_reassessment"))
        history = cls._as_list(evidence_summary.get("reassessment_history"))
        if not latest and history:
            latest = cls._as_dict(history[-1])

        if latest:
            return {
                "score": latest.get("evidence_quality_score", stored_confidence),
                "band": latest.get("evidence_quality_band", "unknown"),
                "assessment_type": latest.get(
                    "confidence_type", "evidence_quality_heuristic"
                ),
                "requires_human_review": latest.get(
                    "requires_human_review", True
                ),
                "rationale": latest.get("confidence_rationale", []),
                "previous_stored_confidence": latest.get(
                    "previous_stored_confidence"
                ),
                "reassessment_version": latest.get("version"),
                "reassessed_at": latest.get("reassessed_at"),
                "evidence_analysis": latest.get("evidence_analysis", {}),
            }

        return {
            "score": stored_confidence,
            "band": "unknown",
            "assessment_type": "legacy_or_unspecified",
            "requires_human_review": True,
            "rationale": [
                "No historical evidence-quality reassessment was recorded."
            ],
            "previous_stored_confidence": None,
            "reassessment_version": None,
            "reassessed_at": None,
            "evidence_analysis": {},
        }

    def build_report(
        self,
        investigation: Any,
        findings: list[Any],
        reviews: list[Any] | None = None,
        audit_logs: list[Any] | None = None,
        evidence_records: list[Any] | None = None,
    ) -> dict[str, Any]:
        reviews = reviews or []
        audit_logs = audit_logs or []
        evidence_records = evidence_records or []

        reviews_by_finding: dict[str, list[Any]] = defaultdict(list)
        audits_by_finding: dict[str, list[Any]] = defaultdict(list)
        evidence_by_finding: dict[str, list[Any]] = defaultdict(list)

        for review in reviews:
            reviews_by_finding[self._finding_id(review)].append(review)
        for audit in audit_logs:
            audits_by_finding[self._audit_finding_id(audit)].append(audit)
        for evidence in evidence_records:
            evidence_by_finding[self._finding_id(evidence)].append(evidence)

        agent_counts = Counter(
            str(self._get(item, "agent_name",
                          self._get(item, "agent", "Unknown")))
            for item in findings
        )
        review_counts = Counter(
            str(self._get(item, "review_status", "pending"))
            for item in findings
        )

        investigation_data = {
            "id": str(self._get(investigation, "id", "")),
            "query": self._get(investigation, "query", ""),
            "status": self._get(investigation, "status", ""),
            "summary": self._get(investigation, "summary", ""),
            "records_examined": self._get(investigation, "records_examined"),
            "created_at": self._json_safe(
                self._get(investigation, "created_at")
            ),
            "completed_at": self._json_safe(
                self._get(investigation, "completed_at")
            ),
        }
        investigation_data = {
            key: value for key, value in investigation_data.items()
            if value is not None
        }

        report_findings: list[dict[str, Any]] = []

        for finding in findings:
            finding_id = str(self._get(finding, "id", ""))
            evidence_summary = self._as_dict(
                self._get(finding, "evidence_summary", {})
            )
            reassessment_history = self._as_list(
                evidence_summary.get("reassessment_history")
            )
            verification_history = self._as_list(
                evidence_summary.get("verification_history")
            )
            reconciliation_history = self._as_list(
                evidence_summary.get("reconciliation_history")
            )

            evidence_analysis = {}
            latest_reassessment = self._as_dict(
                evidence_summary.get("latest_reassessment")
            )
            if latest_reassessment:
                evidence_analysis = self._as_dict(
                    latest_reassessment.get("evidence_analysis")
                )

            evidence_rows = sorted(
                evidence_by_finding.get(finding_id, []),
                key=lambda item: str(self._get(item, "observed_at", "")),
            )
            review_rows = sorted(
                reviews_by_finding.get(finding_id, []),
                key=lambda item: str(self._get(item, "created_at", "")),
            )
            audit_rows = sorted(
                audits_by_finding.get(finding_id, []),
                key=lambda item: str(self._get(item, "created_at", "")),
            )

            evidence_data = []
            for row in evidence_rows:
                evidence_data.append(self._record_dict(
                    row,
                    (
                        "id", "source_type", "source_id", "source_url",
                        "excerpt", "metadata_json", "observed_at",
                    ),
                ))

            review_data = [
                self._record_dict(
                    row, ("id", "reviewer", "decision", "notes", "created_at")
                )
                for row in review_rows
            ]
            audit_data = [
                self._record_dict(
                    row,
                    ("id", "action", "entity_type", "entity_id", "actor",
                     "details", "created_at"),
                )
                for row in audit_rows
            ]

            confidence = self._confidence_assessment(
                evidence_summary,
                self._get(finding, "confidence", 0.0),
            )

            report_findings.append({
                "id": finding_id,
                "agent": self._get(
                    finding, "agent_name", self._get(finding, "agent", "")
                ),
                "category": self._get(finding, "category", ""),
                "severity": self._get(finding, "severity", ""),
                "title": self._get(finding, "title", ""),
                "explanation": self._get(finding, "explanation", ""),
                "nct_id": self._get(finding, "nct_id"),
                "source_url": self._get(finding, "source_url", ""),
                "review_status": self._get(finding, "review_status", "pending"),
                "confidence_assessment": confidence,
                "evidence_analysis": evidence_analysis,
                "structured_evidence": evidence_summary,
                "reassessment_history": reassessment_history,
                "verification_history": verification_history,
                "reconciliation_history": reconciliation_history,
                "latest_reconciliation": self._as_dict(
                    evidence_summary.get("latest_reconciliation")
                ),
                "evidence_records": evidence_data,
                "review_history": review_data,
                "audit_history": audit_data,
                "evidence_record_count": len(evidence_data),
            })

        report = {
            "report_version": self.REPORT_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "investigation": investigation_data,
            "finding_count": len(report_findings),
            "findings_by_agent": dict(agent_counts),
            "review_summary": dict(review_counts),
            "review_record_count": len(reviews),
            "audit_record_count": len(audit_logs),
            "evidence_record_count": len(evidence_records),
            "findings": report_findings,
            "disclaimer": self.DISCLAIMER,
        }
        return self._json_safe(report)

    @staticmethod
    def _format_value(value: Any) -> str:
        if value is None:
            return "Not recorded"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, indent=2, default=str)
        return str(value)

    @classmethod
    def _append_json_block(
        cls, lines: list[str], heading: str, value: Any
    ) -> None:
        lines.extend([
            f"#### {heading}",
            "",
            "```json",
            json.dumps(value, ensure_ascii=False, indent=2, default=str),
            "```",
            "",
        ])

    def to_markdown(self, report: dict[str, Any]) -> str:
        investigation = report.get("investigation", {})
        review_summary = report.get("review_summary", {})

        lines = [
            "# MOSAIC Investigation Report",
            "",
            f"- Report version: {report.get('report_version', self.REPORT_VERSION)}",
            f"- Investigation: `{investigation.get('id', '')}`",
            f"- Query: {investigation.get('query', '')}",
            f"- Status: {investigation.get('status', 'Not recorded')}",
            f"- Generated: {report.get('generated_at', '')}",
            f"- Findings: {report.get('finding_count', 0)}",
        ]

        for key in ("created_at", "completed_at", "records_examined"):
            if key in investigation:
                lines.append(f"- {key.replace('_', ' ').title()}: {investigation[key]}")

        lines.extend([
            "",
            "## Investigation summary",
            "",
            investigation.get("summary") or "No investigation summary recorded.",
            "",
            "## Agent summary",
            "",
        ])
        for agent, count in report.get("findings_by_agent", {}).items():
            lines.append(f"- **{agent}:** {count}")

        lines.extend(["", "## Human review summary", ""])
        for status, count in review_summary.items():
            lines.append(f"- **{status}:** {count}")
        lines.extend([
            "",
            f"- Review records: {report.get('review_record_count', 0)}",
            f"- Audit records: {report.get('audit_record_count', 0)}",
            f"- Separate evidence records: {report.get('evidence_record_count', 0)}",
            "",
            "## Findings",
            "",
        ])

        for item in report.get("findings", []):
            confidence = item.get("confidence_assessment", {})
            analysis = item.get("evidence_analysis", {})
            lines.extend([
                f"### {item.get('title', 'Untitled finding')}",
                "",
                f"- Finding ID: `{item.get('id', '')}`",
                f"- Agent: {item.get('agent', '')}",
                f"- Category: {item.get('category', '')}",
                f"- Severity: {item.get('severity', '')}",
                f"- Trial: {item.get('nct_id') or 'Not recorded'}",
                f"- Review status: {item.get('review_status', 'pending')}",
                f"- Source: {item.get('source_url') or 'Not recorded'}",
                "",
                "#### Evidence-quality assessment",
                "",
                f"- Score: {self._format_value(confidence.get('score'))}",
                f"- Band: {confidence.get('band', 'unknown')}",
                f"- Score type: {confidence.get('assessment_type', 'unknown')}",
                f"- Human review required: {self._format_value(confidence.get('requires_human_review'))}",
                f"- Previous stored score: {self._format_value(confidence.get('previous_stored_confidence'))}",
                f"- Reassessment version: {self._format_value(confidence.get('reassessment_version'))}",
                f"- Reassessed at: {self._format_value(confidence.get('reassessed_at'))}",
                "",
                "**Score rationale:**",
                "",
            ])

            rationale = confidence.get("rationale") or []
            if rationale:
                lines.extend(f"- {entry}" for entry in rationale)
            else:
                lines.append("- No rationale recorded.")

            lines.extend([
                "",
                "#### Evidence completeness analysis",
                "",
                f"- Structurally complete: {self._format_value(analysis.get('complete'))}",
                f"- Missing fields: {self._format_value(analysis.get('missing_fields'))}",
                f"- Human verification required: {self._format_value(analysis.get('human_verification_required'))}",
                "",
                "**Warnings:**",
                "",
            ])
            warnings = analysis.get("warnings") or []
            if warnings:
                lines.extend(f"- {warning}" for warning in warnings)
            else:
                lines.append("- No evidence-analysis warnings recorded.")

            lines.extend([
                "",
                "#### Finding explanation",
                "",
                item.get("explanation") or "No explanation recorded.",
                "",
                "#### Registry verification",
                "",
            ])

            registry_records = [
                record for record in item.get("evidence_records", [])
                if str(record.get("source_type", "")).startswith(
                    "clinicaltrials_registry_verification"
                )
            ]
            if registry_records:
                for record in registry_records:
                    metadata = record.get("metadata_json") or {}
                    lines.extend([
                        f"- Observation: {record.get('observed_at', 'Not recorded')}",
                        f"- NCT ID: {metadata.get('nct_id', record.get('source_id', ''))}",
                        f"- Registry status: {metadata.get('overall_status', 'Not recorded')}",
                        f"- Registry updated at: {metadata.get('registry_updated_at', 'Not recorded')}",
                        f"- Results status known: {self._format_value(metadata.get('results_status_known'))}",
                        f"- Results posted observed: {self._format_value(metadata.get('results_posted_observed'))}",
                        f"- Source: {record.get('source_url') or 'Not recorded'}",
                        "",
                    ])
            else:
                lines.extend(["- No registry verification evidence recorded.", ""])

            lines.extend(["#### PubMed search coverage", ""])
            search_records = [
                record for record in item.get("evidence_records", [])
                if record.get("source_type") == "pubmed_search"
            ]
            if search_records:
                for record in search_records:
                    metadata = record.get("metadata_json") or {}
                    lines.extend([
                        f"**Search observation:** {record.get('observed_at', 'Not recorded')}",
                        f"- Exact query: `{metadata.get('query', 'Not recorded')}`",
                        f"- Retrieved at: {metadata.get('retrieved_at', 'Not recorded')}",
                        f"- Reported result count: {metadata.get('reported_result_count', 'Not recorded')}",
                        f"- Returned PMID count: {metadata.get('returned_pmid_count', 'Not recorded')}",
                        f"- Fetched record count: {metadata.get('fetched_record_count', 'Not recorded')}",
                        f"- PMIDs: {', '.join(str(x) for x in metadata.get('pmids', [])) or 'None returned'}",
                        "",
                    ])
            else:
                lines.extend(["- No PubMed search evidence recorded.", ""])

            lines.extend(["#### Publication candidates", ""])
            candidate_records = [
                record for record in item.get("evidence_records", [])
                if record.get("source_type") == "pubmed_publication_candidate"
            ]
            if candidate_records:
                for record in candidate_records:
                    metadata = record.get("metadata_json") or {}
                    lines.extend([
                        f"**PMID:** {metadata.get('pmid', record.get('source_id', 'Not recorded'))}",
                        f"- Title and abstract: {record.get('excerpt') or 'Not recorded'}",
                        f"- DOI: {metadata.get('doi') or 'Not recorded'}",
                        f"- Publication date: {metadata.get('publication_date') or 'Not recorded'}",
                        f"- Journal: {metadata.get('journal') or 'Not recorded'}",
                        f"- Authors: {', '.join(str(x) for x in metadata.get('authors', [])) or 'Not recorded'}",
                        f"- Trial IDs mentioned: {', '.join(str(x) for x in metadata.get('trial_ids_mentioned', [])) or 'None extracted'}",
                        f"- Matched to current trial: {self._format_value(metadata.get('matched_to_current_trial'))}",
                        f"- Match method: {metadata.get('match_method') or 'No match recorded'}",
                        f"- Match confidence: {self._format_value(metadata.get('match_confidence'))}",
                        f"- Matcher verified flag: {self._format_value(metadata.get('match_verified'))}",
                        f"- PubMed URL: {record.get('source_url') or 'Not recorded'}",
                        "",
                    ])
            else:
                lines.extend(["- No publication candidate evidence records were stored for this finding.", ""])

            lines.extend(["#### Verification history", ""])
            verification_history = item.get("verification_history") or []
            if verification_history:
                for index, verification in enumerate(verification_history, start=1):
                    lines.extend([
                        f"**Verification run {index}**",
                        f"- Verification ID: `{verification.get('verification_id', 'Not recorded')}`",
                        f"- Started: {verification.get('started_at', 'Not recorded')}",
                        f"- Completed: {verification.get('completed_at', 'Not recorded')}",
                        f"- Overall status: {verification.get('status', 'Not recorded')}",
                        f"- Registry status: {(verification.get('registry') or {}).get('status', 'Not recorded')}",
                        f"- PubMed status: {(verification.get('pubmed') or {}).get('status', 'Not recorded')}",
                        "",
                    ])
            else:
                lines.extend(["- No verification history recorded.", ""])

            lines.extend(["#### Evidence reconciliation", ""])
            latest_reconciliation = item.get("latest_reconciliation") or {}
            if latest_reconciliation:
                lines.extend([
                    f"- Latest disposition: **{latest_reconciliation.get('disposition', 'Not recorded')}**",
                    f"- Reconciled at: {latest_reconciliation.get('reconciled_at', 'Not recorded')}",
                    f"- Candidate counts: {self._format_value(latest_reconciliation.get('candidate_counts'))}",
                    f"- Summary: {latest_reconciliation.get('summary', 'Not recorded')}",
                    "- Publication classifications:",
                    "",
                ])
                for candidate in latest_reconciliation.get("publications", []):
                    lines.extend([
                        f"  - PMID {candidate.get('pmid', 'Not recorded')}: **{candidate.get('classification', 'unclassified')}**",
                        f"    - Title: {candidate.get('title') or 'Not recorded'}",
                        f"    - Classification confidence: {candidate.get('classification_confidence', 'Not recorded')}",
                        f"    - Rationale: {candidate.get('rationale', 'Not recorded')}",
                        f"    - URL: {candidate.get('publication_url') or 'Not recorded'}",
                    ])
                lines.append("")
            else:
                lines.extend(["- No evidence reconciliation has been run.", ""])

            history = item.get("reconciliation_history") or []
            if history:
                lines.append("**Reconciliation history:**")
                for index, reconciliation in enumerate(history, start=1):
                    lines.append(
                        f"- Run {index}: {reconciliation.get('disposition', 'Not recorded')} "
                        f"at {reconciliation.get('reconciled_at', 'Not recorded')}"
                    )
                lines.append("")

            lines.extend(["#### Reassessment history", ""])
            reassessments = item.get("reassessment_history") or []
            if reassessments:
                for index, record in enumerate(reassessments, start=1):
                    lines.extend([
                        f"**Reassessment {index}**",
                        f"- Date: {record.get('reassessed_at', 'Not recorded')}",
                        f"- Previous score: {self._format_value(record.get('previous_stored_confidence'))}",
                        f"- Evidence-quality score: {self._format_value(record.get('evidence_quality_score'))}",
                        f"- Band: {record.get('evidence_quality_band', 'Not recorded')}",
                        f"- Review status at reassessment: {record.get('review_status_at_reassessment', 'Not recorded')}",
                        "",
                    ])
            else:
                lines.extend(["- No reassessment history recorded.", ""])

            lines.extend(["#### Human review history", ""])
            if item.get("review_history"):
                for review in item["review_history"]:
                    lines.extend([
                        f"- Decision: **{review.get('decision', 'Not recorded')}**",
                        f"  - Reviewer: {review.get('reviewer', 'Not recorded')}",
                        f"  - Timestamp: {review.get('created_at', 'Not recorded')}",
                        f"  - Notes: {review.get('notes') or 'No notes recorded'}",
                    ])
            else:
                lines.append("- No review history recorded.")

            lines.extend(["", "#### Audit history", ""])
            if item.get("audit_history"):
                for audit in item["audit_history"]:
                    lines.append(
                        f"- Action: {audit.get('action', 'Not recorded')}; "
                        f"Actor: {audit.get('actor', 'Not recorded')}; "
                        f"Date: {audit.get('created_at', 'Not recorded')}"
                    )
                    details = audit.get("details")
                    if details:
                        lines.append(
                            f"  - Details: `{json.dumps(details, ensure_ascii=False, default=str)}`"
                        )
            else:
                lines.append("- No audit history recorded.")

            lines.extend([
                "",
                f"- Evidence records attached to this finding: {item.get('evidence_record_count', 0)}",
                "",
                "---",
                "",
            ])

        lines.extend([
            "## Interpretation and limitations",
            "",
            report.get("disclaimer", self.DISCLAIMER),
            "",
            "A completed verification run means the recorded retrieval and processing steps completed; "
            "it does not mean a publication was found, that a publication is definitively linked to a "
            "trial, or that the research-integrity signal is confirmed.",
            "",
        ])
        return "\n".join(lines)

    def save(
        self,
        report: dict[str, Any],
        output_dir: str | Path = "data/exports",
    ) -> dict[str, str]:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        investigation = report.get("investigation", {})
        investigation_id = str(investigation.get("id", "investigation"))
        markdown_path = output_path / f"{investigation_id}.md"
        json_path = output_path / f"{investigation_id}.json"

        markdown_path.write_text(
            self.to_markdown(report),
            encoding="utf-8",
        )
        json_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )

        return {
            "markdown": str(markdown_path),
            "json": str(json_path),
        }
