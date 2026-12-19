"""Audit conservateur de la provenance des cours, sans inventer de correspondances.

Un ticker Yahoo ne constitue PAS une preuve d'identité ISIN. Les cours dont
l'identité n'est pas confirmée restent utilisables uniquement comme estimations
explicitement signalées, jamais comme valorisations certifiées.
"""
from __future__ import annotations

from pathlib import Path
import math
import pandas as pd

VALID_STATUSES = {'OK', 'OK_DECALE'}
REQUIRED = {'symbol', 'provider_symbol', 'status'}


def audit_market_data(journal: pd.DataFrame, mapping: pd.DataFrame | None = None,
                      max_quote_age_days: int = 3, max_fx_age_days: int = 3):
    if not REQUIRED.issubset(journal.columns):
        raise ValueError('Journal API incomplet : symbol, provider_symbol et status requis')
    if max_quote_age_days < 0 or max_fx_age_days < 0:
        raise ValueError('Tolérances négatives interdites')
    if journal.symbol.astype(str).duplicated().any():
        raise ValueError('Journal API : instruments dupliqués')
    mapping_symbols = {}
    if mapping is not None:
        if not {'symbol', 'provider_symbol'}.issubset(mapping.columns):
            raise ValueError('Correspondances API incomplètes')
        if mapping.symbol.astype(str).duplicated().any():
            raise ValueError('Correspondances API dupliquées')
        mapping_symbols = dict(zip(mapping.symbol.astype(str).str.strip(),
                                   mapping.provider_symbol.fillna('').astype(str).str.strip()))
    rows = []
    for record in journal.to_dict('records'):
        symbol = str(record['symbol']).strip()
        ticker = str(record.get('provider_symbol') or '').strip()
        status = str(record['status']).strip()
        reason = str(record.get('message') or '')
        verdict = 'INDISPONIBLE'
        issue = reason or 'Aucun cours retenu'
        if mapping is not None and symbol not in mapping_symbols:
            verdict, issue = 'REJETE', 'Instrument absent du fichier de correspondances'
        elif mapping is not None and mapping_symbols[symbol] != ticker:
            verdict, issue = 'REJETE', 'Ticker différent du fichier de correspondances'
        elif status in VALID_STATUSES:
            try:
                price = float(record['source_price'])
                rate = float(record['fx_rate'])
                age = int(record['quote_age_days'])
                fx_age = int(record['fx_age_days'])
                currency = str(record['currency']).strip().upper()
                if not math.isfinite(price) or price <= 0 or not math.isfinite(rate) or rate <= 0:
                    raise ValueError('Prix ou taux FX invalide')
                if not currency or not str(record.get('as_of') or '').strip() or not str(record.get('fx_as_of') or '').strip():
                    raise ValueError('Date ou devise manquante')
                if age < 0 or age > max_quote_age_days or fx_age < 0 or fx_age > max_fx_age_days:
                    raise ValueError('Cours ou taux FX hors tolérance')
                # Le fournisseur chart ne fournit pas l'ISIN vérifié de l'instrument.
                verdict, issue = 'A_VERIFIER', 'Identité ISIN/ticker non attestée par le fournisseur'
            except (ValueError, TypeError, KeyError) as exc:
                verdict, issue = 'REJETE', str(exc)
        elif status in {'NON_MAPPE', 'ECHEC_COURS', 'ECHEC_FX', 'COURS_TROP_ANCIEN'}:
            verdict = 'INDISPONIBLE'
        else:
            verdict, issue = 'A_VERIFIER', 'Statut fournisseur non reconnu : ' + status
        rows.append({'symbol': symbol, 'provider_symbol': ticker, 'statut_api': status,
                     'qualite': verdict, 'identite_isin_verifiee': False,
                     'motif': issue, 'cours_source': record.get('source_price', ''),
                     'devise': record.get('currency', ''), 'date_cours': record.get('as_of', ''),
                     'date_fx': record.get('fx_as_of', '')})
    return pd.DataFrame(rows, columns=['symbol', 'provider_symbol', 'statut_api', 'qualite',
                                      'identite_isin_verifiee', 'motif', 'cours_source',
                                      'devise', 'date_cours', 'date_fx'])


def export_market_data_audit(journal, mapping, destination):
    audit = audit_market_data(journal, mapping)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    audit.to_csv(destination, index=False, encoding='utf-8-sig')
    return audit
