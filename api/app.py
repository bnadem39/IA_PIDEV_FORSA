"""
FastAPI Application for Fraud Detection Risk Scoring
Production-ready REST API for real-time fraud risk predictions
"""

from fastapi import FastAPI, HTTPException, status, File, UploadFile, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
import sys
from pathlib import Path
import logging
import json

# Add src to path to import modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import API_TITLE, API_DESCRIPTION, API_VERSION, API_HOST, API_PORT
from risk_scoring import RiskScorer
from llm_analyzer import create_llm_analysis, generate_llm_report, LLMRiskAnalyzer
from report_generator import generate_full_report, save_report, save_analysis_json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


UPLOADS_DIR = Path(__file__).parent.parent / "uploads" / "health-reports"

# ====================================================================
# PYDANTIC MODELS
# ====================================================================

class ClientData(BaseModel):
    """Input model for client data"""
    
    # Optional client identifier
    client_id: Optional[str] = Field(None, description="Unique client identifier")
    
    # Behavioral Features
    avg_delay_days: float = Field(..., ge=0, description="Average payment delay in days")
    payment_instability: float = Field(..., ge=0, le=1, description="Payment instability score (0-1)")
    credit_utilization: float = Field(default=0.45, ge=0, description="Credit utilization ratio (0-1+, optional, default=0.45 if not provided)")
    
    @field_validator('credit_utilization', mode='before')
    @classmethod
    def set_default_credit_utilization(cls, v):
        """Set default value if None or missing"""
        if v is None or v == '':
            return 0.45
        return v
    
    # Transaction Features
    monthly_transaction_count: int = Field(..., ge=0, description="Number of transactions per month")
    transaction_amount_std: float = Field(..., ge=0, description="Standard deviation of transaction amounts")
    high_risk_country_transaction: int = Field(..., ge=0, le=1, description="Has high-risk country transaction (0 or 1)")
    unusual_night_transaction: int = Field(..., ge=0, le=1, description="Has unusual night transaction (0 or 1)")
    
    # Profile Change Features
    address_changed: int = Field(..., ge=0, le=1, description="Address changed recently (0 or 1)")
    phone_changed: int = Field(..., ge=0, le=1, description="Phone number changed recently (0 or 1)")
    email_changed: int = Field(..., ge=0, le=1, description="Email changed recently (0 or 1)")
    country_changed: int = Field(..., ge=0, le=1, description="Country changed recently (0 or 1)")
    income_change_percentage: float = Field(..., ge=0, description="Income change percentage")
    employment_changed: int = Field(..., ge=0, le=1, description="Employment changed recently (0 or 1)")
    recent_credit_requests: int = Field(default=0, ge=0, description="Number of credit requests in last 30 days")
    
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
                "recent_credit_requests": 5
            }
        }
    )


class RiskPrediction(BaseModel):
    """Output model for risk prediction"""

    client_id: Optional[str] = Field(None, description="Client identifier (if provided)")
    risk_probability: float = Field(..., description="Fraud risk probability (0 to 1)")
    risk_category: str = Field(..., description="Risk category: LOW, MEDIUM, or HIGH")
    risk_factors: List[str] = Field(..., description="Top contributing risk factors")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "client_id": "CLIENT_12345",
                "risk_probability": 0.8234,
                "risk_category": "HIGH",
                "risk_factors": ["payment_instability", "avg_delay_days", "income_change_percentage"]
            }
        }
    )


class BatchClientData(BaseModel):
    """Input model for batch predictions"""
    
    clients: List[ClientData] = Field(..., description="List of client data to score")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "clients": [
                    {
                        "client_id": "CLIENT_001",
                        "avg_delay_days": 2.5,
                        "payment_instability": 0.12,
                        # ... other features
                    },
                    {
                        "client_id": "CLIENT_002",
                        "avg_delay_days": 28.0,
                        "payment_instability": 0.75,
                        # ... other features
                    }
                ]
            }
        }
    )


class HealthResponse(BaseModel):
    """Health check response"""
    
    status: str = Field(..., description="API status")
    model_loaded: bool = Field(..., description="Whether model is loaded")
    lm_studio_available: bool = Field(False, description="Whether LM Studio is available")
    lm_studio_model: Optional[str] = Field(None, description="LM Studio model name")
    version: str = Field(..., description="API version")


