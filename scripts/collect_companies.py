from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.collectors.company_collector import CompanyCollector
from src.db.connection import get_session, init_db
from src.db.repository import CompanyRepository
from src.services.collection_service import CollectionService


def main() -> None:
    init_db()

    with get_session() as session:
        repository = CompanyRepository(session)
        service = CollectionService(repository, collector=CompanyCollector())
        service.run()


if __name__ == "__main__":
    main()
