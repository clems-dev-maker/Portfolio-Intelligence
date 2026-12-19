from types import SimpleNamespace
import pandas as pd
from portfolio_intelligence.imports.net_worth_pdf import NetWorthSummary
from portfolio_intelligence.reconciliation import reconcile


def test_gap_is_visible_but_not_claimed_reconciled():
    pdf = NetWorthSummary(3477.41, 2958, 66.26, '', 234.61, 97.10, 121.44)
    metrics = SimpleNamespace(portfolio_value=3477.41, invested_estimate=2611.50,
                              pnl_estimate=865.91, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'amount': [1596.69, 1146.57, 190.38, 50.0], 'weight': [0.535, 0.384, 0.064, 0.017]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value': [3477.41]}))
    checks = reconcile(pd.DataFrame({'type': ['BUY']}), pdf, metrics, analytics, performance).checks.set_index('code')
    assert checks.loc['ALLOCATION_UNEXPLAINED_GAP', 'observed'] == 493.77
    assert checks.loc['ALLOCATION_UNEXPLAINED_GAP', 'status'] == 'NON_VERIFIABLE'
    assert checks.loc['UNREALIZED_PNL_BY_POSITION', 'status'] == 'NON_VERIFIABLE'
