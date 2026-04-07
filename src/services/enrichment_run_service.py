from __future__ import annotations

from dataclasses import dataclass

from src.ai.enrichment_service import CompanyAnalysisService
from src.db.repository import CompanyRepository


@dataclass
class EnrichmentRunResult:
    processed: int
    completed: int
    failed: int


class EnrichmentRunService:
    def __init__(
        self,
        repository: CompanyRepository,
        analysis_service: CompanyAnalysisService,
    ) -> None:
        self.repository = repository
        self.analysis_service = analysis_service

    def run(self) -> EnrichmentRunResult:
        completed = 0
        failed = 0
        companies = self.repository.list_pending_analysis()

        for company in companies:
            result = self.analysis_service.analyze_description(company.description)
            if result.analysis is not None:
                self.repository.update_analysis_success(company, result.analysis)
                completed += 1
            else:
                self.repository.update_analysis_failure(
                    company, result.error or "unknown analysis error"
                )
                failed += 1

        return EnrichmentRunResult(
            processed=len(companies),
            completed=completed,
            failed=failed,
        )
