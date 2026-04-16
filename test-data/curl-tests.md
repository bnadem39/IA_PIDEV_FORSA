# Tests API avec curl

## Test 1: Health Check

```powershell
curl http://localhost:8000/health
```

## Test 2: Prédiction Simple

```powershell
curl -X POST http://localhost:8000/predict `
  -H "Content-Type: application/json" `
  -d '@test-data/medium-risk-client.json'
```

## Test 3: Prédiction avec Rapport (NOUVEAU)

### Client Haut Risque

```powershell
curl -X POST http://localhost:8000/predict-with-report `
  -H "Content-Type: application/json" `
  -d '@test-data/high-risk-client.json'
```

### Client Faible Risque

```powershell
curl -X POST http://localhost:8000/predict-with-report `
  -H "Content-Type: application/json" `
  -d '@test-data/low-risk-client.json'
```

### Client Risque Moyen

```powershell
curl -X POST http://localhost:8000/predict-with-report `
  -H "Content-Type: application/json" `
  -d '@test-data/medium-risk-client.json'
```

## Test 4: Batch Prediction

```powershell
curl -X POST http://localhost:8000/predict/batch `
  -H "Content-Type: application/json" `
  -d '{
    "clients": [
      {
        "client_id": "BATCH_001",
        "avg_delay_days": 5.2,
        "payment_instability": 0.25,
        "monthly_transaction_count": 25,
        "transaction_amount_std": 450.0,
        "high_risk_country_transaction": 0,
        "unusual_night_transaction": 0,
        "address_changed": 0,
        "phone_changed": 0,
        "email_changed": 0,
        "country_changed": 0,
        "income_change_percentage": 15.0,
        "employment_changed": 0,
        "recent_credit_requests": 1
      },
      {
        "client_id": "BATCH_002",
        "avg_delay_days": 22.8,
        "payment_instability": 0.75,
        "monthly_transaction_count": 48,
        "transaction_amount_std": 1500.0,
        "high_risk_country_transaction": 1,
        "unusual_night_transaction": 1,
        "address_changed": 1,
        "phone_changed": 1,
        "email_changed": 1,
        "country_changed": 0,
        "income_change_percentage": 120.0,
        "employment_changed": 1,
        "recent_credit_requests": 6
      }
    ]
  }'
```

## Résultats Attendus

### Réponse /predict

```json
{
  "client_id": "CLIENT_HIGH_RISK_001",
  "risk_probability": 0.8567,
  "risk_category": "HIGH",
  "risk_factors": ["payment_instability", "avg_delay_days", "income_change_percentage"]
}
```

### Réponse /predict-with-report

```json
{
  "client_id": "CLIENT_HIGH_RISK_001",
  "risk_probability": 0.8567,
  "risk_category": "HIGH",
  "risk_factors": ["payment_instability", "avg_delay_days", "income_change_percentage"],
  "report_saved": true,
  "report_path": "reports/rapport_CLIENT_HIGH_RISK_001_20260228_153045.txt",
  "json_path": "reports/analyse_CLIENT_HIGH_RISK_001_20260228_153045.json",
  "report_preview": "================================================================================\nRAPPORT D'ANALYSE DE RISQUE..."
}
```
