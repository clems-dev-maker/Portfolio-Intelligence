import pandas as pd

from portfolio_intelligence.montecarlo import run_monte_carlo


class NetWorth:
    total_value = 10000.0


class Metrics:
    portfolio_value = 10000.0
    invested_estimate = 8000.0
    pnl_estimate = 2000.0
    pnl_percent = 25.0
    transaction_count = 1
    position_count_estimate = 1
    first_date = "2025-01-01"
    last_date = "2026-01-01"
    fees = 0.0
    dividends = 0.0
    interests = 0.0


def test_monte_carlo_outputs():
    tx = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01"]),
        "type": ["BUY"],
        "asset_class": ["FUND"],
        "name": ["Fixture Index"],
        "amount": [-8000.0],
    })
    result = run_monte_carlo(tx, NetWorth(), Metrics(), years=10, simulations=100, seed=1)
    assert not result.summary.empty
    assert not result.percentiles.empty
    assert not result.objective_probabilities.empty
