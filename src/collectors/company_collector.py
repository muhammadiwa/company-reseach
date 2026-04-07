from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen

from pydantic import ValidationError

from src.config import get_settings
from src.schemas.collected_company import CollectedCompany


class CompanyCollector:
    def __init__(self, source_url: str | None = None, collection_limit: int | None = None) -> None:
        settings = get_settings()
        self.source_url = source_url or settings.company_source_url
        self.collection_limit = collection_limit or settings.collection_limit

    def collect(self) -> list[CollectedCompany]:
        records = self._fetch_records()
        companies: list[CollectedCompany] = []

        for record in records:
            try:
                company = self._normalize_record(record)
            except ValidationError:
                continue
            if company is None:
                continue
            companies.append(company)
            if len(companies) >= self.collection_limit:
                break

        return companies

    def _fetch_records(self) -> list[dict[str, object]]:
        try:
            with urlopen(self.source_url, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except URLError as exc:
            raise RuntimeError(f"failed to fetch company source: {self.source_url}") from exc

    def _normalize_record(self, record: dict[str, object]) -> CollectedCompany | None:
        description = str(record.get("long_description") or record.get("one_liner") or "").strip()
        if not description:
            return None

        slug = str(record.get("slug") or "").strip()
        source_url = f"https://www.ycombinator.com/companies/{slug}" if slug else self.source_url
        website = str(record["website"]).strip() if record.get("website") else None

        return CollectedCompany.model_validate(
            {
                "company_name": str(record.get("name") or "").strip(),
                "website": website,
                "description": description,
                "source_name": "Y Combinator Companies API",
                "source_url": source_url,
            }
        )
