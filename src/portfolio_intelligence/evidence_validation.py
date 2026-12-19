"""Local evidence gate, not issuer authentication."""
import pandas as pd
from .document_integrity import documentary_catalog
from .official_sources import SOURCES

CHECKS = ('issuer_mention','benchmark_mention','isin_mention','reference_date_mention','replication_mention')

def validation_catalog(audit, folder=None):
    if not set(audit["symbol"]).intersection(SOURCES):
        return pd.DataFrame(columns=["symbol","validation","integrity","sha256","duplicate_reference","reference_date","missing_checks","exposure_basis","certification"])
    full = documentary_catalog(pd.DataFrame([{'symbol':s,'factor':'À vérifier'} for s in SOURCES]), folder)
    rows = []
    for r in full.to_dict('records'):
        if r['symbol'] not in set(audit['symbol']): continue
        missing = [k for k in CHECKS if r[k] != 'RETROUVEE']
        if r['integrity'] == 'ABSENTE': status = 'ABSENTE'
        elif r['integrity'] not in {'MENTIONS_RETROUVEES','ISIN_NON_RETROUVE','MANDAT_NON_RETROUVE','PDF_SANS_TEXTE'}: status = 'INTEGRITE_INSUFFISANTE'
        elif r['duplicate_reference'] == 'OUI': status = 'DOUBLON_A_REVOIR'
        elif missing or r['integrity'] != 'MENTIONS_RETROUVEES': status = 'MENTIONS_INSUFFISANTES'
        else: status = 'REVUE_HUMAINE_REQUISE'
        rows.append(dict(symbol=r['symbol'],validation=status,integrity=r['integrity'],sha256=r['sha256'],duplicate_reference=r['duplicate_reference'],reference_date=SOURCES[r['symbol']][2],missing_checks=', '.join(missing),exposure_basis=r['exposure_basis'],certification='NON_CERTIFIE'))
    return pd.DataFrame(rows,columns=['symbol','validation','integrity','sha256','duplicate_reference','reference_date','missing_checks','exposure_basis','certification'])
