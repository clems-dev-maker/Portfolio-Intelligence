from datetime import date
import pandas as pd
import pytest
from portfolio_intelligence.official_etf import build_official_audit, factor_summary, create_templates, HOLDINGS, REGISTRY, FACTORS

@pytest.fixture
def audit():
    return pd.DataFrame([[s,t,'ETF_ACTIONS','ISIN_LOCAL','SOCIETES_MODELISEES',100] for s,(_,t) in FACTORS.items()],columns=['symbol','name','instrument_type','status','coverage_status','proxy_eur'])

def test_factors(audit,tmp_path):
    result=build_official_audit(audit,tmp_path)
    assert dict(zip(factor_summary(result).factor,factor_summary(result).proxy_pct)) == {'Growth':20,'Momentum':20,'Quality':20,'Value':20,'Low Volatility':20}
    assert set(result.certification)=={'NON_CERTIFIEE'}

def test_conflict(audit,tmp_path):
    audit.loc[0,'name']='wrong'
    assert build_official_audit(audit,tmp_path).iloc[0].factor=='À vérifier'

@pytest.mark.parametrize('weights,ids,day,expected', [([60,40],['A','B'],'2026-11-01','CONTROLE_STRUCTURE_OK'),([60,20],['A','B'],'2026-11-01','PARTIELLE'),([60,50],['A','B'],'2026-11-01','A_VERIFIER'),([60,40],['A','A'],'2026-11-01','A_VERIFIER'),([60,40],['A','B'],'2025-11-01','A_VERIFIER'),([110,-10],['A','B'],'2026-11-01','A_VERIFIER')])
def test_holdings(audit,tmp_path,weights,ids,day,expected):
    pd.DataFrame([[audit.symbol[0],i,w,day,'https://example.org'] for i,w in zip(ids,weights)],columns=HOLDINGS).to_csv(tmp_path/'etf_official_holdings.csv',index=False)
    r=build_official_audit(audit,tmp_path,date(2026,11,27)).iloc[0]
    assert r.composition_status==expected
    assert r.certification=='NON_CERTIFIEE'

def test_templates(tmp_path):
    create_templates(tmp_path)
    p=tmp_path/'etf_official_registry.csv'; p.write_text('keep')
    create_templates(tmp_path); assert p.read_text()=='keep'

def test_registry(audit,tmp_path):
    pd.DataFrame([[audit.symbol[0],'Issuer','Index','https://example.org','2026-11-01','oui','oui']],columns=REGISTRY).to_csv(tmp_path/'etf_official_registry.csv',index=False)
    r=build_official_audit(audit,tmp_path,date(2026,11,27)).iloc[0]
    assert r.identity_status==r.mandate_status=='REVUE_MANUELLE'
    assert r.certification=='NON_CERTIFIEE'
