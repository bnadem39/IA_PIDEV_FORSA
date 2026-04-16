"""
Test Système — Vérifie que LM Studio est opérationnel et que le pipeline fonctionne
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))


def test_imports():
    """Tester les imports"""
    print("\n🧪 Test 1: Imports des modules...")

    try:
        from src.llm_analyzer import LLMRiskAnalyzer, create_llm_analysis, generate_llm_report
        from src.report_generator import generate_full_report, save_report, save_analysis_json
        print("   ✓ Tous les modules importés")
        return True
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False


def test_lm_studio_connection():
    """Tester la connexion à LM Studio"""
    print("\n🧪 Test 2: Connexion à LM Studio...")

    try:
        from src.llm_analyzer import LLMRiskAnalyzer

        analyzer = LLMRiskAnalyzer()
        available = analyzer.is_available()

        if available:
            print(f"   ✓ LM Studio accessible — modèle : {analyzer.model}")
            return True
        else:
            print(f"   ✗ LM Studio non accessible sur {analyzer.base_url}")
            print("   → Démarrez LM Studio et chargez un modèle")
            return False
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False


def test_llm_analysis():
    """Tester l'analyse JSON via LM Studio"""
    print("\n🧪 Test 3: Analyse JSON via LM Studio...")

    try:
        from src.llm_analyzer import create_llm_analysis

        analysis = create_llm_analysis(
            risk_score=92.0,
            alerts=["Retards de paiement importants (35 jours)"],
            anomalies=["Transactions nocturnes suspectes"],
            strengths=["Client actif depuis 2 ans"],
            client_data={'client_id': 'TEST_SYS_001', 'avg_delay_days': 35.0,
                         'payment_instability': 0.65, 'credit_utilization': 88.0}
        )

        assert 'synthese_executive' in analysis, "Clé 'synthese_executive' manquante"
        assert 'analyse_detaillee' in analysis, "Clé 'analyse_detaillee' manquante"
        assert 'recommandations' in analysis, "Clé 'recommandations' manquante"
        assert 'decision_finale' in analysis, "Clé 'decision_finale' manquante"
        assert analysis['metadata']['provider'] == 'lm_studio', "Provider devrait être 'lm_studio'"

        print(f"   ✓ Analyse JSON correcte — Décision: {analysis['synthese_executive']['decision_recommandee']}")
        return True
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        return False


def test_report_generation():
    """Tester la génération de rapport via LM Studio"""
    print("\n🧪 Test 4: Rapport textuel via LM Studio...")

    try:
        from src.llm_analyzer import create_llm_analysis, generate_llm_report

        client_data = {
            'client_id': 'TEST_SYS_001',
            'avg_delay_days': 32.5,
            'payment_instability': 0.65,
            'credit_utilization': 94.0,
            'monthly_transaction_count': 8
        }

        analysis = create_llm_analysis(
            risk_score=92.0,
            alerts=["Alerte test"],
            anomalies=["Anomalie test"],
            strengths=[],
            client_data=client_data
        )

        system_data = {
            'client_id': 'TEST_SYS_001',
            'risk_score': 92.0,
            'risk_category': 'CRITIQUE',
            'alert_count': 1,
            'alerts': ["Alerte test"],
            'anomaly_count': 1,
            'anomalies': ["Anomalie test"],
            'strengths': [],
            'client_data': client_data
        }

        report = generate_llm_report(client_data, system_data, analysis)

        assert len(report) > 200, f"Rapport trop court ({len(report)} caractères)"

        print(f"   ✓ Rapport généré ({len(report)} caractères)")
        return True
    except Exception as e:
        print(f"   ✗ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n" + "="*80)
    print(" "*15 + "TEST SYSTÈME — 100% LM STUDIO")
    print("="*80)

    results = [
        ("Imports", test_imports()),
        ("LM Studio Connection", test_lm_studio_connection()),
    ]

    # Only run LLM tests if connection works
    if results[-1][1]:
        results.append(("LLM Analysis (JSON)", test_llm_analysis()))
        if results[-1][1]:
            results.append(("LLM Report (Text)", test_report_generation()))
        else:
            results.append(("LLM Report (Text)", False))
    else:
        results.append(("LLM Analysis (JSON)", False))
        results.append(("LLM Report (Text)", False))
        print("\n⚠️  LM Studio non disponible — tests LLM ignorés")

    print("\n" + "="*80)
    print("RÉSULTATS")
    print("="*80 + "\n")

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status:10} | {name}")

    total_pass = sum(1 for _, s in results if s)
    print(f"\n{'─'*80}")
    print(f"Total: {total_pass}/{len(results)} tests réussis")

    if total_pass == len(results):
        print("\n🎉 Tout fonctionne ! Le pipeline LM Studio est opérationnel.")
    elif total_pass >= 2:
        print("\n⚠️  LM Studio semble inaccessible. Démarrez-le et rechargez un modèle.")
    else:
        print("\n❌ Des erreurs critiques ont été détectées.")

    print()


if __name__ == "__main__":
    main()
