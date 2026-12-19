"""Evidence intake; local mandates are not statistical factor exposures.
Manual evidence is never promoted to independent certification.
"""
from pathlib import Path
from datetime import date
from urllib.parse import urlparse
from .private_catalog import catalog_value
import pandas as pd
import numpy as np

FACTORS = catalog_value("FACTORS")
REGISTRY = ['symbol','issuer','benchmark','source_url','publication_date','identity_reviewed','mandate_reviewed']
HOLDINGS = ['symbol','constituent_id','weight_pct','as_of','source_url']

def read_input(path, columns):
    if not Path(path).exists():
        return pd.DataFrame(columns=columns)
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if not set(columns).issubset(frame.columns):
        raise ValueError(f'Colonnes manquantes : {path}')
    return frame[columns].apply(lambda s: s.str.strip())

def valid_url(value):
    try:
        p = urlparse(value)
        return p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False

def fresh(value, today, max_age):
    try:
        return 0 <= (today-date.fromisoformat(value)).days <= max_age
    except ValueError:
        return False

def build_official_audit(audit, folder=None, today=None, max_age=90):
    today = today or date.today()
    if folder is None:
        from portfolio_intelligence.utils.paths import IMPORTS_DIR
        folder = IMPORTS_DIR
    folder = Path(folder)
    from .demo import transaction_mode
    synthetic = transaction_mode(audit)
    if synthetic:
        audit = audit[audit.instrument_type.eq('ETF_ACTIONS')].copy()
    registry = pd.DataFrame(columns=REGISTRY) if synthetic else read_input(folder/'etf_official_registry.csv', REGISTRY)
    holdings = pd.DataFrame(columns=HOLDINGS) if synthetic else read_input(folder/'etf_official_holdings.csv', HOLDINGS)
    rows = []
    for r in audit.itertuples():
        symbol = str(r.symbol).upper()
        factor = 'Non factoriel / non documenté'
        if r.instrument_type != 'ETF_ACTIONS':
            factor = 'Hors périmètre actions'
        elif r.status in {'IDENTITY_CONFLICT','INVALID_MODEL'} or r.coverage_status == 'A_VERIFIER':
            factor = 'À vérifier'
        elif symbol == 'DEMO_ETF' and r.name == 'Demo World Quality':
            factor = 'Quality (fictif)'
        elif symbol in FACTORS:
            label, token = FACTORS[symbol]
            factor = label if token in str(r.name).casefold() else 'À vérifier'
        elif symbol in catalog_value("THEMATIC_IDS"): factor = 'Thématique'
        elif symbol in catalog_value("SECTOR_IDS"): factor = 'Sectoriel'
        elif symbol in catalog_value("INDEX_IDS"): factor = 'Indiciel classique / levier'
        reg = registry[registry.symbol.str.upper().eq(symbol)]
        h = holdings[holdings.symbol.str.upper().eq(symbol)]
        identity = mandate = 'NON_DOCUMENTE'
        issuer = benchmark = source = published = ''
        if len(reg) == 1:
            x = reg.iloc[0]; issuer, benchmark, source, published = x.issuer, x.benchmark, x.source_url, x.publication_date
            if issuer and valid_url(source) and fresh(published,today,365) and factor != 'À vérifier':
                identity = 'REVUE_MANUELLE' if x.identity_reviewed == 'oui' else 'SOURCE_DECLAREE'
                if benchmark: mandate = 'REVUE_MANUELLE' if x.mandate_reviewed == 'oui' else 'SOURCE_DECLAREE'
            else: identity = mandate = 'A_VERIFIER'
        elif len(reg)>1: identity = mandate = 'DOUBLON'
        composition = 'ABSENTE'; total = None
        if not h.empty:
            w = pd.to_numeric(h.weight_pct, errors='coerce')
            total = float(w.sum()) if w.notna().all() and np.isfinite(w).all() else None
            valid = (total is not None and w.gt(0).all() and total <= 100.01 and h.constituent_id.ne('').all() and not h.constituent_id.str.upper().duplicated().any() and h.as_of.nunique()==1 and h.source_url.nunique()==1 and valid_url(h.source_url.iloc[0]) and fresh(h.as_of.iloc[0],today,max_age))
            composition = ('CONTROLE_STRUCTURE_OK' if abs(total-100)<=0.01 else 'PARTIELLE') if valid else 'A_VERIFIER'
        rows.append([symbol,r.name,factor,r.proxy_eur,issuer,benchmark,source,published,identity,mandate,composition,total,'NON_CERTIFIEE','NON_VERIFIEE'])
    frame = pd.DataFrame(rows, columns=['symbol','name','factor','proxy_eur','issuer','benchmark','source_url','publication_date','identity_status','mandate_status','composition_status','weight_sum_pct','certification','valuation_status'])

    from .etf_evidence import enrich
    from .documentary import add_documentary_actions
    if synthetic:
        for col in ['identity_status','mandate_status','composition_status','registry_source_status','holdings_source_status','registry_evidence_status','holdings_evidence_status','documentary_readiness','holdings_content_status','registry_content_status','documentary_next_action']:
            frame[col] = 'FICTIF_NON_APPLICABLE'
        return frame
    return add_documentary_actions(enrich(frame, folder, holdings))

def factor_summary(frame):
    equity = frame[frame.factor.ne('Hors périmètre actions')]
    result = equity.groupby('factor',as_index=False).proxy_eur.sum()
    total = result.proxy_eur.sum()
    result['proxy_pct'] = result.proxy_eur / total * 100 if total else 0.0
    return result

def create_templates(folder):
    folder = Path(folder); folder.mkdir(parents=True,exist_ok=True)
    from .etf_evidence import COLUMNS
    (folder/'etf_evidence').mkdir(exist_ok=True)
    for name, cols in [('etf_official_registry.csv',REGISTRY),('etf_official_holdings.csv',HOLDINGS),('etf_evidence_manifest.csv',COLUMNS)]:
        path=folder/name
        if not path.exists():
            with path.open('x',encoding='utf-8-sig') as f: f.write(','.join(cols)+'\n')
