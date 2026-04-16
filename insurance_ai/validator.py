"""
LLM Output Validator
Accepts only:
  - The exact string "REJECT"
  - A float string in the inclusive range [0.5, 3.5]
Any other output is treated as invalid.
"""

import re
import logging
from dataclasses import dataclass
from typing import Optional

from config import RATING_MIN, RATING_MAX, REJECT_TOKEN

logger = logging.getLogger(__name__)

_FLOAT_RE = re.compile(r"^\d+(\.\d+)?$")


@dataclass
class ValidationResult:
    valid: bool
    is_reject: bool
    rating: Optional[float]      # set when valid and not REJECT
    raw: str                     # original LLM output
    error: Optional[str] = None  # set when invalid


def validate_llm_output(raw: str) -> ValidationResult:
    """
    Strict validator for LM Studio output.
    Strips surrounding whitespace only; any extra characters → invalid.
    """
    stripped = raw.strip()

    # ---- REJECT -------------------------------------------------------
    if stripped.upper() == REJECT_TOKEN:
        if stripped != REJECT_TOKEN:
            # Accept case-insensitive but normalize and log
            logger.warning(
                f"[validator] LLM returned '{stripped}' instead of 'REJECT'. "
                "Normalizing to REJECT."
            )
        logger.info("[validator] Result: REJECT")
        return ValidationResult(valid=True, is_reject=True, rating=None, raw=raw)

    # ---- Numeric -------------------------------------------------------
    if _FLOAT_RE.match(stripped):
        try:
            value = float(stripped)
        except ValueError:
            return ValidationResult(
                valid=False,
                is_reject=False,
                rating=None,
                raw=raw,
                error=f"Could not parse float: '{stripped}'",
            )
        if RATING_MIN <= value <= RATING_MAX:
            logger.info(f"[validator] Result: rating={value}")
            return ValidationResult(valid=True, is_reject=False, rating=value, raw=raw)
        else:
            return ValidationResult(
                valid=False,
                is_reject=False,
                rating=value,
                raw=raw,
                error=(
                    f"Rating {value} is outside the allowed range "
                    f"[{RATING_MIN}, {RATING_MAX}]."
                ),
            )

    # ---- Invalid -------------------------------------------------------
    preview = stripped[:80].replace("\n", " ")
    logger.warning(f"[validator] Invalid LLM output: '{preview}'")
    return ValidationResult(
        valid=False,
        is_reject=False,
        rating=None,
        raw=raw,
        error=f"Output is not REJECT or a valid number: '{preview}'",
    )
