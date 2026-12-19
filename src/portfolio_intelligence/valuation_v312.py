"""v3.0.12 — récupération tolérante mais traçable des clôtures et taux FX.

L'instantané comptable conserve une date unique, les dates réelles restent dans
le journal. Aucun cours absent n'est inventé et aucun taux futur n'est utilisé.
"""
from __future__ import annotations

from datetime import date
import math
import pandas as pd
from portfolio_intelligence.valuation_v309 import read_mapping, yahoo_chart
from portfolio_intelligence.valuation_v308 import read_price_csv
from portfolio_intelligence.market_data_v314 import historical_fx

MAX_QUOTE_AGE_DAYS = 3
MAX_FX_AGE_DAYS = 3
LOG_COLUMNS = ['symbol', 'provider_symbol', 'status', 'source_price', 'currency',
               'as_of', 'message', 'fx_rate', 'fx_as_of', 'snapshot_as_of',
               'quote_age_days', 'fx_age_days']


def _day(value):
    parsed = date.fromisoformat(str(value))
    if parsed > date.today():
        raise ValueError('Date de cotation future')
    return parsed


def fetch_prices_v312(holdings, mapping_path, manual_csv=None, fetcher=yahoo_chart,
                      max_quote_age_days=MAX_QUOTE_AGE_DAYS,
                      max_fx_age_days=MAX_FX_AGE_DAYS, fx_history_fetcher=None):
    """Retient les clôtures récentes, trace les rejets et les décalages FX.

    La date cible est la plus récente des clôtures de titres récupérées, sans
    supposer que l'heure de récupération est l'heure de clôture du marché.
    """
    if max_quote_age_days < 0 or max_fx_age_days < 0:
        raise ValueError('Tolérances de dates négatives interdites')
    if fx_history_fetcher is None and fetcher is yahoo_chart:
        fx_history_fetcher = historical_fx
    mapping = read_mapping(mapping_path, holdings)
    manual = read_price_csv(manual_csv, holdings) if manual_csv else pd.DataFrame(
        columns=['symbol', 'cost_basis_per_unit_eur'])
    pru = dict(zip(manual.symbol, manual.cost_basis_per_unit_eur))
    logs, candidates = [], []
    for row in mapping.itertuples(index=False):
        log = dict.fromkeys(LOG_COLUMNS, '')
        log.update(symbol=row.symbol, provider_symbol=row.provider_symbol)
        logs.append(log)
        if not row.provider_symbol:
            log.update(status='NON_MAPPE', message='Ticker fournisseur non renseigné')
            continue
        try:
            price, currency, as_of = fetcher(row.provider_symbol)
            price = float(price)
            if not math.isfinite(price) or price <= 0:
                raise ValueError('Cours non positif ou non fini')
            currency = str(currency).upper().strip()
            if not currency:
                raise ValueError('Devise manquante')
            quote_day = _day(as_of)
            log.update(source_price=price, currency=currency, as_of=quote_day.isoformat())
            candidates.append((row.symbol, price, currency, quote_day, log))
        except Exception as exc:
            log.update(status='ECHEC_COURS', message=str(exc))

    target = max((entry[3] for entry in candidates), default=None)
    fx_cache = {}
    snapshot_rows = []
    for symbol, price, currency, quote_day, log in candidates:
        age = (target - quote_day).days
        log['snapshot_as_of'] = target.isoformat()
        log['quote_age_days'] = age
        if age > max_quote_age_days:
            log.update(status='COURS_TROP_ANCIEN', message=f'Clôture antérieure de {age} jours (limite {max_quote_age_days})')
            continue
        try:
            if currency == 'EUR':
                rate, fx_day = 1.0, quote_day
            else:
                if currency not in fx_cache:
                    raw_rate, fx_currency, raw_day = fetcher(currency + 'EUR=X')
                    rate_value = float(raw_rate)
                    if str(fx_currency).upper() != 'EUR' or not math.isfinite(rate_value) or rate_value <= 0:
                        raise ValueError('Taux de change EUR absent ou invalide')
                    fx_cache[currency] = (rate_value, _day(raw_day))
                rate, fx_day = fx_cache[currency]
                fx_age = (quote_day - fx_day).days
                log.update(fx_rate=rate, fx_as_of=fx_day.isoformat(), fx_age_days=fx_age)
                if fx_age < 0:
                    if fx_history_fetcher is None:
                        raise ValueError('Taux FX postérieur à la clôture du titre : historique non disponible')
                    rate, fx_day = fx_history_fetcher(currency, quote_day)
                    rate = float(rate)
                    fx_day = _day(fx_day)
                    fx_age = (quote_day - fx_day).days
                    if fx_age < 0 or not math.isfinite(rate) or rate <= 0:
                        raise ValueError('Historique FX invalide ou postérieur à la clôture')
                    log.update(fx_rate=rate, fx_as_of=fx_day.isoformat(), fx_age_days=fx_age)
                if fx_age > max_fx_age_days:
                    raise ValueError(f'Taux FX trop ancien : {fx_age} jours (limite {max_fx_age_days})')
            eur = price * rate
            if not math.isfinite(eur) or eur <= 0:
                raise ValueError('Conversion EUR invalide')
            snapshot_rows.append({'symbol': symbol, 'market_price_eur': eur,
                                  'cost_basis_per_unit_eur': pru.get(symbol, float('nan')),
                                  'as_of': target.isoformat()})
            flags = []
            if age:
                flags.append(f'clôture J-{age}')
            if currency != 'EUR' and (quote_day - fx_day).days:
                flags.append(f'FX J-{(quote_day - fx_day).days}')
            log.update(status='OK_DECALE' if flags else 'OK',
                       fx_rate=rate, fx_as_of=fx_day.isoformat(),
                       fx_age_days=(quote_day - fx_day).days,
                       message='; '.join(flags) if flags else 'Clôture et conversion validées')
        except Exception as exc:
            log.update(status='ECHEC_FX', message=str(exc))
    snapshot = pd.DataFrame(snapshot_rows, columns=['symbol', 'market_price_eur',
                                                     'cost_basis_per_unit_eur', 'as_of'])
    journal = pd.DataFrame(logs, columns=LOG_COLUMNS)
    return snapshot, journal
