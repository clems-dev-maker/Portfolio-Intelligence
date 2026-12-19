"""FX historique et diagnostics des cours, sans inventer de données."""
from datetime import date, datetime, timezone
import json
import math
from urllib.parse import quote
from urllib.request import Request, urlopen
import pandas as pd


def historical_fx(currency: str, on_or_before: date, opener=None):
    if len(currency) != 3 or not currency.isalpha() or currency.upper() == 'EUR':
        raise ValueError('Devise FX invalide')
    url = ('https://query1.finance.yahoo.com/v8/finance/chart/' + quote(currency.upper() + 'EUR=X', safe='=') + '?range=1mo&interval=1d')
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with (opener or urlopen)(request, timeout=12) as response:
        payload = json.load(response)
    entries = (payload.get('chart') or {}).get('result') or []
    if not entries:
        raise ValueError('Historique FX indisponible')
    entry = entries[0]
    if str(entry.get('meta', {}).get('currency', '')).upper() != 'EUR':
        raise ValueError('Devise de taux FX inattendue')
    timestamps = entry.get('timestamp') or []
    closes = ((entry.get('indicators') or {}).get('quote') or [{}])[0].get('close') or []
    candidates = []
    for timestamp, raw in zip(timestamps, closes):
        if raw is None:
            continue
        rate = float(raw)
        day = datetime.fromtimestamp(timestamp, timezone.utc).date()
        if math.isfinite(rate) and rate > 0 and day <= on_or_before:
            candidates.append((day, rate))
    if not candidates:
        raise ValueError('Aucun taux FX antérieur ou égal à la clôture')
    day, rate = max(candidates)
    return rate, day


def coverage_diagnostics(journal: pd.DataFrame) -> pd.DataFrame:
    actions = {'NON_MAPPE': 'Renseigner et vérifier ticker, ISIN et place de cotation',
               'ECHEC_COURS': 'Vérifier ticker, place de cotation et réponse fournisseur',
               'ECHEC_FX': 'Vérifier les dates et la disponibilité historique FX',
               'COURS_TROP_ANCIEN': 'Attendre une clôture récente ou importer un cours vérifié',
               'OK': 'Vérifier identité ISIN/ticker avant certification',
               'OK_DECALE': 'Vérifier identité et dates cours/FX avant certification'}
    if not {'symbol', 'status'}.issubset(journal.columns):
        raise ValueError('Journal API incomplet')
    return pd.DataFrame([{'symbol': r['symbol'], 'provider_symbol': r.get('provider_symbol', ''),
                          'statut': r['status'], 'date_cours': r.get('as_of', ''),
                          'date_fx': r.get('fx_as_of', ''), 'motif': r.get('message', ''),
                          'action': actions.get(r['status'], 'Examiner le journal fournisseur'),
                          'identite_certifiee': False} for r in journal.to_dict('records')])
