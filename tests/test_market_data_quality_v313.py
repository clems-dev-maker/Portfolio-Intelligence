import pandas as pd
import pytest
from portfolio_intelligence.market_data_quality_v313 import audit_market_data


def row(**kwargs):
    data = dict(symbol='IE000TEST', provider_symbol='TEST.DE', status='OK',
                source_price=10, fx_rate=1, currency='EUR', as_of='2026-11-10',
                fx_as_of='2026-11-10', quote_age_days=0, fx_age_days=0, message='')
    data.update(kwargs)
    return data


def test_success_not_isin_certification():
    result = audit_market_data(pd.DataFrame([row()]))
    assert result.iloc[0]['qualite'] == 'A_VERIFIER'
    assert not result.iloc[0]['identite_isin_verifiee']


def test_missing_mapping_and_http_error():
    result = audit_market_data(pd.DataFrame([row(status='NON_MAPPE', provider_symbol=''),
                                             row(symbol='B', status='ECHEC_COURS')]))
    assert list(result.qualite) == ['INDISPONIBLE', 'INDISPONIBLE']


def test_bad_fx_rejected():
    assert audit_market_data(pd.DataFrame([row(fx_rate=-1)])).iloc[0]['qualite'] == 'REJETE'
    assert audit_market_data(pd.DataFrame([row(fx_age_days=5)])).iloc[0]['qualite'] == 'REJETE'


def test_mapping_mismatch_rejected():
    mapping = pd.DataFrame([{'symbol':'IE000TEST', 'provider_symbol':'OTHER.DE'}])
    assert audit_market_data(pd.DataFrame([row()]), mapping).iloc[0]['qualite'] == 'REJETE'


def test_duplicate_journal_rejected():
    with pytest.raises(ValueError):
        audit_market_data(pd.DataFrame([row(), row()]))
