"""
Script de test pour l'intégration Backend Spring <-> API Python
Simule les appels que le backend Spring (port 8089) fera à l'API Python (port 8000)
"""

import requests
import json
from datetime import datetime

# URL de base de l'API Python
API_BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test 1: Vérifier que l'API est opérationnelle"""
    print("\n" + "="*80)
    print("TEST 1: Health Check")
    print("="*80)
    
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        response.raise_for_status()
        data = response.json()
        
        print(f"✅ API Status: {data['status']}")
        print(f"✅ Model Loaded: {data['model_loaded']}")
        print(f"✅ Version: {data['version']}")
        
        return data['model_loaded']
    
    except requests.exceptions.ConnectionError:
        print("❌ ERREUR: Impossible de se connecter à l'API")
        print("   Assurez-vous que l'API Python tourne sur le port 8000")
        print("   Commande: python api/app.py")
        return False
    
    except Exception as e:
        print(f"❌ ERREUR: {e}")
        return False


def test_predict_only(client_data):
    """Test 2: Prédiction simple (sans rapport)"""
    print("\n" + "="*80)
    print("TEST 2: Prédiction Simple (endpoint: /predict)")
    print("="*80)
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/predict",
            json=client_data,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ Client ID: {result.get('client_id')}")
        print(f"✅ Risk Probability: {result['risk_probability']:.4f} ({result['risk_probability']*100:.2f}%)")
        print(f"✅ Risk Category: {result['risk_category']}")
        print(f"✅ Risk Factors: {', '.join(result['risk_factors'][:3])}")
        
        return result
    
    except Exception as e:
        print(f"❌ ERREUR: {e}")
        if hasattr(e, 'response'):
            print(f"   Détails: {e.response.text}")
        return None


def test_predict_with_report(client_data):
    """Test 3: Prédiction avec génération de rapport (NOUVEAU ENDPOINT)"""
    print("\n" + "="*80)
    print("TEST 3: Prédiction + Rapport (endpoint: /predict-with-report)")
    print("="*80)
    print("🔄 Appel à l'API...")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/predict-with-report",
            json=client_data,
            headers={"Content-Type": "application/json"},
            timeout=60  # Timeout plus long car génération de rapport
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"\n📊 RÉSULTATS DE LA PRÉDICTION:")
        print(f"   Client ID: {result.get('client_id')}")
        print(f"   Risk Probability: {result['risk_probability']:.4f} ({result['risk_probability']*100:.2f}%)")
        print(f"   Risk Category: {result['risk_category']}")
        print(f"   Risk Factors: {', '.join(result['risk_factors'][:3])}")
        
        print(f"\n📄 GÉNÉRATION DU RAPPORT:")
        print(f"   Report Saved: {'✅ OUI' if result['report_saved'] else '❌ NON'}")
        
        if result['report_saved']:
            print(f"   Report Path: {result['report_path']}")
            print(f"   JSON Path: {result['json_path']}")
            
            if result.get('report_preview'):
                print(f"\n📝 APERÇU DU RAPPORT:")
                print("-" * 80)
                print(result['report_preview'])
                print("-" * 80)
        
        return result
    
    except requests.exceptions.Timeout:
        print("❌ ERREUR: Timeout - la génération du rapport a pris trop de temps")
        return None
    
    except Exception as e:
        print(f"❌ ERREUR: {e}")
        if hasattr(e, 'response'):
            print(f"   Détails: {e.response.text}")
        return None


def main():
    """Exécuter tous les tests"""
    print("\n" + "="*80)
    print("TESTS D'INTÉGRATION BACKEND SPRING <-> API PYTHON")
    print("="*80)
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API URL: {API_BASE_URL}")
    
    # Test 1: Health check
    if not test_health_check():
        print("\n❌ L'API n'est pas disponible. Tests annulés.")
        return
    
    # Données de test - Client à HAUT RISQUE
    client_high_risk = {
        "client_id": "CLIENT_TEST_001",
        "avg_delay_days": 25.5,
        "payment_instability": 0.78,
        "monthly_transaction_count": 45,
        "transaction_amount_std": 1500.0,
        "high_risk_country_transaction": 1,
        "unusual_night_transaction": 1,
        "address_changed": 1,
        "phone_changed": 1,
        "email_changed": 1,
        "country_changed": 0,
        "income_change_percentage": 150.0,
        "employment_changed": 1
    }
    
    # Données de test - Client à FAIBLE RISQUE
    client_low_risk = {
        "client_id": "CLIENT_TEST_002",
        "avg_delay_days": 2.1,
        "payment_instability": 0.15,
        "monthly_transaction_count": 28,
        "transaction_amount_std": 320.0,
        "high_risk_country_transaction": 0,
        "unusual_night_transaction": 0,
        "address_changed": 0,
        "phone_changed": 0,
        "email_changed": 0,
        "country_changed": 0,
        "income_change_percentage": 12.0,
        "employment_changed": 0
    }
    
    # Test 2: Prédiction simple (haut risque)
    test_predict_only(client_high_risk)
    
    # Test 3: Prédiction avec rapport (haut risque)
    test_predict_with_report(client_high_risk)
    
    # Test 4: Prédiction avec rapport (faible risque)
    print("\n" + "="*80)
    print("TEST 4: Client Faible Risque")
    print("="*80)
    test_predict_with_report(client_low_risk)
    
    print("\n" + "="*80)
    print("TESTS TERMINÉS")
    print("="*80)
    print("\n💡 PROCHAINES ÉTAPES:")
    print("   1. Vérifier les rapports générés dans le dossier 'reports/'")
    print("   2. Configurer le backend Spring pour appeler /predict-with-report")
    print("   3. Tester l'intégration complète Spring -> Python")
    print()


if __name__ == "__main__":
    main()
