# 🔗 Intégration Backend Spring (8089) ↔ API Python IA (8000)

## 🎯 Objectif

Permettre au backend Spring Boot (port 8089) d'appeler automatiquement l'API Python (port 8000) pour :
1. **Calculer le score de risque** d'un client
2. **Générer une analyse détaillée**
3. **Créer un rapport complet** (TXT + JSON)
4. **Sauvegarder automatiquement** les rapports

---

## 🚀 Démarrage Rapide

### Option 1: Script Automatique (Recommandé)

```powershell
# Lance l'API Python automatiquement
.\START_INTEGRATION.ps1
```

Ce script va:
- ✅ Vérifier l'environnement Python
- ✅ Démarrer l'API Python (port 8000)
- ✅ Tester l'intégration
- ✅ Afficher l'état des services

### Option 2: Démarrage Manuel

```powershell
# Terminal 1: API Python
.\.venv\Scripts\Activate.ps1
python api/app.py

# Terminal 2: Tests
python test_spring_integration.py

# Terminal 3: Backend Spring (depuis IntelliJ IDEA)
# Run -> FraudDetectionApplication
```

---

## 📡 Nouveaux Endpoints API Python

### 1. `/predict` - Prédiction Simple

**Utilisation:** Score de risque uniquement, sans rapport

```bash
POST http://localhost:8000/predict
Content-Type: application/json

{
  "client_id": "CLIENT_001",
  "avg_delay_days": 15.5,
  "payment_instability": 0.45,
  ...
}
```

**Réponse:**
```json
{
  "client_id": "CLIENT_001",
  "risk_probability": 0.8234,
  "risk_category": "HIGH",
  "risk_factors": ["payment_instability", "avg_delay_days", "income_change_percentage"]
}
```

### 2. `/predict-with-report` - Prédiction + Rapport ⭐ NOUVEAU

**Utilisation:** Score de risque + génération automatique du rapport complet

```bash
POST http://localhost:8000/predict-with-report
Content-Type: application/json

{
  "client_id": "CLIENT_001",
  "avg_delay_days": 25.5,
  "payment_instability": 0.78,
  ...
}
```

**Réponse:**
```json
{
  "client_id": "CLIENT_001",
  "risk_probability": 0.8234,
  "risk_category": "HIGH",
  "risk_factors": ["payment_instability", "avg_delay_days", "income_change_percentage"],
  "report_saved": true,
  "report_path": "reports/rapport_CLIENT_001_20260228_153045.txt",
  "json_path": "reports/analyse_CLIENT_001_20260228_153045.json",
  "report_preview": "======== RAPPORT D'ANALYSE DE RISQUE ======..."
}
```

---

## 🔄 Flux d'Intégration

```
1. Backend Spring reçoit une demande de crédit
        ↓
2. Spring envoie les données au format JSON à Python (port 8000)
        ↓
3. API Python (/predict-with-report):
   - Calcule le score de risque avec le modèle ML
   - Génère l'analyse détaillée (alertes, anomalies, forces)
   - Crée le rapport TXT complet
   - Sauvegarde rapport TXT + JSON
        ↓
4. API Python retourne la réponse à Spring
        ↓
5. Backend Spring:
   - Sauvegarde le score dans la BDD
   - Log le chemin du rapport généré
   - Retourne la réponse au client
```

---

## 📋 Checklist d'Intégration

### Côté Python (Port 8000)

- [x] Modèle ML entraîné (`models/global_risk_model.pkl`)
- [x] API FastAPI fonctionnelle
- [x] Endpoint `/predict-with-report` créé
- [x] Génération automatique des rapports
- [x] Sauvegarde dans `reports/`

### Côté Spring (Port 8089)

- [ ] Configuration de `ia.api.base-url=http://localhost:8000`
- [ ] WebClient configuré pour appeler l'API Python
- [ ] DTOs créés pour mapper les JSON
- [ ] Service qui appelle `/predict-with-report`
- [ ] Sauvegarde du score dans la BDD
- [ ] Gestion des erreurs

---

## 🧪 Tests

### Test 1: API Python seule

```powershell
python test_spring_integration.py
```

**Résultat attendu:**
```
✅ API Status: healthy
✅ Model Loaded: True
✅ Risk Probability: 0.8234 (82.34%)
✅ Report Saved: True
💾 Report: reports/rapport_CLIENT_TEST_001_20260228_153045.txt
```

### Test 2: Avec curl

```powershell
curl -X POST http://localhost:8000/predict-with-report `
  -H "Content-Type: application/json" `
  -d '@test-data/high-risk-client.json'
```

### Test 3: Intégration complète

1. Lancer API Python (port 8000)
2. Lancer backend Spring (port 8089)
3. Créer une CreditRequest via endpoint Spring
4. Vérifier les rapports dans `reports/`