class RiskPredictionWithReport(BaseModel):
    """Output model for risk prediction with full report"""
    
    client_id: Optional[str] = Field(None, description="Client identifier")
    risk_probability: float = Field(..., description="Fraud risk probability (0 to 1)")
    risk_category: str = Field(..., description="Risk category: LOW, MEDIUM, or HIGH")
    risk_factors: List[str] = Field(..., description="Top contributing risk factors")
    report_saved: bool = Field(..., description="Whether report was saved to disk")
    report_path: Optional[str] = Field(None, description="Path to saved report")
    json_path: Optional[str] = Field(None, description="Path to saved JSON analysis")
    report_preview: Optional[str] = Field(None, description="Preview of the generated report (first 500 chars)")


# ====================================================================
# FASTAPI APPLICATION
# ====================================================================

# Global risk scorer instance
risk_scorer: Optional[RiskScorer] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    global risk_scorer
    
    # Startup
    try:
        logger.info("Loading fraud detection model...")
        risk_scorer = RiskScorer()
        risk_scorer.load_model_and_scaler()
        logger.info("✓ Model loaded successfully - API ready to serve predictions")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        logger.error("API will start but predictions will not be available")
        risk_scorer = None
    
    yield
    
    # Shutdown (cleanup if needed)
    logger.info("Shutting down API...")


app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return a JSON-safe 422 response.

    Some clients send multipart payloads (PDF + JSON). FastAPI's default encoder
    may crash when the validation error contains raw bytes in the 'input' field.
    """
    cleaned_errors = []
    for err in exc.errors():
        err_copy = dict(err)
        if isinstance(err_copy.get("input"), (bytes, bytearray)):
            err_copy["input"] = "<bytes>"
        cleaned_errors.append(err_copy)
    return JSONResponse(status_code=422, content={"detail": cleaned_errors})


# ====================================================================
# API ENDPOINTS
# ====================================================================

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": "Fraud Detection Risk Scoring API",
        "version": API_VERSION,
        "endpoints": {
            "health": "/health",
            "predict": "/predict",
            "predict_with_report": "/predict-with-report",
            "batch_predict": "/predict/batch",
            "docs": "/docs"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Health check endpoint
    
    Returns API status, model availability, and LM Studio status
    """
    # Check LM Studio availability
    lm_available = False
    lm_model = None
    try:
        analyzer = LLMRiskAnalyzer()
        lm_available = analyzer.is_available()
        if lm_available:
            lm_model = analyzer.model
    except Exception:
        pass

    return {
        "status": "healthy",
        "model_loaded": risk_scorer is not None and risk_scorer.is_loaded,
        "lm_studio_available": lm_available,
        "lm_studio_model": lm_model,
        "version": API_VERSION
    }


@app.post("/credit-full-analysis", response_model=RiskPredictionWithReport, tags=["Prediction"])
async def credit_full_analysis(
    client_data_json: str = Form(...),
    medical_file: Optional[UploadFile] = File(None),
    request_id: Optional[str] = Form(None),
):
    """Spring-friendly endpoint (multipart/form-data).

    Expected fields:
    - client_data_json: JSON string containing the client features
    - medical_file: optional PDF (or other) uploaded file
    - request_id: optional correlation id

    This delegates to `/predict-with-report` after parsing/validating the JSON.
    """
    try:
        payload = json.loads(client_data_json)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid client_data_json (must be JSON string). Error: {e}",
        )

    # Validate JSON against the same schema as /predict-with-report
    try:
        client_data = ClientData.model_validate(payload)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"client_data_json validation failed: {e}",
        )

    # Save the uploaded file (if any)
    if medical_file is not None:
        try:
            UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = Path(medical_file.filename or "medical_file").name
            prefix = (request_id or payload.get("client_id") or "UNKNOWN").replace("/", "_").replace("\\", "_")
            dest_path = UPLOADS_DIR / f"{prefix}_{safe_name}"

            file_bytes = await medical_file.read()
            with open(dest_path, "wb") as f:
                f.write(file_bytes)

            logger.info(f"💾 Uploaded medical_file saved: {dest_path}")
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save uploaded medical_file: {e}",
            )

    return await predict_with_report(client_data)


