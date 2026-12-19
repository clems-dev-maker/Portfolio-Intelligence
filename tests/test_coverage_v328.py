import pytest
import pandas as pd
from portfolio_intelligence.instrument_classification import coverage_metadata, enrich_coverage, coverage_rows, MANDATES

@pytest.mark.parametrize('symbol', list(__import__("conftest").CATALOG["MANDATES"]))
def test_mandate_only(symbol):
    label, name = MANDATES[symbol]
    assert coverage_metadata(symbol, name, 'ETF_ACTIONS', 'UNMAPPED_IDENTITY') == ('MANDAT_SEUL', label, 'LOCAL_NON_CERTIFIE')
    assert coverage_metadata(symbol, 'wrong name', 'ETF_ACTIONS', 'UNMAPPED_IDENTITY')[0] == 'A_VERIFIER'

@pytest.mark.parametrize('kind', ['FONDS_OBLIGATAIRE','ETC_MATIERE_PREMIERE','FONDS_PRIVE'])
def test_outside(kind):
    assert coverage_metadata('', '', kind, 'UNMAPPED_IDENTITY')[0] == 'NON_APPLICABLE_ACTIONS'

def test_coverage_denominator():
    audit = pd.DataFrame([['QZCASE000989','Water Infrastructure','ETF_ACTIONS','UNMAPPED_IDENTITY',50],['X','X','ETF_ACTIONS','ISIN_LOCAL',150],['Y','Y','FONDS_OBLIGATAIRE','UNMAPPED_IDENTITY',800]], columns=['symbol','name','instrument_type','status','proxy_eur'])
    result = dict(coverage_rows(audit))
    assert result['Couverture modèle sociétés / proxy ETF actions'] == '75.00%'
    assert result['ETF actions mandat seul (sans composition)'] == 1
    assert result['Instruments hors périmètre actions'] == 1
    assert enrich_coverage(audit).proxy_eur.sum() == 1000
