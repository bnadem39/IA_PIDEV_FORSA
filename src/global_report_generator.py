"""
Global PDF Report Generator — Fusion Fraude + Assurance
Génère un PDF unifié combinant l'analyse de risque de fraude
et l'analyse médicale/assurance en une seule demande de crédit.
"""

import io
import os
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from xml.sax.saxutils import escape as _xml_escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

logger = logging.getLogger(__name__)


def _to_paragraph_text(value: Any) -> str:
    """Coerce arbitrary python values into safe text for ReportLab Paragraph."""
    if value is None:
        return "N/A"

    if isinstance(value, str):
        text = value
    elif isinstance(value, (int, float, bool)):
        text = str(value)
    elif isinstance(value, (list, tuple, set)):
        items = list(value)
        if not items:
            text = "N/A"
        else:
            # bullet list with line breaks
            parts: list[str] = []
            for item in items:
                if item is None:
                    continue
                if isinstance(item, (dict, list, tuple, set)):
                    item_text = json.dumps(item, ensure_ascii=False)
                else:
                    item_text = str(item)
                parts.append(f"• {item_text}")
            text = "\n".join(parts) if parts else "N/A"
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False, indent=2)
    else:
        text = str(value)

    # Escape markup-sensitive characters and preserve newlines
    text = _xml_escape(text)
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")


# ====================================================================
# CHART HELPERS
# ====================================================================

def _gauge_chart(score: float, label: str, low_threshold: float = 40.0,
                 high_threshold: float = 75.0) -> io.BytesIO:
    """Jauge demi-cercle générique (score 0–100)."""
    fig, ax = plt.subplots(figsize=(5, 2.8), subplot_kw={"projection": "polar"})

    zones = [(0, low_threshold, "#27ae60"), (low_threshold, high_threshold, "#f39c12"),
             (high_threshold, 100, "#e74c3c")]
    for lo, hi, color in zones:
        t1, t2 = np.pi * (1 - hi / 100), np.pi * (1 - lo / 100)
        theta = np.linspace(t1, t2, 30)
        ax.fill_between(theta, 0, 1, color=color, alpha=0.3)

    angle = np.pi * (1 - score / 100)
    ax.plot([angle, angle], [0, 0.85], color="black", linewidth=3)
    ax.plot(angle, 0.85, "o", color="black", markersize=8)

    ax.set_ylim(0, 1)
    ax.set_theta_zero_location("W")
    ax.set_theta_direction(1)
    ax.set_xticks(np.pi * np.array([1, 0.75, 0.5, 0.25, 0]))
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8)
    ax.set_yticks([])
    ax.spines["polar"].set_visible(False)
    ax.grid(True, alpha=0.3)
    plt.title(f"{label}: {score:.1f}%", fontsize=12, fontweight="bold", pad=15)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    return buf


def _insurance_gauge_chart(rating: Optional[float], is_reject: bool) -> io.BytesIO:
    """Jauge taux d'assurance (0.5–3.5) ou rejet."""
    fig, ax = plt.subplots(figsize=(5, 2.8))

    if is_reject:
        ax.barh(["Assurance"], [1], color="#e74c3c", height=0.5)
        ax.set_xlim(0, 1)
        ax.set_xticks([])
        ax.text(0.5, 0, "REJETÉ", ha="center", va="center",
                fontsize=18, fontweight="bold", color="white",
                transform=ax.get_xaxis_transform())
        ax.set_title("Décision Assurance", fontsize=12, fontweight="bold")
    else:
        r = rating or 0.5
        norm = (r - 0.5) / (3.5 - 0.5) * 100  # normalize to 0–100
        color = "#27ae60" if r <= 1.5 else "#f39c12" if r <= 2.5 else "#e74c3c"
        ax.barh(["Taux"], [r], color=color, height=0.5)
        ax.set_xlim(0.5, 3.5)
        ax.axvspan(0.5, 1.5, alpha=0.08, color="green")
        ax.axvspan(1.5, 2.5, alpha=0.08, color="orange")
        ax.axvspan(2.5, 3.5, alpha=0.08, color="red")
        ax.set_xlabel("Taux (%)", fontsize=9)
        ax.set_title(f"Taux d'Assurance: {r:.2f}%", fontsize=12, fontweight="bold")
        ax.grid(axis="x", alpha=0.3)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    return buf


