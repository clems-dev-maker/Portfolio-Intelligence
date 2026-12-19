from types import SimpleNamespace
import pandas as pd
from openpyxl import Workbook, load_workbook
from portfolio_intelligence.valuation_v310 import build_coverage_audit, export_coverage_audit


def positions(prices):
    return pd.DataFrame({'symbol': ['A', 'B'], 'quantity_reconstructed': [2, 3],
                         'market_price_eur': prices})


def audit_map(frame):
    return frame.set_index('controle')


def test_partial_does_not_claim_reconciliation():
    a = audit_map(build_coverage_audit(positions([10, None]), SimpleNamespace(total_value=100, cash_value=5),
                                       pd.DataFrame({'status': ['OK', 'NON_MAPPE']})))
    assert a.loc['COUVERTURE_NOMBRE_PCT', 'valeur'] == 50
    assert a.loc['VALORISATION_PARTIELLE_EUR', 'valeur'] == 20
    assert pd.isna(a.loc['RESIDUEL_PDF_EUR', 'valeur'])
    assert a.loc['COURS_NON_MAPPES', 'valeur'] == 1


def test_complete_residual_is_only_a_diagnostic():
    a = audit_map(build_coverage_audit(positions([10, 20]), SimpleNamespace(total_value=100, cash_value=5)))
    assert a.loc['COUVERTURE_NOMBRE_PCT', 'valeur'] == 100
    assert a.loc['RESIDUEL_PDF_EUR', 'valeur'] == 15
    assert a.loc['RESIDUEL_PDF_EUR', 'statut'] == 'A_VERIFIER'


def test_empty_does_not_imply_complete():
    a = audit_map(build_coverage_audit(positions([None, None]).iloc[0:0], SimpleNamespace(total_value=0, cash_value=0)))
    assert pd.isna(a.loc['COUVERTURE_NOMBRE_PCT', 'valeur'])
    assert pd.isna(a.loc['RESIDUEL_PDF_EUR', 'valeur'])


def test_csv_excel(tmp_path):
    path = tmp_path / 'test.xlsx'
    Workbook().save(path)
    export_coverage_audit(positions([10, None]), SimpleNamespace(total_value=100, cash_value=5),
                          pd.DataFrame(), tmp_path, path)
    assert (tmp_path / 'couverture_cours_v310.csv').exists()
    assert 'Couverture cours v310' in load_workbook(path).sheetnames
