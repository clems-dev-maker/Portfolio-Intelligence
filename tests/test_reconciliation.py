from types import SimpleNamespace
import pandas as pd
from portfolio_intelligence.reconciliation import reconcile


def test_reconciliation_detects_inconsistent_pnl():
    tx = pd.DataFrame({'date':['2025-01-01']})
    metrics = SimpleNamespace(portfolio_value=120, invested_estimate=100, pnl_estimate=15, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'weight':[0.6,0.4]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value':[120]}))
    result = reconcile(tx, SimpleNamespace(total_value=120), metrics, analytics, performance)
    assert result.checks.set_index('code').loc['PNL_IDENTITY','status'] == 'ECART'
    assert result.checks.set_index('code').loc['HISTORICAL_RETURNS','status'] == 'NON_VERIFIABLE'


def test_reconciliation_consistent_aggregates():
    tx = pd.DataFrame({'date':['2025-01-01']})
    metrics = SimpleNamespace(portfolio_value=120, invested_estimate=100, pnl_estimate=20, transaction_count=1)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'weight':[0.6,0.4]}))
    performance = SimpleNamespace(monthly_returns=pd.DataFrame({'estimated_value':[120]}))
    result = reconcile(tx, SimpleNamespace(total_value=120), metrics, analytics, performance)
    assert not result.checks.status.eq('ECART').any()
