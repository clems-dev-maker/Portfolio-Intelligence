"""Regression checks for synthetic test data and isolation."""
from copy import deepcopy
from math import isclose
from urllib.parse import urlparse

from conftest import CATALOG, fixture_isin
from portfolio_intelligence import private_catalog as pc
from portfolio_intelligence import instrument_classification as ic
from portfolio_intelligence import lookthrough as lt
from portfolio_intelligence.certification_audit_v319 import _isin_checksum_ok


def test_catalog_is_synthetic_and_structurally_valid():
    assert set(CATALOG) == pc.SET_KEYS | pc.MAP_KEYS
    for key in pc.SET_KEYS:
        assert len(set(CATALOG[key])) == len(CATALOG[key])
        assert all(symbol.startswith('QZCASE') and _isin_checksum_ok(symbol)
                   for symbol in CATALOG[key])
    for key in ('MANDATES', 'ISIN_MODELS', 'FACTORS', 'SOURCES'):
        assert set(CATALOG[key]) <= set(CATALOG['EQUITY_IDS'])
    for model in CATALOG['ETF_HOLDINGS'].values():
        assert all(row['company'].startswith('Test ') and row['weight'] > 0 for row in model)
        assert isclose(sum(row['weight'] for row in model), 1.0, abs_tol=1e-12)
    assert all(meta['company'].startswith('Test ') for meta in CATALOG['DIRECT_COMPANY_META'].values())
    assert all(issuer == 'Fixture Issuer' and benchmark.startswith('Fixture Benchmark ')
               and urlparse(url).hostname == 'issuer.example'
               for issuer, benchmark, _, url, _ in CATALOG['SOURCES'].values())


def test_fixture_does_not_read_local_private_catalog(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    private = tmp_path / 'private_data'
    private.mkdir()
    (private / 'legacy_catalog.json').write_text('invalid data which must never be loaded')
    assert pc.catalog_value('EQUITY_IDS') == set(CATALOG['EQUITY_IDS'])
    assert pc.catalog_value('SOURCES') == CATALOG['SOURCES']


def test_fixture_mutation_does_not_alter_canonical_catalog():
    snapshot = deepcopy(CATALOG)
    code = fixture_isin(999)
    ic.EQUITY_IDS.add(code)
    pc._CACHE['EQUITY_IDS'].append(code)
    lt.ETF_HOLDINGS['fixture broad'][0]['weight'] = 999
    assert CATALOG == snapshot