---

## 📁 Structure des Fichiers

```
projet/
├── api/
│   └── app.py                          # ✅ Modifié - Ajout /predict-with-report
├── src/
│   ├── llm_analyzer.py                 # Génération analyse
│   ├── report_generator.py             # Création rapports
│   └── risk_scoring.py                 # Calcul scores
├── reports/                             # 📄 Rapports générés automatiquement
│   ├── rapport_CLIENT_XXX_*.txt
│   └── analyse_CLIENT_XXX_*.json
├── test_spring_integration.py          # ✅ NOUVEAU - Tests d'intégration
├── START_INTEGRATION.ps1               # ✅ NOUVEAU - Script de démarrage
├── INTEGRATION_SPRING_PYTHON.md        # ✅ NOUVEAU - Documentation complète
└── README_INTEGRATION.md               # ✅ NOUVEAU - Ce fichier
```

---

## 🔍 Vérification des Résultats

### Vérifier les rapports générés

```powershell
# Lister les derniers rapports
ls reports\ | Sort-Object LastWriteTime -Descending | Select -First 5

# Lire un rapport
Get-Content reports\rapport_CLIENT_TEST_001_*.txt

# Lire le JSON d'analyse
Get-Content reports\analyse_CLIENT_TEST_001_*.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

### Vérifier la base de données Spring

```sql
SELECT 
    client_id,
    risk_score,
    risk_level,
    is_risky,
    scored_at
FROM credit_requests
ORDER BY scored_at DESC
LIMIT 5;
```

---

## 🛠️ Configuration

### Python - `src/config.py`

```python
API_HOST = "0.0.0.0"
API_PORT = 8000  # Port de l'API Python
```

### Spring - `application.properties`

```properties
server.port=8089

# API IA Python
ia.api.base-url=http://localhost:8000
ia.api.predict-endpoint=/predict-with-report
ia.api.timeout=30000
```

---

## 📊 Format des Données

Tous les champs suivants sont **obligatoires** dans le JSON:

| Champ                           | Type    | Description                              |
|---------------------------------|---------|------------------------------------------|
| `client_id`                     | string  | Identifiant unique du client             |
| `avg_delay_days`                | float   | Retard moyen de paiement (jours)         |
| `payment_instability`           | float   | Score instabilité (0-1)                  |
| `monthly_transaction_count`     | int     | Nombre transactions/mois                 |
| `transaction_amount_std`        | float   | Écart-type des montants                  |
| `high_risk_country_transaction` | int     | Transaction pays à risque (0 ou 1)       |
| `unusual_night_transaction`     | int     | Transaction nocturne (0 ou 1)            |
| `address_changed`               | int     | Changement d'adresse (0 ou 1)            |
| `phone_changed`                 | int     | Changement de téléphone (0 ou 1)         |
| `email_changed`                 | int     | Changement d'email (0 ou 1)              |
| `country_changed`               | int     | Changement de pays (0 ou 1)              |
| `income_change_percentage`      | float   | Variation de revenu (%)                  |
| `employment_changed`            | int     | Changement d'emploi (0 ou 1)             |

---

## 🆘 Dépannage

### Problème: "Connection refused"

**Cause:** L'API Python n'est pas démarrée

**Solution:**
```powershell
python api/app.py
# Ou
.\START_INTEGRATION.ps1
```

### Problème: "Model not loaded"

**Cause:** Le modèle ML n'est pas entraîné

**Solution:**
```powershell
python src/model_training.py
```

### Problème: Timeout

**Cause:** Génération de rapport trop lente

**Solution:**
- Augmenter le timeout dans `application.properties`
- Vérifier les performances du serveur

---

## 📖 Documentation Complète

Pour plus de détails, consultez:
- [INTEGRATION_SPRING_PYTHON.md](INTEGRATION_SPRING_PYTHON.md) - Guide complet d'intégration
- http://localhost:8000/docs - Documentation interactive de l'API

---

## ✅ Statut de l'Intégration

| Composant                      | Statut | Notes                                    |
|--------------------------------|--------|------------------------------------------|
| API Python (port 8000)         | ✅ OK  | Endpoint `/predict-with-report` ajouté   |
| Génération de rapports         | ✅ OK  | Sauvegarde auto dans `reports/`          |
| Tests d'intégration            | ✅ OK  | `test_spring_integration.py`             |
| Script de démarrage            | ✅ OK  | `START_INTEGRATION.ps1`                  |
| Documentation                  | ✅ OK  | Ce fichier + guide complet               |
| Backend Spring                 | ⏳ TODO| À configurer pour appeler l'API Python   |

---

**Dernière mise à jour:** 2026-02-28  
**Auteur:** GitHub Copilot  
**Version:** 1.0.0
