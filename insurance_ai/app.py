"""
FastAPI Application — Credit Insurance AI Microservice
Exposes endpoints consumed by the Spring Boot backend.

Endpoints:
  GET  /health             → liveness + LM Studio status
  POST /analyze            → full pipeline (file upload + analysis)
  GET  /analysis/{id}      → retrieve saved artifact
"""

import json
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import uvicorn  # type: ignore
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

# ---- local imports ---------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent))

from config import (
    AI_SERVICE_HOST,
    AI_SERVICE_PORT,
    AI_SERVICE_TITLE,
    AI_SERVICE_VERSION,
    ALLOWED_MIME_TYPES,
    ARTIFACTS_DIR,
    MAX_UPLOAD_BYTES,
)
from llm_client import InsuranceLLMClient
from pipeline import AnalysisStatus, InsurancePipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ====================================================================
# GLOBAL STATE
# ====================================================================

_pipeline: Optional[InsurancePipeline] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: initialise pipeline + LLM client. Shutdown: nothing to do."""
    global _pipeline
    logger.info("[startup] Initialising Insurance AI pipeline …")
    try:
        client = InsuranceLLMClient()
        _pipeline = InsurancePipeline(llm_client=client)
        logger.info("[startup] Pipeline ready.")
    except ConnectionError as exc:
        # Service starts even if LM Studio is not yet running;
        # /health will reflect the degraded state.
        logger.warning(f"[startup] LM Studio not reachable at startup: {exc}")
        _pipeline = None
    yield
    logger.info("[shutdown] Insurance AI service stopped.")


# ====================================================================
# APPLICATION
# ====================================================================

app = FastAPI(
    title=AI_SERVICE_TITLE,
    version=AI_SERVICE_VERSION,
    description=(
        "Credit Insurance AI Microservice — processes medical reports and returns "
        "a numeric risk rating (0.5–3.5) or REJECT via LM Studio."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return a JSON-safe 422 response.

    Multipart validation errors can include raw bytes; ensure the response is JSON serializable.
    """
    cleaned_errors = []
    for err in exc.errors():
        err_copy = dict(err)
        if isinstance(err_copy.get("input"), (bytes, bytearray)):
            err_copy["input"] = "<bytes>"
        cleaned_errors.append(err_copy)
    return JSONResponse(status_code=422, content={"detail": cleaned_errors})


# ====================================================================
# PYDANTIC MODELS
# ====================================================================

class HealthResponse(BaseModel):
    status: str
    lm_studio_available: bool
    lm_studio_url: str
    version: str


class AnalyzeResponse(BaseModel):
    analysis_id: str = Field(..., description="Unique analysis identifier")
    request_id: str = Field(..., description="Credit request ID from backend")
    status: str = Field(..., description="Pipeline status")
    ai_result: Optional[str] = Field(
        None, description="REJECT or numeric rating 0.5-3.5"
    )
    rating: Optional[float] = Field(None, description="Numeric rating when not REJECT")
    is_reject: bool = Field(..., description="True if AI recommends REJECT")
    rejection_report: Optional[str] = Field(
        None,
        description="Raw LLM paragraph explaining medical reason (REJECT only)",
    )
    scoring_report: str = Field(
        ...,
        description=(
            "Formatted scoring report ready to be persisted by Spring Boot backend. "
            "Contains health rejection reason when is_reject=true, "
            "or insurance rate + category when is_reject=false."
        ),
    )
    extraction_method: str
    ocr_confidence: Optional[float]
    low_ocr_confidence: bool
    flags: list[str]
    warnings: list[str]
    error: Optional[str]
    created_at: str

    model_config = {"json_schema_extra": {"example": {
        "analysis_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
        "request_id": "REQ-001",
        "status": "DONE",
        "ai_result": "REJECT",
        "rating": None,
        "is_reject": True,
        "rejection_report": (
            "Le rapport medical revele un carcinome pulmonaire metastatique de stade IV."
        ),
        "scoring_report": (
            "========================================================================\n"
            "RAPPORT DE SCORING - ASSURANCE CREDIT\n"
            "========================================================================\n"
            "Demande        : REQ-001\n"
            "DECISION IA    : REJETE\n"
            "MOTIF          : Raison de sante\n"
            "JUSTIFICATION  : Carcinome pulmonaire metastatique stade IV...\n"
            "WARNING        : Ce credit est REJETE pour motif de sante.\n"
            "========================================================================\n"
            "FIN DU RAPPORT"
        ),
        "extraction_method": "pdf_text",
        "ocr_confidence": None,
        "low_ocr_confidence": False,
        "flags": [],
        "warnings": [],
        "error": None,
        "created_at": "2026-03-01T10:00:00+00:00",
    }}}


