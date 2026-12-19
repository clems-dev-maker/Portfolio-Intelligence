"""Local heuristic configuration. No asset-specific names are shipped.

Fallbacks describe generic asset categories, not a selected portfolio. The
optional local file restores the ordered historical heuristics after migration.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
import re
from .private_catalog import _unique, _finite

PUBLIC = {
    'SECTOR_RULES': [
        (('semiconductor', 'semi-conducteur', 'technology', 'digital'), 'Technologie / Semi-conducteurs'),
        (('consumer', 'retail', 'luxe', 'bakery'), 'Consommation / Luxe'),
        (('therapeutics', 'health', 'medical', 'santé'), 'Santé'),
        (('gold', 'silver', 'palladium', 'mining', 'physical'), 'Métaux précieux'),
        (('energy', 'énergie', 'uranium', 'nuclear', 'solar', 'lng'), 'Énergie'),
        (('rare earth', 'industrial', 'industrie'), 'Industrie / Matières stratégiques'),
        (('bond', 'obligation'), 'Obligations'),
        (('crypto',), 'Crypto'),
        (('index', 'indice', 'world', 'global', 'core', 'equity'), 'ETF actions diversifiés'),
    ],
    'GEO_RULES': [(('usa', 'united states', 'états-unis'), 'États-Unis'),
                  (('europe',), 'Europe'), (('japan', 'jpy'), 'Japon'),
                  (('emerging', 'india', 'china'), 'Émergents'), (('australia',), 'Australie'),
                  (('world', 'global', 'quality'), 'Monde développé')],
    'CURRENCY_RULES': [(('usd',), 'USD'), (('eur', 'euro'), 'EUR'), (('jpy', 'japan'), 'JPY'),
                       (('chf',), 'CHF'), (('aud',), 'AUD')],
    'VOL_RULES': [(('crypto',), .75), (('2x', 'leveraged', 'daily'), .42),
                  (('semiconductor', 'semi-conducteur', 'technology', 'digital'), .38),
                  (('solar', 'uranium', 'nuclear', 'rare earth', 'mining'), .36),
                  (('gold', 'silver', 'palladium', 'physical'), .23),
                  (('consumer', 'retail', 'luxe'), .30),
                  (('index', 'indice', 'world', 'global', 'core', 'equity'), .20),
                  (('bond', 'obligation'), .07)],
    'EXPECTED_RETURN_RULES': [(('crypto',), .10), (('2x', 'leveraged', 'daily'), .08),
                              (('semiconductor', 'semi-conducteur', 'technology'), .09),
                              (('gold', 'silver', 'palladium', 'physical'), .04),
                              (('bond', 'obligation'), .03),
                              (('index', 'indice', 'world', 'global', 'core', 'equity'), .065)],
    'ETF_NAME_RULES': [],
    'ETF_MODEL_CONSTRAINTS': {},
    'ETF_SECTOR_MODELS': {},
    'DIRECT_CRYPTO_KEYWORDS': [],
    'ISSUER_DOMAINS': {},
}
_CACHE = None


def _strings(value, *, nonempty=False):
    return (isinstance(value, (tuple, list)) and (not nonempty or bool(value))
            and all(isinstance(s, str) and bool(s.strip()) for s in value))


def validate(data):
    """Reject malformed configuration without echoing any private value."""
    if not isinstance(data, dict) or set(data) != set(PUBLIC):
        raise ValueError('Configuration heuristique privee invalide')
    for key in ('SECTOR_RULES', 'GEO_RULES', 'CURRENCY_RULES', 'VOL_RULES', 'EXPECTED_RETURN_RULES'):
        text = key in ('SECTOR_RULES', 'GEO_RULES', 'CURRENCY_RULES')
        if not isinstance(data[key], (list, tuple)):
            raise ValueError('Configuration heuristique privee invalide')
        for row in data[key]:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or not _strings(row[0], nonempty=True):
                raise ValueError('Configuration heuristique privee invalide')
            value = row[1]
            if text:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError('Configuration heuristique privee invalide')
            elif (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
                  or (key == 'VOL_RULES' and value <= 0) or (key == 'EXPECTED_RETURN_RULES' and value <= -1)):
                raise ValueError('Configuration heuristique privee invalide')
    if not isinstance(data['ETF_NAME_RULES'], list):
        raise ValueError('Configuration heuristique privee invalide')
    for row in data['ETF_NAME_RULES']:
        if (not isinstance(row, dict) or set(row) != {'trigger', 'requires', 'fullmatch', 'model'}
                or not _strings(row['trigger'], nonempty=True) or not _strings(row['requires'])
                or not isinstance(row['model'], str) or not row['model'] or row['model'] == 'demo quality'
                or (row['fullmatch'] is not None and not isinstance(row['fullmatch'], str))):
            raise ValueError('Configuration heuristique privee invalide')
        if row['fullmatch'] is not None:
            try:
                re.compile(row['fullmatch'])
            except re.error:
                raise ValueError('Configuration heuristique privee invalide') from None
    for key in ('ETF_MODEL_CONSTRAINTS', 'ISSUER_DOMAINS'):
        if not isinstance(data[key], dict) or any(not isinstance(k, str) or not k or not _strings(v, nonempty=True) for k, v in data[key].items()):
            raise ValueError('Configuration heuristique privee invalide')
    models = data['ETF_SECTOR_MODELS']
    if not isinstance(models, dict) or not _strings(data['DIRECT_CRYPTO_KEYWORDS']):
        raise ValueError('Configuration heuristique privee invalide')
    for model, holdings in models.items():
        if (not isinstance(model, str) or not model or model == 'demo quality' or not isinstance(holdings, list)
                or not holdings or model not in data['ETF_MODEL_CONSTRAINTS']):
            raise ValueError('Configuration heuristique privee invalide')
        for holding in holdings:
            fields = {'company', 'weight', 'sector', 'geography', 'currency', 'theme'}
            if (not isinstance(holding, dict) or set(holding) != fields
                    or not all(isinstance(holding[k], str) and holding[k] for k in fields - {'weight'})
                    or isinstance(holding['weight'], bool) or not isinstance(holding['weight'], (float, int))
                    or not math.isfinite(holding['weight']) or holding['weight'] <= 0
                    or holding['sector'] not in data['ETF_MODEL_CONSTRAINTS'][model]):
                raise ValueError('Configuration heuristique privee invalide')
        if not math.isclose(sum(h['weight'] for h in holdings), 1.0, abs_tol=1e-6):
            raise ValueError('Configuration heuristique privee invalide')
    return data


def _load():
    global _CACHE
    if _CACHE is None:
        path = Path.cwd() / 'private_data' / 'legacy_heuristics.json'
        try:
            if path.is_symlink() or path.parent.is_symlink():
                raise ValueError
            if not path.exists():
                _CACHE = deepcopy(PUBLIC)
            else:
                if not path.is_file() or path.stat().st_size > 1024 * 1024:
                    raise ValueError
                _CACHE = validate(json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_unique,
                                             parse_float=_finite, parse_constant=_finite))
        except (OSError, ValueError, TypeError, RecursionError):
            raise ValueError('Configuration heuristique privee invalide') from None
    return _CACHE


def rules(key, *, public=False):
    return deepcopy((PUBLIC if public else _load())[key])


def model_key(name):
    """Ordered guarded matches: a conflict terminates, never broadens identity."""
    value = name.casefold()
    for row in rules('ETF_NAME_RULES'):
        if any(token in value for token in row['trigger']):
            if not all(token in value for token in row['requires']):
                return None
            if row['fullmatch'] is not None and not re.fullmatch(row['fullmatch'], value.strip()):
                return None
            return row['model']
    return None
