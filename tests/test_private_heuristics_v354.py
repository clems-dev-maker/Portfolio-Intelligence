"""Independent tests of local migration, fallback and confidentiality."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import pandas as pd
import pytest
from portfolio_intelligence import private_heuristics as ph
from portfolio_intelligence.analytics import build_analytics
from portfolio_intelligence.risk.engine import build_risk
from portfolio_intelligence.imports.net_worth_pdf import NetWorth
from portfolio_intelligence.lookthrough import resolve_etf, _direct_meta
from portfolio_intelligence.privacy_guard import allowed, audit_archive
from conftest import FIXTURE_HEURISTICS


def test_configuration_validation():
    assert ph.validate(deepcopy(FIXTURE_HEURISTICS))
    for key, bad in [('VOL_RULES', [[['test'], -1]]), ('EXPECTED_RETURN_RULES', [[['test'], float('nan')]]),
                     ('SECTOR_RULES', [[[], 'test']]), ('ISSUER_DOMAINS', {'issuer': []}),
                     ('DIRECT_CRYPTO_KEYWORDS', 'test'), ('ETF_NAME_RULES', [{'trigger': ['x']}])]:
        data = deepcopy(FIXTURE_HEURISTICS); data[key] = bad
        with pytest.raises(ValueError, match='Configuration heuristique privee invalide'):
            ph.validate(data)
    data = deepcopy(FIXTURE_HEURISTICS)
    data['ETF_NAME_RULES'][0]['fullmatch'] = '['
    with pytest.raises(ValueError, match='Configuration heuristique privee invalide'):
        ph.validate(data)
    data = deepcopy(FIXTURE_HEURISTICS)
    data['ETF_SECTOR_MODELS']['fixture sector'][0]['weight'] = .7
    with pytest.raises(ValueError, match='Configuration heuristique privee invalide'):
        ph.validate(data)


def test_local_missing_and_malformed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); monkeypatch.setattr(ph, '_CACHE', None)
    assert ph.rules('ISSUER_DOMAINS') == {}
    folder = tmp_path / 'private_data'; folder.mkdir()
    p = folder / 'legacy_heuristics.json'; p.write_text('{"invalid":"private placeholder"}')
    monkeypatch.setattr(ph, '_CACHE', None)
    with pytest.raises(ValueError, match='Configuration heuristique privee invalide') as error:
        ph.rules('VOL_RULES')
    assert 'placeholder' not in str(error.value)
    p.write_text(json.dumps(FIXTURE_HEURISTICS), encoding='utf-8')
    monkeypatch.setattr(ph, '_CACHE', None)
    assert ph.rules('ISSUER_DOMAINS') == FIXTURE_HEURISTICS['ISSUER_DOMAINS']
    copy = ph.rules('VOL_RULES'); copy.clear()
    assert ph.rules('VOL_RULES')


def test_lookup_order_and_no_fallthrough():
    assert ph.model_key('Fixture Energy Sector') == 'fixture sector'
    assert ph.model_key('Unrelated Sector Fixture Index') is None
    assert ph.model_key('Fixture Global EUR (Acc)') == 'fixture global'
    assert ph.model_key('Fixture Global Unknown') is None
    assert ph.model_key('Fixture Global Quality') == 'fixture quality'
    assert _direct_meta('Test Token fictif', 'STOCK')['sector'] == 'Crypto'
    assert resolve_etf('Unknown Demo', 'DEMO_UNKNOWN') == (None, 'UNMAPPED_IDENTITY')


def sample(symbol='TSTX', name='Test invented company'):
    return pd.DataFrame({'symbol':[symbol], 'name':[name], 'asset_class':['STOCK'], 'type':['BUY'],
                         'shares':[1], 'amount':[-100], 'date':pd.to_datetime(['2024-01-01'])})


def test_local_rule_applies_only_to_real_mode(monkeypatch):
    cfg = deepcopy(FIXTURE_HEURISTICS)
    cfg['SECTOR_RULES'].insert(0, (['test invented', 'demo alpha'], 'Santé'))
    cfg['VOL_RULES'].insert(0, (['test invented', 'demo alpha'], .91))
    cfg['EXPECTED_RETURN_RULES'].insert(0, (['test invented', 'demo alpha'], .11))
    monkeypatch.setattr(ph, '_CACHE', cfg)
    nw = NetWorth(100)
    actual = sample()
    assert build_analytics(actual, nw).positions_estimated.iloc[0].sector == 'Santé'
    bundle = build_risk(actual, nw, None)
    risk = bundle.risk_by_position
    assert risk.iloc[0].risk_volatility == pytest.approx(.91)
    assert bundle.summary.set_index("Indicateur").loc["Rendement attendu annualisé", "Valeur"] == pytest.approx(.11)
    demo = sample('DEMO_A', 'Demo Alpha')
    assert build_analytics(demo, nw).positions_estimated.iloc[0].sector == 'Technologie'
    bundle = build_risk(demo, nw, None)
    risk = bundle.risk_by_position
    assert risk.iloc[0].risk_volatility == pytest.approx(.26)
    assert bundle.summary.set_index("Indicateur").loc["Rendement attendu annualisé", "Valeur"] == pytest.approx(.06)


def test_no_configuration_no_specific_identity(monkeypatch):
    monkeypatch.setattr(ph, '_CACHE', deepcopy(ph.PUBLIC))
    assert ph.model_key('Fixture Index') is None
    assert ph.rules('ISSUER_DOMAINS') == {}
    assert resolve_etf('Demo World Quality', 'DEMO_ETF') == ('demo quality', 'ISIN_LOCAL')


def test_fixture_isolation_with_private_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); folder = tmp_path / 'private_data'; folder.mkdir()
    (folder / 'legacy_heuristics.json').write_text('must not be loaded')
    assert ph.rules('ISSUER_DOMAINS') == FIXTURE_HEURISTICS['ISSUER_DOMAINS']


def test_archive_rejects_private_heuristics(tmp_path):
    assert allowed('migrate_heuristics.py')
    assert not allowed('private_data/legacy_heuristics.json')
    p = tmp_path / 'archive.zip'
    with ZipFile(p, 'w') as z:
        z.writestr('private_data/legacy_heuristics.json', '{}')
    assert audit_archive(p) == [('private_data/legacy_heuristics.json', 'PATH_FORBIDDEN')]


def test_migration_synthetic_archive(tmp_path, monkeypatch):
    import migrate_heuristics as m
    a = "SECTOR_RULES=[(('test',),'Santé')]\nGEO_RULES=[]\nCURRENCY_RULES=[]\n"
    r = "VOL_RULES=[(('test',),.3)]\nEXPECTED_RETURN_RULES=[(('test',),.04)]\n"
    lt = '''import re
ETF_HOLDINGS = {}
ETF_HOLDINGS['fictitious sector'] = [dict_placeholder]
def _name_key(name):
    name = name.casefold()
    if 'sector' in name:
        return 'fictitious sector' if 'fictitious sector' in name else None
    if 'fictitious broad' in name:
        return 'fictitious broad' if re.fullmatch(r'fictitious broad',name.strip()) else None
    for key in ('fictitious growth',):
        if key in name:
            return key
    return None
def resolve_etf(name, symbol=''):
    allowed = {'fictitious sector': {'Énergie'}}
    return None
def _direct_meta(name, asset_class):
    lower=name.lower()
    if 'test token' in lower or asset_class.upper()=='CRYPTO':
        return {}
'''.replace('dict_placeholder',repr({'company':'Test Unallocated','weight':1.,'sector':'Énergie','geography':'Inconnue','currency':'Inconnue','theme':'Énergie'}))
    modules={'analytics.py':a,'risk/engine.py':r,'lookthrough.py':lt,'etf_evidence.py':"DOMAINS={'test issuer':('issuer.example',)}"}
    monkeypatch.setattr(m,'EXPECTED',{name:hashlib.sha256(code.encode()).hexdigest() for name,code in modules.items()})
    archive=tmp_path/'old.zip'
    with ZipFile(archive,'w') as z:
        for name,code in modules.items(): z.writestr('src/portfolio_intelligence/'+name,code)
    before=archive.read_bytes(); target=m.migrate(archive,tmp_path); migrated=json.loads(target.read_text())
    assert ph.validate(migrated) and migrated['DIRECT_CRYPTO_KEYWORDS']==['test token']
    assert migrated['ETF_NAME_RULES'][1]['fullmatch']=='fictitious broad'
    assert migrated['ISSUER_DOMAINS']=={'test issuer':['issuer.example']}
    assert archive.read_bytes()==before
    saved=target.read_bytes()
    with pytest.raises(FileExistsError): m.migrate(archive,tmp_path)
    assert target.read_bytes()==saved
    broken=tmp_path/'broken.zip'
    with ZipFile(broken,'w') as z:
        for name,code in modules.items(): z.writestr('src/portfolio_intelligence/'+name,code+'\n')
    with pytest.raises(ValueError,match='originale requise'): m.extract(broken)


def test_clean_process_without_private_data(tmp_path):
    root = Path(__file__).resolve().parents[1]
    import os
    env=dict(os.environ,PYTHONPATH=str(root/'src'))
    subprocess.run([sys.executable,'-c','from portfolio_intelligence.private_heuristics import rules; from portfolio_intelligence.etf_evidence import source_status; assert rules("ISSUER_DOMAINS") == {}; assert source_status("https://issuer.example/a", "fixture issuer")=="EMETTEUR_NON_CONFIGURE"'],cwd=tmp_path,env=env,check=True)
