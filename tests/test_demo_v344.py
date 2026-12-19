from types import SimpleNamespace
import pandas as pd
import pytest
from portfolio_intelligence.demo import (MARKER, demo_mode, observation_mode, export_destination, report_paths, pdf_status)
from portfolio_intelligence.release import generate_demo
from portfolio_intelligence.imports.trade_republic import load_transactions
from portfolio_intelligence.imports.net_worth_pdf import load_net_worth
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.official_etf import build_official_audit
from portfolio_intelligence.documentary import smart_beta_queue
from portfolio_intelligence.evidence_registry import evidence_registry
from portfolio_intelligence.audit_v306 import build_valuation_bridge
from portfolio_intelligence.analytics import build_analytics

@pytest.mark.parametrize('symbols,marker', [(['DEMO_A','REAL'],MARKER),(['REAL'],MARKER),(['DEMO_A'],'')])
def test_mixed_inputs(symbols,marker):
    with pytest.raises(ValueError): demo_mode(pd.DataFrame({'symbol':symbols}),SimpleNamespace(raw_text_excerpt=marker))

def test_observations():
    assert observation_mode([{'isin':'DEMOBOND0001'}])
    assert not observation_mode([{'isin':'FR0000000000'}])
    with pytest.raises(ValueError): observation_mode([{'isin':'DEMOBOND0001'},{'isin':'FR0000000000'}])

@pytest.mark.parametrize('demo,relative', [(True,'data/exports/demo_test.csv'),(True,'data/demo_exports/test.csv'),(False,'data/demo_exports/test.csv'),(False,'demo_test.csv')])
def test_export_rejected(tmp_path,demo,relative):
    with pytest.raises(ValueError): export_destination(tmp_path/relative,demo,tmp_path)

def test_export_allowed(tmp_path):
    x,p=report_paths(True,tmp_path)
    assert x.parent==p.parent==tmp_path/'data/demo_exports'
    assert export_destination(tmp_path/'data/exports/test.csv',False,tmp_path).name=='test.csv'

def test_symlink(tmp_path):
    (tmp_path/'data').mkdir(); (tmp_path/'outside').mkdir()
    try: (tmp_path/'data/demo_exports').symlink_to(tmp_path/'outside',target_is_directory=True)
    except OSError: pytest.skip('Symlink unavailable')
    with pytest.raises(ValueError): report_paths(True,tmp_path)

def test_demo_documentary_and_status(tmp_path):
    tx,pdf=generate_demo(tmp_path,enriched=True)
    t,n=load_transactions(tx),load_net_worth(pdf)
    # Malformed evidence must not be read for synthetic instruments.
    (tmp_path/'etf_official_registry.csv').write_text('invalid')
    a=build_official_audit(build_lookthrough(t,n).mapping_audit,tmp_path)
    assert list(a.symbol)==['DEMO_ETF']
    assert a.iloc[0].documentary_readiness=='FICTIF_NON_APPLICABLE'
    assert smart_beta_queue(a).empty
    assert evidence_registry(a).iloc[0].priority=='NON_APPLICABLE'
    assert pdf_status(n)=='FICTIF'
    assert 'OFFICIEL' not in build_valuation_bridge(n,build_analytics(t,n)).to_string()
