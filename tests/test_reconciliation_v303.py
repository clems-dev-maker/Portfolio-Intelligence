from types import SimpleNamespace
import pandas as pd
from portfolio_intelligence.imports.net_worth_pdf import NetWorthSummary
from portfolio_intelligence.reconciliation import reconcile


def test_official_components_balance_without_double_counting():
    pdf = NetWorthSummary(3477.41, 2958.00, 66.26, '', 234.61, 97.10, 121.44)
    metrics = SimpleNamespace(portfolio_value=3477.41, invested_estimate=3000,
                              pnl_estimate=477.41, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'weight': [1.0]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value': [3477.41]}))
    result = reconcile(pd.DataFrame({'type': ['BUY']}), pdf, metrics, analytics, performance)
    checks = result.checks.set_index('code')
    assert checks.loc['PDF_COMPONENTS_TOTAL', 'status'] == 'OK'
    assert checks.loc['TITRES_HORS_CASH', 'observed'] == 3411.15
    assert checks.loc['CASH_PDF', 'observed'] == 66.26


def test_missing_pdf_sections_not_assumed_zero():
    pdf = NetWorthSummary(100, 90, 10)
    metrics = SimpleNamespace(portfolio_value=100, invested_estimate=90,
                              pnl_estimate=10, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'weight': [1.0]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value': [100]}))
    result = reconcile(pd.DataFrame({'type': ['BUY']}), pdf, metrics, analytics, performance)
    assert result.checks.set_index('code').loc['PDF_COMPONENTS_TOTAL', 'status'] == 'NON_VERIFIABLE'
