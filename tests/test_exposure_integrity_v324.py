import pandas as pd
import pytest
from portfolio_intelligence.analytics import build_analytics
from portfolio_intelligence.holdings import reconstruct_holdings
from portfolio_intelligence.holdings.reconciliation import audit_exposure_scope, exposure_integrity
from portfolio_intelligence.imports.net_worth_pdf import NetWorth
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.risk.engine import build_risk

def fixture():
    tx=pd.DataFrame([('TSTSALE','BUY',2,-84.00),('TSTSALE','SELL',-1,112.00),('TSTCOIN','FREE_RECEIPT',1,0),('TSTPRIVATE','BUY',1,0),('TSTPRIVATE','PRIVATE_MARKET_BUY',0,-120),('Test Elm','BUY',1,-100)],columns=['symbol','type','shares','amount'])
    tx['name']=tx.symbol; tx['asset_class']='STOCK'; return tx

def test_scope_preserves_negative_and_private():
    tx=fixture(); nw=NetWorth(500,cash_value=20,non_listed_value=130)
    a=build_analytics(tx,nw); d,s=exposure_integrity(audit_exposure_scope(tx,reconstruct_holdings(tx),a.positions_estimated),nw)
    assert len(d)==4 and d.included.sum()==1
    assert d.set_index('symbol').loc['TSTSALE','net_flow_proxy']==pytest.approx(-28.00)
    assert d.loc[~d.included,'proxy_weight'].isna().all()
    assert d.market_value_eur.isna().all()
    assert dict(zip(s.Indicateur,s.Valeur))['Private Markets PDF (EUR, agrégé)']==130

def test_no_rebase_or_monetary_risk():
    tx=fixture(); nw=NetWorth(500,cash_value=20)
    a=build_analytics(tx,nw)
    assert a.positions_estimated.estimated_current_value.isna().all()
    assert build_lookthrough(tx,nw).company_exposure.amount.sum()==100
    risk=build_risk(tx,nw,None)
    assert risk.stress_tests['Impact €'].isna().all()
    assert pd.isna(risk.summary.set_index('Indicateur').loc['VaR 95% mensuelle','Valeur'])

def test_unknown_cash_not_assumed_zero():
    tx=fixture(); nw=NetWorth(500)
    a=build_analytics(tx,nw); _,s=exposure_integrity(audit_exposure_scope(tx,reconstruct_holdings(tx),a.positions_estimated),nw)
    assert pd.isna(dict(zip(s.Indicateur,s.Valeur))['Patrimoine investi agrégé (EUR)'])
