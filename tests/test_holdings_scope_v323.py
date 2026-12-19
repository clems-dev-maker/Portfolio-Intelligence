import pandas as pd
from portfolio_intelligence.holdings import reconstruct_holdings
from portfolio_intelligence.analytics import estimated_position_exposures
from portfolio_intelligence.holdings.reconciliation import audit_exposure_scope, scope_summary, export_scope


def test_scope_reasons(tmp_path):
    tx = pd.DataFrame([
        ('A','BUY',2,-100),('A','SELL',-1,120),
        ('B','BUY',1,0),('B','PRIVATE_MARKET_BUY',0,-50),
        ('C','FREE_RECEIPT',1,0),('D','BUY',1,-25),
        ('E','BUY',1,-10),('E','SELL',-1,5),
    ],columns=['symbol','type','shares','amount'])
    tx['name']=tx.symbol; tx['asset_class']='STOCK'
    audit=audit_exposure_scope(tx,reconstruct_holdings(tx),estimated_position_exposures(tx))
    assert dict(zip(audit.symbol,audit.reason)) == {'A':'NON_POSITIVE_NET_FLOW','B':'PRIVATE_MARKET_FLOW_OUTSIDE_PROXY','C':'NO_MONETARY_BUY_SELL','D':'INCLUDED_FLOW_PROXY'}
    assert scope_summary(audit).Nombre.tolist()==[4,1,3,0]
    assert export_scope(audit,tmp_path).exists()


def test_empty_scope():
    tx=pd.DataFrame(columns=['symbol','type','shares','amount','name','asset_class'])
    audit=audit_exposure_scope(tx,reconstruct_holdings(tx),estimated_position_exposures(tx))
    assert scope_summary(audit).Nombre.tolist()==[0,0,0,0]
