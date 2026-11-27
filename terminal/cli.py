from __future__ import annotations

import typer

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from sqlalchemy import text

from config.settings import settings
from database.connection import engine, get_session
from database.database_manager import DatabaseManager
from database.models import Finding, Investigation
from ingestion.ingestion_pipeline import IngestionPipeline
from intelligence.report_generator import ReportGenerator
from memory.memory_manager import MemoryManager
from review.human_review import HumanReviewManager
from services.investigation_service import (
    InvestigationService,
    investigation_to_dict,
)
from services.reassessment_service import ReassessmentService
from services.evidence_verification_service import (
    EvidenceVerificationService,
)
from services.evidence_reconciliation_service import (
    EvidenceReconciliationService,
)


app = typer.Typer(
    name="mosaic",
    help="MOSAIC - local clinical trial intelligence",
    no_args_is_help=True,
)

db_app = typer.Typer(help="Local PostgreSQL operations")
ingest_app = typer.Typer(help="Import public research records")
findings_app = typer.Typer(help="Inspect investigation findings")
review_app = typer.Typer(help="Human review queue")
memory_app = typer.Typer(help="Inspect the three memory layers")

app.add_typer(db_app, name="db")
app.add_typer(ingest_app, name="ingest")
app.add_typer(findings_app, name="findings")
app.add_typer(review_app, name="review")
app.add_typer(memory_app, name="memory")

console = Console()


# ---------------------------------------------------------
# DATABASE COMMANDS
# ---------------------------------------------------------

@db_app.command("init")
def db_init():
    """Enable pgvector and create the MOSAIC database tables."""
    try:
        DatabaseManager.initialize()
        console.print(
            "[green]MOSAIC database initialized successfully.[/green]"
        )
    except Exception as exc:
        console.print(f"[red]Database initialization failed: {exc}[/red]")
        raise typer.Exit(1)


