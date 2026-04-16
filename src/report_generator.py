"""
Report Generator — 100% LM Studio

La génération du rapport textuel est déléguée à LM Studio via llm_analyzer.
Ce module fournit :
  - generate_full_report() : appelle LM Studio pour produire le rapport
  - save_report() : sauvegarde TXT
  - save_analysis_json() : sauvegarde JSON
  - save_report_pdf() : sauvegarde PDF avec graphiques
"""

import json
import os
import io
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


# ====================================================================
# REPORT GENERATION (via LM Studio)
# ====================================================================

def generate_full_report(client_data: Dict, system_data: Dict, llm_analysis: Dict) -> str:
    """
    Génère le rapport complet en appelant LM Studio.

    LM Studio DOIT être démarré.

    Args:
        client_data: Données brutes du client
        system_data: Données système (score, alertes, anomalies, etc.)
        llm_analysis: Analyse JSON produite par create_llm_analysis()

    Returns:
        Rapport textuel complet généré par le LLM
    """
    # Import ici pour éviter les imports circulaires
    import sys
    _src = str(Path(__file__).parent)
    if _src not in sys.path:
        sys.path.insert(0, _src)

    from llm_analyzer import generate_llm_report
    return generate_llm_report(client_data, system_data, llm_analysis)


# ====================================================================
# SAVE FUNCTIONS
# ====================================================================

def save_report(client_id: str, report_text: str, output_dir: str = "reports") -> str:
    """Sauvegarder rapport TXT"""
    Path(output_dir).mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_{client_id}_{timestamp}.txt"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report_text)

    return filepath


def save_analysis_json(client_id: str, full_data: Dict, output_dir: str = "reports") -> str:
    """Sauvegarder JSON"""
    Path(output_dir).mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"analyse_{client_id}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(full_data, f, indent=2, ensure_ascii=False)

    return filepath


# ====================================================================
# CHART GENERATION HELPERS (for PDF)
# ====================================================================

def _create_risk_gauge_chart(risk_score: float, risk_category: str) -> io.BytesIO:
    """Créer un graphique de jauge pour le score de risque"""
    fig, ax = plt.subplots(figsize=(6, 3), subplot_kw={'projection': 'polar'})

    theta = np.linspace(0, np.pi, 100)

    colors_zones = ['#27ae60', '#f39c12', '#e74c3c']
    thresholds = [0, 40, 75, 100]

    for i in range(len(thresholds) - 1):
        start = np.pi * (1 - thresholds[i+1]/100)
        end = np.pi * (1 - thresholds[i]/100)
        theta_zone = np.linspace(start, end, 30)
        ax.fill_between(theta_zone, 0, 1, color=colors_zones[i], alpha=0.3)

    angle = np.pi * (1 - risk_score/100)
    ax.plot([angle, angle], [0, 0.9], color='black', linewidth=3)
    ax.plot(angle, 0.9, 'o', color='black', markersize=10)

    ax.set_ylim(0, 1)
    ax.set_theta_zero_location('W')
    ax.set_theta_direction(1)
    ax.set_xticks(np.pi * np.array([1, 0.75, 0.5, 0.25, 0]))
    ax.set_xticklabels(['0%', '25%', '50%', '75%', '100%'])
    ax.set_yticks([])
    ax.spines['polar'].set_visible(False)
    ax.grid(True, alpha=0.3)

    plt.title(f'Score de Risque: {risk_score:.1f}% - {risk_category}',
              fontsize=14, fontweight='bold', pad=20)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return buf


