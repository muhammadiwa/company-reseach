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
from src.services.enrichment_run_service import EnrichmentRunService


def main() -> None:
    init_db()

    with get_session() as session:
        repository = CompanyRepository(session)
        cache_repository = AnalysisCacheRepository(session)
        analysis_service = CompanyAnalysisService(
            OpenAIResponsesClient(),
            cache_repository=cache_repository,
        )
        service = EnrichmentRunService(repository, analysis_service)
        service.run()


if __name__ == "__main__":
    main()
