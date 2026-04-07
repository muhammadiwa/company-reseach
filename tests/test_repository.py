from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from src.db.connection import create_db_engine, init_db
from src.db.models import Company
from src.db.repository import CompanyCreate, CompanyRepository


def test_company_repository_insert_and_retrieve(tmp_path: Path) -> None:
    database_path = tmp_path / "test_company_research.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)

    with Session(engine) as session:
        repository = CompanyRepository(session)

        created = repository.create(
            CompanyCreate(
                company_name="Acme AI",
                website=None,
                description="Builds internal AI automation tools for operations teams.",
                source_name="Dummy Source",
                source_url="https://example.com/acme-ai",
            )
        )

        fetched = repository.get_by_id(created.id)
        companies = repository.list_all()

    assert created.id > 0
    assert fetched is not None
    assert fetched.company_name == "Acme AI"
    assert fetched.website is None
    assert fetched.source_name == "Dummy Source"
    assert fetched.analysis_status == "pending"
    assert fetched.analysis_error is None
    assert fetched.analyzed_at is None
    assert fetched.created_at is not None
    assert fetched.updated_at is not None
    assert len(companies) == 1


def test_company_model_allows_nullable_analysis_fields(tmp_path: Path) -> None:
    database_path = tmp_path / "test_nullable_fields.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)

    with Session(engine) as session:
        company = Company(
            company_name="Null Safe Co",
            description="Provides compliance tooling.",
            website=None,
            source_name=None,
            source_url=None,
            industry=None,
            business_model=None,
            summary=None,
            use_case=None,
            analysis_error=None,
        )
        session.add(company)
        session.commit()
        session.refresh(company)

        fetched = session.get(Company, company.id)

    assert fetched is not None
    assert fetched.company_name == "Null Safe Co"
    assert fetched.analysis_status == "pending"
    assert fetched.industry is None
    assert fetched.business_model is None
    assert fetched.summary is None
    assert fetched.use_case is None
