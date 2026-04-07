from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.collectors.company_collector import CompanyCollector
from src.db.connection import get_session, init_db
from src.db.repository import CompanyCreate, CompanyRepository


def main() -> None:
    init_db()
    collector = CompanyCollector()

    with get_session() as session:
        repository = CompanyRepository(session)

        for company in collector.collect():
            if repository.get_by_name(company.company_name):
                continue

            repository.create(
                CompanyCreate(
                    company_name=company.company_name,
                    website=str(company.website) if company.website else None,
                    description=company.description,
                    source_name=company.source_name,
                    source_url=company.source_url,
                )
            )


if __name__ == "__main__":
    main()
