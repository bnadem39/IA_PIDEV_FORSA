"""
API Test Script
Tests the FastAPI fraud detection endpoint
"""

import requests
import json

# API endpoint
BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test health check endpoint"""
    print("\n" + "="*60)
    print("Testing Health Check Endpoint")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/health")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Status: {result['status']}")
        print(f"✅ Model Loaded: {result['model_loaded']}")
        print(f"✅ Version: {result['version']}")
    else:
        print(f"❌ Error: {response.status_code}")


def test_low_risk_prediction():
    """Test prediction for low-risk client"""
    print("\n" + "="*60)
    print("Testing Low-Risk Client Prediction")
    print("="*60)
    
    low_risk_client = {
        "client_id": "TEST_LOW_001",
        "avg_delay_days": 2.5,
        "payment_instability": 0.12,
        "credit_utilization": 0.30,
        "monthly_transaction_count": 15,
        "transaction_amount_std": 180,
        "high_risk_country_transaction": 0,
        "unusual_night_transaction": 0,
        "address_changed": 0,
        "phone_changed": 0,
        "email_changed": 0,
        "country_changed": 0,
        "income_change_percentage": 3,
        "employment_changed": 0
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=low_risk_client
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n📊 Client: {result['client_id']}")
        print(f"   Risk Probability: {result['risk_probability']:.4f}")
        print(f"   Risk Category: {result['risk_category']}")
        print(f"   Top Risk Factors: {', '.join(result['risk_factors'])}")
        
        if result['risk_category'] == 'LOW':
            print("✅ Prediction: LOW RISK (as expected)")
        else:
            print(f"⚠️  Unexpected risk category: {result['risk_category']}")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)


def test_high_risk_prediction():
    """Test prediction for high-risk client"""
    print("\n" + "="*60)
    print("Testing High-Risk Client Prediction")
    print("="*60)
    
    high_risk_client = {
        "client_id": "TEST_HIGH_002",
        "avg_delay_days": 28,
        "payment_instability": 0.75,
        "credit_utilization": 0.95,
        "monthly_transaction_count": 52,
        "transaction_amount_std": 1800,
        "high_risk_country_transaction": 1,
        "unusual_night_transaction": 1,
        "address_changed": 1,
        "phone_changed": 1,
        "email_changed": 1,
        "country_changed": 1,
        "income_change_percentage": 200,
        "employment_changed": 1
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=high_risk_client
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n📊 Client: {result['client_id']}")
        print(f"   Risk Probability: {result['risk_probability']:.4f}")
        print(f"   Risk Category: {result['risk_category']}")
        print(f"   Top Risk Factors: {', '.join(result['risk_factors'])}")
        
        if result['risk_category'] == 'HIGH':
            print("✅ Prediction: HIGH RISK (as expected)")
        else:
            print(f"⚠️  Unexpected risk category: {result['risk_category']}")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)


def test_medium_risk_prediction():
    """Test prediction for medium-risk client"""
    print("\n" + "="*60)
    print("Testing Medium-Risk Client Prediction")
    print("="*60)
    
    medium_risk_client = {
        "client_id": "TEST_MEDIUM_003",
        "avg_delay_days": 12,
        "payment_instability": 0.40,
        "credit_utilization": 0.65,
        "monthly_transaction_count": 28,
        "transaction_amount_std": 800,
        "high_risk_country_transaction": 1,
        "unusual_night_transaction": 0,
        "address_changed": 1,
        "phone_changed": 0,
        "email_changed": 1,
        "country_changed": 0,
        "income_change_percentage": 50,
        "employment_changed": 0
    }
    
    response = requests.post(
        f"{BASE_URL}/predict",
        json=medium_risk_client
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n📊 Client: {result['client_id']}")
        print(f"   Risk Probability: {result['risk_probability']:.4f}")
        print(f"   Risk Category: {result['risk_category']}")
        print(f"   Top Risk Factors: {', '.join(result['risk_factors'])}")
        
        if result['risk_category'] == 'MEDIUM':
            print("✅ Prediction: MEDIUM RISK (as expected)")
        else:
            print(f"ℹ️  Risk category: {result['risk_category']} (may vary)")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("FRAUD DETECTION API TEST SUITE")
    print("="*60)
    print(f"\nTarget API: {BASE_URL}")
    print("\nMake sure the API is running:")
    print("  > cd api")
    print("  > py app.py")
    print("\n" + "="*60)
    
    try:
        # Run tests
        test_health_check()
        test_low_risk_prediction()
        test_high_risk_prediction()
        test_medium_risk_prediction()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS COMPLETED")
        print("="*60)
        
    except requests.exceptions.ConnectionError:
        print("\n" + "="*60)
        print("❌ CONNECTION ERROR")
        print("="*60)
        print("\nCould not connect to API.")
        print("Please make sure the API is running:")
        print("\n  1. Open a new terminal")
        print("  2. cd api")
        print("  3. py app.py")
        print("\nThen run this test script again.")
        print("="*60)
