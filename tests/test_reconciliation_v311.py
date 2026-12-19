from types import SimpleNamespace
import pandas as pd
from openpyxl import Workbook, load_workbook
from portfolio_intelligence.reconciliation_v311 import build_position_bridge, export_position_bridge
from portfolio_intelligence.reconciliation import reconcile


def test_partial_no_residual():
    detail = pd.DataFrame({'symbol':['A','B'], 'quantity_reconstructed':[2,3], 'market_price_eur':[10,None], 'note':['','Opération sur titres/transfert']})
    pos, checks = build_position_bridge(detail, SimpleNamespace(total_value=100, cash_value=5))
    c = checks.set_index('code')
    assert c.loc['POSITIONS_AVEC_COURS','observed'] == 1
    assert c.loc['RESIDUEL_PDF_MOINS_POSITIONS_ET_CASH','status'] == 'NON_VERIFIABLE'
    assert pos.loc[1,'quantity_review_status'] == 'A_VERIFIER'


def test_complete_residual_not_pnl():
    detail = pd.DataFrame({'symbol':['A','B'], 'quantity_reconstructed':[2,3], 'market_price_eur':[10,20]})
    _, checks = build_position_bridge(detail, SimpleNamespace(total_value=100, cash_value=5))
    c = checks.set_index('code')
    assert c.loc['RESIDUEL_PDF_MOINS_POSITIONS_ET_CASH','observed'] == 15
    assert c.loc['RESIDUEL_PDF_MOINS_POSITIONS_ET_CASH','status'] == 'A_VERIFIER'


def test_missing_monthly_market_value_not_discrepancy():
    tx = pd.DataFrame({'date':['2025-01-01']})
    metrics = SimpleNamespace(portfolio_value=100, invested_estimate=80, pnl_estimate=20, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'weight':[1.0]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value':[float('nan')]}))
    checks = reconcile(tx, SimpleNamespace(total_value=100), metrics, analytics, performance).checks.set_index('code')
    assert checks.loc['MONTHLY_END_VALUE','status'] == 'NON_VERIFIABLE'
    assert pd.isna(checks.loc['MONTHLY_END_VALUE','observed'])


def test_bridge_exports(tmp_path):
    detail = pd.DataFrame({'symbol':['A'], 'quantity_reconstructed':[2], 'market_price_eur':[10]})
    workbook = tmp_path/'report.xlsx'
    Workbook().save(workbook)
    export_position_bridge(detail, SimpleNamespace(total_value=25, cash_value=5), tmp_path, workbook)
    assert (tmp_path/'rapprochement_positions_v311.csv').exists()
    assert (tmp_path/'synthese_rapprochement_v311.csv').exists()
    assert {'Rapprochement v311', 'Positions audit v311'} <= set(load_workbook(workbook).sheetnames)