@app.post("/predict", response_model=RiskPrediction, tags=["Prediction"])
async def predict_risk(client_data: ClientData):
    """
    Predict fraud risk for a single client
    
    Returns:
    - risk_probability: Probability of fraud (0 to 1)
    - risk_category: LOW, MEDIUM, or HIGH
    - risk_factors: Top contributing factors
    
    Example request:
    ```json
    {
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
        "recent_credit_requests": 5
    }
    ```
    Note: credit_utilization is optional (default: 0.45 if not provided)
    """
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Please check server logs."
        )
    
    try:
        # Convert Pydantic model to dict
        client_dict = client_data.model_dump()
        
        # Ensure credit_utilization is present (required by model)
        if 'credit_utilization' not in client_dict or client_dict['credit_utilization'] is None:
            client_dict['credit_utilization'] = 0.45
            logger.info(f"Auto-filled credit_utilization=0.45 for {client_dict.get('client_id', 'unknown')}")
        
        # Get prediction
        result = risk_scorer.calculate_global_risk(client_dict)
        
        logger.info(f"Prediction for {client_dict.get('client_id', 'unknown')}: "
                   f"{result['risk_category']} ({result['risk_probability']:.4f})")
        
        return result
    
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@app.post("/predict-with-report", response_model=RiskPredictionWithReport, tags=["Prediction"])
async def predict_with_report(client_data: ClientData):
    """
    Predict fraud risk for a single client AND generate full analysis report
    
    This endpoint:
    1. Calculates risk score and probability
    2. Generates detailed analysis JSON via LM Studio
    3. Generates full text report via LM Studio
    4. Saves report and JSON to disk
    5. Returns prediction + report paths
    
    LM Studio MUST be running. No fallback.
    Perfect for integration with Spring Boot backend on port 8089.
    
    Example request:
    ```json
    {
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
        "recent_credit_requests": 5
    }
    ```
    Note: credit_utilization is optional (default: 0.45 if not provided)
    """
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Please check server logs."
        )
    
    try:
        # Convert Pydantic model to dict
        client_dict = client_data.model_dump()
        client_id = client_dict.get('client_id', 'UNKNOWN')
        
        # DEBUG: Log all keys in client_dict
        logger.info(f"DEBUG: client_dict keys: {list(client_dict.keys())}")
        logger.info(f"DEBUG: credit_utilization value: {client_dict.get('credit_utilization', 'KEY_MISSING')}")
        
        # Ensure credit_utilization is present (required by model)
        if 'credit_utilization' not in client_dict or client_dict['credit_utilization'] is None:
            client_dict['credit_utilization'] = 0.45
            logger.info(f"Auto-filled credit_utilization=0.45 for client {client_id}")
        
        logger.info(f"🔄 Processing request with report generation for client: {client_id}")
        
        # Step 1: Get risk prediction
        result = risk_scorer.calculate_global_risk(client_dict)
        risk_score = result['risk_probability'] * 100  # Convert to percentage
        
        logger.info(f"📊 Risk score calculated: {risk_score:.2f}% ({result['risk_category']})")
        
        # Step 2: Build alerts, anomalies, strengths from features
        alerts = []
        anomalies = []
        strengths = []
        
        # Generate alerts based on features
        if client_dict.get('avg_delay_days', 0) > 15:
            alerts.append(f"Retards de paiement élevés ({client_dict['avg_delay_days']:.1f} jours en moyenne)")
        
        if client_dict.get('payment_instability', 0) > 0.5:
            alerts.append(f"Instabilité de paiement importante ({client_dict['payment_instability']:.2f})")
        
        if client_dict.get('high_risk_country_transaction', 0) == 1:
            anomalies.append("Transactions depuis des pays à haut risque")
        
        if client_dict.get('unusual_night_transaction', 0) == 1:
            anomalies.append("Transactions nocturnes inhabituelles")
        
        # Profile change anomalies
        profile_changes = sum([
            client_dict.get('address_changed', 0),
            client_dict.get('phone_changed', 0),
            client_dict.get('email_changed', 0),
            client_dict.get('country_changed', 0),
            client_dict.get('employment_changed', 0)
        ])
        
        if profile_changes >= 3:
            anomalies.append(f"Modifications multiples du profil ({profile_changes} changements récents)")
        
        if client_dict.get('income_change_percentage', 0) > 100:
            anomalies.append(f"Changement de revenu suspect ({client_dict['income_change_percentage']:.1f}%)")
        
        # Credit request velocity
        credit_reqs = client_dict.get('recent_credit_requests', 0)
        if credit_reqs >= 5:
            alerts.append(f"Demandes de crédit multiples en peu de temps ({credit_reqs} demandes récentes)")
        elif credit_reqs >= 3:
            anomalies.append(f"Nombre élevé de demandes de crédit récentes ({credit_reqs})")
        
        # Strengths
        if client_dict.get('avg_delay_days', 0) < 5:
            strengths.append("Paiements réguliers et à temps")
        
        if client_dict.get('payment_instability', 0) < 0.2:
            strengths.append("Comportement de paiement stable")
        
        if client_dict.get('monthly_transaction_count', 0) > 20:
            strengths.append("Client actif avec transactions régulières")
        
        logger.debug(f"📋 Generated {len(alerts)} alerts, {len(anomalies)} anomalies, {len(strengths)} strengths")
        
        # Step 3: Generate analysis using LM Studio
        llm_analysis = create_llm_analysis(
            risk_score=risk_score,
            alerts=alerts,
            anomalies=anomalies,
            strengths=strengths,
            client_data=client_dict
        )
        
        provider = llm_analysis.get('metadata', {}).get('provider', 'unknown')
        logger.info(f"✅ Analysis generated successfully (provider: {provider})")
        
        # Step 4: Prepare system data for report
        system_data = {
            'client_id': client_id,
            'risk_score': risk_score,
            'risk_category': result['risk_category'],
            'alerts': alerts,
            'alert_count': len(alerts),
            'anomalies': anomalies,
            'anomaly_count': len(anomalies),
            'strengths': strengths,
            'client_data': client_dict
        }
        
        # Step 5: Generate full report
        report_text = generate_full_report(client_dict, system_data, llm_analysis)
        
        logger.info(f"📄 Report generated ({len(report_text)} characters)")
        
        # Step 6: Save report and JSON
        try:
            report_path = save_report(client_id, report_text)
            json_path = save_analysis_json(client_id, {
                'client_data': client_dict,
                'system_data': system_data,
                'llm_analysis': llm_analysis,
                'risk_prediction': result
            })
            
            logger.info(f"💾 Report saved: {report_path}")
            logger.info(f"💾 JSON saved: {json_path}")
            
            report_saved = True
        except Exception as save_error:
            logger.error(f"❌ Error saving reports: {save_error}")
            report_path = None
            json_path = None
            report_saved = False
        
        # Step 7: Create preview (first 500 chars)
        report_preview = report_text[:500] + "..." if len(report_text) > 500 else report_text
        
        logger.info(f"✅ Complete! Prediction + Report generated for {client_id}")
        
        return {
            "client_id": client_id,
            "risk_probability": result['risk_probability'],
            "risk_category": result['risk_category'],
            "risk_factors": result['risk_factors'],
            "report_saved": report_saved,
            "report_path": report_path,
            "json_path": json_path,
            "report_preview": report_preview
        }
    
    except ConnectionError as ce:
        logger.error(f"❌ LM Studio non disponible : {ce}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "LM Studio n'est pas accessible. "
                "Vérifiez que LM Studio est démarré sur http://localhost:1234 "
                "et qu'un modèle est chargé."
            ),
        )
    except Exception as e:
        logger.error(f"❌ Error in predict-with-report: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Report generation failed: {str(e)}"
        )


@app.post("/predict/batch", tags=["Prediction"])
async def batch_predict_risk(batch_data: BatchClientData):
    """
    Predict fraud risk for multiple clients in batch
    
    Returns list of predictions for each client
    """
    if risk_scorer is None or not risk_scorer.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Please check server logs."
        )
    
    try:
        # Convert Pydantic models to dicts
        clients_dicts = [client.model_dump() for client in batch_data.clients]
        
        # Ensure credit_utilization is present for all clients
        for client_dict in clients_dicts:
            if 'credit_utilization' not in client_dict or client_dict['credit_utilization'] is None:
                client_dict['credit_utilization'] = 0.45
        
        # Get batch predictions
        results = risk_scorer.batch_score(clients_dicts)
        
        logger.info(f"Batch prediction completed for {len(results)} clients")
        
        return {
            "predictions": results,
            "total_clients": len(results)
        }
    
    except Exception as e:
        logger.error(f"Batch prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch prediction failed: {str(e)}"
        )


# ====================================================================
# RUN APPLICATION
# ====================================================================

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting Fraud Detection API on {API_HOST}:{API_PORT}")
    
    uvicorn.run(
        "app:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,  # Enable auto-reload during development
        log_level="info"
    )
