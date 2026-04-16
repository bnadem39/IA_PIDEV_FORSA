"""
Unified Credit Analysis API
============================
Fusionne l'analyse de risque de fraude (port 8000) et l'analyse assurance
médicale (insurance_ai, port 8001) en une seule application FastAPI.

Endpoint principal : POST /credit-full-analysis
  - Accepte les données client (JSON) + le dossier médical (fichier)
  - Exécute les deux pipelines EN PARALLÈLE (asyncio.gather)
  - Génère un rapport PDF global combiné
  - Retourne le résultat complet

Démarre avec : python run.py
"""

import asyncio
import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, field_validator

# ── src/ path (fraud detection modules) ────────────────────────────
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import API_TITLE, API_VERSION, API_HOST, API_PORT
from risk_scoring import RiskScorer
from llm_analyzer import create_llm_analysis, generate_llm_report, LLMRiskAnalyzer
from report_generator import generate_full_report, save_report, save_analysis_json
from global_report_generator import save_global_report_pdf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)s  %(levelname)s  %(message)s",
)
logger = logging.getLogger(__name__)

# Insurance service base URL (started separately by run.py)
INSURANCE_SERVICE_URL = os.getenv("INSURANCE_SERVICE_URL", "http://localhost:8001")


# ====================================================================
# PYDANTIC MODELS  (copied from api/app.py — keep in sync)
# ====================================================================

class ClientData(BaseModel):
    client_id: Optional[str] = Field(None)
    avg_delay_days: float = Field(..., ge=0)
    payment_instability: float = Field(..., ge=0, le=1)
    credit_utilization: float = Field(default=0.45, ge=0)
    monthly_transaction_count: int = Field(..., ge=0)
    transaction_amount_std: float = Field(..., ge=0)
    high_risk_country_transaction: int = Field(..., ge=0, le=1)
    unusual_night_transaction: int = Field(..., ge=0, le=1)
    address_changed: int = Field(..., ge=0, le=1)
    phone_changed: int = Field(..., ge=0, le=1)
    email_changed: int = Field(..., ge=0, le=1)
    country_changed: int = Field(..., ge=0, le=1)
    income_change_percentage: float = Field(..., ge=0)
    employment_changed: int = Field(..., ge=0, le=1)
    recent_credit_requests: int = Field(default=0, ge=0)

    @field_validator("credit_utilization", mode="before")
    @classmethod
    def set_default_credit_utilization(cls, v):
        if v is None or v == "":
            return 0.45
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "client_id": "CLIENT_12345",
                "avg_delay_days": 15.5,
                "payment_instability": 0.45,
                "credit_utilization": 0.68,
                "monthly_transaction_count": 32,
                "transaction_amount_std": 850.0,
                "high_risk_country_transaction": 1,
                "unusual_night_transaction": 1,
                "address_changed": 1,
                "phone_changed": 0,
                "email_changed": 1,
                "country_changed": 0,
                "income_change_percentage": 75.0,
                "employment_changed": 0,
                "recent_credit_requests": 5,
            }
        }
    )


class RiskPrediction(BaseModel):
    client_id: Optional[str] = None
    risk_probability: float
    risk_category: str
    risk_factors: List[str]


class RiskPredictionWithReport(BaseModel):
    client_id: Optional[str] = None
    risk_probability: float
    risk_category: str
    risk_factors: List[str]
    report_saved: bool
    report_path: Optional[str] = None
    json_path: Optional[str] = None
    report_preview: Optional[str] = None


class BatchClientData(BaseModel):
    clients: List[ClientData]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    lm_studio_available: bool = False
    lm_studio_model: Optional[str] = None
    insurance_service_available: bool = False
    version: str


class CreditFullAnalysisResponse(BaseModel):
    """Réponse unifiée : fraude + assurance + rapport global PDF."""

    request_id: str
    client_id: Optional[str] = None
    generated_at: str

    # ── Fraude ──────────────────────────────────────────────────────
    fraud_risk_probability: float = Field(description="Probabilité de fraude (0–1)")
    fraud_risk_category: str = Field(description="LOW | MEDIUM | HIGH")
    fraud_risk_factors: List[str] = []
    fraud_report_path: Optional[str] = None

    # ── Assurance ───────────────────────────────────────────────────
    insurance_ai_result: str = Field(description="REJECT ou valeur numérique du taux")
    insurance_rating: Optional[float] = Field(None, description="Taux 0.5–3.5 ou None si REJECT")
    insurance_is_reject: bool = False
    insurance_scoring_report: Optional[str] = None

    # ── Rapport global ──────────────────────────────────────────────
    global_report_pdf_path: Optional[str] = None
    global_report_saved: bool = False

    # ── Décision globale ────────────────────────────────────────────
    global_decision: str = Field(description="REFUSÉ | SURVEILLANCE REQUISE | APPROUVÉ SOUS CONDITIONS")


