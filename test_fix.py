"""Test script to verify credit_utilization fix"""
import requests
import json

# Test data WITHOUT credit_utilization (like Spring Boot sends)
test_data = {
    "client_id": "TEST_FROM_SPRING_001",
    "avg_delay_days": 28.5,
    "payment_instability": 0.82,
    "monthly_transaction_count": 52,
    "transaction_amount_std": 1850.0,
    "high_risk_country_transaction": 1,
    "unusual_night_transaction": 1,
    "address_changed": 1,
    "phone_changed": 1,
    "email_changed": 1,
    "country_changed": 1,
    "income_change_percentage": 175.0,
    "employment_changed": 1
    # NO credit_utilization field!
}

print("Testing /predict-with-report WITHOUT credit_utilization...")
print(f"Request data: {json.dumps(test_data, indent=2)}")
print("\n" + "="*80 + "\n")

try:
    response = requests.post('http://127.0.0.1:8000/predict-with-report', json=test_data, timeout=30)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 200:
        print("\n✅ SUCCESS! API accepts requests without credit_utilization")
        result = response.json()
        print(f"\n📊 Risk Score: {result['risk_probability']:.4f}")
        print(f"📊 Risk Category: {result['risk_category']}")
        print(f"📊 Risk Factors: {', '.join(result['risk_factors'])}")
        print(f"📄 Report Saved: {result.get('report_saved', False)}")
        if result.get('report_path'):
            print(f"📄 Report Path: {result['report_path']}")
    else:
        print(f"\n❌ FAILED! Error: {response.text}")
        
except requests.exceptions.RequestException as e:
    print(f"❌ Connection error: {e}")
    print("\nMake sure the API server is running on http://127.0.0.1:8000")
