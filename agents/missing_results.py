
from agents.base_agent import AgentContext, AgentFinding, BaseAgent


class MissingResultsAgent(BaseAgent):
    name = "Missing Results"
    description = (
        "Checks whether completed trials have explicitly unposted registry "
        "results and no linked PubMed publication in the supplied dataset."
    )

    @staticmethod
    def _linked_publication_pmids(context: AgentContext) -> set[str]:
        linked_pmids: set[str] = set()

        for publication in context.publications:
            pmid = BaseAgent.value(publication, "pmid")
            if not pmid:
                continue

            ids = BaseAgent.value(publication, "trial_ids_mentioned", []) or []

            for nct_id in ids:
                linked_pmids.add(
                    f"{str(nct_id).upper()}::{str(pmid)}"
                )

        for trial in context.trials:
            nct_id = str(
                BaseAgent.value(trial, "nct_id", "")
            ).upper()

            links = BaseAgent.value(
                trial, "trial_publications", []
            ) or []

            for link in links:
                pmid = BaseAgent.value(link, "pmid")

                if not pmid:
                    publication = BaseAgent.value(
                        link, "publication"
                    )
                    pmid = BaseAgent.value(
                        publication, "pmid"
                    )

                if nct_id and pmid:
                    linked_pmids.add(
                        f"{nct_id}::{str(pmid)}"
                    )

        return linked_pmids

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        findings = []
        linked_pmids = self._linked_publication_pmids(context)

        for trial in context.trials:
            if not self.is_completed(trial):
                continue

            nct_id = str(
                self.value(trial, "nct_id", "")
            ).upper()

            registry_results_posted = (
                self.registry_results_status(trial)
            )

            if registry_results_posted is not False:
                continue

            has_pubmed_link = any(
                item.startswith(f"{nct_id}::")
                for item in linked_pmids
            )

            if has_pubmed_link:
                continue

            findings.append(
                self._finding(
                    category="no_results_located",
                    title=f"No results located for completed trial {nct_id}",
                    explanation=(
                        "The retrieved registry record explicitly indicates "
                        "that results are not posted, and no linked PubMed "
                        "publication was found in the supplied dataset. "
                        "Search coverage, alternative identifiers and "
                        "publication matching may be incomplete; this signal "
                        "requires human review."
                    ),
                    confidence=0.68,
                    severity="medium",
                    trial=trial,
                    evidence={
                        "results_status_known": True,
                        "results_posted_observed": False,
                        "pubmed_link_in_supplied_dataset": False,
                        "publications_examined": len(context.publications),
                    },
                )
            )

        return findings
