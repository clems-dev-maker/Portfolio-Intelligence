"""Dividend analysis based only on observed cash transactions.

No inferred ETF distributions, forward yields, tax rates or payment dates.
"""
from dataclasses import dataclass
import pandas as pd

@dataclass
class DividendDashboard:
    total: float
    annual: pd.DataFrame
    monthly: pd.DataFrame
    payers: pd.DataFrame
    currencies: pd.DataFrame
    observations: pd.DataFrame
    warnings: list[str]


def build_dividend_dashboard(transactions: pd.DataFrame) -> DividendDashboard:
    df = transactions.copy()
    types = df['type'].fillna('').astype(str).str.upper() if 'type' in df else pd.Series('', index=df.index)
    cats = df['category'].fillna('').astype(str).str.upper() if 'category' in df else pd.Series('', index=df.index)
    mask = types.str.contains('DIVIDEND', regex=False) | cats.str.contains('DIVIDEND', regex=False)
    rows = df.loc[mask].copy()
    if 'amount' not in rows:
        rows['amount'] = 0.0
    rows['amount'] = pd.to_numeric(rows['amount'], errors='coerce')
    rows = rows.dropna(subset=['amount'])
    if 'date' not in rows:
        rows['date'] = pd.NaT
    rows['date'] = pd.to_datetime(rows['date'], errors='coerce')
    dated = rows.dropna(subset=['date']).copy()
    dated['year'] = dated['date'].dt.year
    dated['month'] = dated['date'].dt.strftime('%Y-%m')
    annual = dated.groupby('year', as_index=False)['amount'].sum().rename(columns={'amount':'dividends'})
    monthly = dated.groupby('month', as_index=False)['amount'].sum().rename(columns={'amount':'dividends'})
    # Afficher aussi les mois sans paiement entre la première transaction et la dernière.
    if 'date' in df.columns:
        all_dates = pd.to_datetime(df['date'], errors='coerce').dropna()
        if not all_dates.empty:
            months = pd.period_range(all_dates.min().to_period('M'), all_dates.max().to_period('M'), freq='M')
            calendar = pd.DataFrame({'month': months.astype(str)})
            monthly = calendar.merge(monthly, on='month', how='left')
            monthly['dividends'] = monthly['dividends'].fillna(0.0)
            monthly['payment_count'] = monthly['month'].map(dated.groupby('month').size()).fillna(0).astype(int)
    if 'payment_count' not in monthly:
        monthly['payment_count'] = dated.groupby('month').size().reindex(monthly['month'], fill_value=0).to_numpy() if not monthly.empty else pd.Series(dtype=int)
    if 'name' not in rows:
        rows['name'] = 'Non identifié'
    rows['name'] = rows['name'].fillna('Non identifié')
    payers = rows.groupby('name', as_index=False)['amount'].sum().sort_values('amount', ascending=False).rename(columns={'amount':'dividends'})
    if 'currency' not in rows:
        rows['currency'] = 'Non renseignée'
    rows['currency'] = rows['currency'].fillna('Non renseignée')
    currencies = rows.groupby('currency', as_index=False)['amount'].sum().rename(columns={'amount':'dividends'})
    warnings = ['Les montants proviennent du CSV et ne sont pas des prévisions.',
                'Sans données de dividendes par titre et de positions ouvertes, aucun rendement futur fiable ne peut être calculé.']
    if len(dated) != len(rows):
        warnings.append('Certaines opérations de dividendes n’ont pas de date exploitable.')
    if rows['currency'].nunique() > 1:
        warnings.append('Plusieurs devises détectées : les montants ne sont pas convertis ; le total agrégé est non comparable.')
    return DividendDashboard(float(rows['amount'].sum()), annual, monthly, payers, currencies, rows, warnings)
