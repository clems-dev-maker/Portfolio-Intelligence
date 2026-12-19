"""Inventory of declared evidence, not independent authentication."""
import pandas as pd
from .official_etf import FACTORS

COLUMNS = ['symbol','priority','issuer','benchmark','source_url','publication_date',
           'identity_status','mandate_status','composition_status','documentary_readiness',
           'documentary_next_action','certification']


def evidence_registry(audit):
    result = audit.copy()
    result['priority'] = result.symbol.map(lambda s: 'P0_SMART_BETA' if s in FACTORS else 'P1')
    result.loc[result.documentary_readiness.eq('FICTIF_NON_APPLICABLE'), 'priority'] = 'NON_APPLICABLE'
    return result[COLUMNS].sort_values(['priority','symbol']).reset_index(drop=True)


def registry_progress(audit, *, demo=False):
    registry = evidence_registry(audit)
    synthetic = registry.priority.eq('NON_APPLICABLE')
    demo = demo or (not registry.empty and synthetic.all())
    registry = registry.loc[~synthetic]
    rows = []
    for scope, frame in [('Tous ETF audités', registry), ('Smart Beta présents', registry[registry.priority.eq('P0_SMART_BETA')])]:
        n = len(frame)
        complete = int(frame.documentary_readiness.eq('REVUE_LOCALE_COMPLETE').sum())
        rows.append([scope,n,complete,n-complete,round(100*complete/n,2) if n else None, 'NON_APPLICABLE' if demo else ('APPLICABLE' if n else 'AUCUN_INSTRUMENT')])
    return pd.DataFrame(rows, columns=['scope','instruments','local_complete','pending','local_complete_pct','status'])
