import pandas as pd
from portfolio_intelligence.documentary import add_documentary_actions, smart_beta_queue
from portfolio_intelligence.official_etf import build_official_audit

def test_missing_documents(tmp_path):
    audit = pd.DataFrame([dict(symbol='QZCASE000237', name='Fixture Global Quality', instrument_type='ETF_ACTIONS', status='OK', coverage_status='OK', proxy_eur=120)])
    result = build_official_audit(audit, tmp_path)
    assert result.documentary_next_action.iloc[0] == 'DOCUMENTER_IDENTITE'
    assert result.certification.iloc[0] == 'NON_CERTIFIEE'
    assert len(smart_beta_queue(result)) == 1

def test_empty_queue(tmp_path):
    result = build_official_audit(pd.DataFrame(), tmp_path)
    assert smart_beta_queue(result).empty

def test_complete_still_requires_independent_review():
    frame = pd.DataFrame([dict(documentary_readiness='REVUE_LOCALE_COMPLETE', certification='NON_CERTIFIEE')])
    result = add_documentary_actions(frame)
    assert result.documentary_next_action.iloc[0] == 'REVUE_INDEPENDANTE_REQUISE'
    assert result.certification.iloc[0] == 'NON_CERTIFIEE'
