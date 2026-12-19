"""v3.0.9: cours Yahoo Finance Chart (non officiel), sans supposer les tickers.

Le fournisseur public peut refuser des requêtes; aucune disponibilité n'est garantie.
Les symboles Yahoo sont renseignés explicitement dans un CSV de correspondance.
"""
from __future__ import annotations
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import pandas as pd
from portfolio_intelligence.valuation_v308 import read_price_csv
from portfolio_intelligence.valuation_v307 import value_positions

MAPPING_COLUMNS = ['symbol', 'provider_symbol']


def create_mapping_template(holdings, destination):
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({'symbol': holdings.open_positions.symbol.astype(str).str.strip(),
                  'provider_symbol': ''}).to_csv(target, index=False, encoding='utf-8-sig')
    return target


def read_mapping(path, holdings):
    df = pd.read_csv(path, dtype='string', encoding='utf-8-sig').fillna('')
    df.columns = df.columns.str.strip()
    if not set(MAPPING_COLUMNS).issubset(df.columns):
        raise ValueError('Correspondance : colonnes symbol,provider_symbol obligatoires.')
    df = df[MAPPING_COLUMNS].copy()
    for col in MAPPING_COLUMNS:
        df[col] = df[col].str.strip()
    if df.symbol.eq('').any() or df.symbol.duplicated().any():
        raise ValueError('Correspondance : symboles vides ou doublons.')
    unknown = set(df.symbol) - set(holdings.open_positions.symbol.astype(str).str.strip())
    if unknown:
        raise ValueError('Correspondance : positions inconnues : ' + ', '.join(sorted(unknown)))
    return df


def yahoo_chart(symbol, opener=None):
    """Dernière clôture réellement fournie, date et devise; jamais de prix reconstitué."""
    if not symbol or any(c in symbol for c in '/\\?#& '):
        raise ValueError('Ticker fournisseur invalide.')
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/' + quote(symbol, safe='=^.-') + '?range=5d&interval=1d'
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0 PortfolioIntelligence/3.0.9', 'Accept': 'application/json'})
    if opener is None:
        opener = urlopen
    with opener(req, timeout=12) as response:
        payload = json.load(response)
    result = (payload.get('chart') or {}).get('result') or []
    if not result:
        raise ValueError('Aucun cours retourné par le fournisseur.')
    entry = result[0]
    currency = str(entry.get('meta', {}).get('currency') or '').upper()
    timestamps = entry.get('timestamp') or []
    quotes = ((entry.get('indicators') or {}).get('quote') or [{}])[0].get('close') or []
    valid = [(t, float(p)) for t, p in zip(timestamps, quotes)
             if p is not None and math.isfinite(float(p)) and float(p) > 0]
    if not valid or not currency:
        raise ValueError('Cours ou devise manquant.')
    stamp, price = valid[-1]
    return price, currency, datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()


def fetch_prices(holdings, mapping_path, manual_csv=None, fetcher=yahoo_chart):
    """Retourne snapshot v307 et journal; une erreur fournisseur reste visible."""
    mapping = read_mapping(mapping_path, holdings)
    manual = read_price_csv(manual_csv, holdings) if manual_csv else pd.DataFrame(
        columns=['symbol', 'market_price_eur', 'cost_basis_per_unit_eur', 'as_of'])
    pru = dict(zip(manual.symbol, manual.cost_basis_per_unit_eur))
    rows, log = [], []
    fx_cache = {}
    for row in mapping.itertuples(index=False):
        if not row.provider_symbol:
            log.append((row.symbol, '', 'NON_MAPPE', '', '', '', 'Ticker Yahoo à renseigner'))
            continue
        try:
            price, currency, date = fetcher(row.provider_symbol)
            if not math.isfinite(price) or price <= 0:
                raise ValueError('Cours invalide')
            if currency == 'EUR':
                rate = 1.0
            else:
                if currency not in fx_cache:
                    fx_price, fx_currency, fx_date = fetcher(currency + 'EUR=X')
                    if fx_currency != 'EUR' or fx_date != date:
                        raise ValueError('Conversion FX EUR non disponible à la même date')
                    fx_cache[currency] = fx_price
                rate = fx_cache[currency]
            eur = price * rate
            if not math.isfinite(eur) or eur <= 0:
                raise ValueError('Conversion EUR invalide')
            rows.append({'symbol': row.symbol, 'market_price_eur': eur,
                         'cost_basis_per_unit_eur': pru.get(row.symbol, float('nan')), 'as_of': date})
            log.append((row.symbol, row.provider_symbol, 'OK', price, currency, date, f'FX EUR: {rate:.8f}'))
        except Exception as exc:
            log.append((row.symbol, row.provider_symbol, 'ECHEC', '', '', '', str(exc)))
    snapshot = pd.DataFrame(rows, columns=['symbol', 'market_price_eur', 'cost_basis_per_unit_eur', 'as_of'])
    journal = pd.DataFrame(log, columns=['symbol', 'provider_symbol', 'status', 'source_price', 'currency', 'as_of', 'message'])
    # value_positions impose un instantané homogène : exclure les dates décalées.
    if not snapshot.empty and snapshot.as_of.nunique() > 1:
        latest = snapshot.as_of.max()
        outdated = snapshot.loc[snapshot.as_of.ne(latest), 'symbol'].tolist()
        snapshot = snapshot.loc[snapshot.as_of.eq(latest)].copy()
        journal.loc[journal.symbol.isin(outdated), ['status', 'message']] = ['DATE_DIFFERENTE', 'Date différente de l’instantané le plus récent']
    return snapshot, journal


def write_valuation_v309(holdings, net_worth, snapshot, journal, export_dir):
    detail, summary = value_positions(holdings, snapshot, net_worth)
    folder = Path(export_dir)
    folder.mkdir(parents=True, exist_ok=True)
    detail.to_csv(folder / 'valorisation_positions_v309.csv', index=False, encoding='utf-8-sig')
    summary.to_csv(folder / 'synthese_valorisation_v309.csv', index=False, encoding='utf-8-sig')
    journal.to_csv(folder / 'journal_cours_api_v309.csv', index=False, encoding='utf-8-sig')
    return detail, summary


def add_valuation_sheets(workbook_path, detail, summary, journal):
    """Ajoute les résultats au classeur existant sans modifier les onglets historiques."""
    from openpyxl import load_workbook
    wb = load_workbook(workbook_path)
    for title, frame in [('Valorisation positions', detail), ('Synthese valorisation', summary), ('Journal cours API', journal)]:
        if title in wb:
            del wb[title]
        ws = wb.create_sheet(title)
        ws.freeze_panes = 'A2'
        for col, name in enumerate(frame.columns, 1):
            cell = ws.cell(1, col, name)
            cell.font = __import__('openpyxl').styles.Font(bold=True, color='FFFFFF')
            cell.fill = __import__('openpyxl').styles.PatternFill('solid', fgColor='1F2937')
            ws.column_dimensions[cell.column_letter].width = min(max(len(name) + 3, 16), 40)
        for i, values in enumerate(frame.astype(object).where(pd.notna(frame), None).itertuples(index=False, name=None), 2):
            for j, value in enumerate(values, 1):
                ws.cell(i, j, value)
        ws.auto_filter.ref = ws.dimensions
    wb.save(workbook_path)
