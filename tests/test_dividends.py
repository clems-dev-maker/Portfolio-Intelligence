import pandas as pd
from portfolio_intelligence.dividends import build_dividend_dashboard

def test_dividends_only():
    df = pd.DataFrame({'date':['2026-01-01','2026-02-01','2026-03-01'], 'type':['DIVIDEND','SELL','DIVIDEND'], 'name':['A','A','B'], 'amount':[2,200,3], 'currency':['EUR']*3})
    result = build_dividend_dashboard(df)
    assert result.total == 5
    assert len(result.observations) == 2
    assert result.annual.iloc[0]['dividends'] == 5
