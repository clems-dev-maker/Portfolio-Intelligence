"""Local, non-certified instrument taxonomy and proxy coverage."""
from .private_catalog import catalog_value
import pandas as pd

EQUITY_IDS = catalog_value("EQUITY_IDS")
BOND_IDS = catalog_value("BOND_IDS")

def classify_instrument(symbol, name, asset_class):
    symbol = str(symbol).strip().upper()
    cls = str(asset_class).upper()
    if cls not in {'FUND','ETF','PRIVATE_FUND','ETC','ETP'}:
        return {'STOCK':'ACTION','BOND':'OBLIGATION_DIRECTE','CRYPTO':'CRYPTO'}.get(cls,'INCONNU'), 'CLASSE_CSV'
    if symbol == 'DEMO_ETF' and name == 'Demo World Quality':
        return 'ETF_ACTIONS', 'MODELE_FICTIF'
    if symbol in EQUITY_IDS:
        return 'ETF_ACTIONS', 'ISIN_LOCAL_NON_CERTIFIE'
    if symbol in BOND_IDS:
        return 'FONDS_OBLIGATAIRE', 'ISIN_LOCAL_NON_CERTIFIE'
    if symbol in catalog_value("COMMODITY_IDS"):
        return 'ETC_MATIERE_PREMIERE', 'ISIN_LOCAL_NON_CERTIFIE'
    if cls == 'PRIVATE_FUND':
        return 'FONDS_PRIVE', 'CLASSE_CSV'
    return 'INCONNU', 'NON_VERIFIE'

def coverage_rows(audit):
    equity = audit[audit['instrument_type'].eq('ETF_ACTIONS')]
    modeled = equity[equity.status.isin(['ISIN_LOCAL','NAME_ONLY_LOCAL'])]
    partial = equity[equity.status.eq('SECTOR_ONLY_LOCAL')]
    total = float(equity.proxy_eur.sum())
    extra = enrich_coverage(audit)
    mandate = extra[extra.coverage_status.eq('MANDAT_SEUL')]
    return [ ['ETF actions mandat seul (sans composition)', len(mandate)],
             ['Proxy ETF actions mandat seul (EUR)', float(mandate.proxy_eur.sum())],
             ['Instruments hors périmètre actions', int(extra.coverage_status.eq('NON_APPLICABLE_ACTIONS').sum())],
             ['Instruments à vérifier (type ou identité)', int(extra.coverage_status.isin(['TYPE_NON_VERIFIE','A_VERIFIER']).sum())],
             ['ETF actions classés (proxy positif)', len(equity)],
             ['ETF actions avec modèle sociétés local', len(modeled)],
             ['ETF actions secteur uniquement', len(partial)],
             ['ETF actions sans modèle', len(equity)-len(modeled)-len(partial)],
             ['Couverture modèle sociétés / proxy ETF actions', f'{modeled.proxy_eur.sum()/total:.2%}' if total else 'N/D'],
             ['Couverture certifiée en valeur de marché', 'Inconnue'] ]


# Local labels describe investment mandates, not actual constituent weights.
MANDATES = catalog_value("MANDATES")

def coverage_metadata(symbol, name, instrument_type, status):
    if instrument_type in {'FONDS_OBLIGATAIRE', 'ETC_MATIERE_PREMIERE', 'FONDS_PRIVE'}:
        return 'NON_APPLICABLE_ACTIONS', '', 'N/D'
    if instrument_type != 'ETF_ACTIONS':
        return 'TYPE_NON_VERIFIE', '', 'N/D'
    if status in {'IDENTITY_CONFLICT', 'INVALID_MODEL'}:
        return 'A_VERIFIER', '', 'N/D'
    entry = MANDATES.get(str(symbol).strip().upper())
    if entry:
        if entry[1] not in str(name).casefold():
            return 'A_VERIFIER', '', 'N/D'
        return 'MANDAT_SEUL', entry[0], 'LOCAL_NON_CERTIFIE'
    if status in {'ISIN_LOCAL', 'NAME_ONLY_LOCAL'}:
        return 'SOCIETES_MODELISEES', '', 'LOCAL_NON_CERTIFIE'
    if status == 'SECTOR_ONLY_LOCAL':
        return 'SECTEUR_SEUL', '', 'LOCAL_NON_CERTIFIE'
    return 'NON_MODELISE', '', 'N/D'

AUDIT_EXTRA = ['coverage_status', 'mandate', 'mandate_source']

def enrich_coverage(audit):
    audit = audit.copy()
    values = [coverage_metadata(r.symbol, r.name, r.instrument_type, r.status) for r in audit.itertuples()]
    audit[AUDIT_EXTRA] = pd.DataFrame(values, index=audit.index, columns=AUDIT_EXTRA)
    return audit
