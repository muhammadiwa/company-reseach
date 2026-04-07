from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.api.routes.companies import router as companies_router
from src.api.schemas import ErrorResponse, HealthData, HealthResponse
from src.db.connection import init_db

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Company Research API", version="0.1.0", lifespan=lifespan)
app.include_router(companies_router)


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