# ====================================================================
# ENDPOINTS
# ====================================================================

@app.get("/", tags=["Root"])
async def root() -> dict:
    return {
        "service": AI_SERVICE_TITLE,
        "version": AI_SERVICE_VERSION,
        "docs": "/docs",
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health() -> HealthResponse:
    """Liveness + LM Studio availability check."""
    from config import LM_STUDIO_BASE_URL

    lm_available = False
    if _pipeline is not None:
        lm_available = _pipeline._llm.is_available()
    elif _pipeline is None:
        # Lazy init attempt
        try:
            client = InsuranceLLMClient()
            lm_available = client.is_available()
        except Exception:
            lm_available = False

    return HealthResponse(
        status="ok",
        lm_studio_available=lm_available,
        lm_studio_url=LM_STUDIO_BASE_URL,
        version=AI_SERVICE_VERSION,
    )


@app.post(
    "/analyze",
    response_model=AnalyzeResponse,
    status_code=status.HTTP_200_OK,
    tags=["Analysis"],
)
async def analyze(
    file: UploadFile = File(..., description="Medical report file (PDF or image)"),
    request_id: str = Form(..., description="Credit request ID from Spring Boot backend"),
) -> AnalyzeResponse:
    """
    Full pipeline endpoint.
    Accepts a multipart/form-data request with:
    - file       : the medical report
    - request_id : identifier from the Spring Boot backend
    """
    # ---- Pipeline lazy init -----------------------------------------
    global _pipeline
    if _pipeline is None:
        try:
            _pipeline = InsurancePipeline()
        except ConnectionError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"LM Studio is not reachable: {exc}",
            )

    # ---- MIME validation --------------------------------------------
    mime = file.content_type or ""
    if mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file type '{mime}'. "
                f"Allowed: {', '.join(ALLOWED_MIME_TYPES)}"
            ),
        )

    # ---- Size check -------------------------------------------------
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Max size: {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    # ---- Run pipeline -----------------------------------------------
    result = _pipeline.analyze(
        file_data=data,
        mime_type=mime,
        filename=file.filename or "upload",
        request_id=request_id,
    )

    response = AnalyzeResponse(**result.to_dict())

    # Surface non-fatal errors as 200 with status field (backend decides)
    return response


@app.get(
    "/analysis/{analysis_id}",
    response_model=AnalyzeResponse,
    tags=["Analysis"],
)
async def get_analysis(analysis_id: str) -> AnalyzeResponse:
    """Retrieve a previously saved analysis artifact by its ID."""
    artifact_path = ARTIFACTS_DIR / f"analysis_{analysis_id}.json"
    if not artifact_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis '{analysis_id}' not found.",
        )
    try:
        data = json.loads(artifact_path.read_text(encoding="utf-8"))
        return AnalyzeResponse(**data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read analysis artifact: {exc}",
        )


# ====================================================================
# RUN
# ====================================================================

if __name__ == "__main__":
    logger.info(
        f"Starting {AI_SERVICE_TITLE} v{AI_SERVICE_VERSION} "
        f"on {AI_SERVICE_HOST}:{AI_SERVICE_PORT}"
    )
    uvicorn.run(
        "app:app",
        host=AI_SERVICE_HOST,
        port=AI_SERVICE_PORT,
        reload=False,
        log_level="info",
    )
