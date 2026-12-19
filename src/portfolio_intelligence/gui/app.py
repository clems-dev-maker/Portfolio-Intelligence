from __future__ import annotations

import sys
import json
import pandas as pd
from pathlib import Path

from PySide6.QtGui import QAction, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QComboBox, QLineEdit, QScrollArea, QStackedWidget, QHeaderView,
)
from PySide6.QtCore import QUrl, Qt

from portfolio_intelligence.gui.private_markets import PrivateMarketsPage
from portfolio_intelligence.gui.credit_risk import CreditRiskPage
from portfolio_intelligence.gui.interactive_analytics import InteractiveAnalyticsPage
from portfolio_intelligence.quality import audit_transactions
from portfolio_intelligence.reconciliation import reconcile
from portfolio_intelligence.quality_review import load_reviews, save_reviews, alert_key, filter_alerts
from portfolio_intelligence.analytics import build_analytics, top_label
from portfolio_intelligence.risk.engine import build_risk, risk_value
from portfolio_intelligence.performance.dashboard import build_performance, perf_value
from portfolio_intelligence.lookthrough import build_lookthrough, lookthrough_value
from portfolio_intelligence.montecarlo import run_monte_carlo, mc_value
from portfolio_intelligence.dividends import build_dividend_dashboard
from portfolio_intelligence.holdings import reconstruct_holdings
from portfolio_intelligence.imports.net_worth_pdf import load_net_worth
from portfolio_intelligence.imports.trade_republic import load_transactions, summarize_transactions
from portfolio_intelligence.performance.metrics import build_dashboard_metrics
from portfolio_intelligence.reports.excel import write_report
from portfolio_intelligence.reports.pdf import write_pdf_report
from portfolio_intelligence.utils.paths import DEFAULT_REPORT, DEFAULT_PDF_REPORT, IMPORTS_DIR, autodetect_file, ensure_data_dirs


