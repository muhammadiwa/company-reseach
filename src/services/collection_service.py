from __future__ import annotations

from dataclasses import dataclass

from src.collectors.company_collector import CompanyCollector
from src.db.repository import CompanyCreate, CompanyRepository


@dataclass
class CollectionRunResult:
    collected: int
    inserted: int
    skipped: int


class CollectionService:
    def __init__(
        self,
        repository: CompanyRepository,
        collector: CompanyCollector | None = None,
    ) -> None:
        self.repository = repository
        self.collector = collector or CompanyCollector()

    def run(self, *, limit: int | None = None) -> CollectionRunResult:
        inserted = 0
        skipped = 0
        collector = self.collector
        if limit is not None and limit != collector.collection_limit:
            collector = CompanyCollector(
                source_url=collector.source_url,
                collection_limit=limit,
            )
            if hasattr(self.collector, "_fetch_records"):
                collector._fetch_records = self.collector._fetch_records  # type: ignore[method-assign]

        companies = collector.collect()

        for company in companies:
            if self.repository.get_by_name(company.company_name):
                skipped += 1
                continue

            self.repository.create(
                CompanyCreate(
                    company_name=company.company_name,
                    website=str(company.website) if company.website else None,
                    description=company.description,
                    source_name=company.source_name,
                    source_url=company.source_url,
                )
            )
            inserted += 1

        return CollectionRunResult(
            collected=len(companies),
            inserted=inserted,
            skipped=skipped,
        )
