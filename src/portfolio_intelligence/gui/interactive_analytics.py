"""Interactive allocation exploration, using the existing analytics outputs."""
from __future__ import annotations

import pandas as pd
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QTableWidget, QTableWidgetItem, QPushButton, QFileDialog)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

ALLOCATIONS = {
    "Classes d'actifs": ("class_allocation", "Classe d'actifs"),
    "Secteurs": ("sector_allocation", "Secteur"),
    "Zones géographiques": ("geography_allocation", "Zone"),
}


def prepare_allocation(frame: pd.DataFrame, label: str, limit: int | None = None) -> pd.DataFrame:
    """Clean and rank allocation rows without inventing missing amounts."""
    if frame is None or frame.empty or label not in frame or "amount" not in frame:
        return pd.DataFrame(columns=[label, "amount", "weight"])
    result = frame[[label, "amount"]].copy()
    result["amount"] = pd.to_numeric(result["amount"], errors="coerce")
    result = result.dropna(subset=["amount"])
    result = result[result["amount"] > 0]
    result[label] = result[label].fillna("Non renseigné").astype(str)
    result = result.groupby(label, as_index=False)["amount"].sum()
    result = result.sort_values("amount", ascending=False).reset_index(drop=True)
    if limit is not None and len(result) > limit:
        kept = result.iloc[:limit].copy()
        other = result.iloc[limit:]["amount"].sum()
        result = pd.concat([kept, pd.DataFrame([{label: "Autres", "amount": other}])], ignore_index=True)
    total = result["amount"].sum()
    result["weight"] = result["amount"] / total if total else 0.0
    return result


class InteractiveAnalyticsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.bundle = None
        self.demo = False
        self.current = pd.DataFrame()
        layout = QVBoxLayout(self)
        title = QLabel("Interactive Analytics — v3.0.54.1")
        title.setObjectName("PageTitle")
        layout.addWidget(title)
        self.notice = QLabel("Importe un CSV et un PDF, puis lance l'analyse pour afficher les allocations.")
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)
        controls = QHBoxLayout()
        self.dimension = QComboBox()
        self.dimension.addItems(ALLOCATIONS)
        self.dimension.currentIndexChanged.connect(self.refresh)
        self.mode = QComboBox()
        self.mode.addItems(["Barres", "Anneau"])
        self.mode.currentIndexChanged.connect(self.refresh)
        self.scope = QComboBox()
        self.scope.addItems(["Toutes les catégories", "Top 5 + Autres", "Top 10 + Autres"])
        self.scope.currentIndexChanged.connect(self.refresh)
        self.export_button = QPushButton("Exporter la vue CSV")
        self.export_button.clicked.connect(self.export_csv)
        for widget in (self.dimension, self.mode, self.scope, self.export_button):
            controls.addWidget(widget)
        layout.addLayout(controls)
        self.figure = Figure(figsize=(8, 4), facecolor="#111827")
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(self.canvas, 3)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Catégorie", "Montant estimé", "Poids relatif"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 2)
        self.refresh()

    def set_analytics(self, bundle):
        self.bundle = bundle
        self.refresh()

    def refresh(self, *_args):
        label = ALLOCATIONS[self.dimension.currentText()][1]
        frame = getattr(self.bundle, ALLOCATIONS[self.dimension.currentText()][0], None) if self.bundle is not None else None
        selection = self.scope.currentIndex()
        self.current = prepare_allocation(frame, label, {0: None, 1: 5, 2: 10}[selection])
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor("#111827")
        ax.tick_params(colors="#e5e7eb")
        for spine in ax.spines.values():
            spine.set_color("#475569")
        self.table.setRowCount(len(self.current))
        for i, (_, row) in enumerate(self.current.iterrows()):
            for j, value in enumerate((str(row[label]), f"{row['amount']:,.2f} €".replace(",", " "), f"{row['weight']:.1%}")):
                self.table.setItem(i, j, QTableWidgetItem(value))
        if self.current.empty:
            ax.text(.5, .5, "Aucune donnée d'allocation disponible", ha="center", va="center", color="white", transform=ax.transAxes)
            self.notice.setText("Lance une analyse pour alimenter les graphiques.")
        else:
            names = self.current[label].tolist()
            values = self.current["amount"].tolist()
            self.notice.setText(f"{len(names)} catégories affichées — total des montants affichés : {sum(values):,.2f} € (flux nets estimés, non valorisation de marché)".replace(",", " "))
            if self.mode.currentIndex() == 0:
                ax.barh(names[::-1], values[::-1], color="#60a5fa")
                ax.set_xlabel("Montant estimé (€)", color="#e5e7eb")
                ax.tick_params(axis="y", labelsize=9)
            else:
                wedges, _ = ax.pie(values, wedgeprops={"width": .42}, startangle=90)
                ax.legend(wedges, names, loc="center left", bbox_to_anchor=(1, .5), fontsize=8, labelcolor="#e5e7eb", frameon=False)
                ax.set_aspect("equal")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def export_csv(self):
        if self.current.empty:
            return
        from ..demo import export_default, export_destination
        filename, _ = QFileDialog.getSaveFileName(self, "Exporter l'allocation", export_default("allocation_interactive.csv", self.demo), "CSV (*.csv)")
        if filename:
            from PySide6.QtWidgets import QMessageBox
            try:
                self.current.to_csv(export_destination(filename, self.demo), index=False, encoding="utf-8-sig")
            except Exception as exc:
                QMessageBox.warning(self, "Export", str(exc))
