from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ai.client import OpenAIResponsesClient
from src.ai.enrichment_service import CompanyAnalysisService
from src.db.connection import get_session, init_db
from src.db.repository import AnalysisCacheRepository, CompanyRepository


def main() -> None:
    init_db()

    with get_session() as session:
        repository = CompanyRepository(session)
        cache_repository = AnalysisCacheRepository(session)
        service = CompanyAnalysisService(OpenAIResponsesClient(), cache_repository=cache_repository)
        companies = repository.list_pending_analysis()

        for company in companies:
            result = service.analyze_description(company.description)
            if result.analysis is not None:
                repository.update_analysis_success(company, result.analysis)
            else:
                repository.update_analysis_failure(company, result.error or "unknown analysis error")


if __name__ == "__main__":
    main()
