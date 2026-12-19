from pathlib import Path
import pytest
from portfolio_intelligence.release import generate_demo
from portfolio_intelligence.demo import demo_mode, report_paths, LABEL
from portfolio_intelligence.imports.trade_republic import load_transactions
from portfolio_intelligence.imports.net_worth_pdf import load_net_worth
from portfolio_intelligence.analytics import build_analytics
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.private_markets import load_observations
from portfolio_intelligence.credit_risk import load
from portfolio_intelligence.cli import main
from openpyxl import load_workbook

def test_enriched(tmp_path):
    tx,pdf=generate_demo(tmp_path,enriched=True)
    t,n=load_transactions(tx),load_net_worth(pdf)
    assert demo_mode(t,n) and len(t)==9 and n.total_value==2200
    assert n.account_value+n.cash_value+n.non_listed_value+n.bonds_value+n.crypto_value==n.total_value
    assert len(build_analytics(t,n).positions_estimated)==7
    lt=build_lookthrough(t,n)
    assert 'Demo Alpha' in lt.hidden_concentration['Société'].values
    assert len(load_observations(tmp_path/'demo_private_markets.csv'))==1
    assert len(load(tmp_path/'demo_credit_risk.csv'))==1

def test_mixed(tmp_path):
    tx,pdf=generate_demo(tmp_path,enriched=True)
    t,n=load_transactions(tx),load_net_worth(pdf)
    t.loc[0,'symbol']='REAL'
    with pytest.raises(ValueError): demo_mode(t,n)

def test_demo_reports(tmp_path,monkeypatch):
    tx,pdf=generate_demo(tmp_path/'demo',enriched=True)
    monkeypatch.chdir(tmp_path)
    assert main(['analyze','--transactions',str(tx),'--net-worth',str(pdf)])==0
    x,p=report_paths(True,tmp_path)
    assert x.exists() and p.exists()
    wb=load_workbook(x)
    assert wb['DEMONSTRATION']['A1'].value==LABEL
    from portfolio_intelligence.imports.net_worth_pdf import _extract_text
    assert LABEL in _extract_text(p)
    assert not (tmp_path/'data/exports/rapport_portefeuille.xlsx').exists()
