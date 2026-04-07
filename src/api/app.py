from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes.companies import router as companies_router
from src.api.routes.operations import router as operations_router
from src.api.schemas import ErrorResponse, HealthData, HealthResponse
from src.db.connection import init_db

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Company Research API", version="0.1.0", lifespan=lifespan)
app.include_router(companies_router)
app.include_router(operations_router)
STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    code = "not_found" if exc.status_code == 404 else "http_error"
    message = "Resource not found." if exc.status_code == 404 else "Request failed."
    payload = ErrorResponse(
        success=False,
        message=message,
        error={
            "code": code,
            "detail": exc.detail,
        },
    )
    return JSONResponse(status_code=exc.status_code, content=payload.model_dump())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    payload = ErrorResponse(
        success=False,
        message="Validation failed.",
        error={
            "code": "validation_error",
            "detail": exc.errors(),
        },
    )
    return JSONResponse(status_code=422, content=payload.model_dump())


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        success=True,
        message="Service is healthy.",
        data=HealthData(status="ok"),
    )


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/company/{company_id}", include_in_schema=False)
def company_detail_page(company_id: int) -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