@db_app.command("status")
def db_status():
    """Check the local database connection and list tables."""
    if not DatabaseManager.check_connection():
        console.print(
            "[red]PostgreSQL is unavailable. Check DATABASE_URL.[/red]"
        )
        raise typer.Exit(1)

    with engine.connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name
                """
            )
        )
        tables = [row[0] for row in result.fetchall()]

    console.print("[green]PostgreSQL connection successful.[/green]")
    console.print(f"Database: {settings.app_name}")
    console.print(f"Tables found: {len(tables)}")

    table = Table("Database tables")

    for table_name in tables:
        table.add_row(table_name)

    console.print(table)


# ---------------------------------------------------------
# INGESTION COMMANDS
# ---------------------------------------------------------

@ingest_app.command("trials")
def ingest_trials(
    query: str = typer.Option(
        ...,
        help="ClinicalTrials.gov search query",
    ),
    page_size: int = typer.Option(50, min=1, max=100),
    pages: int = typer.Option(1, min=1, max=100),
):
    """Ingest trial records from ClinicalTrials.gov."""
    try:
        with get_session() as db:
            pipeline = IngestionPipeline(db)
            result = pipeline.ingest_trials(
                query=query,
                page_size=page_size,
                max_pages=pages,
            )

        console.print(
            "[green]ClinicalTrials.gov ingestion completed.[/green]"
        )
        console.print(result)

    except Exception as exc:
        console.print(f"[red]Trial ingestion failed: {exc}[/red]")
        raise typer.Exit(1)


@ingest_app.command("pubmed")
def ingest_pubmed(
    query: str = typer.Option(
        ...,
        help="PubMed search query",
    ),
    max_records: int = typer.Option(100, min=1, max=5000),
):
    """Ingest publication records from PubMed."""
    try:
        with get_session() as db:
            pipeline = IngestionPipeline(db)
            result = pipeline.ingest_publications(
                query=query,
                max_records=max_records,
            )

        console.print("[green]PubMed ingestion completed.[/green]")
        console.print(result)

    except Exception as exc:
        console.print(f"[red]Publication ingestion failed: {exc}[/red]")
        raise typer.Exit(1)


# ---------------------------------------------------------
# INVESTIGATION COMMAND
# ---------------------------------------------------------

@app.command()
def investigate(
    query: str = typer.Option(
        ...,
        help="Investigation search query",
    ),
    limit: int = typer.Option(100, min=1, max=1000),
):
    """Run the MOSAIC multi-agent investigation."""
    try:
        with get_session() as db:
            investigation = InvestigationService(db).run(query, limit)
            data = investigation_to_dict(investigation)

        console.print(
            Panel(
                f"ID: {data['id']}\n{data['summary']}",
                title="MOSAIC Investigation",
            )
        )

        table = Table(
            "Agent",
            "Severity",
            "Confidence",
            "Review",
            "Finding",
        )

        for item in data["findings"]:
            table.add_row(
                item["agent_name"],
                item["severity"],
                f"{item['confidence']:.0%}",
                item["review_status"],
                item["title"],
            )

        console.print(table)

    except Exception as exc:
        console.print(f"[red]Investigation failed: {exc}[/red]")
        raise typer.Exit(1)


# ---------------------------------------------------------
# REPORT COMMAND
# ---------------------------------------------------------

@app.command()
def report(investigation_id: str):
    """Generate Markdown and JSON reports for an investigation."""
    try:
        with get_session() as db:
            investigation = db.get(
                Investigation,
                investigation_id,
            )

            if investigation is None:
                console.print("[red]Investigation not found.[/red]")
                raise typer.Exit(1)

            findings = list(investigation.findings)

            reviews = []
            evidence_records = []
            audit_logs = []

            if findings:
                finding_ids = [
                    item.id for item in findings
                ]

                from database.models import AuditLog, Evidence, Review

                reviews = (
                    db.query(Review)
                    .filter(Review.finding_id.in_(finding_ids))
                    .order_by(Review.created_at.asc())
                    .all()
                )

                evidence_records = (
                    db.query(Evidence)
                    .filter(Evidence.finding_id.in_(finding_ids))
                    .order_by(Evidence.observed_at.asc())
                    .all()
                )

                audit_logs = (
                    db.query(AuditLog)
                    .filter(
                        AuditLog.entity_type == "finding",
                        AuditLog.entity_id.in_(
                            [str(item) for item in finding_ids]
                        ),
                    )
                    .order_by(AuditLog.created_at.asc())
                    .all()
                )

            generator = ReportGenerator()

            report_data = generator.build_report(
                investigation=investigation,
                findings=findings,
                reviews=reviews,
                audit_logs=audit_logs,
                evidence_records=evidence_records,
            )

            paths = generator.save(report_data)

        console.print("[green]Reports saved successfully.[/green]")
        console.print(f"Markdown: {paths['markdown']}")
        console.print(f"JSON: {paths['json']}")

    except typer.Exit:
        raise

    except Exception as exc:
        console.print(f"[red]Report generation failed: {exc}[/red]")
        raise typer.Exit(1)


# ---------------------------------------------------------
# HISTORICAL REASSESSMENT COMMAND
# ---------------------------------------------------------

@app.command()
def reassess(
    investigation_id: str = typer.Option(
        ...,
        "--investigation-id",
        help="Investigation UUID to reassess",
    ),
):
    """Reassess historical findings using the evidence-quality framework."""
    try:
        with get_session() as db:
            result = ReassessmentService(db).reassess_investigation(
                investigation_id
            )

        console.print(
            Panel(
                f"Investigation: {result['investigation_id']}\n"
                f"Findings reassessed: {result['findings_reassessed']}",
                title="MOSAIC Historical Reassessment",
            )
        )

        if not result["results"]:
            console.print(
                result.get("message", "No findings to reassess.")
            )
            return

        table = Table(
            "Finding",
            "Previous Score",
            "New Evidence Score",
            "Band",
            "Warnings",
            "Review Status",
        )

        for item in result["results"]:
            previous = item.get("previous_stored_confidence")
            previous_text = (
                f"{float(previous):.2f}"
                if previous is not None
                else "N/A"
            )

            score = item.get("evidence_quality_score")
            score_text = (
                f"{float(score):.2f}"
                if score is not None
                else "N/A"
            )

            table.add_row(
                str(item["finding_id"])[:8],
                previous_text,
                score_text,
                str(item["evidence_quality_band"]),
                str(item["warning_count"]),
                str(item["review_status"]),
            )

        console.print(table)
        console.print(
            "[green]Reassessment history and audit records saved.[/green]"
        )

    except (ValueError, LookupError) as exc:
        console.print(f"[red]Reassessment failed: {exc}[/red]")
        raise typer.Exit(1)

    except Exception as exc:
        console.print(
            f"[red]Unexpected reassessment error: {exc}[/red]"
        )
        raise typer.Exit(1)


# ---------------------------------------------------------
# EVIDENCE VERIFICATION COMMAND
# ---------------------------------------------------------

@app.command()
def verify(
    investigation_id: str = typer.Option(
        ...,
        "--investigation-id",
        help="Investigation UUID whose findings should be verified",
    ),
    max_records_per_query: int = typer.Option(
        50,
        "--max-records-per-query",
        min=1,
        max=500,
        help="Maximum PubMed records retrieved for each search query",
    ),
):
    """Refresh registry records and verify publication coverage."""
    try:
        with get_session() as db:
            result = EvidenceVerificationService(db).verify_investigation(
                investigation_id=investigation_id,
                max_records_per_query=max_records_per_query,
            )

        console.print(
            Panel(
                f"Investigation: {result['investigation_id']}\n"
                f"Findings examined: {result['findings_examined']}\n"
                f"Findings verified: {result['findings_verified']}\n"
                f"Incomplete or skipped: "
                f"{result['findings_incomplete_or_skipped']}",
                title="MOSAIC Evidence Verification",
            )
        )

        if not result["results"]:
            console.print(
                result.get("message", "No findings to verify.")
            )
            return

        table = Table(
            "Finding",
            "NCT ID",
            "Registry",
            "PubMed",
            "Review Status",
        )

        for item in result["results"]:
            registry_status = item.get(
                "registry", {}
            ).get("status", "N/A")

            pubmed_status = item.get(
                "pubmed", {}
            ).get("status", "N/A")

            table.add_row(
                str(item["finding_id"])[:8],
                str(item.get("nct_id") or "N/A"),
                str(registry_status),
                str(pubmed_status),
                str(item.get("review_status_preserved", "N/A")),
            )

        console.print(table)

        console.print(
            "[green]Verification history and evidence records saved.[/green]"
        )
        console.print(
            "[yellow]Verification does not automatically confirm findings.[/yellow]"
        )

    except (ValueError, LookupError) as exc:
        console.print(f"[red]Verification failed: {exc}[/red]")
        raise typer.Exit(1)

    except Exception as exc:
        console.print(
            f"[red]Unexpected verification error: {exc}[/red]"
        )
        raise typer.Exit(1)


# ---------------------------------------------------------
# EVIDENCE RECONCILIATION COMMAND
# ---------------------------------------------------------

@app.command()
def reconcile(
    investigation_id: str = typer.Option(
        ...,
        "--investigation-id",
        help="Investigation UUID whose findings should be reconciled",
    ),
):
    """Classify publication candidates and reconcile finding explanations."""
    try:
        with get_session() as db:
            result = EvidenceReconciliationService(db).reconcile_investigation(
                investigation_id
            )

        console.print(
            Panel(
                f"Investigation: {result['investigation_id']}\n"
                f"Findings reconciled: {result['findings_reconciled']}\n"
                f"Explicit matches: {result['totals']['explicit_matches']}\n"
                f"Potential matches: {result['totals']['potential_matches']}\n"
                f"Unsupported candidates: {result['totals']['unrelated_or_unsupported']}",
                title="MOSAIC Evidence Reconciliation",
            )
        )

        table = Table(
            "Finding",
            "NCT ID",
            "Disposition",
            "Explicit",
            "Potential",
            "Review Status",
        )
        for item in result["results"]:
            counts = item["candidate_counts"]
            table.add_row(
                str(item["finding_id"])[:8],
                str(item.get("nct_id") or "N/A"),
                item["disposition"],
                str(counts["explicit_matches"]),
                str(counts["potential_matches"]),
                str(item["review_status_preserved"]),
            )
        console.print(table)
        console.print(
            "[green]Reconciliation history and audit records saved.[/green]"
        )
        console.print(
            "[yellow]No finding was automatically confirmed or rejected.[/yellow]"
        )

    except (ValueError, LookupError) as exc:
        console.print(f"[red]Reconciliation failed: {exc}[/red]")
        raise typer.Exit(1)
    except Exception as exc:
        console.print(f"[red]Unexpected reconciliation error: {exc}[/red]")
        raise typer.Exit(1)


# ---------------------------------------------------------
# FINDINGS COMMANDS
# ---------------------------------------------------------

@findings_app.command("list")
def findings_list(
    status: str = typer.Option("pending"),
    limit: int = typer.Option(50, min=1, max=500),
):
    """List findings, optionally filtered by review status."""
    with get_session() as db:
        query = db.query(Finding)

        if status.lower() != "all":
            query = query.filter(
                Finding.review_status == status
            )

        rows = (
            query.order_by(Finding.created_at.desc())
            .limit(limit)
            .all()
        )

        table = Table(
            "ID",
            "Agent",
            "Severity",
            "Confidence",
            "Status",
            "Title",
        )

        for item in rows:
            table.add_row(
                str(item.id),
                item.agent_name,
                item.severity,
                f"{item.confidence:.0%}",
                item.review_status,
                item.title,
            )

    console.print(table)


@findings_app.command("show")
def finding_show(finding_id: str):
    """Show the full details and evidence of one finding."""
    with get_session() as db:
        item = db.get(Finding, finding_id)

        if item is None:
            console.print("[red]Finding not found.[/red]")
            raise typer.Exit(1)

        content = (
            f"{item.explanation}\n\n"
            f"Trial: {item.nct_id or 'Not specified'}\n"
            f"Source: {item.source_url or 'Not supplied'}\n"
            f"Evidence: {item.evidence_summary}\n"
            f"Review status: {item.review_status}"
        )

        console.print(
            Panel(content, title=item.title)
        )


# ---------------------------------------------------------
# HUMAN REVIEW COMMANDS
# ---------------------------------------------------------

@review_app.command("list")
def review_list(
    limit: int = typer.Option(50, min=1, max=500),
):
    """Show findings awaiting human review."""
    with get_session() as db:
        rows = HumanReviewManager(db).pending_findings(limit)

        table = Table(
            "Finding ID",
            "Agent",
            "Severity",
            "Confidence",
            "Title",
        )

        for item in rows:
            table.add_row(
                str(item.id),
                item.agent_name,
                item.severity,
                f"{item.confidence:.0%}",
                item.title,
            )

    console.print(table)


@review_app.command("decide")
def review_decide(
    finding_id: str,
    decision: str = typer.Option(
        ...,
        help="confirmed, rejected, or needs_more_evidence",
    ),
    notes: str = typer.Option(
        "",
        help="Reason for the review decision",
    ),
):
    """Save a human decision and update procedural memory."""
    try:
        with get_session() as db:
            item = HumanReviewManager(db).submit_decision(
                finding_id,
                decision,
                notes,
            )

        console.print(
            f"[green]Saved review decision: {item.review_status}[/green]"
        )

    except (ValueError, LookupError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)


# ---------------------------------------------------------
# MEMORY COMMANDS
# ---------------------------------------------------------

@memory_app.command("inspect")
def memory_inspect(
    layer: str = typer.Option(
        "all",
        help="all, episodic, procedural, semantic",
    ),
    limit: int = typer.Option(30, min=1, max=200),
):
    """Inspect stored memory entries."""
    if layer not in {"all", "episodic", "procedural", "semantic"}:
        raise typer.BadParameter("Invalid memory layer.")

    with get_session() as db:
        manager = MemoryManager(db)

        if layer == "all":
            entries = manager.inspect(limit=limit)
            flattened = [
                item
                for group in entries.values()
                for item in group
            ]
        else:
            flattened = manager.inspect(layer, limit)

        table = Table(
            "Layer",
            "Type",
            "Content",
            "Created",
        )

        for item in flattened:
            table.add_row(
                str(getattr(item, "layer", "")),
                str(getattr(item, "entry_type", "")),
                str(getattr(item, "content", ""))[:100],
                str(getattr(item, "created_at", "")),
            )

    console.print(table)


# ---------------------------------------------------------
# LOCAL API COMMAND
# ---------------------------------------------------------

@app.command()
def api(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8000, min=1, max=65535),
):
    """Start the local FastAPI backend."""
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=settings.debug,
    )


# ---------------------------------------------------------
# APPLICATION ENTRY POINT
# ---------------------------------------------------------

if __name__ == "__main__":
    app()
