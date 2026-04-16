# 🚀 Guide Rapide - Système LLM d'Analyse de Risque

## Installation Express

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Configurer la clé API
cp .env.example .env
# Éditez .env et ajoutez votre clé API
```

## Configuration API

### Option 1: OpenAI (Recommandé)
1. Créez un compte sur https://platform.openai.com
2. Générez une clé API
3. Ajoutez dans `.env`:
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...votre_clé...
```

### Option 2: HuggingFace (100% Gratuit)
1. Créez un compte sur https://huggingface.co
2. Générez un token: https://huggingface.co/settings/tokens
3. Ajoutez dans `.env`:
```env
LLM_PROVIDER=huggingface
HUGGINGFACE_API_KEY=hf_...votre_token...
```

## Utilisation Simple

```bash
# Test client haut risque
python main.py high

# Test client faible risque
python main.py low

# Tester les deux
python main.py both
```

## Utilisation dans votre Code

```python
from src.llm_analyzer import LLMRiskAnalyzer
from src.report_generator import generate_full_report, save_report

# Préparer les données
client_data = {
    'client_id': 'CLIENT_123',
    'avg_delay_days': 32.5,
    'credit_utilization': 0.94,
    'monthly_transaction_count': 58,
    # ... autres champs
}

risk_score = 92.0
alerts = ["Saturation crédit à 94%", "Transaction pays risque"]
anomalies = ["Retards moyens: 32.5 jours"]
strengths = []

# Analyser avec LLM
analyzer = LLMRiskAnalyzer()  # ou LLMRiskAnalyzer(provider="huggingface")
analysis = analyzer.analyze(client_data, risk_score, alerts, anomalies, strengths)

# Générer rapport
report = generate_full_report(client_data, risk_score, alerts, anomalies, strengths, analysis)

# Sauvegarder
filepath = save_report(report, client_data['client_id'])
print(f"✓ Rapport: {filepath}")
```

## Structure JSON de l'Analyse

L'analyse retourne:
```json
{
  "synthese_executive": {
    "titre": "...",
    "resume_une_phrase": "...",
    "evaluation_risque_narrative": "...",
    "decision_recommandee": "APPROUVER|REJET|SURVEILLANCE|INVESTIGATION",
    "niveau_urgence": "IMMEDIATE|HAUTE|MOYENNE|BASSE"
  },
  "analyse_detaillee": {
    "analyse_alertes": "...",
    "analyse_comportementale": "...",
    "red_flags_fraude": "...",
    "elements_attenuants": "..."
  },
  "recommandations": {
    "actions_immediates": ["...", "..."],
    "actions_court_terme": ["...", "..."],
    "conditions_reevaluation": ["...", "..."]
  },
  "decision_finale": {
    "verdict": "...",
    "justification": "...",
    "niveau_confiance": "ELEVE|MOYEN|FAIBLE",
    "prochaines_etapes": "..."
  },
  "graphiques_suggeres": [
    {
      "type": "line_chart",
      "titre": "...",
      "description": "...",
      "axe_x": "...",
      "axe_y": "...",
      "utilite": "..."
    }
  ]
}
```

## Fichiers Générés

- `reports/rapport_llm_CLIENT_ID_TIMESTAMP.txt` - Rapport formaté
- `reports/analysis_llm_CLIENT_ID_TIMESTAMP.json` - Analyse JSON

## Mode Fallback

Si l'API LLM échoue, le système bascule automatiquement en mode fallback avec analyse basique.

## Coûts Estimés

- **OpenAI GPT-3.5:** ~$0.002-0.004 par analyse
- **HuggingFace:** Gratuit (limites de rate)

## Support Providers

| Provider | Modèle | Coût | Vitesse |
|----------|--------|------|---------|
| OpenAI | gpt-3.5-turbo | ~$0.003 | Rapide (5-15s) |
| HuggingFace | Mistral-7B | Gratuit | Moyen (15-30s) |

## Troubleshooting

### Erreur "API Key manquante"
→ Vérifiez que `.env` existe et contient la bonne clé

### Erreur "Module not found"
→ `pip install -r requirements.txt`

### API trop lente
→ Essayez l'autre provider ou réduisez max_tokens

### JSON invalide
→ Le LLM peut parfois générer du texte malformé. Le système retente automatiquement.

## Fichiers du Projet

```
projet/
├── .env                      # Configuration API (à créer)
├── .env.example              # Template de config
├── requirements.txt          # Dépendances Python
├── main.py                   # Script de test
├── src/
│   ├── config.py             # Configuration globale
│   ├── llm_analyzer.py       # Analyseur LLM
│   ├── report_generator.py   # Générateur rapports
│   ├── data_loader.py        # (existant)
│   ├── risk_scoring.py       # (existant)
│   └── ...
└── reports/                  # Rapports générés
```

## Prochaines Étapes

1. ✅ Configurez votre `.env`
2. ✅ Testez avec `python main.py high`
3. ✅ Consultez le rapport généré dans `reports/`
4. ✅ Intégrez dans votre workflow

---

**Version:** 2.0 (LLM-Enhanced)  
**Dernière mise à jour:** 16 février 2026
