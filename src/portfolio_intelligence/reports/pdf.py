from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape
from datetime import datetime

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

from portfolio_intelligence.analytics import build_analytics
from portfolio_intelligence.risk.engine import build_risk
from portfolio_intelligence.performance.dashboard import build_performance
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.montecarlo import run_monte_carlo
from portfolio_intelligence.dividends import build_dividend_dashboard
from portfolio_intelligence.holdings import reconstruct_holdings
from portfolio_intelligence.quality import audit_transactions


def _fmt(value) -> str:
    if pd.isna(value):
        return "—"

    if isinstance(value, float):
        return f"{value:,.2f}".replace(",", " ")

    return str(value)


def _display_cell(column, value):
    if pd.isna(value):
        return "—"
    if isinstance(value, (int, float)):
        if column in {"weight", "Poids", "Probabilité", "risk_contribution_pct", "Impact %"}:
            return f"{value:.2%}"
        if column == "quantity_reconstructed":
            return f"{value:.8f}".rstrip("0").rstrip(".")
    return _fmt(value)


def _table_from_df(df: pd.DataFrame, max_rows: int = 12) -> Table:
    if df is None or df.empty:
        data = [["Information"], ["Aucune donnée disponible"]]
    else:
        view = df.head(max_rows).copy()
        data = [list(view.columns)]
        for _, row in view.iterrows():
            data.append([_display_cell(str(c), v) for c, v in zip(view.columns, row.tolist())])
    width = A4[0] - 2.8 * cm - 12
    n = len(data[0])
    body = ParagraphStyle("Cell", fontSize=7, leading=9, splitLongWords=True)
    header = ParagraphStyle("CellHeader", parent=body, textColor=colors.white, fontName="Helvetica-Bold")
    data = [[Paragraph(escape(str(v)), header if i == 0 else body) for v in row] for i, row in enumerate(data)]
    table = Table(data, colWidths=[width / n] * n, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return table


def _heading(story, text: str, styles) -> None:
    story.append(Paragraph(text, styles["Heading2"]))
    story.append(Spacer(1, 0.25 * cm))


def write_pdf_report(
    output: str | Path,
    transactions: pd.DataFrame,
    tx_summary,
    net_worth,
    metrics,
    *, official_audit=None,
) -> Path:
    from ..demo import demo_mode, LABEL
    demo = demo_mode(transactions, net_worth)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    analytics = build_analytics(transactions, net_worth)
    performance = build_performance(transactions, net_worth, metrics)
    risk = build_risk(transactions, net_worth, metrics)
    lookthrough = build_lookthrough(transactions, net_worth)
    montecarlo = run_monte_carlo(transactions, net_worth, metrics)
    holdings = reconstruct_holdings(transactions)

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="Muted",
            parent=styles["Normal"],
            textColor=colors.HexColor("#475569"),
            fontSize=9,
            leading=12,
        )
    )

    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=1.4 * cm,
        leftMargin=1.4 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.2 * cm,
    )
    story = []

    story.append(Paragraph("Portfolio Intelligence v3.0.54.1", styles["Title"]))
    story.append(Paragraph("Rapport patrimonial professionnel", styles["Heading2"]))
    story.append(
        Paragraph(
            f"Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')} — {'données fictives' if demo else 'données Trade Republic importées depuis le CSV et le PDF de valeur nette'}.",
            styles["Muted"],
        )
    )
    story.append(Spacer(1, 0.6 * cm))

    summary = pd.DataFrame(
        [
            ["Valeur portefeuille", f"{metrics.portfolio_value:,.2f} €".replace(",", " ")],
            ["Capital investi estimé", f"{metrics.invested_estimate:,.2f} €".replace(",", " ")],
            ["Écart patrimoine / capital estimé (non certifié)", f"{metrics.pnl_estimate:,.2f} €".replace(",", " ")],
            ["Écart patrimoine / capital estimé % (non certifié)", f"{metrics.pnl_percent:.2f}%"],
            ["Transactions", metrics.transaction_count],
            ["Positions ouvertes estimées", len(holdings.open_positions)],
            ["Positions clôturées estimées", len(holdings.closed_positions)],
            ["Positions à vérifier (Holdings Tracker)", len(holdings.review_positions)],
            ["Période", f"{metrics.first_date} → {metrics.last_date}"],
        ],
        columns=["Indicateur", "Valeur"],
    )
    _heading(story, "Synthèse", styles)
    story.append(_table_from_df(summary, max_rows=20))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Performance", styles)
    story.append(_table_from_df(performance.summary, max_rows=14))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Risque", styles)
    risk_display = risk.summary.astype(object).copy()
    if not risk_display.empty:
        for i, row in risk_display.iterrows():
            label, value = row["Indicateur"], row["Valeur"]
            if pd.notna(value) and any(k in label for k in ("Volatilité", "Rendement", "Drawdown", "Top ")):
                risk_display.loc[i, "Valeur"] = f"{value:.2%}"
    story.append(_table_from_df(risk_display, max_rows=14))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Alertes de risque", styles)
    story.append(_table_from_df(risk.alerts, max_rows=10))
    story.append(PageBreak())

    _heading(story, "Allocation par classe d'actifs", styles)
    story.append(_table_from_df(analytics.class_allocation, max_rows=12))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Allocation sectorielle", styles)
    story.append(_table_from_df(analytics.sector_allocation, max_rows=12))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Allocation géographique", styles)
    story.append(_table_from_df(analytics.geography_allocation, max_rows=12))
    story.append(PageBreak())

    _heading(story, "Look-through : bases notionnelles et couverture", styles)
    story.append(_table_from_df(lookthrough.coverage, max_rows=30))
    _heading(story, "Audit des correspondances ETF (proxy positif)", styles)
    story.append(_table_from_df(lookthrough.mapping_audit[["symbol", "name", "model", "status", "instrument_type", "classification_source"]] if not lookthrough.mapping_audit.empty else lookthrough.mapping_audit, max_rows=100))
    _heading(story, "Couverture et mandats locaux (sans poids de composition)", styles)
    story.append(_table_from_df(lookthrough.mapping_audit[["symbol", "coverage_status", "mandate", "mandate_source"]], max_rows=100))
    from portfolio_intelligence.official_etf import build_official_audit, factor_summary
    official = build_official_audit(lookthrough.mapping_audit, folder=output.parent / "synthetic_evidence" if demo else None) if official_audit is None else official_audit
    _heading(story, "Mandats factoriels locaux (proxy ETF actions, non certifiés)", styles)
    story.append(_table_from_df(factor_summary(official), max_rows=30))
    _heading(story, "Revue documentaire ETF (non certifiée)", styles)
    story.append(_table_from_df(official[['symbol','identity_status','mandate_status','composition_status','holdings_content_status','registry_content_status']], max_rows=100))
    from portfolio_intelligence.etf_evidence import summary
    _heading(story, "Etat documentaire local (sans certification indépendante)", styles)
    story.append(_table_from_df(summary(official), max_rows=10))
    from portfolio_intelligence.documentary import smart_beta_queue
    _heading(story, "Priorités documentaires Smart Beta", styles)
    story.append(_table_from_df(smart_beta_queue(official)[["symbol", "factor", "documentary_next_action"]], max_rows=100))
    from portfolio_intelligence.evidence_registry import evidence_registry, registry_progress
    _heading(story, "Registre ETF : progression locale, non certifiée", styles)
    from portfolio_intelligence.official_sources import source_catalog
    story.append(Paragraph("Références identifiées et état des archives locales", styles["Normal"]))
    story.append(_table_from_df(source_catalog(official)[["symbol", "reference_issuer", "reference_date", "replication"]], max_rows=10))
    from portfolio_intelligence.source_archive import archive_catalog
    story.append(_table_from_df(archive_catalog(official, folder=output.parent / "synthetic_evidence" if demo else None)[["symbol", "archive_status"]], max_rows=10))
    from portfolio_intelligence.document_integrity import documentary_catalog
    story.append(Paragraph("Contrôles documentaires locaux : mentions, non authentification", styles["Normal"]))
    story.append(_table_from_df(documentary_catalog(official, folder=output.parent / "synthetic_evidence" if demo else None)[["symbol", "issuer_mention", "replication_mention", "certification"]], max_rows=10))
    from portfolio_intelligence.evidence_validation import validation_catalog
    story.append(Paragraph("Validation locale : revue humaine requise, aucune authentification", styles["Normal"]))
    story.append(_table_from_df(validation_catalog(official, folder=output.parent / "synthetic_evidence" if demo else None)[["symbol", "validation", "certification"]], max_rows=10))
    story.append(_table_from_df(registry_progress(official, demo=demo).fillna('N/D'), max_rows=10))
    story.append(_table_from_df(evidence_registry(official)[['symbol','priority','issuer','publication_date']], max_rows=100))
    _heading(story, "Look-through : top sociétés consolidées", styles)
    story.append(_table_from_df(lookthrough.company_exposure, max_rows=20))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Concentrations cachées", styles)
    story.append(_table_from_df(lookthrough.hidden_concentration, max_rows=20))
    story.append(PageBreak())


    _heading(story, "Monte Carlo : scénario patrimonial conditionnel", styles)
    story.append(Paragraph("Paramètres du proxy positif ou hypothèses de repli appliqués au patrimoine total ; aucune calibration sur les valeurs de marché.", styles["Normal"]))
    from portfolio_intelligence.reporting_precision import mc_display
    story.append(_table_from_df(mc_display(montecarlo.scenarios), max_rows=20))
    _heading(story, "Monte Carlo : percentiles par horizon", styles)
    story.append(_table_from_df(montecarlo.percentiles, max_rows=12))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Monte Carlo : objectifs patrimoniaux", styles)
    story.append(_table_from_df(montecarlo.objective_probabilities, max_rows=12))
    story.append(PageBreak())

    _heading(story, "Stress tests", styles)
    story.append(_table_from_df(risk.stress_tests, max_rows=12))
    story.append(Spacer(1, 0.5 * cm))

    _heading(story, "Méthodologie", styles)
    story.append(
        Paragraph(
            "Les métriques de risque, performance, look-through et Monte Carlo sont des estimations destinées au suivi patrimonial. "
            "Elles ne constituent pas un conseil en investissement. Les expositions ETF sont modélisées localement et devront être remplacées par les holdings officiels pour une précision institutionnelle complète.",
            styles["Normal"],
        )
    )

    dividends = build_dividend_dashboard(transactions)
    _heading(story, "Dividend Intelligence — revenus encaisses", styles)
    story.append(Paragraph(f"Total historique CSV : {dividends.total:.2f} (devise du CSV)", styles['Normal']))
    story.append(Spacer(1, 0.3 * cm))
    story.append(_table_from_df(dividends.annual))
    story.append(Spacer(1, 0.3 * cm))
    story.append(_table_from_df(dividends.payers.head(8)))
    for warning in dividends.warnings:
        story.append(Paragraph(warning, styles['Muted']))
    _heading(story, "Holdings Tracker — positions reconstituees", styles)
    summary_hold = pd.DataFrame({"Indicateur": ["Ouvertes estimees", "Cloturees estimees", "A verifier"],
                                 "Nombre": [len(holdings.open_positions), len(holdings.closed_positions), len(holdings.review_positions)]})
    story.append(_table_from_df(summary_hold))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Quantites estimees depuis les transactions signees ; verifier avec le releve actuel. Les positions cloturees restent dans l'historique des dividendes.", styles["Muted"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(_table_from_df(holdings.open_positions[["name", "symbol", "quantity_reconstructed"]].head(10)))
    from portfolio_intelligence.holdings.reconciliation import audit_exposure_scope, scope_summary
    scope = audit_exposure_scope(transactions, holdings, analytics.positions_estimated)
    story.append(PageBreak())
    _heading(story, "Holdings Reconciliation — périmètre des expositions", styles)
    story.append(_table_from_df(scope_summary(scope)))
    from portfolio_intelligence.holdings.reconciliation import exposure_integrity
    _, integrity = exposure_integrity(scope, net_worth)
    story.append(_table_from_df(integrity))
    story.append(Paragraph("Le proxy achats moins ventes ne représente ni un prix de revient ni une valeur de marché. Les expositions ne sont plus rebasées. Les poids sont relatifs aux seuls flux positifs ; les montants look-through sont des flux notionnels, non des valeurs de marché. Le risque en EUR est indisponible.", styles["Muted"]))
    story.append(_table_from_df(scope.loc[~scope.included, ["symbol", "reason", "net_flow_proxy"]], max_rows=30))
    quality = audit_transactions(transactions, holdings)
    story.append(PageBreak())
    _heading(story, "Data Quality — synthèse des contrôles", styles)
    story.append(_table_from_df(quality.summary))
    story.append(Spacer(1, 0.4 * cm))
    _heading(story, "Alertes de qualité des données", styles)
    story.append(_table_from_df(quality.alerts[["severity", "code", "symbol", "count"]], max_rows=20))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Les alertes sont des contrôles de cohérence, non des preuves d erreur. Vérifier les données originales et les relevés officiels.", styles["Muted"]))
    if demo:
        story.insert(0, Paragraph(LABEL, styles["Heading2"]))
        def mark_page(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.drawCentredString(A4[0]/2, 20, LABEL)
            canvas.restoreState()
        doc.build(story, onFirstPage=mark_page, onLaterPages=mark_page)
    else:
        doc.build(story)
    return output
