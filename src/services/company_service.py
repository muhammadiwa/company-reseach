from __future__ import annotations

from collections.abc import Sequence

from src.db.repository import CompanyRepository


class CompanyService:
    def __init__(self, repository: CompanyRepository) -> None:
        self.repository = repository

    def list_companies(self) -> Sequence[object]:
        return self.repository.list_all()

    def get_company(self, company_id: int) -> object | None:
        return self.repository.get_by_id(company_id)
