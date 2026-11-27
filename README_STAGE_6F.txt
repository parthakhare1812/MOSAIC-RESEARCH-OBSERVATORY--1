MOSAIC — Stage 6F: Evidence-Aware Reassessment
=============================================

Purpose
-------
Stage 6F connects the Stage 6A–6E verification/reconciliation output to the
evidence-quality scorer and evidence analyzer. It does NOT determine misconduct,
does NOT treat publication similarity as proof, and does NOT change human review
decisions.

Files in this package
---------------------
intelligence/confidence_scorer.py
    Complete replacement. Reads latest_verification and latest_reconciliation.
    Gives bounded credit for documented, internally consistent evidence.

intelligence/evidence_analyzer.py
    Complete replacement. Reports explicit registry status separately from
    publication classification and flags potential candidates for manual review.

services/reassessment_service.py
    Complete replacement. Version 2.0 appends an evidence-aware reassessment
    while preserving earlier history, original Finding.confidence, review status,
    and audit records.

tests/test_stage_6f_evidence_aware.py
    Focused tests for the scoring and analysis rules.

Installation
------------
1. Back up the following files:
   intelligence/confidence_scorer.py
   intelligence/evidence_analyzer.py
   services/reassessment_service.py

2. Extract this folder into the MOSAIC project root and allow the files to merge
   into their matching directories. Do not replace the database or .env file.

3. Keep Stage 6E's matching/, terminal/, and report_generator.py files as they
   are. The Stage 6E CLI already exposes the `reassess` command.

4. Do not reset PostgreSQL and do not rerun ingestion or verification merely
   to install Stage 6F.

Validation (run from C:\\Users\\Partha\\Desktop\\MOSAIC)
------------------------------------------------------
python -m compileall intelligence services tests
python -m pytest -q

Then reassess the existing investigation:
python -m terminal.cli reassess --investigation-id 73c285a1-2816-48b9-9f03-29cf0a2202c6

Then regenerate the report:
python -m terminal.cli report 73c285a1-2816-48b9-9f03-29cf0a2202c6

Inspect the new report for:
- Reassessment version 2.0.
- Evidence basis includes latest verification/reconciliation IDs.
- NCT00817973 retains an explicit publication classification while registry
  results_posted remains false.
- NCT00717223 remains a potential candidate requiring human review.
- NCT00287183 remains without a confident publication link in the retrieved set.
- Existing needs_more_evidence review decision remains unchanged.

Important
---------
The scorer is a heuristic evidence-quality measure, not a probability of
misconduct, trial noncompliance, or publication absence. It measures the
documented evidence workflow, not the truth of the underlying allegation.

This package has source-level syntax validation only. It has NOT been run
against your local PostgreSQL database. Run the commands above and share the
full output before proceeding to the next stage.

Next backend stages (not included as executable code in this package)
---------------------------------------------------------------------
Stage 6G: integration tests for database persistence, audit history, repeated
          reassessment, transaction rollback, and idempotent reconciliation.
Stage 7: specialist-agent evidence reasoning and source-grounded findings.
Stage 8: backend reliability, API contracts, error handling, and full
         end-to-end regression suite.
Stage 9: API completion and frontend integration.
Stage 10: local frontend.
Stage 11: end-to-end validation, documentation, and demonstration workflow.

These later stages should be implemented against the results of the combined
compile/test run, rather than shipping unvalidated replacements that could
overwrite working project modules.
