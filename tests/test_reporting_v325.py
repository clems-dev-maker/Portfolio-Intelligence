import pandas as pd
import pytest
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.risk.engine import build_risk
from portfolio_intelligence.montecarlo import run_monte_carlo
from test_montecarlo import NetWorth, Metrics

def transactions():
    return pd.DataFrame({'date': pd.to_datetime(['2025-01-01']*3), 'type':['BUY','SELL','BUY'], 'asset_class':['FUND','FUND','STOCK'], 'name':['Fixture Leverage 2x','Fixture Leverage 2x','Other'], 'amount':[-159,86.65,-2636.16]})

def test_partial_sale_leverage_denominators():
    lt = build_lookthrough(transactions(), NetWorth())
    values = lt.coverage.set_index('Indicateur')['Valeur']
    assert values['Base proxy positif (EUR)'] == pytest.approx(2708.51)
    assert values['Base notionnelle avec levier (EUR)'] == pytest.approx(2780.86)
    assert values['Surcroît notionnel (EUR)'] == pytest.approx(72.35)
    assert lt.company_exposure.weight.sum() == pytest.approx(1)

def test_historical_risk_not_invented():
    values = build_risk(transactions(), NetWorth(), Metrics()).summary.set_index('Indicateur')['Valeur']
    assert pd.isna(values['Sharpe historique'])
    assert pd.isna(values['Drawdown historique'])
    assert pd.notna(values['Sharpe hypothétique'])
    assert pd.notna(values['Drawdown heuristique (1,75 × volatilité)'])

def test_mc_conditional_and_horizon():
    result = run_monte_carlo(transactions(), NetWorth(), Metrics(), years=7, simulations=20)
    assert list(result.percentiles.horizon_years) == [5,7]
    assert 'conditionnel' in result.scenarios.iloc[0]['Valeur']
    assert pd.isna(result.summary.set_index('Indicateur').loc['Valeur médiane à 30 ans','Valeur'])

def test_mc_invalid_inputs():
    with pytest.raises(ValueError):
        run_monte_carlo(transactions(), NetWorth(), Metrics(), simulations=0)
