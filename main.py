"""
Script de test — Analyse et rapport 100% LM Studio
"""

import sys
from src.llm_analyzer import LLMRiskAnalyzer, create_llm_analysis, generate_llm_report
from src.report_generator import save_report, save_analysis_json, save_report_pdf


def test_high_risk_client():
    """Test client HAUT risque"""
    print("\n" + "="*80)
    print("TEST: CLIENT HAUT RISQUE")
    print("="*80)
    
    # 1. Données client
    client_data = {
        'client_id': 'CLI_9999_HIGH',
        'avg_delay_days': 45.8,
        'payment_instability': 0.87,
        'credit_utilization': 95.2,
        'monthly_transaction_count': 3,
        'nb_modifs_profil': 12,
        'ratio_rejets': 0.35,
        'montant_moyen_transaction': 25000
    }
    
    risk_score = 87.3
    
    alerts = [
        "Retards paiement sévères (45.8j en moyenne)",
        "Instabilité extrême (0.87)",
        "Utilisation crédit critique (95.2%)",
        "Modifications profil suspectes (12 en 6 mois)",
        "Taux rejet transactions élevé (35%)"
    ]
    
    anomalies = [
        "Pic montants après modifications profil",
        "Transactions géographiquement incohérentes",
        "Pattern temporel suspect (nuit/weekend)"
    ]
    
    strengths = [
        "Compte actif depuis 8 mois"
    ]
    
    # 2. Analyse via LM Studio (avec fallback auto)
    print("\n🔄 Analyse via LM Studio...")
    analysis = create_llm_analysis(risk_score, alerts, anomalies, strengths, client_data)
    provider = analysis.get('metadata', {}).get('provider', 'inconnu')
    print(f"✓ Analyse générée (provider: {provider})")
    
    # 3. Génération rapport via LM Studio
    system_data = {
        'client_id': client_data['client_id'],
        'risk_score': risk_score,
        'risk_category': 'CRITIQUE',
        'alert_count': len(alerts),
        'alerts': alerts,
        'anomaly_count': len(anomalies),
        'anomalies': anomalies,
        'strengths': strengths,
        'client_data': client_data
    }
    
    print("\n📝 Génération rapport via LM Studio...")
    report_text = generate_llm_report(client_data, system_data, analysis)
    
    # 4. Sauvegarde
    txt_path = save_report(client_data['client_id'], report_text)
    
    full_data = {
        'system_data': system_data,
        'llm_analysis': analysis
    }
    json_path = save_analysis_json(client_data['client_id'], full_data)
    
    # 5. Génération PDF
    print("📄 Génération PDF...")
    try:
        pdf_path = save_report_pdf(client_data['client_id'], client_data, system_data, analysis)
        print(f"✅ Rapport PDF: {pdf_path}")
    except Exception as e:
        print(f"⚠️  Erreur PDF: {e}")
    
    print(f"\n✅ Rapport TXT: {txt_path}")
    print(f"✅ Analyse JSON: {json_path}")
    
    # 6. Affichage
    print("\n" + "─"*80)
    print("APERÇU RAPPORT:")
    print("─"*80)
    print(report_text[:1500] + "\n...\n[TRONQUÉ]")
    
    return txt_path, json_path


def test_low_risk_client():
    """Test client FAIBLE risque"""
    print("\n" + "="*80)
    print("TEST: CLIENT FAIBLE RISQUE")
    print("="*80)
    
    # 1. Données client
    client_data = {
        'client_id': 'CLI_0001_LOW',
        'avg_delay_days': 2.1,
        'payment_instability': 0.15,
        'credit_utilization': 28.5,
        'monthly_transaction_count': 45,
        'nb_modifs_profil': 1,
        'ratio_rejets': 0.02,
        'montant_moyen_transaction': 1200
    }
    
    risk_score = 15.7
    
    alerts = []
    
    anomalies = [
        "Légère augmentation fréquence transactions (+5%)"
    ]
    
    strengths = [
        "Paiements toujours à temps (retard moyen 2.1j)",
        "Stabilité financière excellente (0.15)",
        "Utilisation crédit saine (28.5%)",
        "Profil stable (1 seule modification)",
        "Faible taux rejet (2%)",
        "Volume transactions régulier (45/mois)"
    ]
    
    # 2. Analyse via LM Studio (avec fallback auto)
    print("\n🔄 Analyse via LM Studio...")
    analysis = create_llm_analysis(risk_score, alerts, anomalies, strengths, client_data)
    provider = analysis.get('metadata', {}).get('provider', 'inconnu')
    print(f"✓ Analyse générée (provider: {provider})")
    
    # 3. Génération rapport via LM Studio
    system_data = {
        'client_id': client_data['client_id'],
        'risk_score': risk_score,
        'risk_category': 'FAIBLE',
        'alert_count': len(alerts),
        'alerts': alerts if alerts else ["Aucune alerte"],
        'anomaly_count': len(anomalies),
        'anomalies': anomalies,
        'strengths': strengths,
        'client_data': client_data
    }
    
    print("\n📝 Génération rapport via LM Studio...")
    report_text = generate_llm_report(client_data, system_data, analysis)
    
    # 4. Sauvegarde
    txt_path = save_report(client_data['client_id'], report_text)
    
    full_data = {
        'system_data': system_data,
        'llm_analysis': analysis
    }
    json_path = save_analysis_json(client_data['client_id'], full_data)
    
    # 5. Génération PDF
    print("📄 Génération PDF...")
    try:
        pdf_path = save_report_pdf(client_data['client_id'], client_data, system_data, analysis)
        print(f"✅ Rapport PDF: {pdf_path}")
    except Exception as e:
        print(f"⚠️  Erreur PDF: {e}")
    
    print(f"\n✅ Rapport TXT: {txt_path}")
    print(f"✅ Analyse JSON: {json_path}")
    
    # 6. Affichage
    print("\n" + "─"*80)
    print("APERÇU RAPPORT:")
    print("─"*80)
    print(report_text[:1500] + "\n...\n[TRONQUÉ]")
    
    return txt_path, json_path


if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
    else:
        test_type = "high"
    
    print(f"\n🚀 DÉMARRAGE TEST: {test_type.upper()}")
    
    try:
        if test_type == "high":
            test_high_risk_client()
        elif test_type == "low":
            test_low_risk_client()
        else:
            print(f"Type inconnu: {test_type}")
            print("Usage: py main.py [high|low]")
            sys.exit(1)
        
        print("\n✅ TEST TERMINÉ AVEC SUCCÈS!\n")
    except Exception as e:
        print(f"\n❌ ERREUR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
