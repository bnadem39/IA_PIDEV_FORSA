"""
AI Analysis Pipeline — Credit Insurance
Orchestrates the full flow:
  extraction → preprocessing → LLM score call → validation → (REJECT ⇒ report call)
"""

import json
import logging
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import ARTIFACTS_DIR, MAX_LLM_RETRIES, REJECT_TOKEN
from extractor import ExtractionResult, extract_document
from preprocessor import PreprocessResult, preprocess
from validator import ValidationResult, validate_llm_output
from llm_client import InsuranceLLMClient

logger = logging.getLogger(__name__)


# ====================================================================
# ANALYSIS STATUSES
# ====================================================================

class AnalysisStatus:
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    INVALID_LLM_OUTPUT = "INVALID_LLM_OUTPUT"
    LM_UNAVAILABLE = "LM_UNAVAILABLE"
    OCR_FAILED = "OCR_FAILED"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"


# ====================================================================
# RESULT DATACLASS
# ====================================================================

# ====================================================================
# RATING CATEGORY HELPER
# ====================================================================

def _rating_category(rating: float) -> str:
    """Map numeric rating to human label for scoring report."""
    if rating <= 0.5:
        return "Aucune maladie / bilan normal"
    elif rating <= 2.0:
        return "Problème de santé mineur"
    elif rating <= 3.5:
        return "Maladie chronique modérée"
    return "Inconnu"


def _build_scoring_report(
    is_reject: bool,
    rating: Optional[float],
    rejection_report: Optional[str],
    request_id: str,
    analysis_id: str,
    created_at: str,
    warnings: list[str],
) -> str:
    """
    Build the canonical scoring report string that the Spring Boot backend
    writes directly into the ScoreResult / risk report.

    - REJECT  → clearly states health refusal + LLM explanation
    - Numeric → states the attributed rate + business category
    """
    sep = "=" * 72
    lines = [
        sep,
        "RAPPORT DE SCORING — ASSURANCE CRÉDIT",
        sep,
        f"Demande        : {request_id}",
        f"Analyse ID     : {analysis_id}",
        f"Date           : {created_at}",
        "",
    ]

    if is_reject:
        lines += [
            "DÉCISION IA    : REJETÉ",
            "MOTIF          : Raison de santé",
            "",
            "─" * 72,
            "JUSTIFICATION MÉDICALE (générée par IA — revue agent obligatoire)",
            "─" * 72,
            rejection_report
            if rejection_report
            else "(Aucune justification générée — saisie manuelle par l'agent requise.)",
            "",
            "─" * 72,
            "⚠  Ce crédit est REJETÉ pour motif de santé selon l'analyse du rapport",
            "   médical. La décision finale appartient à l'agent.",
        ]
    else:
        category = _rating_category(rating or 0.5)
        lines += [
            f"DÉCISION IA    : TAUX ATTRIBUÉ",
            f"TAUX           : {rating}",
            f"CATÉGORIE      : {category}",
            "",
            "─" * 72,
            "INTERPRÉTATION",
            "─" * 72,
            f"Le rapport médical a été analysé par le système IA.",
            f"Taux de surprime santé recommandé : {rating} (plage 0.5 – 3.5).",
            f"Catégorie de risque santé         : {category}.",
            "",
            "La validation finale appartient à l'agent.",
        ]

    if warnings:
        lines += ["", "─" * 72, "AVERTISSEMENTS", "─" * 72]
        lines += [f"• {w}" for w in warnings]

    lines += ["", sep, "FIN DU RAPPORT", sep]
    return "\n".join(lines)


# ====================================================================
# RESULT DATACLASS
# ====================================================================

@dataclass
class AnalysisResult:
    analysis_id: str
    request_id: str
    status: str
    ai_result: Optional[str]           # "REJECT" | "1.5" | None
    rating: Optional[float]            # float when not REJECT, None otherwise
    is_reject: bool
    rejection_report: Optional[str]    # raw LLM paragraph (REJECT only)
    scoring_report: str                # ← formatted report for backend ScoreResult
    extraction_method: str
    ocr_confidence: Optional[float]
    low_ocr_confidence: bool
    flags: list[str]
    warnings: list[str]
    error: Optional[str]
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


# ====================================================================
# PIPELINE
# ====================================================================

