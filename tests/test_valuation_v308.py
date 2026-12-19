import pandas as pd
import pytest
from portfolio_intelligence.holdings.engine import reconstruct_holdings
from portfolio_intelligence.imports.net_worth_pdf import NetWorthSummary
from portfolio_intelligence.valuation_v308 import create_price_template, read_price_csv, write_valuation_v308


def sample():
    tx = pd.DataFrame([{'type': 'BUY', 'symbol': 'ABC', 'shares': 2, 'name': 'ABC', 'asset_class': 'STOCK'}])
    return reconstruct_holdings(tx), NetWorthSummary(total_value=125, cash_value=5)


def test_template_no_invented_prices(tmp_path):
    holdings, _ = sample()
    path = create_price_template(holdings, tmp_path / 'modele.csv')
    frame = pd.read_csv(path)
    assert frame.symbol.tolist() == ['ABC']
    assert frame.market_price_eur.isna().all()
    assert read_price_csv(path, holdings).empty


def test_import_and_reconcile(tmp_path):
    holdings, net_worth = sample()
    path = tmp_path / 'cours.csv'
    pd.DataFrame([{'symbol': 'ABC', 'market_price_eur': 60, 'cost_basis_per_unit_eur': 40, 'as_of': '2026-11-10'}]).to_csv(path, index=False)
    detail, summary = write_valuation_v308(holdings, net_worth, path, tmp_path)
    assert detail.iloc[0].market_value_eur == 120
    assert detail.iloc[0].unrealized_pnl_eur == 40
    assert summary.iloc[-1].montant == 0
    assert (tmp_path / 'synthese_valorisation_v308.csv').exists()


def test_partial_remains_unverifiable(tmp_path):
    holdings, nw = sample()
    detail, summary = write_valuation_v308(holdings, nw, None, tmp_path)
    assert detail.iloc[0].status == 'PRIX_MANQUANT'
    assert pd.isna(summary.iloc[-1].montant)

@pytest.mark.parametrize('row, message', [
    ({'symbol': 'XYZ', 'market_price_eur': 20, 'cost_basis_per_unit_eur': 10, 'as_of': '2026-11-10'}, 'inconnus'),
    ({'symbol': 'ABC', 'market_price_eur': 'abc', 'cost_basis_per_unit_eur': 10, 'as_of': '2026-11-10'}, 'non numérique'),
    ({'symbol': 'ABC', 'market_price_eur': 20, 'cost_basis_per_unit_eur': 10, 'as_of': ''}, 'date'),
    ({'symbol': 'ABC', 'market_price_eur': -20, 'cost_basis_per_unit_eur': 10, 'as_of': '2026-11-10'}, 'négative'),
])
def test_invalid_import(tmp_path, row, message):
    holdings, nw = sample()
    path = tmp_path / 'bad.csv'
    pd.DataFrame([row]).to_csv(path, index=False)
    with pytest.raises(ValueError, match=message):
        write_valuation_v308(holdings, nw, path, tmp_path)
