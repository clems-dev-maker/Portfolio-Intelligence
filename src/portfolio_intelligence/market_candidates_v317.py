"""v3.0.17 — tests isolés de variantes et repli provider_symbol, sans certification."""
from __future__ import annotations
from datetime import date
from pathlib import Path
import re
import pandas as pd
from portfolio_intelligence.market_candidates_v316 import probe_candidates
from portfolio_intelligence.valuation_v309 import yahoo_chart

COLUMNS = ['symbol', 'ticker_source', 'ticker_saisi', 'variante_testee', 'statut_test',
           'cours_brut', 'devise', 'date_cours', 'age_jours',
           'identite_certifiee_fournisseur', 'utilisable_pour_valorisation', 'motif']

# Suffixes de places connus, convertis uniquement en candidats de test (jamais certifiés).
SUFFIXES = {'LN': '.L', 'FP': '.PA', 'GY': '.DE', 'GR': '.DE', 'SW': '.SW', 'IM': '.MI', 'NA': '.AS', 'BB': '.BR'}

def expand_variants(raw: str) -> list[str]:
    """Scinde les alternatives et traduit les suffixes courants; sans deviner l'ISIN."""
    variants = []
    for part in re.split(r'\s*/\s*|\s*;\s*|\s*\|\s*', str(raw or '')):
        part = part.strip().upper()
        if not part:
            continue
        match = re.fullmatch(r'([A-Z0-9.^-]+)\s+([A-Z]{2})', part)
        if match and match.group(2) in SUFFIXES:
            part = match.group(1) + SUFFIXES[match.group(2)]
        if re.fullmatch(r'[A-Z0-9.^-]{1,64}', part) and part not in variants:
            variants.append(part)
    return variants


def probe_variant_candidates(reviews: pd.DataFrame, fetcher=yahoo_chart, today=None, max_age_days=3):
    if not {'symbol', 'ticker_candidat', 'decision'}.issubset(reviews.columns):
        raise ValueError('Revue incomplète : symbol, ticker_candidat, decision requis')
    frame = reviews.fillna('').astype(str)
    if frame['symbol'].str.strip().eq('').any() or frame['symbol'].str.strip().duplicated().any():
        raise ValueError('Identifiants vides ou dupliqués')
    rows = []
    cache = {}
    for record in frame.to_dict('records'):
        symbol = record['symbol'].strip()
        manual = record['ticker_candidat'].strip()
        fallback = record.get('provider_symbol', '').strip()
        source = 'ticker_candidat' if manual else ('provider_symbol (repli)' if fallback else 'aucun')
        raw = manual or fallback
        variants = expand_variants(raw)
        if record['decision'].strip() == 'REJETE':
            variants = []
            status, reason = 'EXCLU', 'Identité rejetée dans la revue'
        elif not raw:
            status, reason = 'SANS_CANDIDAT', 'Aucun ticker documenté'
        elif not variants:
            status, reason = 'FORMAT_NON_PRIS_EN_CHARGE', 'Aucune variante au format pris en charge'
        else:
            status, reason = '', ''
        if not variants:
            rows.append(dict(symbol=symbol, ticker_source=source, ticker_saisi=raw,
                             variante_testee='', statut_test=status, motif=reason,
                             identite_certifiee_fournisseur=False, utilisable_pour_valorisation=False))
            continue
        for variant in variants:
            one = pd.DataFrame([{'symbol': symbol, 'ticker_candidat': variant,
                                 'decision': record['decision'],
                                 'nom_instrument': record.get('nom_instrument', ''),
                                 'source_identite': record.get('source_identite', '')}])
            # Cache les réponses, y compris les erreurs, entre instruments partageant un symbole.
            def cached_fetch(ticker):
                if ticker not in cache:
                    try:
                        cache[ticker] = (True, fetcher(ticker))
                    except Exception as exc:
                        cache[ticker] = (False, str(exc))
                success, value = cache[ticker]
                if not success:
                    raise ValueError(value)
                return value
            checked = probe_candidates(one, fetcher=cached_fetch, today=today, max_age_days=max_age_days).iloc[0].to_dict()
            rows.append(dict(symbol=symbol, ticker_source=source, ticker_saisi=raw,
                             variante_testee=variant, statut_test=checked['statut_test'],
                             cours_brut=checked['cours_brut'], devise=checked['devise'],
                             date_cours=checked['date_cours'], age_jours=checked['age_jours'],
                             identite_certifiee_fournisseur=False,
                             utilisable_pour_valorisation=False, motif=checked['motif']))
    frame = pd.DataFrame(rows, columns=COLUMNS).astype(object)
    return frame.where(frame.notna(), '')


def export_variant_diagnostics(review_path, destination, fetcher=yahoo_chart, today=None):
    reviews = pd.read_csv(review_path, dtype=str, encoding='utf-8-sig').fillna('')
    result = probe_variant_candidates(reviews, fetcher=fetcher, today=today)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(target, index=False, encoding='utf-8-sig')
    return result