class InsurancePipeline:
    """
    Stateless pipeline. One instance can be reused for multiple requests.
    The LLM client is created once and reused.
    """

    def __init__(self, llm_client: Optional[InsuranceLLMClient] = None) -> None:
        self._llm = llm_client or InsuranceLLMClient()

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def analyze(
        self,
        file_data: bytes,
        mime_type: str,
        filename: str,
        request_id: str,
    ) -> AnalysisResult:
        """
        Full pipeline:
        1. Extract text (OCR / PDF)
        2. Preprocess
        3. Score call → validate (retry on invalid)
        4. If REJECT → report call
        5. Persist artifact
        Returns AnalysisResult. Never raises; errors captured in result.
        """
        analysis_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

        # ---- 1. Extraction -------------------------------------------
        try:
            extraction: ExtractionResult = extract_document(
                data=file_data, mime_type=mime_type, filename=filename
            )
        except Exception as exc:
            logger.error(f"[pipeline] Extraction failed for {filename}: {exc}")
            result = AnalysisResult(
                analysis_id=analysis_id,
                request_id=request_id,
                status=AnalysisStatus.OCR_FAILED,
                ai_result=None,
                rating=None,
                is_reject=False,
                rejection_report=None,                scoring_report=f"ERREUR EXTRACTION — {exc}",                extraction_method="unknown",
                ocr_confidence=None,
                low_ocr_confidence=False,
                flags=["ocr_failed"],
                warnings=[],
                error=str(exc),
                created_at=created_at,
            )
            self._save_artifact(result)
            return result

        # ---- 2. Preprocessing ----------------------------------------
        prep: PreprocessResult = preprocess(extraction.text)

        all_flags: list[str] = list(extraction.warnings) + prep.flags
        all_warnings: list[str] = list(extraction.warnings)

        if extraction.low_confidence:
            all_flags.append("low_ocr_confidence")
            all_warnings.append(
                f"OCR confidence {extraction.ocr_confidence:.0%} is below threshold. "
                "Results may be inaccurate."
            )

        # ---- 3. LLM score call + validation (retry loop) -------------
        validation: Optional[ValidationResult] = None
        last_invalid_error: Optional[str] = None

        try:
            for attempt in range(1, MAX_LLM_RETRIES + 1):
                raw = self._llm.score_call(prep.clean_text)
                validation = validate_llm_output(raw)
                if validation.valid:
                    break
                last_invalid_error = validation.error
                logger.warning(
                    f"[pipeline] Invalid LLM output attempt {attempt}/{MAX_LLM_RETRIES}: "
                    f"{validation.error}"
                )

        except ConnectionError as exc:
            logger.error(f"[pipeline] LM Studio unavailable: {exc}")
            result = AnalysisResult(
                analysis_id=analysis_id,
                request_id=request_id,
                status=AnalysisStatus.LM_UNAVAILABLE,
                ai_result=None,
                rating=None,
                is_reject=False,
                rejection_report=None,
                scoring_report=f"ERREUR — LM Studio indisponible. Analyse manuelle requise.",
                extraction_method=extraction.method,
                ocr_confidence=extraction.ocr_confidence,
                low_ocr_confidence=extraction.low_confidence,
                flags=all_flags + ["lm_unavailable"],
                warnings=all_warnings,
                error=str(exc),
                created_at=created_at,
            )
            self._save_artifact(result)
            return result

        except RuntimeError as exc:
            logger.error(f"[pipeline] LLM call failed: {exc}")
            result = AnalysisResult(
                analysis_id=analysis_id,
                request_id=request_id,
                status=AnalysisStatus.ERROR,
                ai_result=None,
                rating=None,
                is_reject=False,
                rejection_report=None,
                scoring_report=f"ERREUR LLM — {exc}",
                extraction_method=extraction.method,
                ocr_confidence=extraction.ocr_confidence,
                low_ocr_confidence=extraction.low_confidence,
                flags=all_flags + ["llm_error"],
                warnings=all_warnings,
                error=str(exc),
                created_at=created_at,
            )
            self._save_artifact(result)
            return result

        # ---- Still invalid after all retries -------------------------
        if not validation.valid:
            all_flags.append("invalid_llm_output")
            result = AnalysisResult(
                analysis_id=analysis_id,
                request_id=request_id,
                status=AnalysisStatus.INVALID_LLM_OUTPUT,
                ai_result=validation.raw if validation else None,
                rating=None,
                is_reject=False,
                rejection_report=None,
                scoring_report="ERREUR — Sortie LLM invalide. Analyse manuelle requise par l'agent.",
                extraction_method=extraction.method,
                ocr_confidence=extraction.ocr_confidence,
                low_ocr_confidence=extraction.low_confidence,
                flags=all_flags,
                warnings=all_warnings,
                error=last_invalid_error,
                created_at=created_at,
            )
            self._save_artifact(result)
            return result

        # ---- 4. REJECT → request report paragraph --------------------
        rejection_report: Optional[str] = None
        if validation.is_reject:
            try:
                rejection_report = self._llm.report_call(prep.clean_text)
                logger.info("[pipeline] Rejection report generated.")
            except Exception as exc:
                # Non-blocking: score is REJECT regardless
                all_warnings.append(
                    f"Rejection report generation failed: {exc}. "
                    "Agent must write the rejection justification manually."
                )
                logger.warning(f"[pipeline] report_call failed: {exc}")

        # ---- 5. Build final result ------------------------------------
        ai_result_str = REJECT_TOKEN if validation.is_reject else str(validation.rating)

        scoring_report = _build_scoring_report(
            is_reject=validation.is_reject,
            rating=validation.rating,
            rejection_report=rejection_report,
            request_id=request_id,
            analysis_id=analysis_id,
            created_at=created_at,
            warnings=all_warnings,
        )

        result = AnalysisResult(
            analysis_id=analysis_id,
            request_id=request_id,
            status=AnalysisStatus.DONE,
            ai_result=ai_result_str,
            rating=validation.rating,
            is_reject=validation.is_reject,
            rejection_report=rejection_report,
            scoring_report=scoring_report,
            extraction_method=extraction.method,
            ocr_confidence=extraction.ocr_confidence,
            low_ocr_confidence=extraction.low_confidence,
            flags=all_flags,
            warnings=all_warnings,
            error=None,
            created_at=created_at,
        )

        self._save_artifact(result)
        logger.info(
            f"[pipeline] DONE | request={request_id} | "
            f"ai_result={ai_result_str} | analysis={analysis_id}"
        )
        return result

    # ------------------------------------------------------------------
    # Artifact persistence
    # ------------------------------------------------------------------

    def _save_artifact(self, result: AnalysisResult) -> None:
        """Persist analysis JSON to artifacts directory (non-blocking)."""
        try:
            path = ARTIFACTS_DIR / f"analysis_{result.analysis_id}.json"
            path.write_text(
                json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            logger.info(f"[pipeline] Artifact saved: {path.name}")
        except Exception as exc:
            logger.error(f"[pipeline] Failed to save artifact: {exc}")
