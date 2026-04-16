"""
LM Studio Client — Credit Insurance AI
Uses the same openai SDK pattern as the existing fraud detection agent.
Two distinct call modes:
  1. score_call()   — strict single-token output (REJECT | 0.5–3.5)
  2. report_call()  — free-text report for REJECT explanation
"""

import logging
import time
from typing import Optional

from openai import OpenAI, OpenAIError  # type: ignore

from config import (
    LM_STUDIO_BASE_URL,
    LM_STUDIO_API_KEY,
    LM_STUDIO_MODEL,
    LM_STUDIO_TIMEOUT,
    LM_STUDIO_MAX_TOKENS_SCORE,
    LM_STUDIO_TEMPERATURE_SCORE,
    LM_STUDIO_MAX_TOKENS_REPORT,
    LM_STUDIO_TEMPERATURE_REPORT,
    MAX_LLM_RETRIES,
    RATING_MIN,
    RATING_MAX,
)

logger = logging.getLogger(__name__)

# ====================================================================
# PROMPT TEMPLATES
# ====================================================================

_SCORE_SYSTEM_PROMPT = """\
You are a clinical risk assessor for credit insurance.
You will receive preprocessed medical text extracted from a medical report.
Based on the clinical content, apply the following business rules exactly:

- If evidence indicates a serious or terminal disease \
(examples: metastatic cancer, terminal-stage disease, severe heart failure NYHA IV, \
end-stage organ failure), respond with the single word:
REJECT

- If evidence indicates moderate chronic diseases with ongoing management but materially \
affecting insurability (examples: uncontrolled diabetes with complications, symptomatic \
moderate heart failure, severe COPD), respond with a single numeric rating between \
2.0 and 3.5 (inclusive). Use lower values for better prognosis within this band.

- If evidence indicates minor health issues or resolved conditions \
(examples: mild asthma, controlled hypertension without complications, minor injuries), \
respond with a numeric rating between 1.0 and 2.0 (inclusive).

- If there is no disease or only normal findings, respond with the numeric value:
0.5

Output rules (must be followed strictly):
1. Output exactly one single-line token and nothing else.
2. Valid outputs are:
   - The word: REJECT
   - Or a single numeric value (e.g., 0.5 or 2.2) in the inclusive range 0.5 to 3.5.
3. No additional text, explanations, comments, JSON, or markup.
4. Use a dot . as decimal separator (e.g., 1.5). Do not quote the value.\
"""

_SCORE_USER_TEMPLATE = """\
Preprocessed medical text (do not add extraneous content):
{medical_text}\
"""

_REPORT_SYSTEM_PROMPT = """\
You are a clinical risk analyst writing a brief rejection justification for \
a credit insurance agent. The AI scoring system has recommended REJECT for this \
medical report. Write one short paragraph (3–5 sentences) in French explaining \
the main health reason(s) that led to the rejection recommendation. \
Be factual, concise, and professional. \
Do NOT use JSON, bullet points, or headings. Plain text only.\
"""

_REPORT_USER_TEMPLATE = """\
Medical report summary:
{medical_text}

Write the rejection justification paragraph:\
"""


# ====================================================================
# CLIENT
# ====================================================================

class InsuranceLLMClient:
    """
    Thread-safe LM Studio client for credit insurance scoring.
    Reuses the same openai SDK approach as the existing fraud detection agent.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.base_url = base_url or LM_STUDIO_BASE_URL
        self.api_key = api_key or LM_STUDIO_API_KEY
        self.model: str = model or LM_STUDIO_MODEL
        self._client: Optional[OpenAI] = None
        self._connect()

    # ------------------------------------------------------------------
    # Connection helpers
    # ------------------------------------------------------------------

    def _connect(self) -> None:
        self._client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=LM_STUDIO_TIMEOUT,
        )
        if not self.model:
            self.model = self._auto_detect_model()
        logger.info(
            f"[llm_client] Connected to LM Studio: {self.base_url} | model: {self.model}"
        )

    def _auto_detect_model(self) -> str:
        """Detect the currently loaded model in LM Studio."""
        try:
            models = self._client.models.list()
            if models.data:
                model_id = models.data[0].id
                logger.info(f"[llm_client] Auto-detected model: {model_id}")
                return model_id
            raise RuntimeError("No model is loaded in LM Studio.")
        except Exception as exc:
            raise ConnectionError(
                f"Cannot auto-detect LM Studio model at {self.base_url}. "
                f"Make sure LM Studio is running with a loaded model. Error: {exc}"
            ) from exc

    def is_available(self) -> bool:
        try:
            self._client.models.list()
            return True
        except Exception:
            return False

    def check_available(self) -> None:
        if not self.is_available():
            raise ConnectionError(
                f"LM Studio is not reachable at {self.base_url}. "
                "Start LM Studio and load a model."
            )

    # ------------------------------------------------------------------
    # Internal chat call
    # ------------------------------------------------------------------

    def _chat(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int,
        temperature: float,
    ) -> str:
        """Execute a single chat completion and return the content string."""
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score_call(self, medical_text: str) -> str:
        """
        Call LM Studio to get REJECT or a numeric rating.
        Retries up to MAX_LLM_RETRIES on failure.
        Returns the raw string (caller must validate).
        """
        self.check_available()
        user_msg = _SCORE_USER_TEMPLATE.format(medical_text=medical_text)
        last_err: Optional[Exception] = None

        for attempt in range(1, MAX_LLM_RETRIES + 1):
            try:
                raw = self._chat(
                    system_prompt=_SCORE_SYSTEM_PROMPT,
                    user_message=user_msg,
                    max_tokens=LM_STUDIO_MAX_TOKENS_SCORE,
                    temperature=LM_STUDIO_TEMPERATURE_SCORE,
                )
                logger.info(
                    f"[llm_client] score_call attempt {attempt}: "
                    f"raw='{raw.strip()[:40]}'"
                )
                return raw
            except OpenAIError as exc:
                last_err = exc
                logger.warning(
                    f"[llm_client] score_call attempt {attempt} failed: {exc}"
                )
                if attempt < MAX_LLM_RETRIES:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"LM Studio score_call failed after {MAX_LLM_RETRIES} attempts: {last_err}"
        )

    def report_call(self, medical_text: str) -> str:
        """
        Call LM Studio to generate a brief rejection explanation paragraph.
        Only called when score_call() returned REJECT.
        """
        self.check_available()
        user_msg = _REPORT_USER_TEMPLATE.format(medical_text=medical_text)
        last_err: Optional[Exception] = None

        for attempt in range(1, MAX_LLM_RETRIES + 1):
            try:
                raw = self._chat(
                    system_prompt=_REPORT_SYSTEM_PROMPT,
                    user_message=user_msg,
                    max_tokens=LM_STUDIO_MAX_TOKENS_REPORT,
                    temperature=LM_STUDIO_TEMPERATURE_REPORT,
                )
                logger.info(
                    f"[llm_client] report_call attempt {attempt}: "
                    f"len={len(raw)}"
                )
                return raw.strip()
            except OpenAIError as exc:
                last_err = exc
                logger.warning(
                    f"[llm_client] report_call attempt {attempt} failed: {exc}"
                )
                if attempt < MAX_LLM_RETRIES:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"LM Studio report_call failed after {MAX_LLM_RETRIES} attempts: {last_err}"
        )