def _radar_chart(client_data: Dict) -> io.BytesIO:
    """Radar multi-dimensionnel du profil client."""
    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(projection="polar"))

    categories = ["Retard\nPaiement", "Instab.\nFinancière",
                  "Utilisation\nCrédit", "Activité\nTx", "Modifs\nProfil"]
    values = [
        min(client_data.get("avg_delay_days", 0) / 60 * 100, 100),
        client_data.get("payment_instability", 0) * 100,
        client_data.get("credit_utilization", 0),
        max(0, 100 - client_data.get("monthly_transaction_count", 0) * 5),
        min(client_data.get("nb_modifs_profil", 0) * 10, 100),
    ]
    values += values[:1]
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist() + [0.0]

    ax.plot(angles, values, "o-", linewidth=2, color="#e74c3c")
    ax.fill(angles, values, alpha=0.22, color="#e74c3c")
    ax.plot(angles, [50] * len(angles), "--", linewidth=1.2, color="gray", alpha=0.6)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_ylim(0, 100)
    ax.grid(True, alpha=0.3)
    plt.title("Profil de Risque Multi-Dimensionnel", fontsize=12, fontweight="bold", pad=20)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    return buf


def _summary_bar_chart(fraud_score: float, insurance_rating: Optional[float],
                        is_reject: bool) -> io.BytesIO:
    """Graphique résumé côte à côte des deux scoring."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))

    # Fraude
    ax1 = axes[0]
    color_f = "#e74c3c" if fraud_score >= 75 else "#f39c12" if fraud_score >= 40 else "#27ae60"
    ax1.barh(["Risque Fraude"], [fraud_score], color=color_f, height=0.5)
    ax1.set_xlim(0, 100)
    ax1.axvspan(0, 40, alpha=0.07, color="green")
    ax1.axvspan(40, 75, alpha=0.07, color="orange")
    ax1.axvspan(75, 100, alpha=0.07, color="red")
    ax1.set_xlabel("Score (%)")
    ax1.set_title(f"Fraude: {fraud_score:.1f}%", fontsize=11, fontweight="bold")
    ax1.grid(axis="x", alpha=0.3)

    # Assurance
    ax2 = axes[1]
    if is_reject:
        ax2.barh(["Assurance"], [1], color="#e74c3c", height=0.5)
        ax2.set_xlim(0, 1)
        ax2.set_xticks([])
        ax2.set_title("Assurance: REJETÉ", fontsize=11, fontweight="bold", color="#e74c3c")
    else:
        r = insurance_rating or 0.5
        color_i = "#27ae60" if r <= 1.5 else "#f39c12" if r <= 2.5 else "#e74c3c"
        ax2.barh(["Taux Assurance"], [r], color=color_i, height=0.5)
        ax2.set_xlim(0.5, 3.5)
        ax2.set_xlabel("Taux (%)")
        ax2.set_title(f"Taux Assurance: {r:.2f}%", fontsize=11, fontweight="bold")
        ax2.grid(axis="x", alpha=0.3)

    plt.suptitle("Résumé Global de l'Analyse", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    return buf


# ====================================================================
# MAIN GLOBAL PDF FUNCTION
# ====================================================================

def save_global_report_pdf(
    client_id: str,
    client_data: Dict,
    fraud_system_data: Dict,
    fraud_llm_analysis: Dict,
    insurance_result: Dict,
    output_dir: str = "reports"
) -> str:
    """
    Génère un rapport PDF global structuré combinant:
    - Analyse de risque de fraude (ML + LLM)
    - Analyse assurance médicale (LM Studio)

    Arguments:
        client_id: identifiant du client
        client_data: données brutes du client (features)
        fraud_system_data: dict avec risk_score, risk_category, alert_count, etc.
        fraud_llm_analysis: dict LLM analyse fraude (synthese_executive, recommandations…)
        insurance_result: dict avec keys: ai_result, rating, is_reject, scoring_report,
                          rejection_report, flags, warnings, extraction_method
        output_dir: dossier de sortie

    Returns:
        Chemin absolu du PDF généré.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            PageBreak, Image, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
    except ImportError:
        raise ImportError("reportlab non installé. Exécutez: pip install reportlab>=4.0.0")

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"rapport_global_{client_id}_{timestamp}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(
        filepath, pagesize=letter,
        rightMargin=0.75 * inch, leftMargin=0.75 * inch,
        topMargin=0.75 * inch, bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    DARK = "#1a1a1a"
    BLUE = "#2c3e50"
    GRAY = "#666666"
    RED = "#e74c3c"
    ORANGE = "#f39c12"
    GREEN = "#27ae60"

    title_style = ParagraphStyle("GTitle", parent=styles["Heading1"],
        fontSize=22, textColor=colors.HexColor(DARK),
        spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold")
    subtitle_style = ParagraphStyle("GSubtitle", parent=styles["Normal"],
        fontSize=11, textColor=colors.HexColor(GRAY),
        spaceAfter=20, alignment=TA_CENTER, fontName="Helvetica")
    section_style = ParagraphStyle("GSection", parent=styles["Heading2"],
        fontSize=13, textColor=colors.HexColor(BLUE),
        spaceAfter=8, spaceBefore=14, fontName="Helvetica-Bold")
    body_style = ParagraphStyle("GBody", parent=styles["BodyText"],
        fontSize=10, textColor=colors.HexColor(DARK),
        spaceAfter=5, alignment=TA_JUSTIFY, fontName="Helvetica")
    label_style = ParagraphStyle("GLabel", parent=styles["Normal"],
        fontSize=10, textColor=colors.HexColor(GRAY),
        fontName="Helvetica-Bold")
    footer_style = ParagraphStyle("GFooter", parent=styles["Normal"],
        fontSize=8, textColor=colors.HexColor(GRAY), alignment=TA_CENTER)

    fraud_score = fraud_system_data.get("risk_score", 0)
    fraud_cat = fraud_system_data.get("risk_category", "N/A")
    ins_rating = insurance_result.get("rating")
    ins_reject = insurance_result.get("is_reject", False)
    ins_ai_result = insurance_result.get("ai_result", "N/A")

    # Overall decision colour
    if ins_reject or fraud_score >= 75:
        overall_color = colors.HexColor(RED)
        overall_verdict = "REFUSÉ"
    elif fraud_score >= 40 or (ins_rating and ins_rating >= 2.5):
        overall_color = colors.HexColor(ORANGE)
        overall_verdict = "SURVEILLANCE REQUISE"
    else:
        overall_color = colors.HexColor(GREEN)
        overall_verdict = "APPROUVÉ SOUS CONDITIONS"

    story = []

    # ── PAGE DE GARDE ──────────────────────────────────────────────
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("RAPPORT D'ANALYSE CRÉDIT GLOBAL", title_style))
    story.append(Paragraph(
        f"Fraude · Assurance · Décision finale — {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor(BLUE)))
    story.append(Spacer(1, 0.25 * inch))

    cover_data = [
        ["Client ID", client_id],
        ["Score Fraude", f"{fraud_score:.2f}%  —  {fraud_cat}"],
        ["Taux Assurance", "REJETÉ" if ins_reject else f"{ins_rating:.2f}%" if ins_rating else ins_ai_result],
        ["Décision Globale", overall_verdict],
    ]
    cover_table = Table(cover_data, colWidths=[2.2 * inch, 4.3 * inch])
    cover_table.setStyle(TableStyle([
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 11),
        ("FONT", (1, 0), (1, -1), "Helvetica", 11),
        ("TEXTCOLOR", (0, 3), (-1, 3), overall_color),
        ("FONT", (0, 3), (-1, 3), "Helvetica-Bold", 13),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#dddddd")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(cover_table)
    story.append(Spacer(1, 0.3 * inch))

    # Summary chart
    try:
        summary_buf = _summary_bar_chart(fraud_score, ins_rating, ins_reject)
        story.append(Image(summary_buf, width=6.5 * inch, height=2.5 * inch))
    except Exception as e:
        logger.warning("Erreur graphique résumé: %s", e)

    story.append(PageBreak())

    # ── SECTION 1 : ANALYSE FRAUDE ─────────────────────────────────
    story.append(Paragraph("1. ANALYSE DE RISQUE DE FRAUDE", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 0.1 * inch))

    synth = fraud_llm_analysis.get("synthese_executive", {})
    if synth:
        story.append(Paragraph(f"<b>{_to_paragraph_text(synth.get('titre', ''))}</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(synth.get("resume_une_phrase", "")), body_style))
        story.append(Spacer(1, 0.05 * inch))
        story.append(Paragraph(_to_paragraph_text(synth.get("evaluation_risque_narrative", "")), body_style))
        story.append(Spacer(1, 0.1 * inch))

        synth_table = Table([
            ["Décision Recommandée", synth.get("decision_recommandee", "N/A")],
            ["Niveau d'Urgence", synth.get("niveau_urgence", "N/A")],
        ], colWidths=[2.5 * inch, 4 * inch])
        synth_table.setStyle(TableStyle([
            ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f9fa")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(synth_table)
        story.append(Spacer(1, 0.2 * inch))

    # Fraud gauge + radar
    try:
        fg_buf = _gauge_chart(fraud_score, "Score Fraude")
        story.append(Image(fg_buf, width=4.5 * inch, height=2.5 * inch))
        story.append(Spacer(1, 0.15 * inch))
        radar_buf = _radar_chart(client_data)
        story.append(Image(radar_buf, width=5 * inch, height=5 * inch))
    except Exception as e:
        logger.warning("Erreur graphiques fraude: %s", e)

    # Detailed analysis
    detail = fraud_llm_analysis.get("analyse_detaillee", {})
    if detail:
        story.append(Spacer(1, 0.15 * inch))
        story.append(Paragraph("<b>Analyse des alertes:</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(detail.get("analyse_alertes", "N/A")), body_style))
        story.append(Paragraph("<b>Analyse comportementale:</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(detail.get("analyse_comportementale", "N/A")), body_style))
        story.append(Paragraph("<b>Red flags fraude:</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(detail.get("red_flags_fraude", "N/A")), body_style))
        story.append(Paragraph("<b>Éléments atténuants:</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(detail.get("elements_attenuants", "N/A")), body_style))

    reco = fraud_llm_analysis.get("recommandations", {})
    if reco:
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph("<b>Recommandations fraude:</b>", body_style))
        for action in reco.get("actions_immediates", []):
            story.append(Paragraph(_to_paragraph_text([action]), body_style))
        for action in reco.get("actions_court_terme", []):
            story.append(Paragraph(_to_paragraph_text([action]), body_style))

    story.append(PageBreak())

    # ── SECTION 2 : ANALYSE ASSURANCE ─────────────────────────────
    story.append(Paragraph("2. ANALYSE ASSURANCE MÉDICALE", section_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 0.1 * inch))

    ins_score_pct = 100.0 if ins_reject else (((ins_rating or 0.5) - 0.5) / 3.0 * 100)
    ins_cat = "REJETÉ" if ins_reject else ("FAIBLE" if ins_score_pct < 35 else "MOYEN" if ins_score_pct < 70 else "ÉLEVÉ")

    ins_info = [
        ["Résultat IA", ins_ai_result],
        ["Taux / Décision", "REJETÉ" if ins_reject else f"{ins_rating:.2f}%" if ins_rating else "N/A"],
        ["Catégorie", ins_cat],
        ["Méthode extraction", insurance_result.get("extraction_method", "N/A")],
    ]
    ins_table = Table(ins_info, colWidths=[2.2 * inch, 4.3 * inch])
    ins_table.setStyle(TableStyle([
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#dddddd")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(ins_table)
    story.append(Spacer(1, 0.2 * inch))

    # Insurance gauge
    try:
        ig_buf = _insurance_gauge_chart(ins_rating, ins_reject)
        story.append(Image(ig_buf, width=4.5 * inch, height=2.5 * inch))
    except Exception as e:
        logger.warning("Erreur graphique assurance: %s", e)

    story.append(Spacer(1, 0.15 * inch))

    # Scoring report verbatim
    scoring_report_text = insurance_result.get("scoring_report", "")
    if scoring_report_text:
        story.append(Paragraph("<b>Rapport de scoring assurance:</b>", body_style))
        # Ensure we can split regardless of upstream type
        if isinstance(scoring_report_text, (list, tuple)):
            scoring_report_text = "\n".join(str(x) for x in scoring_report_text)
        else:
            scoring_report_text = str(scoring_report_text)

        for line in scoring_report_text.splitlines():
            line = line.strip()
            if line:
                safe_line = _to_paragraph_text(line.replace("=", "").strip())
                story.append(Paragraph(safe_line or "&nbsp;", body_style))
        story.append(Spacer(1, 0.1 * inch))

    # Rejection report
    rej_report = insurance_result.get("rejection_report", "")
    if rej_report and ins_reject:
        story.append(Paragraph("<b>Motif de rejet (analyse IA médicale):</b>", body_style))
        story.append(Paragraph(_to_paragraph_text(rej_report), body_style))
        story.append(Spacer(1, 0.1 * inch))

    # Flags / warnings
    flags = insurance_result.get("flags", [])
    warnings = insurance_result.get("warnings", [])
    if flags:
        story.append(Paragraph("<b>Signaux d'alerte médicaux:</b>", body_style))
        for f in flags:
            story.append(Paragraph(f"⚠ {_to_paragraph_text(f)}", body_style))
    if warnings:
        story.append(Paragraph("<b>Avertissements OCR / extraction:</b>", body_style))
        for w in warnings:
            story.append(Paragraph(_to_paragraph_text([w]), body_style))

    story.append(PageBreak())

    # ── SECTION 3 : DÉCISION GLOBALE ──────────────────────────────
    story.append(Paragraph("3. DÉCISION GLOBALE ET RECOMMANDATION FINALE", section_style))
    story.append(HRFlowable(width="100%", thickness=2, color=overall_color))
    story.append(Spacer(1, 0.2 * inch))

    # Build decision narrative
    dec_lines = []
    if ins_reject:
        dec_lines.append("La demande de crédit est <b>REJETÉE</b> en raison d'un rejet assurance pour motif médical.")
        if rej_report:
            rej_txt = str(rej_report)
            snippet = rej_txt[:300] + ("..." if len(rej_txt) > 300 else "")
            dec_lines.append(f"Motif assurance: {_to_paragraph_text(snippet)}")
    elif fraud_score >= 75:
        dec_lines.append("La demande est <b>REFUSÉE</b> en raison d'un score de fraude critique.")
    elif fraud_score >= 40:
        dec_lines.append("La demande nécessite une <b>SURVEILLANCE RENFORCÉE</b>. Score fraude modéré.")
    else:
        dec_lines.append("Le profil fraude est <b>ACCEPTABLE</b>.")

    if not ins_reject and ins_rating:
        cat_label = "faible risque santé" if ins_rating <= 1.5 else "risque santé modéré" if ins_rating <= 2.5 else "risque santé élevé"
        dec_lines.append(f"Taux d'assurance appliqué: <b>{ins_rating:.2f}%</b> ({cat_label}).")

    # Final LLM verdict
    dec_fin = fraud_llm_analysis.get("decision_finale", {})
    if dec_fin:
        verdict = _to_paragraph_text(dec_fin.get('verdict', 'N/A'))
        justification = _to_paragraph_text(dec_fin.get('justification', ''))
        dec_lines.append(f"Verdict fraude IA: <b>{verdict}</b> — {justification}")
        dec_lines.append(f"Niveau de confiance: {_to_paragraph_text(dec_fin.get('niveau_confiance', 'N/A'))}")
        prochaines = dec_fin.get("prochaines_etapes", "")
        if prochaines:
            dec_lines.append(f"Prochaines étapes: {_to_paragraph_text(prochaines)}")

    for line in dec_lines:
        story.append(Paragraph(line, body_style))
        story.append(Spacer(1, 0.07 * inch))

    story.append(Spacer(1, 0.25 * inch))

    # Verdict box
    verdict_data = [["DÉCISION FINALE", overall_verdict]]
    verdict_table = Table(verdict_data, colWidths=[2.5 * inch, 4 * inch])
    verdict_table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica-Bold", 14),
        ("TEXTCOLOR", (1, 0), (1, 0), overall_color),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f4f8")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("BOX", (0, 0), (-1, -1), 2, overall_color),
    ]))
    story.append(verdict_table)

    # ── FOOTER ────────────────────────────────────────────────────
    story.append(Spacer(1, 0.5 * inch))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    meta = fraud_llm_analysis.get("metadata", {})
    story.append(Paragraph(
        f"Modèle fraude: {meta.get('provider', 'LM Studio')} ({meta.get('model', 'N/A')})  |  "
        f"Généré le: {datetime.now().strftime('%d/%m/%Y à %H:%M:%S')}",
        footer_style,
    ))
    story.append(Paragraph("Système AI Analyse Crédit — Confidentiel", footer_style))

    doc.build(story)
    logger.info("Rapport global PDF généré: %s", filepath)
    return filepath
