"""
Medical Text Preprocessor
Normalizes raw extracted text before sending to the LLM:
  - whitespace / encoding cleanup
  - length cap (MAX_TEXT_CHARS)
  - lightweight medical-keyword tagging (for human readability in prompt)
"""

import re
import logging
from dataclasses import dataclass, field

from config import MAX_TEXT_CHARS

logger = logging.getLogger(__name__)

# Simple keyword lists for tagging — no external NLP dependency required.
_SERIOUS_KEYWORDS = [
    "cancer", "carcinome", "carcinoma", "leucémie", "leukemia", "lymphome", "lymphoma",
    "mélanome", "melanoma", "métastase", "metastasis", "métastatique", "metastatic",
    "insuffisance cardiaque sévère", "nyha iv", "nyha 4", "insuffisance rénale terminale",
    "end-stage", "stade terminal", "stade 4", "stage 4", "pronostic vital engagé",
    "insuffisance hépatique", "cirrhose décompensée",
]
_MODERATE_KEYWORDS = [
    "diabète", "diabetes", "hypertension sévère", "severe hypertension",
    "insuffisance cardiaque modérée", "heart failure", "bpco sévère", "copd severe",
    "insuffisance rénale chronique", "chronic kidney disease", "ckd",
    "sclérose en plaques", "multiple sclerosis",
]
_MINOR_KEYWORDS = [
    "asthme", "asthma", "hypertension légère", "mild hypertension",
    "diabète contrôlé", "controlled diabetes", "arthrite", "arthritis",
    "cholestérol", "cholesterol", "obésité", "obesity",
]


@dataclass
class PreprocessResult:
    """Cleaned text + detected severity tags."""
    clean_text: str
    char_count: int
    was_truncated: bool
    detected_serious: list[str] = field(default_factory=list)
    detected_moderate: list[str] = field(default_factory=list)
    detected_minor: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)


def _normalize(text: str) -> str:
    """Collapse whitespace, fix common encoding artifacts, remove control chars."""
    # Remove form-feed, null bytes
    text = text.replace("\x0c", "\n").replace("\x00", "")
    # Collapse runs of blank lines (keep max 2)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse inline multiple spaces/tabs
    text = re.sub(r"[ \t]{2,}", " ", text)
    # Strip trailing space per line
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def _detect_keywords(text_lower: str, keywords: list[str]) -> list[str]:
    found = []
    for kw in keywords:
        if kw in text_lower:
            found.append(kw)
    return found


def preprocess(raw_text: str) -> PreprocessResult:
    """
    Clean and prepare extracted medical text for the LLM prompt.
    Caps at MAX_TEXT_CHARS to avoid oversized prompts.
    """
    clean = _normalize(raw_text)

    was_truncated = False
    if len(clean) > MAX_TEXT_CHARS:
        clean = clean[:MAX_TEXT_CHARS]
        was_truncated = True
        logger.warning(
            f"[preprocess] Text truncated to {MAX_TEXT_CHARS} chars "
            "(increase MAX_TEXT_CHARS env var if needed)."
        )

    text_lower = clean.lower()
    serious = _detect_keywords(text_lower, _SERIOUS_KEYWORDS)
    moderate = _detect_keywords(text_lower, _MODERATE_KEYWORDS)
    minor = _detect_keywords(text_lower, _MINOR_KEYWORDS)

    flags = []
    if was_truncated:
        flags.append("text_truncated")
    if serious:
        flags.append("serious_keywords_detected")
    if moderate and not serious:
        flags.append("moderate_keywords_detected")

    logger.info(
        f"[preprocess] chars={len(clean)}, truncated={was_truncated}, "
        f"serious={len(serious)}, moderate={len(moderate)}, minor={len(minor)}"
    )

    return PreprocessResult(
        clean_text=clean,
        char_count=len(clean),
        was_truncated=was_truncated,
        detected_serious=serious,
        detected_moderate=moderate,
        detected_minor=minor,
        flags=flags,
    )
