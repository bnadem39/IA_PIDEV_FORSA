"""
Configuration — Credit Insurance AI Microservice
All settings are overridable via environment variables.
If a .env file is present in insurance_ai/ it is loaded automatically.
"""

import os
from pathlib import Path

# Load .env if present (no error if missing)
try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv(Path(__file__).parent / ".env", override=False)
except ImportError:
    pass  # python-dotenv not installed — rely on real env vars

# ====================================================================
# PATHS
# ====================================================================

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR.parent / "uploads"))
ARTIFACTS_DIR = Path(os.getenv("ARTIFACTS_DIR", BASE_DIR.parent / "artifacts"))

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

# ====================================================================
# LM STUDIO — same pattern as existing fraud detection agent
# ====================================================================

LM_STUDIO_BASE_URL: str = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_API_KEY: str = os.getenv("LM_STUDIO_API_KEY", "lm-studio")
LM_STUDIO_MODEL: str = os.getenv("LM_STUDIO_MODEL", "")       # empty = auto-detect
LM_STUDIO_TIMEOUT: int = int(os.getenv("LM_STUDIO_TIMEOUT", "120"))
LM_STUDIO_MAX_TOKENS_SCORE: int = 8          # only 1 token needed for score/REJECT
LM_STUDIO_TEMPERATURE_SCORE: float = 0.0    # fully deterministic for scoring
LM_STUDIO_MAX_TOKENS_REPORT: int = int(os.getenv("LM_STUDIO_MAX_TOKENS_REPORT", "512"))
LM_STUDIO_TEMPERATURE_REPORT: float = float(os.getenv("LM_STUDIO_TEMPERATURE_REPORT", "0.3"))

# ====================================================================
# BUSINESS RULES
# ====================================================================

RATING_MIN: float = 0.5
RATING_MAX: float = 3.5
REJECT_TOKEN: str = "REJECT"
MAX_LLM_RETRIES: int = int(os.getenv("MAX_LLM_RETRIES", "3"))

# OCR
TESSERACT_CMD: str = os.getenv(
    "TESSERACT_CMD",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
OCR_CONFIDENCE_THRESHOLD: float = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.6"))
MAX_TEXT_CHARS: int = int(os.getenv("MAX_TEXT_CHARS", "8000"))   # cap prompt size

# ====================================================================
# API
# ====================================================================

AI_SERVICE_HOST: str = os.getenv("AI_SERVICE_HOST", "0.0.0.0")
AI_SERVICE_PORT: int = int(os.getenv("AI_SERVICE_PORT", "8001"))
AI_SERVICE_TITLE: str = "Credit Insurance AI Service"
AI_SERVICE_VERSION: str = "1.0.0"

# Allowed upload MIME types
ALLOWED_MIME_TYPES: list[str] = [
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "image/bmp",
    "image/webp",
]
MAX_UPLOAD_BYTES: int = int(os.getenv("MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))  # 20 MB
