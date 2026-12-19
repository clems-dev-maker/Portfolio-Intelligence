import pandas as pd
from portfolio_intelligence.financial_audit import build_financial_audit
from portfolio_intelligence.dividends import build_dividend_dashboard
from portfolio_intelligence.performance.dashboard import build_monthly_performance

def sample():
    return pd.DataFrame({'date':pd.to_datetime(['2026-01-01','2026-01-02','2026-03-03','2026-03-04']), 'type':['CUSTOMER_INPAYMENT','BUY','DIVIDEND','SELL'], 'amount':[100,-80,2,30], 'name':['','A','A','A']})

def test_cashflow_not_buy_sell():
    d=build_monthly_performance(sample(), 130)
    assert d['net_contribution'].sum()==100
    assert d['estimated_return'].isna().all()
    assert d['cumulative_return'].isna().all()

def test_dividend_zero_month_calendar():
    d=build_dividend_dashboard(sample())
    assert d.monthly['month'].tolist()==['2026-01','2026-02','2026-03']
    assert d.monthly['dividends'].tolist()==[0,0,2]
    assert d.monthly['payment_count'].tolist()==[0,0,1]

def test_audit_distinguishes_internal_and_external():
    a=build_financial_audit(sample()).set_index('controle')
    assert a.loc['Apports externes identifiés','valeur']==100
    assert a.loc['Achats de titres','valeur']==80
    assert a.loc['XIRR','statut']=='NON_VERIFIABLE'
