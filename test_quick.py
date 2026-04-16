"""
Test rapide — Génération d'un rapport complet via LM Studio
LM Studio DOIT être démarré avec un modèle chargé.
"""

from src.llm_analyzer import create_llm_analysis, generate_llm_report
from src.report_generator import save_report, save_analysis_json, save_report_pdf

# Données client à HAUT risque
client_data = {
    'client_id': 'CLI_TEST_001',
    'avg_delay_days': 42.5,
    'payment_instability': 0.78,
    'credit_utilization': 92.3,
    'monthly_transaction_count': 5,
    'nb_modifs_profil': 8,
    'ratio_rejets': 0.28,
    'montant_moyen_transaction': 18500
}

risk_score = 83.7

alerts = [
    "Retards de paiement importants (42.5 jours en moyenne)",
    "Instabilité financière élevée (0.78)",
    "Utilisation du crédit excessive (92.3%)",
    "Modifications du profil suspectes (8 modifications en 3 mois)",
    "Taux de rejet élevé (28%)"
]

anomalies = [
    "Augmentation brutale des montants de transaction après modification du profil",
    "Transactions provenant de zones géographiques inhabituelles",
    "Activité nocturne suspecte"
]

strengths = [
    "Client depuis 10 mois",
    "Quelques paiements effectués à temps"
]

print("\n" + "="*80)
print("GÉNÉRATION DE RAPPORT DE TEST — 100% LM STUDIO")
print("="*80)

# 1. Analyse JSON via LM Studio
print("\n🔄 Génération de l'analyse JSON via LM Studio...")
analysis = create_llm_analysis(risk_score, alerts, anomalies, strengths, client_data)
print(f"✅ Analyse JSON générée (modèle: {analysis['metadata']['model']})")

# 2. Données système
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

# 3. Rapport textuel via LM Studio
print("📝 Génération du rapport complet via LM Studio...")
report_text = generate_llm_report(client_data, system_data, analysis)
print(f"✅ Rapport généré ({len(report_text)} caractères)")

# 4. Sauvegarde
txt_path = save_report(client_data['client_id'], report_text)
json_path = save_analysis_json(client_data['client_id'], {
    'system_data': system_data,
    'llm_analysis': analysis
})

print(f"\n✅ Rapport TXT sauvegardé: {txt_path}")
print(f"✅ Analyse JSON sauvegardée: {json_path}")

# 5. PDF
print("📄 Génération du PDF...")
try:
    pdf_path = save_report_pdf(client_data['client_id'], client_data, system_data, analysis)
    print(f"✅ Rapport PDF sauvegardé: {pdf_path}")
except Exception as e:
    print(f"⚠️ Erreur génération PDF: {e}")

# 6. Affichage
print("\n" + "="*80)
print("RAPPORT COMPLET (généré par LM Studio)")
print("="*80 + "\n")
print(report_text)

print("\n" + "="*80)
print("✅ GÉNÉRATION TERMINÉE — 100% LM Studio!")
print("="*80 + "\n")
