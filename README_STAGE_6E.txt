# MOSAIC Stage 6E — Evidence Reconciliation

This package contains complete replacement files and one new service.

## Files
- `matching/publication_matcher.py` — conservative identifier/exact-title matching.
- `services/evidence_reconciliation_service.py` — new publication classification and finding reconciliation service.
- `terminal/cli.py` — adds the `reconcile` command.
- `intelligence/report_generator.py` — report version 5.0 includes reconciliation results/history.

## Install
Copy the files into the matching locations in your MOSAIC project, overwriting the existing files where applicable. Do not reset or recreate the database.

## Validate
From the MOSAIC project root:

```powershell
python -m compileall matching services intelligence terminal
python -m terminal.cli --help
python -m terminal.cli reconcile --help
python -m terminal.cli report --help
python -m pytest -q
```

## Run Stage 6E against the existing investigation
Use the existing investigation ID:

```powershell
python -m terminal.cli reconcile --investigation-id 73c285a1-2816-48b9-9f03-29cf0a2202c6
python -m terminal.cli report 73c285a1-2816-48b9-9f03-29cf0a2202c6
```

Then inspect:
`data\exports\73c285a1-2816-48b9-9f03-29cf0a2202c6.md`

## Important semantics
- Explicit NCT matches are distinct from topic/title-based potential matches.
- A PubMed search hit alone does not create a publication link.
- A journal publication does not prove that ClinicalTrials.gov registry results were posted.
- The service preserves review decisions, reassessment history, and prior explanations in reconciliation history.
- No finding is automatically confirmed or rejected.