def _create_metrics_comparison_chart(client_data: Dict, system_data: Dict) -> io.BytesIO:
    """Créer un graphique de comparaison des métriques vs seuils"""
    fig, ax = plt.subplots(figsize=(8, 5))

    metrics = {
        'Retard Pmt\n(jours)': {
            'value': client_data.get('avg_delay_days', 0),
            'threshold': 30,
            'higher_is_worse': True
        },
        'Instabilité\n(0-1)': {
            'value': client_data.get('payment_instability', 0),
            'threshold': 0.5,
            'higher_is_worse': True
        },
        'Utilisation\nCrédit (%)': {
            'value': client_data.get('credit_utilization', 0),
            'threshold': 70,
            'higher_is_worse': True
        },
        'Transactions\n/mois': {
            'value': client_data.get('monthly_transaction_count', 0),
            'threshold': 10,
            'higher_is_worse': False
        }
    }

    labels = list(metrics.keys())
    normalized_values = []
    normalized_thresholds = []
    colors_bars = []

    for label in labels:
        m = metrics[label]
        val = m['value']
        thresh = m['threshold']

        if 'Instabilité' in label:
            val_norm = val * 100
            thresh_norm = thresh * 100
        elif 'Transactions' in label:
            val_norm = min(val / thresh * 50, 100)
            thresh_norm = 50
        else:
            val_norm = val
            thresh_norm = thresh

        normalized_values.append(val_norm)
        normalized_thresholds.append(thresh_norm)

        if m['higher_is_worse']:
            colors_bars.append('#e74c3c' if val > thresh else '#27ae60')
        else:
            colors_bars.append('#27ae60' if val >= thresh else '#f39c12')

    x = np.arange(len(labels))
    width = 0.35

    bars1 = ax.bar(x - width/2, normalized_values, width, label='Valeur Client', color=colors_bars, alpha=0.8)
    bars2 = ax.bar(x + width/2, normalized_thresholds, width, label='Seuil', color='gray', alpha=0.5)

    ax.set_ylabel('Valeur', fontsize=11, fontweight='bold')
    ax.set_title('Comparaison Métriques de Risque', fontsize=13, fontweight='bold', pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.legend(loc='upper right')
    ax.grid(axis='y', alpha=0.3)

    for bar in bars1:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}', ha='center', va='bottom', fontsize=8)

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return buf


def _create_risk_radar_chart(client_data: Dict, system_data: Dict) -> io.BytesIO:
    """Créer un graphique radar du profil de risque"""
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(projection='polar'))

    categories = [
        'Retard\nPaiement',
        'Instabilité\nFinancière',
        'Utilisation\nCrédit',
        'Activité\nTransactions',
        'Modifications\nProfil'
    ]

    values = [
        min(client_data.get('avg_delay_days', 0) / 60 * 100, 100),
        client_data.get('payment_instability', 0) * 100,
        client_data.get('credit_utilization', 0),
        max(0, 100 - client_data.get('monthly_transaction_count', 0) * 5),
        min(client_data.get('nb_modifs_profil', 0) * 10, 100)
    ]

    values += values[:1]

    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]

    ax.plot(angles, values, 'o-', linewidth=2, color='#e74c3c', label='Profil Client')
    ax.fill(angles, values, alpha=0.25, color='#e74c3c')

    threshold_line = [50] * len(angles)
    ax.plot(angles, threshold_line, '--', linewidth=1.5, color='gray', alpha=0.7, label='Seuil Moyen')

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10)
    ax.set_ylim(0, 100)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(['25', '50', '75', '100'], fontsize=8, color='gray')
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

    plt.title('Profil de Risque Multi-Dimensionnel', fontsize=13, fontweight='bold', pad=20)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return buf