class KpiCard(QFrame):
    def __init__(self, title: str, value: str = "—") -> None:
        super().__init__()
        self.setObjectName("KpiCard")
        layout = QVBoxLayout(self)
        self.title = QLabel(title)
        self.title.setObjectName("KpiTitle")
        self.value = QLabel(value)
        self.value.setObjectName("KpiValue")
        self.value.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.value)

    def set_value(self, value: str) -> None:
        self.value.setText(value)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        ensure_data_dirs()
        self.setWindowTitle("Portfolio Intelligence v3.0.54.1 — Interactive Analytics Dashboard")
        self.quality_alerts = pd.DataFrame()
        self.review_path = Path.cwd() / "data" / "quality_reviews.json"
        self.reviews = load_reviews(self.review_path)
        self.resize(1280, 820)
        self.transactions_path: Path | None = autodetect_file(IMPORTS_DIR, ".csv", ("transaction", "exportation", "trade"))
        self.net_worth_path: Path | None = autodetect_file(IMPORTS_DIR, ".pdf", ("valeur", "net", "patrimoine", "releve"))
        self.report_path = DEFAULT_REPORT
        self.pdf_report_path = DEFAULT_PDF_REPORT
        self._build_ui()
        self._inputs_changed()
        self._apply_theme()
        self._update_file_labels()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        main = QHBoxLayout(root)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(245)
        side = QVBoxLayout(sidebar)
        title = QLabel("Portfolio\nIntelligence")
        title.setObjectName("AppTitle")
        side.addWidget(title)
        self.demo_banner = QLabel("Mode : données non vérifiées")
        self.demo_banner.setWordWrap(True)
        side.addWidget(self.demo_banner)
        side.addSpacing(16)
        self.nav_buttons = {}
        for label in (
            "Data Quality", "Dashboard", "Analytics", "Performance", "Risque",
            "Look-through", "Rapports", "Monte Carlo", "Dividend Intelligence", "Private Markets", "Credit Risk",
        ):
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            side.addWidget(btn)
            self.nav_buttons[label] = btn
        side.addStretch()
        self.status_label = QLabel("Prêt")
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        side.addWidget(self.status_label)
        main.addWidget(sidebar)

        content = QVBoxLayout()
        header = QLabel("Executive Dashboard — v3.0.54.1")
        header.setObjectName("PageTitle")
        content.addWidget(header)

        file_bar = QFrame()
        file_bar.setObjectName("Panel")
        file_layout = QGridLayout(file_bar)
        self.csv_label = QLabel()
        self.pdf_label = QLabel()
        self.prices_label = QLabel("Aucun cours importé — valorisation non vérifiable")
        self.prices_label.setWordWrap(True)
        self.prices_path = None
        self.mapping_path = None
        self.csv_label.setWordWrap(True)
        self.pdf_label.setWordWrap(True)
        csv_btn = QPushButton("Importer CSV")
        csv_btn.clicked.connect(self.choose_csv)
        pdf_btn = QPushButton("Importer PDF")
        pdf_btn.clicked.connect(self.choose_pdf)
        price_btn = QPushButton("Importer cours CSV")
        price_btn.clicked.connect(self.choose_prices)
        template_btn = QPushButton("Créer modèle de cours")
        template_btn.clicked.connect(self.create_prices_template)
        mapping_btn = QPushButton("Créer modèle API")
        mapping_btn.clicked.connect(self.create_api_template)
        choose_mapping_btn = QPushButton("Importer correspondances API")
        choose_mapping_btn.clicked.connect(self.choose_api_mapping)
        fetch_btn = QPushButton("Récupérer cours API")
        fetch_btn.clicked.connect(self.fetch_api_prices)
        run_btn = QPushButton("Analyser et générer Excel + PDF + Monte Carlo + Dividend")
        run_btn.setObjectName("PrimaryButton")
        run_btn.clicked.connect(self.analyze)
        open_btn = QPushButton("Ouvrir Excel")
        open_btn.clicked.connect(self.open_report)
        open_pdf_btn = QPushButton("Ouvrir PDF")
        open_pdf_btn.clicked.connect(self.open_pdf_report)
        file_layout.addWidget(QLabel("Transactions"), 0, 0)
        file_layout.addWidget(self.csv_label, 0, 1)
        file_layout.addWidget(csv_btn, 0, 2)
        file_layout.addWidget(QLabel("Valeur nette"), 1, 0)
        file_layout.addWidget(self.pdf_label, 1, 1)
        file_layout.addWidget(pdf_btn, 1, 2)
        file_layout.addWidget(QLabel("Cours / PRU EUR"), 2, 0)
        file_layout.addWidget(self.prices_label, 2, 1)
        file_layout.addWidget(price_btn, 2, 2)
        file_layout.addWidget(template_btn, 3, 2)
        file_layout.addWidget(mapping_btn, 4, 0)
        file_layout.addWidget(choose_mapping_btn, 4, 1)
        file_layout.addWidget(fetch_btn, 4, 2)
        file_layout.addWidget(run_btn, 5, 1)
        file_layout.addWidget(open_btn, 5, 2)
        file_layout.addWidget(open_pdf_btn, 6, 2)
        identity_row = QHBoxLayout()
        worklist_btn = QPushButton("Créer revue des identités v3.0.17")
        worklist_btn.clicked.connect(self.create_identity_worklist)
        review_btn = QPushButton("Contrôler revue des identités")
        review_btn.clicked.connect(self.validate_identity_worklist)
        identity_row.addWidget(worklist_btn)
        identity_row.addWidget(review_btn)
        candidate_btn = QPushButton("Tester tickers candidats v3.0.16")
        candidate_btn.clicked.connect(self.test_candidate_tickers)
        identity_row.addWidget(candidate_btn)
        variant_btn = QPushButton("Tester variantes et replis v3.0.17")
        variant_btn.clicked.connect(self.test_variant_tickers)
        identity_row.addWidget(variant_btn)
        certification_row = QHBoxLayout()
        certification_btn = QPushButton("Créer revue de certification v3.0.18")
        certification_btn.clicked.connect(self.create_certification_review)
        certification_audit_btn = QPushButton("Auditer revue de certification")
        certification_audit_btn.clicked.connect(self.audit_certification_review)
        certification_row.addWidget(certification_btn)
        certification_row.addWidget(certification_audit_btn)
        content.addWidget(file_bar)
        content.addLayout(certification_row)
        audit_v319_btn = QPushButton("Auditer CSV enrichi — v3.0.19")
        audit_v319_btn.clicked.connect(self.audit_enriched_review_v319)
        content.addWidget(audit_v319_btn)
        content.addLayout(identity_row)

        kpis = QGridLayout()
        self.card_value = KpiCard("Valeur portefeuille")
        self.card_invested = KpiCard("Capital investi estimé")
        self.card_pnl = KpiCard("Écart patrimoine / capital estimé (non certifié)")
        self.card_tx = KpiCard("Transactions")
        self.card_positions = KpiCard("Positions estimées")
        self.card_period = KpiCard("Période")
        self.card_asset_class = KpiCard("Classe dominante")
        self.card_sector = KpiCard("Secteur dominant")
        self.card_geo = KpiCard("Zone dominante")
        self.card_perf_total = KpiCard("Ratio estimé (non certifié)")
        self.card_cagr = KpiCard("CAGR estimé")
        self.card_xirr = KpiCard("XIRR estimé")
        self.card_best_month = KpiCard("Meilleur mois estimé")
        self.card_company = KpiCard("Société dominante (proxy)")
        self.card_theme = KpiCard("Thème dominant (proxy)")
        self.card_hidden = KpiCard("Concentration cachée")
        self.card_vol = KpiCard("Volatilité estimée")
        self.card_var = KpiCard("VaR 95% mensuelle")
        self.card_hhi = KpiCard("Concentration HHI (proxy)")
        self.card_sharpe = KpiCard("Sharpe historique")
        self.card_drawdown = KpiCard("Drawdown historique")
        self.card_sharpe_hyp = KpiCard("Sharpe hypothétique")
        self.card_dd_hyp = KpiCard("Drawdown heuristique")
        self.factor_table = self._make_table("Mandats factoriels — proxy ETF actions (%)")
        self.official_sources_table = self._make_table("Références ETF — état des archives locales")
        self.evidence_registry_table = self._make_table("Registre des preuves ETF — déclarations locales")
        self.evidence_progress_table = self._make_table("Progression documentaire locale — non certifiée")
        self.official_table = self._make_table("Revue documentaire ETF — non certifiée")
        self.lt_mapping_table = self._make_table("Audit ETF")
        self.lt_coverage_table = self._make_table("Bases notionnelles / couverture")
        self.card_top10 = KpiCard("Top 10 positions (proxy)")
        self.card_excel = KpiCard("Rapport Excel")
        self.card_pdf = KpiCard("Rapport PDF")
        self.card_report_status = KpiCard("Statut rapports")
        self.card_mc_10 = KpiCard("Projection médiane 10 ans")
        self.card_mc_20 = KpiCard("Projection médiane 20 ans")
        self.card_mc_30 = KpiCard("Projection médiane 30 ans")
        self.card_mc_goal = KpiCard("Probabilité objectif 100k (30 ans)")
        self.card_mc_loss = KpiCard("Risque < capital versé (30 ans)")
        self.card_mc_dd = KpiCard("Drawdown simulé (P5)")
        self.card_div_total = KpiCard("Dividendes encaissés (historique CSV)")
        self.card_div_year = KpiCard("Dividendes année courante")
        self.card_div_count = KpiCard("Versements de dividendes")
        self.card_hold_open = KpiCard("Positions ouvertes estimées")
        self.card_hold_closed = KpiCard("Positions clôturées estimées")
        self.card_hold_review = KpiCard("À vérifier (Holdings Tracker)")
        for i, card in enumerate([
            self.card_value,
            self.card_invested,
            self.card_pnl,
            self.card_tx,
            self.card_positions,
            self.card_period,
            self.card_asset_class,
            self.card_sector,
            self.card_geo,
            self.card_perf_total,
            self.card_cagr,
            self.card_xirr,
            self.card_best_month,
            self.card_company,
            self.card_theme,
            self.card_hidden,
            self.card_vol,
            self.card_var,
            self.card_hhi,
            self.card_sharpe,
            self.card_drawdown,
            self.card_top10,
            self.card_excel,
            self.card_pdf,
            self.card_report_status,
            self.card_mc_10,
            self.card_mc_20,
            self.card_mc_30,
            self.card_mc_goal,
            self.card_mc_loss,
            self.card_mc_dd,
            self.card_div_total,
            self.card_div_year,
            self.card_div_count,
            self.card_hold_open, self.card_hold_closed, self.card_hold_review,
        ]):
            kpis.addWidget(card, i // 3, i % 3)
        content.addLayout(kpis)

        tables = QHBoxLayout()
        self.class_table = self._make_table("Allocation classes d'actifs")
        self.sector_table = self._make_table("Allocation sectorielle")
        self.geo_table = self._make_table("Allocation géographique")
        tables.addWidget(self.class_table)
        tables.addWidget(self.sector_table)
        tables.addWidget(self.geo_table)
        content.addLayout(tables)

        lt_tables = QHBoxLayout()
        self.company_table = self._make_table("Top sociétés (proxy)")
        self.lt_sector_table = self._make_table("Secteurs modélisés")
        self.theme_table = self._make_table("Thèmes modélisés")
        lt_tables.addWidget(self.company_table)
        lt_tables.addWidget(self.lt_sector_table)
        lt_tables.addWidget(self.theme_table)
        content.addLayout(lt_tables)

        perf_tables = QHBoxLayout()
        self.monthly_perf_table = self._make_table("Performance mensuelle")
        self.annual_perf_table = self._make_table("Performance annuelle")
        self.attribution_table = self._make_table("Attribution")
        perf_tables.addWidget(self.monthly_perf_table)
        perf_tables.addWidget(self.annual_perf_table)
        perf_tables.addWidget(self.attribution_table)
        content.addLayout(perf_tables)

        risk_tables = QHBoxLayout()
        self.risk_table = self._make_table("Contribution risque")
        self.stress_table = self._make_table("Stress tests")
        self.alert_table = self._make_table("Alertes")
        risk_tables.addWidget(self.risk_table)
        risk_tables.addWidget(self.stress_table)
        risk_tables.addWidget(self.alert_table)
        content.addLayout(risk_tables)
        mc_tables = QHBoxLayout()
        self.mc_percentiles_table = self._make_table("Percentiles Monte Carlo")
        self.mc_objectives_table = self._make_table("Objectifs Monte Carlo")
        self.mc_assumptions_table = self._make_table("Hypothèses Monte Carlo")
        for widget in (self.mc_percentiles_table, self.mc_objectives_table, self.mc_assumptions_table):
            mc_tables.addWidget(widget)
        content.addLayout(mc_tables)

        dividend_tables = QHBoxLayout()
        self.div_month_table = self._make_table("Dividendes mensuels")
        self.div_payer_table = self._make_table("Contributeurs historiques")
        dividend_tables.addWidget(self.div_month_table)
        dividend_tables.addWidget(self.div_payer_table)
        content.addLayout(dividend_tables)

        holdings_tables = QHBoxLayout()
        self.hold_open_table = self._make_table("Positions ouvertes")
        self.hold_closed_table = self._make_table("Positions clôturées")
        self.hold_review_table = self._make_table("À vérifier")
        for table in (self.hold_open_table, self.hold_closed_table, self.hold_review_table):
            holdings_tables.addWidget(table)
        content.addLayout(holdings_tables)

        info = QLabel(
            "v2.7 ajoute un Monte Carlo Dashboard : génération simultanée Excel + PDF, synthèse professionnelle, KPI, performance, risque, allocations et look-through prêts à partager. "
            "Le PDF reste un rapport de synthèse ; l’Excel conserve le détail complet des données."
        )
        info.setObjectName("InfoText")
        info.setWordWrap(True)
        content.addWidget(info)
        content.addStretch()
        dashboard = QWidget()
        dashboard.setLayout(content)
        dashboard_scroll = QScrollArea()
        dashboard_scroll.setWidgetResizable(True)
        dashboard_scroll.setWidget(dashboard)
        self.pages = QStackedWidget()
        self.pages.addWidget(dashboard_scroll)
        self.pages.addWidget(self._build_quality_page())
        self.interactive_analytics = InteractiveAnalyticsPage()
        self.pages.addWidget(self.interactive_analytics)
        # Dedicated module pages reuse the existing KPI cards and tables.
        # Adding a widget to a new layout transfers it from the long dashboard.
        module_pages = {
            "Performance": (
                [self.card_perf_total, self.card_cagr, self.card_xirr, self.card_best_month],
                [self.monthly_perf_table, self.annual_perf_table, self.attribution_table],
            ),
            "Risque": (
                [self.card_vol, self.card_var, self.card_hhi, self.card_sharpe,
                 self.card_drawdown, self.card_top10, self.card_sharpe_hyp, self.card_dd_hyp],
                [self.risk_table, self.stress_table, self.alert_table],
            ),
            "Look-through": (
                [self.card_company, self.card_theme, self.card_hidden],
                [self.lt_coverage_table, self.factor_table, self.evidence_progress_table, self.official_sources_table, self.evidence_registry_table, self.official_table, self.lt_mapping_table, self.company_table, self.lt_sector_table, self.theme_table],
            ),
            "Rapports": (
                [self.card_excel, self.card_pdf, self.card_report_status],
                [],
            ),
            "Monte Carlo": (
                [self.card_mc_10, self.card_mc_20, self.card_mc_30,
                 self.card_mc_goal, self.card_mc_loss, self.card_mc_dd],
                [self.mc_percentiles_table, self.mc_objectives_table,
                 self.mc_assumptions_table],
            ),
            "Dividend Intelligence": (
                [self.card_div_total, self.card_div_year, self.card_div_count],
                [self.div_month_table, self.div_payer_table],
            ),
        }
        page_indices = {"Dashboard": 0, "Data Quality": 1, "Analytics": 2}
        for name, (cards, tables_for_page) in module_pages.items():
            page = QWidget()
            page_layout = QVBoxLayout(page)
            heading = QLabel(name + " — v3.0.54.1")
            heading.setObjectName("PageTitle")
            page_layout.addWidget(heading)
            if cards:
                card_grid = QGridLayout()
                for i, card in enumerate(cards):
                    card_grid.addWidget(card, i // 3, i % 3)
                page_layout.addLayout(card_grid)
            for table in tables_for_page:
                page_layout.addWidget(table)
            page_layout.addStretch()
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            page_indices[name] = self.pages.addWidget(scroll)
        self.private_page = PrivateMarketsPage()
        self.credit_page = CreditRiskPage()
        self.private_page.mode_provider = self._selected_mode
        self.credit_page.mode_provider = self._selected_mode
        page_indices["Private Markets"] = self.pages.addWidget(self.private_page)
        page_indices["Credit Risk"] = self.pages.addWidget(self.credit_page)
        for name, btn in self.nav_buttons.items():
            index = page_indices[name]
            btn.clicked.connect(lambda checked=False, idx=index: self.pages.setCurrentIndex(idx))
        main.addWidget(self.pages, 1)

        menu = self.menuBar().addMenu("Fichier")
        action_analyze = QAction("Analyser", self)
        action_analyze.triggered.connect(self.analyze)
        menu.addAction(action_analyze)

    def _build_quality_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel("Data Quality & Reconciliation — v3.0.54.1")
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)
        self.quality_kpis = QLabel("Lancer une analyse pour afficher les contrôles de qualité.")
        self.quality_kpis.setWordWrap(True)
        layout.addWidget(self.quality_kpis)
        self.reconciliation_kpis = QLabel("Rapprochement : lancer une analyse.")
        self.reconciliation_kpis.setWordWrap(True)
        layout.addWidget(self.reconciliation_kpis)
        self.reconciliation_table = QTableWidget(0, 4)
        self.reconciliation_table.setHorizontalHeaderLabels(["Contrôle", "Statut", "Observé", "Attendu"])
        self.reconciliation_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.reconciliation_table)
        filters = QHBoxLayout()
        self.quality_search = QLineEdit()
        self.quality_search.setPlaceholderText("Rechercher un symbole, ISIN, code ou message")
        self.quality_search.textChanged.connect(self._refresh_quality)
        filters.addWidget(self.quality_search)
        self.quality_severity = QComboBox()
        self.quality_severity.addItems(["Toutes gravités", "HIGH", "MEDIUM"])
        self.quality_severity.currentTextChanged.connect(self._refresh_quality)
        filters.addWidget(self.quality_severity)
        self.quality_status = QComboBox()
        self.quality_status.addItems(["Tous statuts", "À vérifier", "En cours", "Vérifié"])
        self.quality_status.currentTextChanged.connect(self._refresh_quality)
        filters.addWidget(self.quality_status)
        layout.addLayout(filters)
        self.quality_table = QTableWidget(0, 7)
        self.quality_table.setHorizontalHeaderLabels(["Gravité", "Code", "Instrument", "Nombre", "Message", "Action recommandée", "Statut"])
        self.quality_table.setAlternatingRowColors(True)
        self.quality_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.quality_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.quality_table.cellChanged.connect(self._on_quality_status_changed)
        layout.addWidget(self.quality_table)
        self.quality_hint = QLabel("Modifier le statut dans la dernière colonne : À vérifier / En cours / Vérifié. Les choix sont enregistrés localement.")
        self.quality_hint.setWordWrap(True)
        layout.addWidget(self.quality_hint)
        return page

    def _refresh_quality(self, *_args) -> None:
        if self.quality_alerts.empty:
            self.quality_table.setRowCount(0)
            return
        frame = filter_alerts(self.quality_alerts, self.quality_search.text(), self.quality_severity.currentText(), self.quality_status.currentText(), self.reviews)
        self.quality_table.blockSignals(True)
        self.quality_table.setRowCount(len(frame))
        for i, (_, row) in enumerate(frame.iterrows()):
            key = alert_key(row)
            values = [row.get(k, "") for k in ("severity", "code", "symbol", "count", "message", "action")]
            for j, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.quality_table.setItem(i, j, item)
            item = QTableWidgetItem(self.reviews.get(key, "À vérifier"))
            item.setData(0x0100, key)
            self.quality_table.setItem(i, 6, item)
        self.quality_table.blockSignals(False)

    def _on_quality_status_changed(self, row: int, column: int) -> None:
        if column != 6:
            return
        item = self.quality_table.item(row, column)
        if item is None:
            return
        status = item.text().strip()
        if status not in ("À vérifier", "En cours", "Vérifié"):
            QMessageBox.warning(self, "Statut invalide", "Utiliser : À vérifier, En cours ou Vérifié.")
            self._refresh_quality()
            return
        key = item.data(0x0100)
        if key:
            self.reviews[key] = status
            try:
                save_reviews(self.review_path, self.reviews)
            except OSError as exc:
                QMessageBox.warning(self, "Enregistrement impossible", str(exc))
            self._refresh_quality()

    def _make_table(self, title: str) -> QTableWidget:
        table = QTableWidget(0, 3)
        table.setObjectName("DataTable")
        table.setHorizontalHeaderLabels([title, "Montant", "Poids"])
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        return table

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #0f172a; color: #e5e7eb; font-family: Segoe UI, Arial; }
            #Sidebar { background: #111827; border-right: 1px solid #334155; }
            #AppTitle { font-size: 24px; font-weight: 700; color: #f8fafc; }
            #PageTitle { font-size: 30px; font-weight: 700; color: #f8fafc; margin-bottom: 12px; }
            #Panel, #KpiCard { background: #1e293b; border: 1px solid #334155; border-radius: 14px; padding: 12px; }
            #KpiTitle { color: #94a3b8; font-size: 13px; }
            #KpiValue { color: #f8fafc; font-size: 21px; font-weight: 700; }
            QPushButton { background: #334155; color: #f8fafc; border: none; border-radius: 8px; padding: 10px 14px; }
            QPushButton:hover { background: #475569; }
            QPushButton:disabled { color: #64748b; background: #1f2937; }
            #PrimaryButton { background: #2563eb; font-weight: 700; }
            #PrimaryButton:hover { background: #1d4ed8; }
            #NavButton { text-align: left; }
            #StatusLabel, #InfoText { color: #cbd5e1; }
            QMenuBar { background: #0f172a; color: #e5e7eb; }
            QMenu { background: #1e293b; color: #e5e7eb; }
            QTableWidget { background: #111827; alternate-background-color: #172033; color: #e5e7eb; gridline-color: #334155; border: 1px solid #334155; border-radius: 10px; }
            QHeaderView::section { background: #1e293b; color: #f8fafc; padding: 6px; border: 1px solid #334155; }
            """
        )

    def _update_file_labels(self) -> None:
        self.csv_label.setText(str(self.transactions_path) if self.transactions_path else "Aucun CSV détecté")
        self.pdf_label.setText(str(self.net_worth_path) if self.net_worth_path else "Aucun PDF détecté")

    def _selected_mode(self):
        from ..demo import demo_mode
        if self.transactions_path is None or self.net_worth_path is None:
            raise ValueError('Importer le CSV et le PDF avant cette action.')
        return demo_mode(load_transactions(self.transactions_path), load_net_worth(self.net_worth_path))

    def _require_real(self):
        if self._selected_mode():
            raise ValueError('Action documentaire ou API réservée aux données utilisateur.')

    def _inputs_changed(self):
        self.prices_path = self.mapping_path = None
        self.prices_label.setText('Aucun cours importé')
        self.report_path = self.pdf_report_path = None
        self.quality_alerts = pd.DataFrame()
        self.reviews = {}
        self._refresh_quality()
        for name, widget in vars(self).items():
            if name.startswith("card_") and isinstance(widget, KpiCard): widget.set_value("—")
            if isinstance(widget, QTableWidget): widget.setRowCount(0)
        self.interactive_analytics.set_analytics(None)
        for page in (self.private_page, self.credit_page):
            page.rows = []
            page.table.setRowCount(0)
            page.summary.setText('Importer les observations du mode courant.')
        self.demo_banner.setText('Mode : données non vérifiées — relancer analyse')
        try:
            from ..demo import LABEL
            mode = self._selected_mode()
            self.demo_banner.setText(LABEL if mode else 'Mode : données utilisateur — relancer analyse')
        except Exception:
            pass

    def choose_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir le CSV", str(IMPORTS_DIR), "CSV (*.csv)")
        if path:
            self.transactions_path = Path(path)
            self._inputs_changed()
            self._update_file_labels()

    def choose_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir le PDF", str(IMPORTS_DIR), "PDF (*.pdf)")
        if path:
            self.net_worth_path = Path(path)
            self._inputs_changed()
            self._update_file_labels()

    def choose_prices(self) -> None:
        try: self._require_real()
        except Exception as exc:
            QMessageBox.warning(self, "Mode", str(exc)); return
        path, _ = QFileDialog.getOpenFileName(self, "Importer cours et PRU en EUR", str(IMPORTS_DIR), "CSV (*.csv)")
        if path:
            self.prices_path = Path(path)
            self.prices_label.setText(str(self.prices_path))

    def create_prices_template(self) -> None:
        try:
            self._require_real()
            if self.transactions_path is None:
                raise FileNotFoundError("Importer d'abord le CSV de transactions.")
            from portfolio_intelligence.valuation_v308 import create_price_template
            holdings = reconstruct_holdings(load_transactions(self.transactions_path))
            destination = IMPORTS_DIR / "modele_cours_v308.csv"
            create_price_template(holdings, destination)
            QMessageBox.information(self, "Modèle créé", f"Modèle CSV créé :\n{destination}\n\nRemplir les cours EUR, PRU EUR et dates AAAA-MM-JJ.\nNe pas modifier les symboles.")
        except Exception as exc:
            QMessageBox.critical(self, "Modèle de cours", str(exc))

    def create_api_template(self) -> None:
        try:
            self._require_real()
            if self.transactions_path is None:
                raise FileNotFoundError("Importer d'abord les transactions.")
            from portfolio_intelligence.valuation_v309 import create_mapping_template
            holdings = reconstruct_holdings(load_transactions(self.transactions_path))
            destination = create_mapping_template(holdings, IMPORTS_DIR / 'correspondances_api_v309.csv')
            QMessageBox.information(self, 'Modèle API', f'Fichier créé :\n{destination}\n\nRenseigner provider_symbol avec le ticker Yahoo exact (place de cotation comprise).')
        except Exception as exc:
            QMessageBox.critical(self, 'Modèle API', str(exc))

    def choose_api_mapping(self) -> None:
        try: self._require_real()
        except Exception as exc:
            QMessageBox.warning(self, "Mode", str(exc)); return
        path, _ = QFileDialog.getOpenFileName(self, 'Correspondances symboles Yahoo', str(IMPORTS_DIR), 'CSV (*.csv)')
        if path:
            self.mapping_path = Path(path)
            self.status_label.setText(f'Correspondances API : {path}')

    def fetch_api_prices(self) -> None:
        try:
            self._require_real()
            if self.transactions_path is None or self.mapping_path is None:
                raise ValueError('Importer les transactions et le CSV de correspondances API.')
            from portfolio_intelligence.valuation_v312 import fetch_prices_v312
            holdings = reconstruct_holdings(load_transactions(self.transactions_path))
            snapshot, journal = fetch_prices_v312(holdings, self.mapping_path, self.prices_path)
            folder = IMPORTS_DIR
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / 'cours_api_v309.csv'
            snapshot.to_csv(target, index=False, encoding='utf-8-sig')
            journal.to_csv(folder / 'journal_cours_api_v309.csv', index=False, encoding='utf-8-sig')
            from portfolio_intelligence.market_data_quality_v313 import export_market_data_audit
            from portfolio_intelligence.valuation_v309 import read_mapping
            audit = export_market_data_audit(journal, read_mapping(self.mapping_path, holdings),
                                             folder / 'qualite_cours_v313.csv')
            from portfolio_intelligence.market_data_v314 import coverage_diagnostics
            coverage_diagnostics(journal).to_csv(folder / 'diagnostic_cours_v314.csv', index=False, encoding='utf-8-sig')
            quality_counts = audit['qualite'].value_counts().to_dict()
            self.prices_path = target
            self.prices_label.setText(f'{target} — {len(snapshot)}/{len(holdings.open_positions)} cours API')
            QMessageBox.information(self, 'Cours API', f'{len(snapshot)} cours techniquement retenus (identité ISIN non certifiée).\nAudit : {folder / "qualite_cours_v313.csv"}\nÀ vérifier : {quality_counts.get("A_VERIFIER", 0)} | Indisponibles : {quality_counts.get("INDISPONIBLE", 0)} | Rejetés : {quality_counts.get("REJETE", 0)}\n\nDiagnostic : {folder / "diagnostic_cours_v314.csv"}\n\nLancer ensuite Analyser pour recalculer les estimations.')
        except Exception as exc:
            QMessageBox.critical(self, 'Cours API', str(exc))

    def create_identity_worklist(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_identity_v315 import export_identity_worklist
            source = IMPORTS_DIR / 'diagnostic_cours_v314.csv'
            if not source.exists():
                raise FileNotFoundError('Récupérer les cours API pour générer le diagnostic v3.0.14.')
            destination = IMPORTS_DIR / 'revue_identites_v315.csv'
            if destination.exists():
                raise FileExistsError(f'Une revue existe déjà : {destination}\nRenommer ou archiver le fichier avant de recréer le modèle.')
            worklist = export_identity_worklist(source, destination)
            QMessageBox.information(self, 'Revue identités',
                f'{len(worklist)} instruments à examiner.\nFichier : {destination}\n'
                'Renseigner les preuves et la décision manuelle, puis contrôler la revue.\n'
                'Aucun ticker ni cours n’est modifié automatiquement.')
        except Exception as exc:
            QMessageBox.critical(self, 'Revue identités', str(exc))

    def validate_identity_worklist(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_identity_v315 import export_review_results
            source = IMPORTS_DIR / 'diagnostic_cours_v314.csv'
            review = IMPORTS_DIR / 'revue_identites_v315.csv'
            result = IMPORTS_DIR / 'audit_identites_v315.csv'
            if not source.exists() or not review.exists():
                raise FileNotFoundError('Diagnostic et revue des identités nécessaires.')
            validated = export_review_results(review, source, result)
            confirmed = int(validated['identite_confirmee_manuellement'].sum())
            QMessageBox.information(self, 'Audit identités',
                f'{confirmed}/{len(validated)} identités confirmées manuellement.\n'
                f'Résultats : {result}\n'
                'Confirmation manuelle ≠ certification par le fournisseur.\n'
                'Les correspondances API et cours ne sont pas modifiés.')
        except Exception as exc:
            QMessageBox.critical(self, 'Audit identités', str(exc))

    def test_candidate_tickers(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_candidates_v316 import export_candidate_diagnostics
            review = IMPORTS_DIR / 'revue_identites_v315.csv'
            target = IMPORTS_DIR / 'diagnostic_candidats_v316.csv'
            if not review.exists():
                raise FileNotFoundError('Revue des identités v3.0.15 absente. Créer la revue et renseigner ticker_candidat.')
            result = export_candidate_diagnostics(review, target)
            counts = result['statut_test'].value_counts().to_dict()
            QMessageBox.information(self, 'Tests candidats v3.0.16',
                f'{len(result)} instruments examinés.\n'
                f'Cours disponibles non certifiés : {counts.get("COURS_DISPONIBLE_NON_CERTIFIE", 0)}\n'
                f'Échecs fournisseur : {counts.get("ECHEC_FOURNISSEUR", 0)}\n'
                f'Sans candidat : {counts.get("SANS_CANDIDAT", 0)}\n'
                f'Diagnostic : {target}\n\n'
                'Aucune correspondance, aucun cours et aucune valorisation ne sont modifiés.')
        except Exception as exc:
            QMessageBox.critical(self, 'Tests candidats v3.0.16', str(exc))

    def test_variant_tickers(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_candidates_v317 import export_variant_diagnostics
            review = IMPORTS_DIR / 'revue_identites_v315.csv'
            target = IMPORTS_DIR / 'diagnostic_variantes_v317.csv'
            if not review.exists():
                raise FileNotFoundError('Revue des identités absente : importer revue_identites_v315.csv.')
            result = export_variant_diagnostics(review, target)
            counts = result['statut_test'].value_counts().to_dict()
            QMessageBox.information(self, 'Tests variantes v3.0.17',
                f'{result.symbol.nunique()} instruments ; {len(result)} essais ou absences.\n'
                f'Cours disponibles non certifiés : {counts.get("COURS_DISPONIBLE_NON_CERTIFIE", 0)}\n'
                f'Échecs fournisseur : {counts.get("ECHEC_FOURNISSEUR", 0)}\n'
                f'Sans candidat : {counts.get("SANS_CANDIDAT", 0)}\n'
                f'Diagnostic : {target}\n\n'
                'Aucune correspondance, aucun cours et aucune valorisation ne sont modifiés.')
        except Exception as exc:
            QMessageBox.critical(self, 'Tests variantes v3.0.17', str(exc))

    def create_certification_review(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_certification_v318 import export_certification_review
            diagnostic = IMPORTS_DIR / 'diagnostic_variantes_v317.csv'
            target = IMPORTS_DIR / 'revue_certification_v318.csv'
            if not diagnostic.exists():
                raise FileNotFoundError(f'Diagnostic absent : {diagnostic}. Lancer les tests de variantes v3.0.17.')
            result = export_certification_review(diagnostic, target)
            QMessageBox.information(self, 'Revue certification v3.0.18',
                f'{len(result)} essais à examiner.\nRevue : {target}\n\n'
                'Compléter les preuves documentaires et la décision humaine. '
                'Aucune donnée de valorisation n’est modifiée.')
        except Exception as exc:
            QMessageBox.critical(self, 'Revue certification v3.0.18', str(exc))

    def audit_certification_review(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.market_certification_v318 import export_certification_audit
            review = IMPORTS_DIR / 'revue_certification_v318.csv'
            target = IMPORTS_DIR / 'audit_certification_v318.csv'
            if not review.exists():
                raise FileNotFoundError(f'Revue absente : {review}')
            result = export_certification_audit(review, target)
            counts = result['statut_audit'].value_counts().to_dict()
            QMessageBox.information(self, 'Audit certification v3.0.18',
                f'{len(result)} lignes auditées.\n'
                f'Documentées à contrôler : {counts.get("DOCUMENTE_A_CONTROLER", 0)}\n'
                f'Incomplètes : {counts.get("INCOMPLET", 0)}\n'
                f'Incohérentes : {counts.get("INCOHERENT", 0)}\n'
                f'Rapport : {target}\n\n'
                'La présence de documents ne certifie pas leur exactitude. '
                'Aucun cours n’est activé pour valorisation.')
        except Exception as exc:
            QMessageBox.critical(self, 'Audit certification v3.0.18', str(exc))

    def audit_enriched_review_v319(self) -> None:
        try:
            self._require_real()
            from portfolio_intelligence.certification_audit_v319 import export_review_audit_v319
            selected, _ = QFileDialog.getOpenFileName(self, "Sélectionner la revue CSV complétée", str(IMPORTS_DIR), "CSV (*.csv)")
            if not selected:
                return
            target, _ = QFileDialog.getSaveFileName(self, "Enregistrer le rapport d'anomalies", str(IMPORTS_DIR / 'audit_certification_v319.csv'), "CSV (*.csv)")
            if not target:
                return
            result = export_review_audit_v319(selected, target)
            critical = int((result['severite'] == 'CRITIQUE').sum()) if len(result) else 0
            QMessageBox.information(self, 'Audit v3.0.19',
                f'{len(result)} points à contrôler, dont {critical} critiques.\nRapport : {target}\n\n'
                'La revue d’origine reste inchangée. Aucun cours n’est certifié ni activé.')
        except Exception as exc:
            QMessageBox.critical(self, 'Audit v3.0.19', str(exc))

    def _fill_table(self, table: QTableWidget, frame, label_col: str) -> None:
        rows = len(frame)
        table.setRowCount(rows)
        for i in range(rows):
            row = frame.iloc[i]
            table.setItem(i, 0, QTableWidgetItem(str(row[label_col])))
            table.setItem(i, 1, QTableWidgetItem(f"{row['amount']:,.2f} €".replace(",", " ")))
            table.setItem(i, 2, QTableWidgetItem(f"{row['weight'] * 100:.1f}%"))
        table.resizeColumnsToContents()
        for col in range(table.columnCount()):
            table.setColumnWidth(col, max(110, min(520, table.columnWidth(col))))

    def _fill_generic_table(self, table: QTableWidget, frame, columns: list[str], formats: list[str]) -> None:
        rows = len(frame)
        table.setRowCount(rows)
        table.setColumnCount(len(columns))
        table.setHorizontalHeaderLabels(columns)
        if not rows:
            table.setRowCount(1)
            table.setItem(0, 0, QTableWidgetItem("Aucune donnée disponible"))
            return
        for i in range(rows):
            row = frame.iloc[i]
            for j, col in enumerate(columns):
                value = row.get(col, "—") if hasattr(row, "get") else "—"
                fmt = formats[j] if j < len(formats) else "str"
                if pd.isna(value) if isinstance(value, (float, int)) else False:
                    text = "N/D"
                elif isinstance(value, (float, int)):
                    if fmt == "pct":
                        text = f"{value * 100:.1f}%"
                    elif fmt == "eur":
                        text = f"{value:,.0f} €".replace(",", " ")
                    else:
                        text = f"{value:,.2f}".replace(",", " ")
                else:
                    text = str(value)
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                table.setItem(i, j, item)
        table.resizeColumnsToContents()
        for col in range(table.columnCount()):
            table.setColumnWidth(col, max(110, min(520, table.columnWidth(col))))

    def analyze(self) -> None:
        try:
            if self.transactions_path is None:
                raise FileNotFoundError("Aucun fichier CSV sélectionné.")
            if self.net_worth_path is None:
                raise FileNotFoundError("Aucun fichier PDF sélectionné.")
            transactions = load_transactions(self.transactions_path)
            tx_summary = summarize_transactions(transactions)
            net_worth = load_net_worth(self.net_worth_path)
            from ..demo import demo_mode, report_paths, LABEL
            demo = demo_mode(transactions, net_worth)
            self.report_path, self.pdf_report_path = report_paths(demo, Path.cwd())
            self.demo_banner.setText(LABEL if demo else "Mode : données utilisateur")
            self.review_path = Path.cwd() / "data" / ("demo_quality_reviews.json" if demo else "quality_reviews.json")
            self.reviews = load_reviews(self.review_path)
            metrics = build_dashboard_metrics(transactions, tx_summary, net_worth)
            analytics = build_analytics(transactions, net_worth)
            self.interactive_analytics.demo = demo
            self.interactive_analytics.set_analytics(analytics)
            performance = build_performance(transactions, net_worth, metrics)
            lookthrough = build_lookthrough(transactions, net_worth)
            risk = build_risk(transactions, net_worth, metrics)
            montecarlo = run_monte_carlo(transactions, net_worth, metrics)
            dividends = build_dividend_dashboard(transactions)
            holdings = reconstruct_holdings(transactions)
            quality = audit_transactions(transactions, holdings)
            self.quality_alerts = quality.alerts
            summary = dict(zip(quality.summary["indicator"], quality.summary["value"]))
            self.quality_kpis.setText("  |  ".join(f"{k} : {v}" for k, v in summary.items()))
            self._refresh_quality()
            reconciliation = reconcile(transactions, net_worth, metrics, analytics, performance, holdings)
            from portfolio_intelligence.holdings.reconciliation import audit_exposure_scope
            scope = audit_exposure_scope(transactions, holdings, analytics.positions_estimated)
            included = int(scope.included.sum())
            self.reconciliation_kpis.setText("Rapprochement financier : " + reconciliation.summary +
                f" | Holdings Tracker : {len(holdings.review_positions)} à vérifier | Holdings : {len(scope)} ouvertes, {included} avec proxy, {len(scope)-included} hors proxy. "
                "Voir exposure_integrity_v324.csv ; poids relatifs au proxy, sans rebasing ; couverture en valeur inconnue.")
            self.reconciliation_table.setRowCount(len(reconciliation.checks))
            for i, row in reconciliation.checks.iterrows():
                for j, key in enumerate(("code", "status", "observed", "expected")):
                    value = row[key]
                    self.reconciliation_table.setItem(i, j, QTableWidgetItem("—" if pd.isna(value) else str(value)))
            self.report_path.parent.mkdir(parents=True, exist_ok=True)
            reconciliation.checks.to_csv(self.report_path.parent / "reconciliation_financiere.csv", index=False, encoding="utf-8-sig")
            from portfolio_intelligence.official_etf import build_official_audit
            official = build_official_audit(lookthrough.mapping_audit, folder=self.report_path.parent / "synthetic_evidence" if demo else None)
            report = write_report(self.report_path, transactions, tx_summary, net_worth, metrics, official_audit=official)
            pdf_report = write_pdf_report(self.pdf_report_path, transactions, tx_summary, net_worth, metrics, official_audit=official)
            self.card_hold_open.set_value(str(len(holdings.open_positions)))
            self.card_hold_closed.set_value(str(len(holdings.closed_positions)))
            self.card_hold_review.set_value(str(len(holdings.review_positions)))
            for table, frame in ((self.hold_open_table, holdings.open_positions),
                                 (self.hold_closed_table, holdings.closed_positions),
                                 (self.hold_review_table, holdings.review_positions)):
                self._fill_generic_table(table, frame.head(30), ["name", "symbol", "quantity_reconstructed", "status"], ["str", "str", "str", "str"])
            # Export de rapprochement automatique à côté des rapports.
            holdings.positions.to_csv(self.report_path.parent / "reconciliation_positions.csv", index=False, encoding="utf-8-sig")
            from portfolio_intelligence.audit_v306 import write_audit_v306
            write_audit_v306(holdings, net_worth, analytics, self.report_path.parent)
            from portfolio_intelligence.valuation_v308 import write_valuation_v308
            valuation_detail, valuation_summary = write_valuation_v308(
                holdings, net_worth, None if demo else self.prices_path, self.report_path.parent
            )
            from portfolio_intelligence.valuation_v309 import add_valuation_sheets
            journal_path = IMPORTS_DIR / 'journal_cours_api_v309.csv'
            journal = pd.read_csv(journal_path) if not demo and self.prices_path is not None and self.prices_path.name == 'cours_api_v309.csv' and journal_path.exists() else pd.DataFrame(columns=['symbol', 'provider_symbol', 'status', 'source_price', 'currency', 'as_of', 'message'])
            add_valuation_sheets(report, valuation_detail, valuation_summary, journal)
            from portfolio_intelligence.valuation_v310 import export_coverage_audit
            coverage_audit = export_coverage_audit(
                valuation_detail, net_worth, journal, self.report_path.parent, report
            )
            from portfolio_intelligence.reconciliation_v311 import export_position_bridge
            _, bridge_summary = export_position_bridge(valuation_detail, net_worth, self.report_path.parent, report)
            bridge_count = bridge_summary.loc[bridge_summary.code.eq("POSITIONS_A_VERIFIER"), "observed"].iloc[0]
            self.reconciliation_kpis.setText(self.reconciliation_kpis.text() + f" | Rapprochement v311 (positions ouvertes valorisables ou non) : {bridge_count} à vérifier ; Tracker : tous statuts.")
            coverage = int(valuation_detail.market_price_eur.notna().sum())
            self.prices_label.setText(
                f"{self.prices_path or 'Aucun CSV de cours'} — {coverage}/{len(valuation_detail)} positions valorisées"
            )
            self.card_div_total.set_value(f"{dividends.total:,.2f} (devise CSV)".replace(",", " "))
            this_year = pd.Timestamp.today().year
            year_rows = dividends.annual.loc[dividends.annual['year'].eq(this_year), 'dividends']
            self.card_div_year.set_value(f"{year_rows.sum():,.2f} (devise CSV)".replace(",", " "))
            self.card_div_count.set_value(str(len(dividends.observations)))
            from portfolio_intelligence.financial_audit import write_financial_audit
            write_financial_audit(transactions, self.report_path.parent)
            self._fill_generic_table(self.div_month_table, dividends.monthly.tail(8), ['month', 'dividends'], ['str', 'decimal'])
            self._fill_generic_table(self.div_payer_table, dividends.payers.head(12), ['name', 'dividends'], ['str', 'decimal'])
            self.card_value.set_value(f"{metrics.portfolio_value:,.2f} €".replace(",", " "))
            self.card_invested.set_value(f"{metrics.invested_estimate:,.2f} €".replace(",", " "))
            self.card_pnl.set_value(f"{metrics.pnl_estimate:,.2f} € / {metrics.pnl_percent:.2f}%".replace(",", " "))
            self.card_tx.set_value(str(metrics.transaction_count))
            self.card_positions.set_value(str(len(holdings.open_positions)) + " ouvertes estimées")
            self.card_period.set_value(f"{metrics.first_date or '—'} → {metrics.last_date or '—'}")
            self.card_asset_class.set_value(top_label(analytics.class_allocation, "Classe d'actifs"))
            self.card_sector.set_value(top_label(analytics.sector_allocation, "Secteur"))
            self.card_geo.set_value(top_label(analytics.geography_allocation, "Zone"))
            self.card_perf_total.set_value("N/D — sans valorisations historiques")
            self.card_cagr.set_value("N/D")
            self.card_xirr.set_value("N/D")
            self.card_best_month.set_value("N/D")
            self.card_company.set_value(lookthrough_value(lookthrough.company_exposure, "Société"))
            self.card_theme.set_value(lookthrough_value(lookthrough.theme_exposure, "Thème"))
            self.card_hidden.set_value(lookthrough_value(lookthrough.hidden_concentration, "Société"))
            self.card_vol.set_value(f"{risk_value(risk.summary, 'Volatilité annualisée estimée') * 100:.1f}% (hyp.)")
            self.card_var.set_value("Non vérifiable")
            self.card_hhi.set_value(f"{risk_value(risk.summary, 'HHI concentration'):,.0f}".replace(",", " "))
            self.card_sharpe.set_value("N/D (historique)")
            self.card_drawdown.set_value("N/D (historique)")
            sh = risk_value(risk.summary, "Sharpe hypothétique", float("nan"))
            dd = risk_value(risk.summary, "Drawdown heuristique (1,75 × volatilité)", float("nan"))
            self.card_sharpe_hyp.set_value(f"{sh:.2f}" if pd.notna(sh) else "N/D")
            self.card_dd_hyp.set_value(f"{dd:.1%}" if pd.notna(dd) else "N/D")
            self._fill_generic_table(self.lt_mapping_table, lookthrough.mapping_audit, ["symbol", "name", "model", "status", "instrument_type", "classification_source", "coverage_status", "mandate", "mandate_source"], ["str"] * 9)
            from portfolio_intelligence.official_etf import build_official_audit, factor_summary
            self._fill_generic_table(self.factor_table, factor_summary(official), ['factor','proxy_eur','proxy_pct'], ['str']*3)
            from portfolio_intelligence.evidence_registry import evidence_registry, registry_progress, COLUMNS
            self._fill_generic_table(self.evidence_registry_table, evidence_registry(official), COLUMNS, ['str']*len(COLUMNS))
            from portfolio_intelligence.official_sources import source_catalog, COLUMNS as SOURCE_COLUMNS
            from portfolio_intelligence.source_archive import archive_catalog
            archived = archive_catalog(official, folder=self.report_path.parent / "synthetic_evidence" if demo else None)
            self._fill_generic_table(self.official_sources_table, archived, list(archived.columns), ['str']*len(archived.columns))
            progress = registry_progress(official, demo=demo).fillna('N/D')
            self._fill_generic_table(self.evidence_progress_table, progress, list(progress.columns), ['str']*len(progress.columns))
            self._fill_generic_table(self.official_table, official, ['symbol','identity_status','mandate_status','composition_status','certification','valuation_status','registry_source_status','holdings_source_status','registry_evidence_status','holdings_evidence_status','documentary_readiness','holdings_content_status','registry_content_status','documentary_next_action'], ['str']*14)
            self._fill_generic_table(self.lt_coverage_table, lookthrough.coverage, ["Indicateur", "Valeur"], ["str", "str"])
            self.card_top10.set_value(f"{risk_value(risk.summary, 'Top 10 positions') * 100:.1f}%")
            self.card_excel.set_value(str(report.name))
            self.card_pdf.set_value(str(pdf_report.name))
            self.card_report_status.set_value("Excel + PDF + audit CSV générés")
            self.card_mc_10.set_value(f"{mc_value(montecarlo.summary, 'Valeur médiane à 10 ans'):,.0f} €".replace(",", " "))
            self.card_mc_20.set_value(f"{mc_value(montecarlo.summary, 'Valeur médiane à 20 ans'):,.0f} €".replace(",", " "))
            self.card_mc_30.set_value(f"{mc_value(montecarlo.summary, 'Valeur médiane à 30 ans'):,.0f} €".replace(",", " "))
            self.card_mc_goal.set_value(f"{mc_value(montecarlo.summary, 'Probabilité objectif 100k') * 100:.1f}%")
            self.card_mc_loss.set_value(f"{mc_value(montecarlo.summary, 'Probabilité finale < capital versé') * 100:.1f}%")
            self.card_mc_dd.set_value(f"{mc_value(montecarlo.summary, 'Drawdown sévère P5') * 100:.1f}%")
            self._fill_table(self.class_table, analytics.class_allocation, "Classe d'actifs")
            self._fill_table(self.sector_table, analytics.sector_allocation, "Secteur")
            self._fill_table(self.geo_table, analytics.geography_allocation, "Zone")
            self._fill_table(self.company_table, lookthrough.company_exposure, "Société")
            self._fill_table(self.lt_sector_table, lookthrough.sector_exposure, "Secteur modélisé")
            self._fill_table(self.theme_table, lookthrough.theme_exposure, "Thème")
            self._fill_generic_table(self.monthly_perf_table, performance.monthly_returns.tail(8), ["month", "estimated_return", "cumulative_return"], ["str", "pct", "pct"])
            self._fill_generic_table(self.annual_perf_table, performance.annual_returns, ["year", "annual_return", "ending_value"], ["str", "pct", "eur"])
            self._fill_generic_table(self.attribution_table, performance.attribution.head(8), ["name", "net_contribution", "weight"], ["str", "eur", "pct"])
            self._fill_generic_table(self.risk_table, risk.risk_by_position, ["name", "risk_contribution_pct", "risk_volatility"], ["str", "pct", "pct"])
            self._fill_generic_table(self.stress_table, risk.stress_tests, ["Scénario", "Impact %", "Impact €"], ["str", "pct", "eur"])
            self._fill_generic_table(self.alert_table, risk.alerts, ["Niveau", "Alerte", "Valeur"], ["str", "str", "pct"])
            self._fill_generic_table(self.mc_percentiles_table, montecarlo.percentiles, ["horizon_years", "p05", "median", "p95"], ["str", "eur", "eur", "eur"])
            self._fill_generic_table(self.mc_objectives_table, montecarlo.objective_probabilities, ["Objectif", "Probabilité"], ["eur", "pct"])
            from portfolio_intelligence.reporting_precision import mc_display
            self._fill_generic_table(self.mc_assumptions_table, mc_display(montecarlo.scenarios), ["Indicateur", "Valeur"], ["str", "str"])
            self.status_label.setText(f"Rapports générés : {report} et {pdf_report}")
            QMessageBox.information(self, "Analyse terminée", f"Rapport Excel généré :\n{report}\n\nRapport PDF généré :\n{pdf_report}")
        except Exception as exc:
            QMessageBox.critical(self, "Erreur", str(exc))
            self.status_label.setText(f"Erreur : {exc}")

    def open_report(self) -> None:
        if self.report_path is not None and self.report_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.report_path.resolve())))
        else:
            QMessageBox.warning(self, "Rapport introuvable", "Génère d'abord le rapport Excel.")

    def open_pdf_report(self) -> None:
        if self.pdf_report_path is not None and self.pdf_report_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.pdf_report_path.resolve())))
        else:
            QMessageBox.warning(self, "Rapport PDF introuvable", "Génère d'abord le rapport PDF.")


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Portfolio Intelligence")
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

