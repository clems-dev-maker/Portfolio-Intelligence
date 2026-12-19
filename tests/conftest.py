"""Independent, deterministic test catalog; never read financial user data.

The deliberately fictitious identifiers, entities, test weights, documents and
sources are defined from test scenarios, not adapted from a real portfolio.
"""
from copy import deepcopy
import pytest
from portfolio_intelligence import private_catalog as pc, private_heuristics as ph
# Collection must start with a clean model, even if an actual local catalog exists.
pc._CACHE = {}
ph._CACHE = deepcopy(ph.PUBLIC)
from portfolio_intelligence import instrument_classification as ic, lookthrough as lt, official_etf as oe, official_sources as os
from portfolio_intelligence import etf_evidence as ee


def fixture_isin(number):
    """Use a user-assigned test namespace and a valid Luhn check digit."""
    stem = f'QZCASE{number:05d}'
    for check in range(10):
        value = stem + str(check)
        digits = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in value)
        if sum(sum(map(int, str(int(c) * (2 if i % 2 else 1))))
               for i, c in enumerate(reversed(digits))) % 10 == 0:
            return value
    raise AssertionError('No valid check digit')


BROAD, QUALITY, ENERGY, WATER, BOND, COMMODITY, VALUE, MOMENTUM, GROWTH, JAPAN, EMERGING, DIGITAL, DIVERSIFIED = [fixture_isin(n) for n in (71, 23, 45, 98, 12, 87, 52, 94, 37, 16, 64, 82, 39)]
LOW_VOL = fixture_isin(105)


def company(label, sector, geography, currency, theme):
    return dict(company=label, sector=sector, geography=geography, currency=currency, theme=theme)


ALDER = company('Test Alder', 'Industrie', 'Canada', 'CAD', 'Industrie')
BIRCH = company('Test Birch', 'Santé', 'Europe', 'EUR', 'Santé')
CEDAR = company('Test Cedar', 'Technologie', 'Japon', 'JPY', 'Technologie')
DUNE = company('Test Dune', 'Semi-conducteurs', 'Asie', 'JPY', 'Technologie')
ELM = company('Test Elm', 'Consommation', 'Europe', 'EUR', 'Consommation')
FJORD = company('Test Fjord', 'Finance', 'Canada', 'CAD', 'Finance')
GROVE = company('Test Grove', 'Technologie diversifiée', 'Europe', 'EUR', 'Technologie')


def holdings(*weighted):
    return [dict(meta, weight=weight) for meta, weight in weighted]


def source(label, replication):
    return ('Fixture Issuer', f'Fixture Benchmark {label}', '2024-06-15',
            f'https://issuer.example/{label.lower()}', replication)


CATALOG = {
    'EQUITY_IDS': [BROAD, QUALITY, ENERGY, WATER, VALUE, MOMENTUM, GROWTH, JAPAN, EMERGING, DIGITAL, DIVERSIFIED, LOW_VOL],
    'BOND_IDS': [BOND],
    'COMMODITY_IDS': [COMMODITY],
    'THEMATIC_IDS': [WATER, DIGITAL],
    'SECTOR_IDS': [ENERGY],
    'INDEX_IDS': [BROAD, JAPAN, EMERGING, DIVERSIFIED],
    'MANDATES': {
        WATER: ('Water infrastructure (fixture)', 'water infrastructure'),
        DIGITAL: ('Digital services (fixture)', 'digital services'),
        VALUE: ('Value (fixture)', 'fixture value'),
        MOMENTUM: ('Momentum (fixture)', 'fixture momentum'),
        LOW_VOL: ('Low volatility (fixture)', 'fixture low volatility'),
    },
    'ETF_HOLDINGS': {
        'fixture broad': holdings((ALDER, .35), (BIRCH, .45), (FJORD, .20)),
        'fixture quality': holdings((ALDER, .25), (CEDAR, .55), (ELM, .20)),
        'fixture leverage': holdings((CEDAR, .70), (DUNE, .30)),
        'fixture global': holdings((BIRCH, .30), (ELM, .35), (FJORD, .35)),
        'fixture chips': holdings((DUNE, 1.0)),
        'fixture technology': holdings((GROVE, .40), (CEDAR, .60)),
        'fixture growth': holdings((BIRCH, .75), (ELM, .25)),
        'fixture emerging': holdings((CEDAR, .80), (DUNE, .20)),
        'fixture japan': holdings((CEDAR, .65), (DUNE, .35)),
    },
    'DIRECT_COMPANY_META': {meta['company'].casefold(): meta for meta in (ALDER, BIRCH, CEDAR, DUNE, ELM, FJORD, GROVE)},
    'ISIN_MODELS': {BROAD: 'fixture broad', QUALITY: 'fixture quality', ENERGY: 'fixture sector',
                    JAPAN: 'fixture japan', EMERGING: 'fixture emerging', GROWTH: 'fixture growth', DIVERSIFIED: 'fixture global'},
    'FACTORS': {QUALITY: ('Quality', 'fixture global quality'), GROWTH: ('Growth', 'fixture growth'),
                MOMENTUM: ('Momentum', 'fixture momentum'), VALUE: ('Value', 'fixture value'),
                LOW_VOL: ('Low Volatility', 'fixture low volatility')},
    'SOURCES': {QUALITY: source('Quality', 'PHYSIQUE'), GROWTH: source('Growth', 'PHYSIQUE_OPTIMISEE'),
                MOMENTUM: source('Momentum', 'SYNTHETIQUE'), VALUE: source('Value', 'PHYSIQUE'),
                LOW_VOL: source('LowVol', 'PHYSIQUE_OPTIMISEE')},
}




