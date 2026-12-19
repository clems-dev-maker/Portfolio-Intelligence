import pandas as pd
import pytest
from portfolio_intelligence.lookthrough import build_lookthrough, resolve_etf, ETF_HOLDINGS
from portfolio_intelligence.reports.pdf import _display_cell
from portfolio_intelligence.reporting_precision import mc_display
from portfolio_intelligence.imports.net_worth_pdf import NetWorth

@pytest.mark.parametrize('name,symbol,status', [('Fixture Energy Sector USD (Acc)','QZCASE000450','SECTOR_ONLY_LOCAL'),('Fixture Global Quality USD (Acc)','QZCASE000237','ISIN_LOCAL'),('Fixture Global USD (Acc)','QZCASE000450','IDENTITY_CONFLICT'),('Fixture Global USD (Acc)','XX0000000000','UNMAPPED_IDENTITY'),('Fixture Global Momentum','', 'UNMAPPED_NAME')])
def test_identity(name,symbol,status):
    assert resolve_etf(name,symbol)[1] == status

def test_energy_no_false_constituents_and_conservation():
    tx=pd.DataFrame({'name':['Fixture Energy Sector USD (Acc)','Water Infrastructure (Acc)'],'symbol':['QZCASE000450','QZCASE000989'],'shares':[1,1],'asset_class':['FUND','FUND'],'type':['BUY','BUY'],'amount':[-100,-50]})
    result=build_lookthrough(tx,NetWorth(200))
    assert set(result.company_exposure['Société']) == {'Composition énergie inconnue','Non ventilé : Water Infrastructure (Acc)'}
    assert result.company_exposure.amount.sum()==150
    assert result.company_exposure.weight.sum()==pytest.approx(1)
    assert len(result.mapping_audit)==2

def test_invalid_sector(monkeypatch):
    monkeypatch.setitem(ETF_HOLDINGS,'fixture sector', [dict(weight=1,sector='Technologie')])
    assert resolve_etf('Fixture Energy Sector','QZCASE000450')==(None,'INVALID_MODEL')

def test_precision():
    assert _display_cell('weight',.084)=='8.40%'
    assert _display_cell('Probabilité',.9994)=='99.94%'
    assert _display_cell('quantity_reconstructed',.104320)=='0.10432'
    frame=pd.DataFrame({'Indicateur':['Horizon années','Volatilité annualisée estimée'],'Valeur':[30,.2305]})
    assert list(mc_display(frame).Valeur)==['30','23.05%']
