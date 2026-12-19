import json
import subprocess
import sys
from pathlib import Path
import pytest
from portfolio_intelligence import private_catalog as pc
from portfolio_intelligence.privacy_guard import allowed


def test_missing_catalog(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pc, '_CACHE', None)
    assert pc.catalog_value('SOURCES') == {}
    assert pc.catalog_value('EQUITY_IDS') == set()


def test_invalid_catalog(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pc, '_CACHE', None)
    p = tmp_path / 'private_data' / 'legacy_catalog.json'
    p.parent.mkdir()
    p.write_text('{}')
    with pytest.raises(ValueError, match='Catalogue privé invalide'):
        pc.catalog_value('SOURCES')


def test_private_catalog_excluded():
    assert not allowed('private_data/legacy_catalog.json')
    assert allowed('migrate_catalog.py')


def test_clean_process_demo(tmp_path):
    root = Path(__file__).resolve().parents[1]
    import os
    env = dict(os.environ, PYTHONPATH=str(root / 'src'))
    subprocess.run([sys.executable, '-c', 'from portfolio_intelligence.lookthrough import resolve_etf; from portfolio_intelligence.official_sources import SOURCES; assert not SOURCES; assert resolve_etf("Demo World Quality", "DEMO_ETF")[0] == "demo quality"; assert resolve_etf("Fixture Global", "UNKNOWN")[0] is None'], cwd=tmp_path, env=env, check=True)