# ====================================================================
# GLOBAL RISK SCORER
# ====================================================================

risk_scorer: Optional[RiskScorer] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global risk_scorer
    try:
        logger.info("Chargement du modèle de détection de fraude...")
        risk_scorer = RiskScorer()
        risk_scorer.load_model_and_scaler()
        logger.info("✓ Modèle fraude chargé — API prête")
    except Exception as e:
        logger.error("Impossible de charger le modèle: %s", e)
        risk_scorer = None
    yield
    logger.info("Arrêt de l'API unifiée.")


# ====================================================================
# FASTAPI APP
# ====================================================================

app = FastAPI(
    title="Unified Credit Analysis API",
    description=(
        "API unifiée : analyse de risque de fraude + analyse assurance médicale. "
        "Utilise LM Studio localement pour les deux modules d'IA."
    ),
    version=API_VERSION,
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

    FastAPI's default encoder may crash if validation error details contain raw bytes.
    """
    cleaned_errors = []
    for err in exc.errors():
        err_copy = dict(err)
        if isinstance(err_copy.get("input"), (bytes, bytearray)):
            err_copy["input"] = "<bytes>"
        cleaned_errors.append(err_copy)
    return JSONResponse(status_code=422, content={"detail": cleaned_errors})


# ====================================================================
# INTERNAL HELPERS
# ====================================================================

def _compute_global_decision(fraud_score: float, ins_reject: bool,
                              ins_rating: Optional[float]) -> str:
    if ins_reject or fraud_score >= 0.75:
        return "REFUSÉ"
    if fraud_score >= 0.40 or (ins_rating and ins_rating >= 2.5):
        return "SURVEILLANCE REQUISE"
    return "APPROUVÉ SOUS CONDITIONS"


async def _run_fraud_pipeline(client_data: ClientData):
    """Exécute le pipeline fraude dans le thread-pool pour ne pas bloquer l'event loop."""
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modèle fraude non disponible.",
        )

    def _sync():
        data_dict = client_data.model_dump(exclude={"client_id"})
        result = risk_scorer.calculate_global_risk(data_dict)
        client_id = client_data.client_id or "UNKNOWN"
        risk_score_pct = result["risk_probability"] * 100

        # Build system_data dict expected by report generator
        alerts = [f for f in result.get("risk_factors", []) if result["risk_probability"] >= 0.4]
        system_data = {
            "risk_score": risk_score_pct,
            "risk_category": result["risk_category"],
            "alert_count": len(alerts),
            "anomaly_count": max(0, len(alerts) - 1),
            "strengths": [],
        }

        llm_analysis: Dict[str, Any] = {}
        report_text = ""
        try:
            # create_llm_analysis expects (risk_score, alerts, anomalies, strengths, client_data)
            llm_analysis = create_llm_analysis(
                risk_score_pct,
                alerts,
                [],
                system_data.get("strengths", []),
                data_dict,
            )
            report_text = generate_llm_report(data_dict, system_data, llm_analysis)
            # generate_full_report() wraps generate_llm_report(); avoid calling the LLM twice.
            full_report = report_text
        except Exception as exc:
            logger.warning("LLM fraude indisponible: %s", exc)
            full_report = f"Score de risque: {risk_score_pct:.1f}% — {result['risk_category']}\n"
            full_report += "\n".join(result.get("risk_factors", []))

        # Save TXT report
        report_path = None
        json_path = None
        try:
            report_path = save_report(client_id, full_report)
            json_path = save_analysis_json(client_id, {
                "client_data": data_dict,
                "system_data": system_data,
                "llm_analysis": llm_analysis,
            })
        except Exception as exc:
            logger.warning("Impossible de sauvegarder rapport fraude: %s", exc)

        return {
            "result": result,
            "client_id": client_id,
            "system_data": system_data,
            "llm_analysis": llm_analysis,
            "full_report": full_report,
            "report_path": report_path,
            "json_path": json_path,
        }

    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync)


