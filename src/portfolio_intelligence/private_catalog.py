"""Optional local catalog; never packaged. Missing catalog means unknown coverage."""
import json
import math
from pathlib import Path

SET_KEYS = {"EQUITY_IDS", "BOND_IDS", "COMMODITY_IDS", "THEMATIC_IDS", "SECTOR_IDS", "INDEX_IDS"}
MAP_KEYS = {"MANDATES", "ETF_HOLDINGS", "DIRECT_COMPANY_META", "ISIN_MODELS", "FACTORS", "SOURCES"}
_CACHE = None

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result

def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite number")
    return number

def catalog_value(key):
    global _CACHE
    if _CACHE is None:
        path = Path.cwd() / "private_data" / "legacy_catalog.json"
        if not path.exists():
            _CACHE = {}
        else:
            try:
                data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique, parse_float=_finite, parse_constant=_finite)
                if set(data) != SET_KEYS | MAP_KEYS or any(not isinstance(data[k], list) or not all(isinstance(x,str) for x in data[k]) for k in SET_KEYS) or any(not isinstance(data[k],dict) for k in MAP_KEYS):
                    raise ValueError
                _CACHE = data
            except (OSError, ValueError, TypeError):
                raise ValueError("Catalogue privé invalide.") from None
    if key in SET_KEYS:
        return set(_CACHE.get(key, []))
    if key in MAP_KEYS:
        return _CACHE.get(key, {}).copy()
    raise KeyError(key)
