"""
LLM Risk Analyzer — 100% LM Studio (local)

Ce module appelle exclusivement LM Studio pour :
  1. Générer l'analyse structurée JSON du dossier client
  2. Générer le rapport textuel complet

LM Studio DOIT être démarré et un modèle chargé.
Aucun fallback statique n'est fourni.
"""

import json
import re
import logging
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from openai import OpenAI

# Support import from both `src/` and project root
try:
    from config import (
        LM_STUDIO_BASE_URL,
        LM_STUDIO_API_KEY,
        LM_STUDIO_MODEL,
        LM_STUDIO_TIMEOUT,
        LM_STUDIO_MAX_TOKENS,
        LM_STUDIO_TEMPERATURE,
    )
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).parent))
    from config import (
        LM_STUDIO_BASE_URL,
        LM_STUDIO_API_KEY,
        LM_STUDIO_MODEL,
        LM_STUDIO_TIMEOUT,
        LM_STUDIO_MAX_TOKENS,
        LM_STUDIO_TEMPERATURE,
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ====================================================================
# PROMPTS
# ====================================================================

ANALYSIS_SYSTEM_PROMPT = """Tu es un analyste expert en détection de fraude financière.
Tu dois produire une analyse structurée en JSON à partir des données client fournies.

IMPORTANT : ta réponse doit être UNIQUEMENT du JSON valide, sans texte avant ni après.
Ne mets pas de bloc ```json``` autour. Juste le JSON brut.

Le JSON doit respecter EXACTEMENT cette structure :

{
  "synthese_executive": {
    "titre": "string",
    "resume_une_phrase": "string",
    "evaluation_risque_narrative": "string (2-4 phrases détaillées)",
    "decision_recommandee": "APPROUVER | SURVEILLANCE_RENFORCEE | INVESTIGATION_APPROFONDIE",
    "niveau_urgence": "FAIBLE | MOYENNE | HAUTE | IMMEDIATE"
  },
  "analyse_detaillee": {
    "analyse_alertes": "string (analyse détaillée des alertes)",
    "analyse_comportementale": "string (analyse du comportement de paiement et transactions)",
    "red_flags_fraude": "string (signaux de fraude identifiés)",
    "elements_attenuants": "string (éléments positifs qui réduisent le risque)"
  },
  "recommandations": {
    "actions_immediates": ["string", "string"],
    "actions_court_terme": ["string", "string"],
    "conditions_reevaluation": ["string", "string"]
  },
  "decision_finale": {
    "verdict": "string (décision argumentée en 2-3 phrases)",
    "justification": "string (justification détaillée)",
    "niveau_confiance": "FAIBLE | MOYEN | ELEVE",
    "prochaines_etapes": "string"
  },
  "graphiques_suggeres": [
    {
      "type": "gauge | bar | line | radar",
      "titre": "string",
      "description": "string",
      "axe_x": "string",
      "axe_y": "string",
      "utilite": "string"
    }
  ]
}"""


REPORT_SYSTEM_PROMPT = """Tu es un analyste expert en détection de fraude financière.
Tu dois rédiger un rapport professionnel complet et détaillé en français.

Le rapport doit être structuré comme suit (utilise exactement ces en-têtes) :

================================================================================
RAPPORT D'ANALYSE DE RISQUE DE FRAUDE
================================================================================

Client ID: ...
Date: ...
Généré par: LM Studio — Système AI d'Analyse de Risque

────────────────────────────────────────────────────────────────────────────────
📊 SYNTHÈSE EXECUTIVE
────────────────────────────────────────────────────────────────────────────────
(Titre, résumé en une phrase, évaluation narrative détaillée, décision recommandée, niveau d'urgence)

────────────────────────────────────────────────────────────────────────────────
📈 DONNÉES SYSTÈME
────────────────────────────────────────────────────────────────────────────────
(Score de risque, classification, liste des alertes avec •, anomalies avec •, points forts avec •, profil client)

────────────────────────────────────────────────────────────────────────────────
🔍 ANALYSE DÉTAILLÉE
────────────────────────────────────────────────────────────────────────────────
(Analyse approfondie des alertes, analyse comportementale, red flags fraude, éléments atténuants — chaque sous-section fait 3-5 phrases minimum)

────────────────────────────────────────────────────────────────────────────────
💡 RECOMMANDATIONS
────────────────────────────────────────────────────────────────────────────────
(Actions immédiates, actions court terme, conditions de réévaluation — listes avec •)

────────────────────────────────────────────────────────────────────────────────
⚖️  DÉCISION FINALE
────────────────────────────────────────────────────────────────────────────────
(Verdict argumenté, justification détaillée, niveau de confiance, prochaines étapes)

────────────────────────────────────────────────────────────────────────────────
ℹ️  MÉTADONNÉES
────────────────────────────────────────────────────────────────────────────────
Modèle: lm_studio (...)
Généré: ...

================================================================================
FIN DU RAPPORT
================================================================================

IMPORTANT: Rédige un vrai rapport argumenté et détaillé. Chaque section doit contenir
au minimum 3-4 phrases d'analyse. Sois précis, cite les chiffres, et fais des recommandations concrètes.
Ne retourne QUE le texte du rapport, sans aucun bloc de code ou markdown autour.
"""


def _build_user_prompt(risk_score: float, alerts: List[str],
                       anomalies: List[str], strengths: List[str],
                       client_data: Dict) -> str:
    """Construit le prompt utilisateur avec les données du client."""
    return f"""Analyse le dossier suivant :

--- DONNÉES CLIENT ---
Client ID : {client_data.get('client_id', 'N/A')}
Score de risque calculé : {risk_score:.1f}%

Indicateurs clés :
- Retard moyen de paiement : {client_data.get('avg_delay_days', 'N/A')} jours
- Instabilité de paiement : {client_data.get('payment_instability', 'N/A')}
- Utilisation crédit : {client_data.get('credit_utilization', 'N/A')}
- Transactions/mois : {client_data.get('monthly_transaction_count', 'N/A')}
- Écart-type montants : {client_data.get('transaction_amount_std', 'N/A')}
- Transaction pays à risque : {client_data.get('high_risk_country_transaction', 'N/A')}
- Transaction nocturne : {client_data.get('unusual_night_transaction', 'N/A')}
- Changement adresse : {client_data.get('address_changed', 'N/A')}
- Changement téléphone : {client_data.get('phone_changed', 'N/A')}
- Changement email : {client_data.get('email_changed', 'N/A')}
- Changement pays : {client_data.get('country_changed', 'N/A')}
- Variation revenu : {client_data.get('income_change_percentage', 'N/A')}%
- Changement emploi : {client_data.get('employment_changed', 'N/A')}

--- ALERTES ({len(alerts)}) ---
{chr(10).join(f'- {a}' for a in alerts) if alerts else '- Aucune alerte'}

--- ANOMALIES ({len(anomalies)}) ---
{chr(10).join(f'- {a}' for a in anomalies) if anomalies else '- Aucune anomalie'}

--- POINTS FORTS ({len(strengths)}) ---
{chr(10).join(f'- {s}' for s in strengths) if strengths else '- Aucun point fort identifié'}"""


# ====================================================================
# LLM ANALYZER CLASS
# ====================================================================

class LLMRiskAnalyzer:
    """Analyseur de risque utilisant exclusivement LM Studio."""

    def __init__(self, base_url: str = None, api_key: str = None, model: str = None):
        self.base_url = base_url or LM_STUDIO_BASE_URL
        self.api_key = api_key or LM_STUDIO_API_KEY
        self.model = model or LM_STUDIO_MODEL
        self.client: Optional[OpenAI] = None
        self._connect()

    def _connect(self):
        """Initialise le client OpenAI pointant vers LM Studio."""
        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=LM_STUDIO_TIMEOUT,
        )
        # Auto-detect model si non spécifié
        if not self.model:
            self.model = self._detect_model()
        logger.info(f"LM Studio connecté : {self.base_url} | modèle : {self.model}")

    def _detect_model(self) -> str:
        """Détecte automatiquement le modèle chargé dans LM Studio."""
        try:
            models = self.client.models.list()
            if models.data:
                model_id = models.data[0].id
                logger.info(f"Modèle auto-détecté : {model_id}")
                return model_id
        except Exception as e:
            raise ConnectionError(
                f"Impossible de détecter le modèle LM Studio sur {self.base_url}. "
                f"Vérifiez que LM Studio est démarré et qu'un modèle est chargé. Erreur : {e}"
            )

    def is_available(self) -> bool:
        """Vérifie si LM Studio est accessible."""
        if not self.client:
            return False
        try:
            self.client.models.list()
            return True
        except Exception:
            return False

    def _check_available(self):
        """Lève une erreur si LM Studio n'est pas accessible."""
        if not self.is_available():
            raise ConnectionError(
                f"LM Studio n'est pas accessible sur {self.base_url}. "
                "Veuillez démarrer LM Studio et charger un modèle."
            )

    # -----------------------------------------------------------------
    # 1. ANALYSE JSON
    # -----------------------------------------------------------------

    def analyze(self, client_data: Dict, risk_score: float,
                alerts: List[str], anomalies: List[str] = None,
                strengths: List[str] = None) -> Dict[str, Any]:
        """
        Génère l'analyse structurée JSON via LM Studio.

        Raises:
            ConnectionError: Si LM Studio est indisponible
            ValueError: Si la réponse n'est pas du JSON valide
        """
        self._check_available()

        anomalies = anomalies or []
        strengths = strengths or []

        user_prompt = _build_user_prompt(risk_score, alerts, anomalies, strengths, client_data)
        user_prompt += "\n\nProduis maintenant le JSON d'analyse complet."

        logger.info(f"[Analyse JSON] Envoi du prompt à LM Studio ({self.model})...")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=LM_STUDIO_TEMPERATURE,
            max_tokens=LM_STUDIO_MAX_TOKENS,
        )

        raw_content = response.choices[0].message.content.strip()
        logger.info(f"Réponse LM Studio reçue ({len(raw_content)} caractères)")

        analysis = self._parse_json_response(raw_content)

        # Ajouter les métadonnées
        analysis["metadata"] = {
            "generated_at": datetime.now().isoformat(),
            "provider": "lm_studio",
            "model": self.model,
            "client_id": client_data.get("client_id", "N/A"),
            "risk_score": risk_score,
        }

        logger.info("✅ Analyse JSON générée avec succès via LM Studio")
        return analysis

    # -----------------------------------------------------------------
    # 2. RAPPORT TEXTUEL COMPLET
    # -----------------------------------------------------------------

    def generate_report(self, client_data: Dict, system_data: Dict,
                        analysis: Dict) -> str:
        """
        Génère le rapport textuel complet via LM Studio.

        Args:
            client_data: Données brutes du client
            system_data: Données système (score, alertes, anomalies, etc.)
            analysis: Analyse JSON produite par self.analyze()

        Returns:
            Rapport textuel complet (str)

        Raises:
            ConnectionError: Si LM Studio est indisponible
        """
        self._check_available()

        risk_score = system_data.get('risk_score', 0)
        alerts = system_data.get('alerts', [])
        anomalies = system_data.get('anomalies', [])
        strengths = system_data.get('strengths', [])

        user_prompt = _build_user_prompt(risk_score, alerts, anomalies, strengths, client_data)

        # Ajouter l'analyse JSON comme contexte
        analysis_clean = {k: v for k, v in analysis.items() if k != "metadata"}
        user_prompt += f"""

--- ANALYSE JSON (déjà produite) ---
{json.dumps(analysis_clean, indent=2, ensure_ascii=False)}

À partir de toutes ces données et de l'analyse JSON ci-dessus, rédige maintenant
le rapport textuel complet en suivant exactement le format demandé.
Date du rapport : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Modèle utilisé : {analysis.get('metadata', {}).get('model', self.model)}
"""

        logger.info(f"[Rapport] Envoi du prompt à LM Studio ({self.model})...")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": REPORT_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=LM_STUDIO_TEMPERATURE,
            max_tokens=LM_STUDIO_MAX_TOKENS,
        )

        report = response.choices[0].message.content.strip()
        logger.info(f"✅ Rapport généré avec succès via LM Studio ({len(report)} caractères)")
        return report

    # -----------------------------------------------------------------
    # PARSING HELPERS
    # -----------------------------------------------------------------

    def _parse_json_response(self, raw: str) -> Dict[str, Any]:
        """Parse la réponse du LLM en JSON, avec nettoyage si nécessaire."""
        if not isinstance(raw, str):
            raise ValueError("Réponse LLM inattendue (type non-string)")

        text = raw.lstrip("\ufeff").strip()
        decoder = json.JSONDecoder()

        candidates: list[str] = []

        # 1) Prefer fenced JSON block if present: ```json ... ```
        fence = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.IGNORECASE | re.DOTALL)
        if fence:
            candidates.append(fence.group(1).strip())

        # 2) Also try a simple fence-strip of the whole response
        cleaned = re.sub(r"^\s*```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```\s*$", "", cleaned)
        cleaned = cleaned.strip()
        candidates.append(cleaned)

        # 3) Finally, fall back to the raw text
        if cleaned != text:
            candidates.append(text)

        # Try each candidate with multiple strategies
        for cand in candidates:
            if not cand:
                continue

            # Direct parse
            try:
                obj = json.loads(cand)
                if isinstance(obj, dict):
                    return obj
                raise ValueError("Le JSON retourné n'est pas un objet (dict)")
            except json.JSONDecodeError:
                pass

            # Parse first JSON object/array even if there's surrounding text
            for m in re.finditer(r"[\[{]", cand):
                start = m.start()
                try:
                    obj, _end = decoder.raw_decode(cand[start:])
                    if isinstance(obj, dict):
                        return obj
                except json.JSONDecodeError:
                    continue

        raise ValueError(f"Impossible de parser la réponse LLM en JSON. Début : {raw[:300]}")