def _create_alert_distribution_chart(system_data: Dict) -> io.BytesIO:
    """Créer un graphique de distribution des alertes/anomalies"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    alert_count = system_data.get('alert_count', 0)
    anomaly_count = system_data.get('anomaly_count', 0)
    strength_count = len(system_data.get('strengths', []))

    categories = ['Alertes', 'Anomalies', 'Points\nForts']
    counts = [alert_count, anomaly_count, strength_count]
    colors_pie = ['#e74c3c', '#f39c12', '#27ae60']

    if sum(counts) > 0:
        wedges, texts, autotexts = ax1.pie(
            counts, labels=categories, colors=colors_pie,
            autopct='%1.0f%%', startangle=90, textprops={'fontsize': 10}
        )
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
    else:
        ax1.text(0.5, 0.5, 'Aucune donnée', ha='center', va='center')

    ax1.set_title('Répartition des Signaux', fontsize=12, fontweight='bold')

    risk_score = system_data.get('risk_score', 0)
    ax2.barh(['Score de\nRisque'], [risk_score],
             color='#e74c3c' if risk_score >= 75 else '#f39c12' if risk_score >= 40 else '#27ae60',
             height=0.5)
    ax2.set_xlim(0, 100)
    ax2.set_xlabel('Score (%)', fontsize=10)
    ax2.set_title(f'Score Global: {risk_score:.1f}%', fontsize=12, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)

    ax2.axvspan(0, 40, alpha=0.1, color='green')
    ax2.axvspan(40, 75, alpha=0.1, color='orange')
    ax2.axvspan(75, 100, alpha=0.1, color='red')

    ax2.text(20, 0.7, 'FAIBLE', ha='center', fontsize=8, alpha=0.6)
    ax2.text(57.5, 0.7, 'MOYEN', ha='center', fontsize=8, alpha=0.6)
    ax2.text(87.5, 0.7, 'CRITIQUE', ha='center', fontsize=8, alpha=0.6)

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return buf


# ====================================================================
# PDF GENERATION
# ====================================================================

def save_report_pdf(client_id: str, client_data: Dict, system_data: Dict,
                    llm_analysis: Dict, output_dir: str = "reports") -> str:
    """
    Sauvegarde le rapport en PDF avec graphiques.

    Le contenu textuel des sections est extrait de l'analyse JSON
    produite par LM Studio. Les graphiques sont générés localement.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            PageBreak, Image
        )
        from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    except ImportError:
        raise ImportError("reportlab non installé. Exécutez: pip install reportlab>=4.0.0")

    Path(output_dir).mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_{client_id}_{timestamp}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(
        filepath, pagesize=letter,
        rightMargin=0.75*inch, leftMargin=0.75*inch,
        topMargin=0.75*inch, bottomMargin=0.75*inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Heading1'],
        fontSize=24, textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30, alignment=TA_CENTER, fontName='Helvetica-Bold'
    )
    heading_style = ParagraphStyle(
        'CustomHeading', parent=styles['Heading2'],
        fontSize=14, textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12, spaceBefore=12, fontName='Helvetica-Bold'
    )
    body_style = ParagraphStyle(
        'CustomBody', parent=styles['BodyText'],
        fontSize=10, textColor=colors.HexColor('#333333'),
        spaceAfter=6, alignment=TA_JUSTIFY, fontName='Helvetica'
    )
    footer_style = ParagraphStyle(
        'Footer', parent=styles['Normal'],
        fontSize=8, textColor=colors.HexColor('#666666'), alignment=TA_CENTER
    )

    story = []

    # === EN-TÊTE ===
    risk_score = system_data.get('risk_score', 0)
    risk_cat = system_data.get('risk_category', 'N/A')

    story.append(Paragraph("RAPPORT D'ANALYSE DE RISQUE DE FRAUDE", title_style))
    story.append(Spacer(1, 0.2*inch))

    if risk_score >= 75:
        risk_color = colors.HexColor('#e74c3c')
    elif risk_score >= 40:
        risk_color = colors.HexColor('#f39c12')
    else:
        risk_color = colors.HexColor('#27ae60')

    info_data = [
        ['Client ID:', client_id],
        ['Date:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ['Score de Risque:', f'{risk_score:.2f}%'],
        ['Classification:', risk_cat],
        ['Généré par:', f"LM Studio ({llm_analysis.get('metadata', {}).get('model', 'N/A')})"],
    ]

    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
        ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
        ('TEXTCOLOR', (0, 2), (0, 2), risk_color),
        ('TEXTCOLOR', (1, 2), (1, 2), risk_color),
        ('FONT', (1, 2), (1, 2), 'Helvetica-Bold', 12),
        ('TEXTCOLOR', (0, 3), (0, 3), risk_color),
        ('TEXTCOLOR', (1, 3), (1, 3), risk_color),
        ('FONT', (1, 3), (1, 3), 'Helvetica-Bold', 11),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.3*inch))

    # === SYNTHÈSE EXECUTIVE ===
    synth = llm_analysis.get('synthese_executive', {})
    story.append(Paragraph("SYNTHÈSE EXECUTIVE", heading_style))
    story.append(Paragraph(f"<b>{synth.get('titre', 'N/A')}</b>", body_style))
    story.append(Paragraph(synth.get('resume_une_phrase', 'N/A'), body_style))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("<b>Évaluation:</b>", body_style))
    story.append(Paragraph(synth.get('evaluation_risque_narrative', 'N/A'), body_style))

    decision_data = [
        ['Décision Recommandée:', synth.get('decision_recommandee', 'N/A')],
        ["Niveau d'Urgence:", synth.get('niveau_urgence', 'N/A')],
    ]
    decision_table = Table(decision_data, colWidths=[2.5*inch, 3.5*inch])
    decision_table.setStyle(TableStyle([
        ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
        ('FONT', (1, 0), (1, -1), 'Helvetica-Bold', 11),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(Spacer(1, 0.15*inch))
    story.append(decision_table)
    story.append(Spacer(1, 0.3*inch))

    # === GRAPHIQUES ===
    story.append(Paragraph("VISUALISATIONS", heading_style))
    story.append(Spacer(1, 0.1*inch))

    try:
        gauge_buf = _create_risk_gauge_chart(risk_score, risk_cat)
        story.append(Image(gauge_buf, width=5*inch, height=2.5*inch))
        story.append(Spacer(1, 0.2*inch))

        metrics_buf = _create_metrics_comparison_chart(client_data, system_data)
        story.append(Image(metrics_buf, width=6*inch, height=3.5*inch))
        story.append(Spacer(1, 0.2*inch))

        story.append(PageBreak())

        radar_buf = _create_risk_radar_chart(client_data, system_data)
        story.append(Image(radar_buf, width=5.5*inch, height=5.5*inch))
        story.append(Spacer(1, 0.2*inch))

        dist_buf = _create_alert_distribution_chart(system_data)
        story.append(Image(dist_buf, width=6.5*inch, height=3*inch))
    except Exception as e:
        story.append(Paragraph(f"<i>Erreur génération graphiques: {e}</i>", body_style))

    story.append(Spacer(1, 0.3*inch))

    # === ANALYSE DÉTAILLÉE ===
    detail = llm_analysis.get('analyse_detaillee', {})
    story.append(Paragraph("ANALYSE DÉTAILLÉE", heading_style))
    story.append(Paragraph("<b>Analyse des Alertes:</b>", body_style))
    story.append(Paragraph(detail.get('analyse_alertes', 'N/A'), body_style))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("<b>Analyse Comportementale:</b>", body_style))
    story.append(Paragraph(detail.get('analyse_comportementale', 'N/A'), body_style))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("<b>Red Flags Fraude:</b>", body_style))
    story.append(Paragraph(detail.get('red_flags_fraude', 'N/A'), body_style))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("<b>Éléments Atténuants:</b>", body_style))
    story.append(Paragraph(detail.get('elements_attenuants', 'N/A'), body_style))
    story.append(Spacer(1, 0.3*inch))

    # === RECOMMANDATIONS ===
    reco = llm_analysis.get('recommandations', {})
    story.append(Paragraph("RECOMMANDATIONS", heading_style))

    if reco.get('actions_immediates'):
        story.append(Paragraph("<b>Actions Immédiates:</b>", body_style))
        for action in reco['actions_immediates']:
            story.append(Paragraph(f"• {action}", body_style))
        story.append(Spacer(1, 0.1*inch))

    if reco.get('actions_court_terme'):
        story.append(Paragraph("<b>Actions Court Terme:</b>", body_style))
        for action in reco['actions_court_terme']:
            story.append(Paragraph(f"• {action}", body_style))
        story.append(Spacer(1, 0.1*inch))

    if reco.get('conditions_reevaluation'):
        story.append(Paragraph("<b>Conditions de Réévaluation:</b>", body_style))
        for condition in reco['conditions_reevaluation']:
            story.append(Paragraph(f"• {condition}", body_style))

    story.append(Spacer(1, 0.3*inch))

    # === DÉCISION FINALE ===
    dec = llm_analysis.get('decision_finale', {})
    story.append(Paragraph("DÉCISION FINALE", heading_style))
    story.append(Paragraph(f"<b>Verdict:</b> {dec.get('verdict', 'N/A')}", body_style))
    story.append(Paragraph(f"<b>Justification:</b> {dec.get('justification', 'N/A')}", body_style))
    story.append(Paragraph(f"<b>Niveau de Confiance:</b> {dec.get('niveau_confiance', 'N/A')}", body_style))
    story.append(Paragraph(f"<b>Prochaines Étapes:</b> {dec.get('prochaines_etapes', 'N/A')}", body_style))

    # === FOOTER ===
    meta = llm_analysis.get('metadata', {})
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("─" * 80, footer_style))
    story.append(Paragraph(
        f"Modèle: {meta.get('provider', 'N/A')} ({meta.get('model', 'N/A')}) | "
        f"Généré: {meta.get('generated_at', 'N/A')}",
        footer_style
    ))
    story.append(Paragraph("LM Studio — Système AI d'Analyse de Risque", footer_style))

    doc.build(story)
    return filepath
