from portfolio_intelligence.demo import observation_mode, export_default, export_destination
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QTableWidget,QTableWidgetItem,QAbstractItemView
from portfolio_intelligence.private_markets import template,load_observations,latest,export_csv

class PrivateMarketsPage(QWidget):
    def __init__(self):
        super().__init__(); self.rows=[]; self.mode_provider=None
        layout=QVBoxLayout(self)
        title=QLabel('Private Markets Intelligence — v3.0.54.1'); title.setObjectName('PageTitle'); layout.addWidget(title)
        self.summary=QLabel('Aucune observation importée. Valeurs indicatives, hors valorisation globale.'); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        for label,fn in [('Créer modèle CSV',self.create),('Importer observations NAV / courtier',self.load),('Exporter historique CSV',self.export)]:
            b=QPushButton(label); b.clicked.connect(fn); layout.addWidget(b)
        self.table=QTableWidget(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); layout.addWidget(self.table)
    def create(self):
        try: demo = self.mode_provider() if self.mode_provider else observation_mode(self.rows)
        except Exception as e: QMessageBox.warning(self, "Mode", str(e)); return
        p,_=QFileDialog.getSaveFileName(self,'Modèle',export_default('private_markets.csv', demo),'CSV (*.csv)')
        if p:
            try: template(export_destination(p, demo))
            except Exception as e: QMessageBox.warning(self,'Private Markets',str(e))
    def load(self):
        p,_=QFileDialog.getOpenFileName(self,'Observations','','CSV (*.csv)')
        if not p:return
        try:
            rows=load_observations(p)
            if self.mode_provider is not None and observation_mode(rows) != self.mode_provider():
                raise ValueError('Observations incompatibles avec le mode courant')
        except Exception as e: QMessageBox.warning(self,'Private Markets',str(e)); return
        self.rows=rows; current=latest(rows)
        self.summary.setText(f'{len(current)} fonds | Valeur indicative EUR : {sum(r["value_eur"] for r in current):.2f} | Plus-value indicative : {sum(r["pnl_eur"] for r in current):.2f} EUR. Hors valorisation globale. Historique complet ci-dessous.')
        cols=['isin','name','date','kind','currency','unit_value','value_eur','pnl_eur','return_pct','age_days','status','source','liquidity','fees_note']
        self.table.setColumnCount(len(cols)); self.table.setHorizontalHeaderLabels(cols); self.table.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,k in enumerate(cols): self.table.setItem(i,j,QTableWidgetItem(str(r[k]) if r[k] is not None else '—'))
    def export(self):
        if not self.rows: return
        p,_=QFileDialog.getSaveFileName(self,'Historique',export_default('private_markets_history.csv', observation_mode(self.rows)),'CSV (*.csv)')
        if p:
            try: export_csv(export_destination(p, observation_mode(self.rows)),self.rows)
            except Exception as e: QMessageBox.warning(self,'Private Markets',str(e))