# ====================================================================
# SINGLETON & PUBLIC API
# ====================================================================

_analyzer_instance: Optional[LLMRiskAnalyzer] = None


def _get_analyzer() -> LLMRiskAnalyzer:
    """Retourne une instance singleton du LLMRiskAnalyzer."""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = LLMRiskAnalyzer()
    return _analyzer_instance


def create_llm_analysis(risk_score: float, alerts: List[str],
                        anomalies: List[str] = None, strengths: List[str] = None,
                        client_data: Dict = None) -> Dict[str, Any]:
    """
    Génère une analyse JSON structurée via LM Studio.

    LM Studio DOIT être démarré. Aucun fallback.

    Raises:
        ConnectionError: Si LM Studio est indisponible
    """
    anomalies = anomalies or []
    strengths = strengths or []
    client_data = client_data or {}

    analyzer = _get_analyzer()
    return analyzer.analyze(client_data, risk_score, alerts, anomalies, strengths)


def generate_llm_report(client_data: Dict, system_data: Dict,
                        analysis: Dict) -> str:
    """
    Génère le rapport textuel complet via LM Studio.

    LM Studio DOIT être démarré. Aucun fallback.

    Raises:
        ConnectionError: Si LM Studio est indisponible
    """
    analyzer = _get_analyzer()
    return analyzer.generate_report(client_data, system_data, analysis)