async def _run_insurance_pipeline(
    file_bytes: bytes, filename: str, content_type: str, request_id: str
) -> Dict[str, Any]:
    """Appelle le service assurance (port 8001) via HTTP."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            resp = await client.post(
                f"{INSURANCE_SERVICE_URL}/analyze",
                data={"request_id": request_id},
                files={"file": (filename, file_bytes, content_type)},
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.ConnectError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Service assurance (port 8001) injoignable. "
                    "Vérifiez que run.py a démarré les deux services."
                ),
            )
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Erreur service assurance: {exc.response.text}",
            )


# ====================================================================
# ENDPOINTS — FRAUDE (repris de api/app.py)
# ====================================================================

@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Unified Credit Analysis API",
        "version": API_VERSION,
        "endpoints": {
            "health": "/health",
            "predict": "/predict",
            "predict_with_report": "/predict-with-report",
            "credit_full_analysis": "/credit-full-analysis",
            "batch_predict": "/predict/batch",
            "docs": "/docs",
        },
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    lm_available = False
    lm_model = None
    try:
        analyzer = LLMRiskAnalyzer()
        lm_available = analyzer.is_available()
        if lm_available:
            lm_model = analyzer.model
    except Exception:
        pass

    ins_available = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{INSURANCE_SERVICE_URL}/health")
            ins_available = resp.status_code == 200
    except Exception:
        pass

    return {
        "status": "healthy",
        "model_loaded": risk_scorer is not None and risk_scorer.is_loaded,
        "lm_studio_available": lm_available,
        "lm_studio_model": lm_model,
        "insurance_service_available": ins_available,
        "version": API_VERSION,
    }


@app.post("/predict", response_model=RiskPrediction, tags=["Fraude"])
async def predict_risk(client_data: ClientData):
    """Prédiction rapide du risque de fraude (sans rapport)."""
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(status_code=503, detail="Modèle non disponible.")

    data_dict = client_data.model_dump(exclude={"client_id"})
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, risk_scorer.predict, data_dict)
    return {
        "client_id": client_data.client_id,
        "risk_probability": result["risk_probability"],
        "risk_category": result["risk_category"],
        "risk_factors": result["risk_factors"],
    }


@app.post("/predict-with-report", response_model=RiskPredictionWithReport, tags=["Fraude"])
async def predict_with_report(client_data: ClientData):
    """Prédiction fraude complète avec rapport LLM (TXT + JSON)."""
    fraud = await _run_fraud_pipeline(client_data)
    result = fraud["result"]
    return {
        "client_id": fraud["client_id"],
        "risk_probability": result["risk_probability"],
        "risk_category": result["risk_category"],
        "risk_factors": result.get("risk_factors", []),
        "report_saved": fraud["report_path"] is not None,
        "report_path": fraud["report_path"],
        "json_path": fraud["json_path"],
        "report_preview": (fraud["full_report"] or "")[:500],
    }


@app.post("/predict/batch", tags=["Fraude"])
async def batch_predict(batch: BatchClientData):
    """Prédictions en lot (sans rapport)."""
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(status_code=503, detail="Modèle non disponible.")

    results = []
    for cd in batch.clients:
        data_dict = cd.model_dump(exclude={"client_id"})
        loop = asyncio.get_event_loop()
        r = await loop.run_in_executor(None, risk_scorer.predict, data_dict)
        results.append({
            "client_id": cd.client_id,
            "risk_probability": r["risk_probability"],
            "risk_category": r["risk_category"],
            "risk_factors": r.get("risk_factors", []),
        })
    return {"predictions": results, "count": len(results)}


# ====================================================================
# ENDPOINT PRINCIPAL — ANALYSE CRÉDIT COMPLÈTE
# ====================================================================

@app.post(
    "/credit-full-analysis",
    response_model=CreditFullAnalysisResponse,
    tags=["Analyse Crédit Complète"],
    summary="Analyse crédit complète : fraude + assurance médicale + rapport PDF global",
    description=(
        "Lance en **parallèle** l'analyse de risque de fraude (ML + LLM) et l'analyse "
        "du dossier médical (OCR + LM Studio), puis génère un **rapport PDF global structuré**.\n\n"
        "**Form fields attendus :**\n"
        "- `client_data_json` : données client sérialisées en JSON (string)\n"
        "- `medical_file` : fichier PDF ou image du dossier médical\n"
        "- `request_id` : identifiant unique de la demande (optionnel)\n"
    ),
)
async def credit_full_analysis(
    client_data_json: str = Form(
        ...,
        description="Données client en JSON (même structure que /predict)",
        examples={
            "default": {
                "summary": "Exemple minimal",
                "value": (
                    '{"client_id":"CL001","avg_delay_days":15,"payment_instability":0.4,'
                    '"monthly_transaction_count":20,"transaction_amount_std":500,'
                    '"high_risk_country_transaction":0,"unusual_night_transaction":0,'
                    '"address_changed":0,"phone_changed":0,"email_changed":0,'
                    '"country_changed":0,"income_change_percentage":10,'
                    '"employment_changed":0}'
                ),
            }
        },
    ),
    medical_file: Optional[UploadFile] = File(
        default=None,
        description="Dossier médical (PDF, PNG, JPG) — champ principal",
    ),
    file: Optional[UploadFile] = File(
        default=None,
        description="Alias de medical_file (compatibilité clients)",
    ),
    request_id: str = Form(
        default="",
        description="Identifiant de la demande (auto-généré si vide)",
    ),
):
    # ── Parse & validate client data ────────────────────────────────
    try:
        raw = json.loads(client_data_json)
        client_data = ClientData.model_validate(raw)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"client_data_json invalide: {exc}",
        )

    # ── Auto request_id ─────────────────────────────────────────────
    if not request_id:
        request_id = f"REQ_{client_data.client_id or 'X'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    logger.info("[%s] Démarrage analyse crédit complète — client=%s", request_id, client_data.client_id)

    # ── Read file bytes (before async gather) ───────────────────────
    # Support both `medical_file` and `file` form names.
    chosen_file = medical_file or file
    if chosen_file is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Missing file: provide 'medical_file' (or 'file') in multipart/form-data.",
        )

    file_bytes = await chosen_file.read()
    filename = chosen_file.filename or "document"
    content_type = chosen_file.content_type or "application/octet-stream"

    # ── Run both pipelines in PARALLEL ──────────────────────────────
    fraud_task = _run_fraud_pipeline(client_data)
    insurance_task = _run_insurance_pipeline(file_bytes, filename, content_type, request_id)

    fraud_output, insurance_output = await asyncio.gather(
        fraud_task, insurance_task, return_exceptions=True
    )

    # ── Handle pipeline errors gracefully ───────────────────────────
    if isinstance(fraud_output, Exception):
        logger.error("[%s] Erreur pipeline fraude: %s", request_id, fraud_output)
        raise HTTPException(status_code=500, detail=f"Erreur pipeline fraude: {fraud_output}")
    if isinstance(insurance_output, Exception):
        logger.error("[%s] Erreur pipeline assurance: %s", request_id, insurance_output)
        raise HTTPException(status_code=502, detail=f"Erreur pipeline assurance: {insurance_output}")

    # ── Unpack results ───────────────────────────────────────────────
    fraud_result = fraud_output["result"]
    fraud_system_data = fraud_output["system_data"]
    fraud_llm_analysis = fraud_output["llm_analysis"]
    fraud_report_path = fraud_output.get("report_path")
    client_data_dict = client_data.model_dump(exclude={"client_id"})

    ins_ai_result = insurance_output.get("ai_result") or "N/A"
    ins_rating = insurance_output.get("rating")
    ins_is_reject = bool(insurance_output.get("is_reject", False))
    ins_scoring_report = insurance_output.get("scoring_report") or ""

    # ── Global decision ─────────────────────────────────────────────
    global_decision = _compute_global_decision(
        fraud_result["risk_probability"], ins_is_reject, ins_rating
    )

    # ── Generate global PDF report ───────────────────────────────────
    pdf_path = None
    pdf_saved = False
    try:
        def _build_pdf():
            return save_global_report_pdf(
                client_id=client_data.client_id or "UNKNOWN",
                client_data=client_data_dict,
                fraud_system_data=fraud_system_data,
                fraud_llm_analysis=fraud_llm_analysis,
                insurance_result={
                    "ai_result": ins_ai_result,
                    "rating": ins_rating,
                    "is_reject": ins_is_reject,
                    "scoring_report": ins_scoring_report,
                    "rejection_report": insurance_output.get("rejection_report", ""),
                    "flags": insurance_output.get("flags", []),
                    "warnings": insurance_output.get("warnings", []),
                    "extraction_method": insurance_output.get("extraction_method", "N/A"),
                },
                output_dir="reports",
            )

        loop = asyncio.get_running_loop()
        pdf_path = await loop.run_in_executor(None, _build_pdf)
        pdf_saved = True
        logger.info("[%s] Rapport PDF global généré: %s", request_id, pdf_path)
    except Exception as exc:
        logger.warning("[%s] Erreur génération PDF global: %s", request_id, exc)

    # ── Return combined response ─────────────────────────────────────
    return CreditFullAnalysisResponse(
        request_id=request_id,
        client_id=client_data.client_id,
        generated_at=datetime.now().isoformat(),
        # Fraud
        fraud_risk_probability=fraud_result["risk_probability"],
        fraud_risk_category=fraud_result["risk_category"],
        fraud_risk_factors=fraud_result.get("risk_factors", []),
        fraud_report_path=fraud_report_path,
        # Insurance
        insurance_ai_result=ins_ai_result,
        insurance_rating=ins_rating,
        insurance_is_reject=ins_is_reject,
        insurance_scoring_report=ins_scoring_report,
        # Global PDF
        global_report_pdf_path=pdf_path,
        global_report_saved=pdf_saved,
        # Decision
        global_decision=global_decision,
    )


# ====================================================================
# ENTRYPOINT (utilisé seulement en développement direct)
# ====================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("unified_app:app", host="0.0.0.0", port=8000, reload=False)
