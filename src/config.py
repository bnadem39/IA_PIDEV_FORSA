"""
Configuration Module
Centralized configuration for the fraud detection system
"""

from pathlib import Path
from typing import List
import os

# ====================================================================
# PROJECT PATHS
# ====================================================================

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"

DATASET_PATH = DATA_DIR / "synthetic_dataset.json"
MODEL_PATH = MODELS_DIR / "global_risk_model.pkl"
SCALER_PATH = MODELS_DIR / "scaler.pkl"

# ====================================================================
# FEATURE CONFIGURATION
# ====================================================================

# All features used for training (excluding client_id and label)
FEATURE_COLUMNS: List[str] = [
    # Behavioral Features
    "avg_delay_days",
    "payment_instability",
    "credit_utilization",
    
    # Transaction Features
    "monthly_transaction_count",
    "transaction_amount_std",
    "high_risk_country_transaction",
    "unusual_night_transaction",
    
    # Profile Change Features
    "address_changed",
    "phone_changed",
    "email_changed",
    "country_changed",
    "income_change_percentage",
    "employment_changed",
    "recent_credit_requests",
]

TARGET_COLUMN: str = "label"
ID_COLUMN: str = "client_id"

# ====================================================================
# MODEL CONFIGURATION
# ====================================================================

# Model hyperparameters
MODEL_PARAMS = {
    "n_estimators": 200,
    "max_depth": 15,
    "min_samples_split": 10,
    "min_samples_leaf": 5,
    "random_state": 42,
    "n_jobs": -1,
    "class_weight": "balanced"
}

# Train-test split ratio
TEST_SIZE: float = 0.2
RANDOM_STATE: int = 42

# ====================================================================
# RISK SCORING CONFIGURATION
# ====================================================================

# Risk category thresholds
RISK_THRESHOLDS = {
    "HIGH": 0.75,
    "MEDIUM": 0.40,
    "LOW": 0.0
}

# ====================================================================
# API CONFIGURATION
# ====================================================================

API_TITLE = "Fraud Detection Risk Scoring API"
API_DESCRIPTION = "Unified global risk model for fraud detection"
API_VERSION = "1.0.0"
API_HOST = "0.0.0.0"
API_PORT = 8000

# ====================================================================
# FEATURE ENGINEERING CONFIGURATION
# ====================================================================

# Features to normalize (continuous numerical features)
FEATURES_TO_NORMALIZE: List[str] = [
    "avg_delay_days",
    "payment_instability",
    "credit_utilization",
    "monthly_transaction_count",
    "transaction_amount_std",
    "income_change_percentage",
    "recent_credit_requests",
]

# Binary features (no normalization needed)
BINARY_FEATURES: List[str] = [
    "high_risk_country_transaction",
    "unusual_night_transaction",
    "address_changed",
    "phone_changed",
    "email_changed",
    "country_changed",
    "employment_changed",
]

# ====================================================================
# LM STUDIO CONFIGURATION (Local LLM)
# ====================================================================

LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY", "lm-studio")  # LM Studio n'exige pas de clé
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "")  # Vide = auto-detect le modèle chargé
LM_STUDIO_TIMEOUT = int(os.getenv("LM_STUDIO_TIMEOUT", "120"))  # Timeout en secondes
LM_STUDIO_MAX_TOKENS = int(os.getenv("LM_STUDIO_MAX_TOKENS", "4096"))
LM_STUDIO_TEMPERATURE = float(os.getenv("LM_STUDIO_TEMPERATURE", "0.3"))

# ====================================================================
# LOGGING CONFIGURATION
# ====================================================================

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"

# API Retry (simple defaults)
API_MAX_RETRIES = int(os.getenv("API_MAX_RETRIES", "3"))
API_RETRY_DELAY = int(os.getenv("API_RETRY_DELAY", "2"))
