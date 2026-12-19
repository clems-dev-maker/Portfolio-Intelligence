"""Audit des données observables. Aucun rendement de marché n'est inféré."""
from pathlib import Path
import pandas as pd

IN = {"CUSTOMER_INPAYMENT", "DEPOSIT", "CASH_DEPOSIT"}
OUT = {"CUSTOMER_OUTPAYMENT", "WITHDRAWAL", "CASH_WITHDRAWAL"}

def build_financial_audit(transactions: pd.DataFrame) -> pd.DataFrame:
    df = transactions.copy()
    typ = df.get('type', pd.Series('', index=df.index)).fillna('').astype(str).str.upper()
    signed = pd.to_numeric(df.get('amount', pd.Series(0., index=df.index)), errors='coerce').fillna(0)
    amounts = signed.abs()
    cats = df.get('category', pd.Series('', index=df.index)).fillna('').astype(str).str.upper()
    dates = pd.to_datetime(df.get('date', pd.Series(pd.NaT, index=df.index)), errors='coerce')
    rows = [
        ('Nombre opérations', len(df), 'OBSERVE', 'Lignes du CSV'),
        ('Apports externes identifiés', float(amounts[typ.isin(IN)].sum()), 'OBSERVE', 'Types de dépôts reconnus seulement'),
        ('Retraits externes identifiés', float(amounts[typ.isin(OUT)].sum()), 'OBSERVE', 'Types de retraits reconnus seulement'),
        ('Achats de titres', float(amounts[typ.eq('BUY')].sum()), 'INTERNE', 'Ne constitue pas un apport externe'),
        ('Ventes de titres', float(amounts[typ.eq('SELL')].sum()), 'INTERNE', 'Ne constitue pas un retrait externe'),
        ('Dividendes CSV', float(signed[typ.str.contains('DIVIDEND', regex=False) | cats.str.contains('DIVIDEND', regex=False)].sum()), 'REVENU', 'Montant de transaction, fiscalité séparée'),
        ('Intérêts CSV', float(signed[typ.str.contains('INTEREST', regex=False) | cats.str.contains('INTEREST', regex=False)].sum()), 'REVENU', 'Montant de transaction, fiscalité séparée'),
        ('Dates manquantes', int(dates.isna().sum()), 'QUALITE', 'Opérations sans date exploitable'),
        ('Rendements mensuels / CAGR / drawdown historique', None, 'NON_VERIFIABLE', 'Nécessite des valorisations de marché datées et flux externes exhaustifs'),
        ('XIRR', None, 'NON_VERIFIABLE', 'Nécessite la valeur finale datée et les flux externes complets'),
    ]
    return pd.DataFrame(rows, columns=['controle', 'valeur', 'statut', 'explication'])

def write_financial_audit(transactions: pd.DataFrame, export_dir: str | Path) -> Path:
    target = Path(export_dir) / 'audit_performance_v305.csv'
    target.parent.mkdir(parents=True, exist_ok=True)
    build_financial_audit(transactions).to_csv(target, index=False, encoding='utf-8-sig')
    return target
