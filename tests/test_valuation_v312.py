import pandas as pd
from portfolio_intelligence.holdings.engine import reconstruct_holdings
from portfolio_intelligence.valuation_v312 import fetch_prices_v312
from portfolio_intelligence.valuation_v307 import value_positions


def run(tmp_path, quotes, symbols):
    holdings = reconstruct_holdings(pd.DataFrame([
        {'type': 'BUY', 'symbol': s, 'shares': 1, 'name': s, 'asset_class': 'STOCK'}
        for s in symbols]))
    path = tmp_path / 'mapping.csv'
    pd.DataFrame([{'symbol': s, 'provider_symbol': s} for s in symbols]).to_csv(path, index=False)
    snapshot, journal = fetch_prices_v312(holdings, path, fetcher=lambda s: quotes[s])
    return holdings, snapshot, journal


def test_accept_previous_close_and_keep_homogeneous_snapshot(tmp_path):
    holdings, snap, log = run(tmp_path, {'A': (10, 'EUR', '2026-11-10'),
                                        'B': (20, 'EUR', '2026-11-11')}, ['A', 'B'])
    assert len(snap) == 2
    assert set(snap.as_of) == {'2026-11-11'}
    assert log.set_index('symbol').loc['A', 'status'] == 'OK_DECALE'
    assert log.set_index('symbol').loc['A', 'as_of'] == '2026-11-10'
    value_positions(holdings, snap, None)


def test_accept_prior_fx_date(tmp_path):
    _, snap, log = run(tmp_path, {'A': (10, 'USD', '2026-11-10'),
                                  'USDEUR=X': (0.9, 'EUR', '2026-11-09')}, ['A'])
    assert snap.iloc[0].market_price_eur == 9
    assert log.iloc[0].status == 'OK_DECALE'
    assert log.iloc[0].fx_as_of == '2026-11-09'


def test_reject_future_fx_and_old_fx(tmp_path):
    for fx_date in ['2026-11-11', '2026-11-05']:
        _, snap, log = run(tmp_path, {'A': (10, 'USD', '2026-11-10'),
                                      'USDEUR=X': (0.9, 'EUR', fx_date)}, ['A'])
        assert snap.empty
        assert log.iloc[0].status == 'ECHEC_FX'
        assert log.iloc[0].source_price == 10


def test_reject_stale_quote_and_preserve_error(tmp_path):
    _, snap, log = run(tmp_path, {'A': (10, 'EUR', '2026-11-05'),
                                  'B': (20, 'EUR', '2026-11-11')}, ['A', 'B'])
    assert len(snap) == 1
    assert log.set_index('symbol').loc['A', 'status'] == 'COURS_TROP_ANCIEN'


def test_provider_error_is_logged(tmp_path):
    _, snap, log = run(tmp_path, {}, ['A'])
    assert snap.empty
    assert log.iloc[0].status == 'ECHEC_COURS'