def name_rule(trigger, model, *, requires=(), fullmatch=None):
    return dict(trigger=list(trigger), requires=list(requires), fullmatch=fullmatch, model=model)


FIXTURE_HEURISTICS = deepcopy(ph.PUBLIC)
FIXTURE_HEURISTICS.update({
    'ETF_NAME_RULES': [
        name_rule(['sector'], 'fixture sector', requires=['fixture energy sector']),
        name_rule(['fixture global quality'], 'fixture quality'),
        name_rule(['fixture global'], 'fixture global', fullmatch=r'fixture global(?: eur| usd| \(acc\))*'),
        name_rule(['fixture index'], 'fixture broad'),
        name_rule(['fixture growth'], 'fixture growth'),
        name_rule(['fixture japan'], 'fixture japan'),
        name_rule(['fixture emerging'], 'fixture emerging'),
        name_rule(['fixture leverage'], 'fixture leverage'),
        name_rule(['fixture chips'], 'fixture chips'),
        name_rule(['fixture technology'], 'fixture technology'),
    ],
    'ETF_MODEL_CONSTRAINTS': {'fixture sector': ['Énergie'], 'fixture chips': ['Semi-conducteurs'],
                              'fixture technology': ['Technologie', 'Technologie diversifiée']},
    'ETF_SECTOR_MODELS': {'fixture sector': [dict(company='Composition énergie inconnue', weight=1.0,
        sector='Énergie', geography='Inconnue', currency='Inconnue', theme='Énergie')]},
    'DIRECT_CRYPTO_KEYWORDS': ['test token'],
    'ISSUER_DOMAINS': {'fixture issuer': ['issuer.example']},
})


@pytest.fixture(autouse=True)
def synthetic_catalog(monkeypatch):
    catalog = deepcopy(CATALOG)
    monkeypatch.setattr(pc, '_CACHE', catalog)
    monkeypatch.setattr(ph, '_CACHE', deepcopy(FIXTURE_HEURISTICS))
    # A fictitious issuer domain exercises local domain validation without a real issuer.
    monkeypatch.setitem(ee.DOMAINS, 'fixture issuer', ('issuer.example',))
    snapshots = []
    for module, keys in [(ic, ['EQUITY_IDS', 'BOND_IDS', 'MANDATES']),
                         (lt, ['ETF_HOLDINGS', 'DIRECT_COMPANY_META', 'ISIN_MODELS']),
                         (oe, ['FACTORS']), (os, ['SOURCES'])]:
        for key in keys:
            target = getattr(module, key)
            snapshots.append((target, target.copy()))
            target.clear()
            if key == 'ETF_HOLDINGS':
                target.update({k: v for k, v in snapshots[-1][1].items() if k == 'demo quality'})
                target.update(deepcopy(FIXTURE_HEURISTICS['ETF_SECTOR_MODELS']))
            target.update(catalog[key])
    try:
        yield
    finally:
        for target, original in snapshots:
            target.clear()
            target.update(original)
