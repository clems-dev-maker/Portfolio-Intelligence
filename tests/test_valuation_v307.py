import pandas as pd
import pytest
from portfolio_intelligence.holdings.engine import reconstruct_holdings
from portfolio_intelligence.imports.net_worth_pdf import NetWorthSummary
from portfolio_intelligence.valuation_v307 import value_positions


def sample():
    tx = pd.DataFrame([{'type': 'BUY', 'symbol': 'ABC', 'shares': 2, 'name': 'ABC', 'asset_class': 'STOCK'}])
    return reconstruct_holdings(tx), NetWorthSummary(total_value=125, cash_value=5)


def test_complete_valuation():
    h, nw = sample()
    snap = pd.DataFrame([{'symbol': 'ABC', 'market_price_eur': 60, 'cost_basis_per_unit_eur': 40, 'as_of': '2026-11-10'}])
    detail, summary = value_positions(h, snap, nw)
    assert detail.iloc[0].unrealized_pnl_eur == 40
    assert summary.iloc[-1].montant == 0


def test_missing_prices_not_inferred():
    h, nw = sample()
    detail, summary = value_positions(h, None, nw)
    assert detail.iloc[0].status == 'PRIX_MANQUANT'
    assert pd.isna(summary.iloc[-1].montant)


def test_duplicates_rejected():
    h, nw = sample()
    snap = pd.DataFrame([{'symbol': 'ABC', 'market_price_eur': 60, 'cost_basis_per_unit_eur': 40, 'as_of': '2026-11-10'}]*2)
    with pytest.raises(ValueError, match='doublons'):
        value_positions(h, snap, nw)


def test_mixed_dates_rejected():
    h, nw = sample()
    snap = pd.DataFrame([{'symbol': 'ABC', 'market_price_eur': 60, 'cost_basis_per_unit_eur': 40, 'as_of': '2026-11-10'}, {'symbol': 'XYZ', 'market_price_eur': 1, 'cost_basis_per_unit_eur': 1, 'as_of': '2026-11-09'}])
    with pytest.raises(ValueError, match='Dates'):
        value_positions(h, snap, nw)
