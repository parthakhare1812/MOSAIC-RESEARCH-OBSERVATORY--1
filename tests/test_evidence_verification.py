
from types import SimpleNamespace

from services import evidence_verification_service as verification_module
from services.evidence_verification_service import EvidenceVerificationService


class FakeQuery:
    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return []


class FakeDatabase:
    def __init__(self):
        self.added_records = []

    def query(self, model):
        return FakeQuery()

    def add(self, record):
        self.added_records.append(record)


def test_pubmed_verification_accepts_dictionary_publications(monkeypatch):
    publication = {
        "pmid": "12345678",
        "title": "Example clinical trial publication",
        "abstract": "An example abstract for testing.",
        "publication_date": "2024",
        "doi": "10.1000/example",
        "authors": ["Example Author"],
        "journal": "Example Journal",
        "trial_ids_mentioned": ["NCT12345678"],
        "source_url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
        "raw_record": {
            "_mosaic_search_provenance": {
                "queries": ['"NCT12345678"[All Fields]'],
                "retrievals": [],
            }
        },
    }

    search_result = {
        "publications": [publication],
        "query_runs": [
            {
                "query": '"NCT12345678"[All Fields]',
                "retrieved_at": "2026-11-27T10:00:00+00:00",
                "reported_result_count": 1,
                "returned_pmid_count": 1,
                "fetched_record_count": 1,
                "pmids": ["12345678"],
            }
        ],
        "search_completed_at": "2026-11-27T10:00:01+00:00",
    }

    monkeypatch.setattr(
        verification_module,
        "fetch_pubmed_queries",
        lambda *args, **kwargs: search_result,
    )

    upserted = {}

    def fake_upsert(db, records):
        upserted["records"] = records
        return len(records)

    monkeypatch.setattr(
        verification_module,
        "upsert_publications",
        fake_upsert,
    )

    monkeypatch.setattr(
        verification_module.PublicationMatcher,
        "match_all",
        lambda self: {"created": 0, "already_linked": 0},
    )

    db = FakeDatabase()
    service = EvidenceVerificationService(db)

    finding = SimpleNamespace(
        id="finding-test-001",
        nct_id="NCT12345678",
    )

    trial = SimpleNamespace(
        nct_id="NCT12345678",
        title="Example clinical trial publication",
        sponsor=None,
        interventions=[],
    )

    result = service._verify_publications(
        finding=finding,
        trial=trial,
        verification_id="verification-test-001",
        max_records_per_query=50,
    )

    assert result["status"] == "completed"
    assert result["publications_found"] == 1
    assert result["queries_executed"]
    assert upserted["records"] == [publication]

    candidate_evidence = [
        record
        for record in db.added_records
        if record.source_type == "pubmed_publication_candidate"
    ]

    assert len(candidate_evidence) == 1
    assert candidate_evidence[0].source_id == "12345678"
    assert candidate_evidence[0].metadata_json["pmid"] == "12345678"


def test_pubmed_verification_handles_empty_publication_list(monkeypatch):
    monkeypatch.setattr(
        verification_module,
        "fetch_pubmed_queries",
        lambda *args, **kwargs: {
            "publications": [],
            "query_runs": [],
            "search_completed_at": "2026-11-27T10:00:01+00:00",
        },
    )

    monkeypatch.setattr(
        verification_module.PublicationMatcher,
        "match_all",
        lambda self: {"created": 0, "already_linked": 0},
    )

    db = FakeDatabase()
    service = EvidenceVerificationService(db)

    finding = SimpleNamespace(
        id="finding-test-002",
        nct_id="NCT12345678",
    )

    trial = SimpleNamespace(
        nct_id="NCT12345678",
        title="Example clinical trial publication",
        sponsor=None,
        interventions=[],
    )

    result = service._verify_publications(
        finding=finding,
        trial=trial,
        verification_id="verification-test-002",
        max_records_per_query=50,
    )

    assert result["status"] == "completed"
    assert result["publications_found"] == 0
    assert result["linked_publications"] == 0
    assert not any(
        record.source_type == "pubmed_publication_candidate"
        for record in db.added_records
    )
