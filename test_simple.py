import httpx
import json

print("Test de l'endpoint /credit-full-analysis...")

with open('reports/dummy_medical.pdf', 'rb') as f:
    files = {'medical_file': ('dummy_medical.pdf', f, 'application/pdf')}
    data = {
        'client_data_json': json.dumps({
            'client_id': 'TEST_OCR',
            'avg_delay_days': 5.0,
            'payment_instability': 0.1,
            'credit_utilization': 0.2,
            'monthly_transaction_count': 5,
            'transaction_amount_std': 100.0,
            'high_risk_country_transaction': 0,
            'unusual_night_transaction': 0,
            'address_changed': 0,
            'phone_changed': 0,
            'email_changed': 0,
            'country_changed': 0,
            'income_change_percentage': 10,
            'employment_changed': 0
        }),
        'request_id': 'TEST_OCR'
    }

    r = httpx.post('http://localhost:8000/credit-full-analysis',
                  data=data, files=files, timeout=120.0)

    print(f"Status: {r.status_code}")

    if r.status_code == 200:
        result = r.json()
        print("✅ Analyse réussie!")
        print(f"Client ID: {result.get('client_id')}")
        print(f"Fraude: {result.get('fraud_risk_probability'):.2f}% - {result.get('fraud_risk_category')}")
        print(f"Assurance: {result.get('insurance_ai_result')}")
        print(f"Décision: {result.get('global_decision')}")
        print(f"PDF généré: {result.get('global_report_saved')}")

        if "N/A" not in str(result.get('insurance_ai_result', '')):
            print("✅ Analyse médicale fonctionnelle!")
        else:
            print("❌ Analyse médicale toujours N/A")
    else:
        print(f"❌ Erreur: {r.text}")