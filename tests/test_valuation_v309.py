import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from portfolio_intelligence.holdings.engine import reconstruct_holdings
from portfolio_intelligence.valuation_v309 import (
    create_mapping_template, read_mapping, fetch_prices, add_valuation_sheets,
)


def holdings():
    return reconstruct_holdings(pd.DataFrame([
        {'type': 'BUY', 'symbol': 'ABC', 'shares': 2, 'name': 'ABC', 'asset_class': 'STOCK'},
        {'type': 'BUY', 'symbol': 'XYZ', 'shares': 1, 'name': 'XYZ', 'asset_class': 'STOCK'},
    ]))


def test_mapping_blank_by_default(tmp_path):
    path = create_mapping_template(holdings(), tmp_path / 'map.csv')
    assert read_mapping(path, holdings()).provider_symbol.eq('').all()


def test_eur_quote_and_unmapped(tmp_path):
    path = tmp_path / 'map.csv'
    pd.DataFrame([{'symbol': 'ABC', 'provider_symbol': 'ABC.PA'},
                  {'symbol': 'XYZ', 'provider_symbol': ''}]).to_csv(path, index=False)
    snapshot, journal = fetch_prices(holdings(), path, fetcher=lambda _: (12.5, 'EUR', '2026-11-10'))
    assert len(snapshot) == 1
    assert snapshot.iloc[0].market_price_eur == 12.5
    assert 'NON_MAPPE' in set(journal.status)


def test_currency_conversion_and_pru(tmp_path):
    path = tmp_path / 'map.csv'
    pd.DataFrame([{'symbol': 'ABC', 'provider_symbol': 'ABC'}]).to_csv(path, index=False)
    manual = tmp_path / 'manual.csv'
    pd.DataFrame([{'symbol': 'ABC', 'market_price_eur': 8, 'cost_basis_per_unit_eur': 7,
                   'as_of': '2026-11-10'}]).to_csv(manual, index=False)
    def fetcher(symbol):
        return (0.9, 'EUR', '2026-11-10') if symbol == 'USDEUR=X' else (10, 'USD', '2026-11-10')
    snap, log = fetch_prices(holdings(), path, manual, fetcher)
    assert snap.iloc[0].market_price_eur == 9
    assert snap.iloc[0].cost_basis_per_unit_eur == 7
    assert log.iloc[0].status == 'OK'


def test_fx_mismatch_is_failure(tmp_path):
    path = tmp_path / 'map.csv'
    pd.DataFrame([{'symbol': 'ABC', 'provider_symbol': 'ABC'}]).to_csv(path, index=False)
    def fetcher(symbol):
        return (0.9, 'EUR', '2026-11-09') if symbol == 'USDEUR=X' else (10, 'USD', '2026-11-10')
    snap, log = fetch_prices(holdings(), path, fetcher=fetcher)
    assert snap.empty
    assert log.iloc[0].status == 'ECHEC'


def test_excel_sheets(tmp_path):
    path = tmp_path / 'report.xlsx'
    wb = Workbook()
    wb.save(path)
    add_valuation_sheets(path, pd.DataFrame([{'symbol': 'ABC', 'market_value_eur': 25.0}]),
                         pd.DataFrame([{'controle': 'Positions avec cours EUR', 'montant': 1}]),
                         pd.DataFrame([{'symbol': 'ABC', 'status': 'OK'}]))
    book = load_workbook(path)
    assert book['Valorisation positions']['B2'].value == 25
    assert book['Journal cours API']['B2'].value == 'OK'


def test_unknown_mapping_rejected(tmp_path):
    path = tmp_path / 'map.csv'
    pd.DataFrame([{'symbol': 'UNKNOWN', 'provider_symbol': 'ABC'}]).to_csv(path, index=False)
    with pytest.raises(ValueError, match='inconnues'):
        read_mapping(path, holdings())
