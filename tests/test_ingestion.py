from ingestion.clinicaltrials import normalize_trial
from ingestion.pubmed import extract_nct_ids, parse_pubmed_xml


def test_normalize_clinical_trial_record():
    record = {
        "hasResults": False,
        "protocolSection": {
            "identificationModule": {"nctId": "NCT12345678", "briefTitle": "Test trial"},
            "statusModule": {
                "overallStatus": "COMPLETED",
                "startDateStruct": {"date": "2020-01"},
                "completionDateStruct": {"date": "2022-01"},
            },
            "sponsorCollaboratorsModule": {"leadSponsor": {"name": "Example Sponsor"}},
            "conditionsModule": {"conditions": ["Condition A"]},
        },
    }
    result = normalize_trial(record)
    assert result["nct_id"] == "NCT12345678"
    assert result["title"] == "Test trial"
    assert result["overall_status"] == "COMPLETED"
    assert result["results_posted"] is False


def test_extract_nct_ids_deduplicates_and_normalizes():
    assert extract_nct_ids("NCT12345678 and nct12345678") == ["NCT12345678"]


def test_parse_pubmed_xml():
    xml = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>98765</PMID>
    <Article><ArticleTitle>Example paper NCT12345678</ArticleTitle>
    <Abstract><AbstractText>Study abstract.</AbstractText></Abstract>
    <Journal><Title>Example Journal</Title><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal>
    </Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""
    records = parse_pubmed_xml(xml)
    assert len(records) == 1
    assert records[0]["pmid"] == "98765"
    assert records[0]["trial_ids_mentioned"] == ["NCT12345678"]



def test_normalize_trial_preserves_unknown_results_status():
    record = {
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT87654321",
                "briefTitle": "Unknown results status trial",
            },
            "statusModule": {"overallStatus": "COMPLETED"},
        }
    }

    normalized = normalize_trial(record)
    metadata = normalized["raw_record"]["_mosaic_metadata"]

    assert normalized["results_posted"] is False
    assert metadata["results_status_known"] is False
    assert metadata["results_posted_observed"] is None


def test_normalize_trial_preserves_explicit_false_results_status():
    record = {
        "hasResults": False,
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT87654322",
                "briefTitle": "Explicit false results status trial",
            },
            "statusModule": {"overallStatus": "COMPLETED"},
        }
    }

    normalized = normalize_trial(record)
    metadata = normalized["raw_record"]["_mosaic_metadata"]

    assert metadata["results_status_known"] is True
    assert metadata["results_posted_observed"] is False
