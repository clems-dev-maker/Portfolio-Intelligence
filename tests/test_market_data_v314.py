from datetime import date, datetime, timezone
from io import BytesIO
import json
import pandas as pd
from portfolio_intelligence.holdings.engine import reconstruct_holdings
from portfolio_intelligence.valuation_v312 import fetch_prices_v312
from portfolio_intelligence.market_data_v314 import historical_fx, coverage_diagnostics


def test_historical_fx_never_uses_future_rate():
    def stamp(day):
        return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
    payload = {'chart': {'result': [{'meta': {'currency': 'EUR'},
                'timestamp': [stamp('2026-11-10'), stamp('2026-11-12')],
                'indicators': {'quote': [{'close': [0.91, 0.93]}]}}]}}
    class Response(BytesIO):
        pass
    def opener(req, timeout):
        return Response(json.dumps(payload).encode())
    assert historical_fx('USD', date(2026, 11, 11), opener) == (0.91, date(2026, 11, 10))


def test_fx_fallback_recovers_quote(tmp_path):
    holdings = reconstruct_holdings(pd.DataFrame([{'type':'BUY','symbol':'A','shares':1,'name':'A','asset_class':'STOCK'}]))
    mapping = tmp_path / 'mapping.csv'
    pd.DataFrame([{'symbol':'A','provider_symbol':'A'}]).to_csv(mapping,index=False)
    quotes = {'A':(10,'USD','2026-11-11'), 'USDEUR=X':(0.95,'EUR','2026-11-12')}
    snap, log = fetch_prices_v312(holdings,mapping,fetcher=lambda s:quotes[s],
                                  fx_history_fetcher=lambda c,d:(0.9,date(2026,11,10)))
    assert len(snap)==1 and snap.iloc[0].market_price_eur == 9
    assert log.iloc[0].fx_as_of == '2026-11-10'
    assert log.iloc[0].status == 'OK_DECALE'
    assert not coverage_diagnostics(log).iloc[0].identite_certifiee


def test_future_historical_fx_rejected(tmp_path):
    holdings = reconstruct_holdings(pd.DataFrame([{'type':'BUY','symbol':'A','shares':1,'name':'A','asset_class':'STOCK'}]))
    mapping = tmp_path / 'mapping.csv'
    pd.DataFrame([{'symbol':'A','provider_symbol':'A'}]).to_csv(mapping,index=False)
    quotes = {'A':(10,'USD','2026-11-11'), 'USDEUR=X':(0.95,'EUR','2026-11-12')}
    snap, log = fetch_prices_v312(holdings,mapping,fetcher=lambda s:quotes[s],
                                  fx_history_fetcher=lambda c,d:(0.9,date(2026,11,12)))
    assert snap.empty and log.iloc[0].status == 'ECHEC_FX'
