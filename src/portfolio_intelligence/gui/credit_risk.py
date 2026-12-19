from portfolio_intelligence.demo import observation_mode, export_default, export_destination
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QTableWidget,QTableWidgetItem,QAbstractItemView
from portfolio_intelligence.credit_risk import FIELDS,OPTIONAL,EXTRA,template,load,export

class CreditRiskPage(QWidget):
    def __init__(self):
        super().__init__(); self.rows=[]; self.mode_provider=None
        layout=QVBoxLayout(self)
        title=QLabel('Credit Risk Intelligence — v3.0.54.1'); title.setObjectName('PageTitle'); layout.addWidget(title)
        self.summary=QLabel('Observations indépendantes, non certifiées. Chocs linéaires indicatifs, hors valorisation globale.'); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        for label,fn in [('Créer modèle CSV',self.create),('Importer observations crédit',self.load),('Exporter analyse CSV',self.export)]:
            b=QPushButton(label); b.clicked.connect(fn); layout.addWidget(b)
        self.table=QTableWidget(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); layout.addWidget(self.table)
    def create(self):
        try: demo = self.mode_provider() if self.mode_provider else observation_mode(self.rows)
        except Exception as e: QMessageBox.warning(self, "Mode", str(e)); return
        p,_=QFileDialog.getSaveFileName(self,'Modèle',export_default('credit_risk.csv', demo),'CSV (*.csv)')
        if p:
            try: template(export_destination(p, demo))
            except Exception as e: QMessageBox.warning(self,'Credit Risk',str(e))
    def load(self):
        p,_=QFileDialog.getOpenFileName(self,'Observations','','CSV (*.csv)')
        if not p:return
        try:
            rows=load(p)
            if self.mode_provider is not None and observation_mode(rows) != self.mode_provider():
                raise ValueError('Observations incompatibles avec le mode courant')
        except Exception as e: QMessageBox.warning(self,'Credit Risk',str(e)); return
        self.rows=rows
        self.summary.setText(f'{len(rows)} instruments | {sum(r["classification"]=="INVESTMENT_GRADE" for r in rows)} IG | {sum(r["classification"]=="HIGH_YIELD" for r in rows)} HY | {sum(r["classification"]=="NON_CLASSE" for r in rows)} non classés | {sum(r["classification"]=="DEFAULT" for r in rows)} défauts notés | {sum(bool(r["alerts"]) for r in rows)} avec alertes. Données déclaratives, hors valorisation globale.')
        cols=FIELDS+OPTIONAL+EXTRA; self.table.setColumnCount(len(cols)); self.table.setHorizontalHeaderLabels(cols); self.table.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,k in enumerate(cols): self.table.setItem(i,j,QTableWidgetItem(str(r[k]) if r[k] is not None else 'N/D'))
    def export(self):
        if not self.rows: return
        p,_=QFileDialog.getSaveFileName(self,'Analyse',export_default('credit_risk_analysis.csv', observation_mode(self.rows)),'CSV (*.csv)')
        if p:
            try: export(export_destination(p, observation_mode(self.rows)),self.rows)
            except Exception as e: QMessageBox.warning(self,'Credit Risk',str(e))
