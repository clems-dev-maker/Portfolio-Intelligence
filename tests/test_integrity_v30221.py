import pandas as pd
import pytest
from portfolio_intelligence.analytics import build_analytics
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.imports.net_worth_pdf import NetWorth
from portfolio_intelligence.reports.pdf import _table_from_df
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm


def sample():
    return pd.DataFrame(dict(symbol=['A','A','B',''],name=['Closed','Closed','Test Elm','Cash'],asset_class=['STOCK','STOCK','STOCK','CASH'],type=['BUY','SELL','BUY','DEPOSIT'],shares=[1,-1,1,None],amount=[-100,50,-100,200],date=pd.to_datetime(['2026-01-01']*4)))


def test_closed_loss_excluded_and_cash_not_rebased():
    a=build_analytics(sample(),NetWorth(150,cash_value=50))
    assert a.positions_estimated.name.tolist()==['Test Elm']
    assert a.positions_estimated.estimated_current_value.isna().all()
    assert a.monthly_evolution.estimated_value.isna().all()
    assert a.monthly_evolution.net_flow.sum()==200


def test_lookthrough_excludes_cash():
    a=build_lookthrough(sample(),NetWorth(150,cash_value=50))
    assert a.company_exposure.amount.sum()==pytest.approx(100)


def test_pdf_table_width():
    t=_table_from_df(pd.DataFrame({'long column name':['x'*200], 'second':['A & B < C']}))
    assert t.wrap(A4[0],1000)[0] <= A4[0]-2.8*cm
