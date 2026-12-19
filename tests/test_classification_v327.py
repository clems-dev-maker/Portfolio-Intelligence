import pandas as pd
import pytest
from portfolio_intelligence.instrument_classification import classify_instrument
from portfolio_intelligence.lookthrough import build_lookthrough
from portfolio_intelligence.reports.pdf import _display_cell
from portfolio_intelligence.imports.net_worth_pdf import NetWorth

@pytest.mark.parametrize('symbol,expected', [('QZCASE000716','ETF_ACTIONS'),('QZCASE000120','FONDS_OBLIGATAIRE'),('QZCASE000872','ETC_MATIERE_PREMIERE'),('XX','INCONNU')])
def test_classification(symbol,expected):
    assert classify_instrument(symbol,'Test','FUND')[0] == expected

def test_overlap_and_coverage():
    tx = pd.DataFrame({'name':['Fixture Index USD (Acc)','Fixture Global Quality USD (Acc)','Fixture Energy Sector USD (Acc)','Water Infrastructure (Acc)','Physical Gold USD (Acc)','Test Alder','Test Unmapped'], 'symbol':['QZCASE000716','QZCASE000237','QZCASE000450','QZCASE000989','QZCASE000872','TSTAL','TSTUN'], 'shares':[1]*7,'asset_class':['FUND']*5+['STOCK']*2,'type':['BUY']*7,'amount':[-100]*7})
    lt=build_lookthrough(tx,NetWorth(700))
    h=lt.hidden_concentration.set_index('Société')
    assert h.loc['Test Alder','source_count']==3
    assert h.loc['Test Alder','weight']==pytest.approx(h.loc['Test Alder','amount']/700)
    assert 'Test Birch' not in h.index
    assert not any(x.startswith('Autres') for x in h.index)
    assert lt.company_exposure.amount.sum()==pytest.approx(700)
    c=lt.coverage.set_index('Indicateur').Valeur
    assert c['Couverture modèle sociétés / proxy ETF actions']=='50.00%'
    assert c['ETF actions secteur uniquement']==1
    assert c['ETF actions sans modèle']==1

def test_stress_format():
    assert _display_cell('Impact %',-.36168)=='-36.17%'

def test_empty_coverage():
    lt=build_lookthrough(pd.DataFrame({'name':[],'asset_class':[],'type':[],'amount':[]}),NetWorth(0))
    assert lt.coverage.set_index('Indicateur').Valeur['Couverture modèle sociétés / proxy ETF actions']=='N/D'
