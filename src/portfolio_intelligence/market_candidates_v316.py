"""v3.0.16 — essais isolés de tickers candidats; aucun changement de valorisation."""
from __future__ import annotations
from datetime import date
from pathlib import Path
import math
import pandas as pd
from portfolio_intelligence.valuation_v309 import yahoo_chart

COLUMNS = ['symbol','ticker_candidat','decision','nom_instrument','source_identite',
           'statut_test','cours_brut','devise','date_cours','age_jours',
           'identite_certifiee_fournisseur','utilisable_pour_valorisation','motif']


def probe_candidates(reviews: pd.DataFrame, fetcher=yahoo_chart, today=None, max_age_days=3):
    """Teste les tickers sans déduire leur identité depuis la seule réponse prix."""
    if max_age_days < 0:
        raise ValueError('Âge maximum négatif')
    if not {'symbol','ticker_candidat','decision'}.issubset(reviews.columns):
        raise ValueError('Revue incomplète : symbol, ticker_candidat, decision requis')
    df = reviews.fillna('').astype(str).copy()
    for key in ('symbol','ticker_candidat','decision'):
        df[key] = df[key].str.strip()
    if df.symbol.eq('').any() or df.symbol.duplicated().any():
        raise ValueError('Identifiants vides ou dupliqués')
    today = today or date.today()
    cache = {}
    result = []
    for r in df.to_dict('records'):
        symbol, ticker = r['symbol'], r['ticker_candidat']
        item = dict.fromkeys(COLUMNS, '')
        item.update(symbol=symbol, ticker_candidat=ticker, decision=r['decision'],
                    nom_instrument=r.get('nom_instrument',''), source_identite=r.get('source_identite',''),
                    identite_certifiee_fournisseur=False, utilisable_pour_valorisation=False)
        if r['decision'] == 'REJETE':
            item.update(statut_test='EXCLU', motif='Identité rejetée dans la revue')
        elif not ticker:
            item.update(statut_test='SANS_CANDIDAT', motif='Aucun ticker candidat documenté')
        elif any(c in ticker for c in '/\\?#& ') or len(ticker)>64:
            item.update(statut_test='TICKER_INVALIDE', motif='Format de ticker non accepté')
        else:
            try:
                if ticker not in cache:
                    try:
                        cache[ticker] = ('OK', fetcher(ticker))
                    except Exception as exc:
                        cache[ticker] = ('ERROR', str(exc))
                kind, value = cache[ticker]
                if kind == 'ERROR':
                    raise ValueError(value)
                price, currency, as_of = value
                price = float(price)
                day = date.fromisoformat(str(as_of))
                currency = str(currency).strip().upper()
                if not math.isfinite(price) or price <= 0 or not currency or len(currency)!=3:
                    raise ValueError('Cours ou devise invalide')
                age = (today-day).days
                item.update(cours_brut=price, devise=currency, date_cours=day.isoformat(), age_jours=age)
                if age < 0:
                    item.update(statut_test='DATE_FUTURE', motif='Date de cours postérieure au jour du test')
                elif age > max_age_days:
                    item.update(statut_test='COURS_ANCIEN', motif=f'Clôture âgée de {age} jours')
                else:
                    item.update(statut_test='COURS_DISPONIBLE_NON_CERTIFIE',
                                motif='Réponse prix valide; ISIN, place et devise non certifiés par le fournisseur')
            except Exception as exc:
                item.update(statut_test='ECHEC_FOURNISSEUR', motif=str(exc)[:300])
        result.append(item)
    return pd.DataFrame(result, columns=COLUMNS)


def export_candidate_diagnostics(review_path, destination, fetcher=yahoo_chart, today=None):
    reviews = pd.read_csv(review_path, dtype=str, encoding='utf-8-sig').fillna('')
    result = probe_candidates(reviews, fetcher=fetcher, today=today)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(target, index=False, encoding='utf-8-sig')
    return result
