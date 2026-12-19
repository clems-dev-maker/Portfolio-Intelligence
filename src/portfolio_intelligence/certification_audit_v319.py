"""v3.0.19: audit local, conservateur et sans modification de la revue source.

Un résultat de contrôle de structure ne certifie ni l'identité ni le cours.
"""
from __future__ import annotations
from pathlib import Path
from urllib.parse import urlparse
import re
import pandas as pd

from portfolio_intelligence.market_certification_v318 import REVIEW_COLUMNS

ISIN_PATTERN = re.compile(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$')
CURRENCIES = {'EUR', 'USD', 'GBP', 'CHF', 'CAD', 'JPY', 'AUD', 'SEK', 'NOK', 'DKK'}


def _clean(value) -> str:
    return str(value).strip().replace('\ufeff', '') if pd.notna(value) else ''


def _isin_checksum_ok(value: str) -> bool:
    if not ISIN_PATTERN.fullmatch(value):
        return False
    digits = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in value)
    total = 0
    for i, char in enumerate(reversed(digits)):
        n = int(char) * (2 if i % 2 else 1)
        total += n // 10 + n % 10
    return total % 10 == 0


def audit_review_v319(review: pd.DataFrame) -> pd.DataFrame:
    missing = set(REVIEW_COLUMNS) - set(review.columns)
    if missing:
        raise ValueError('Colonnes manquantes : ' + ', '.join(sorted(missing)))
    issues = []
    frame = review.fillna('')
    for idx, raw in frame.iterrows():
        r = {col: _clean(raw[col]) for col in REVIEW_COLUMNS}
        line = idx + 2 if isinstance(idx, int) else str(idx)
        symbol, verified = r['symbol'].upper(), r['isin_verifie'].upper()
        def flag(code, level, field, detail):
            issues.append({'ligne_csv': line, 'symbol': r['symbol'], 'variante_testee': r['variante_testee'],
                           'code': code, 'severite': level, 'colonne': field, 'detail': detail,
                           'utilisable_pour_valorisation': False})
        if not r['nom_instrument_verifie']:
            flag('IDENTITE_MANQUANTE', 'A_VERIFIER', 'nom_instrument_verifie', 'Nom non renseigné')
        if ISIN_PATTERN.fullmatch(symbol):
            if not _isin_checksum_ok(symbol):
                flag('ISIN_SOURCE_INVALIDE', 'CRITIQUE', 'symbol', 'Format ou clé ISIN source invalide')
            if not verified:
                flag('ISIN_VERIFIE_MANQUANT', 'A_VERIFIER', 'isin_verifie', 'ISIN vérifié absent')
            elif verified != symbol:
                flag('ISIN_DIVERGENT', 'CRITIQUE', 'isin_verifie', f'ISIN source {symbol} différent de {verified}')
            elif not _isin_checksum_ok(verified):
                flag('ISIN_VERIFIE_INVALIDE', 'CRITIQUE', 'isin_verifie', 'Clé ISIN vérifiée invalide')
        elif verified and ISIN_PATTERN.fullmatch(verified) and not _isin_checksum_ok(verified):
            flag('ISIN_VERIFIE_INVALIDE', 'CRITIQUE', 'isin_verifie', 'Clé ISIN vérifiée invalide')
        if not r['place_cotation_verifiee']:
            flag('PLACE_MANQUANTE', 'A_VERIFIER', 'place_cotation_verifiee', 'Place ou type de marché non renseigné')
        elif r['place_cotation_verifiee'].upper() in CURRENCIES or r['place_cotation_verifiee'].lower().startswith('http'):
            flag('PLACE_SUSPECTE', 'CRITIQUE', 'place_cotation_verifiee', 'Devise ou URL dans la colonne de place')
        currency = r['devise_verifiee'].upper()
        if not currency:
            flag('DEVISE_MANQUANTE', 'A_VERIFIER', 'devise_verifiee', 'Devise vérifiée absente')
        elif currency.startswith('HTTP') or (currency not in CURRENCIES and not currency.startswith('EUR (') and not currency.startswith('USD (')):
            flag('DEVISE_SUSPECTE', 'CRITIQUE', 'devise_verifiee', 'Valeur non reconnue comme devise')
        elif r['devise'].upper() in CURRENCIES and currency not in {r['devise'].upper()} and not currency.startswith(r['devise'].upper()+' ('):
            flag('DEVISE_DIFFERENTE', 'A_VERIFIER', 'devise_verifiee', 'Devise du cours et devise vérifiée différentes ; cotation alternative possible')
        url = r['source_officielle_url']
        if not url:
            flag('SOURCE_MANQUANTE', 'A_VERIFIER', 'source_officielle_url', 'Source documentaire absente')
        elif urlparse(url).scheme != 'https' or not urlparse(url).netloc:
            flag('SOURCE_INVALIDE', 'A_VERIFIER', 'source_officielle_url', 'URL HTTPS attendue')
        if not r['date_verification']:
            flag('DATE_MANQUANTE', 'A_VERIFIER', 'date_verification', 'Date de vérification absente')
        if r['decision_humaine'].upper() not in {'A_VERIFIER', 'CONFIRME', 'REJETE'}:
            flag('DECISION_INVALIDE', 'CRITIQUE', 'decision_humaine', 'Décision inconnue')
        if r['statut_certification'].upper() != 'NON_CERTIFIE':
            flag('CERTIFICATION_NON_PROUVEE', 'CRITIQUE', 'statut_certification', 'Aucune preuve de certification du cours par cet audit')
        if r['commentaire'] and r['variante_testee'] and r['variante_testee'].upper() not in r['commentaire'].upper():
            # A free-text comment need not contain the ticker: never treat this as a defect.
            pass
    if not issues:
        return pd.DataFrame(columns=['ligne_csv','symbol','variante_testee','code','severite','colonne','detail','utilisable_pour_valorisation'])
    return pd.DataFrame(issues)


def export_review_audit_v319(review_path, destination):
    source, target = Path(review_path), Path(destination)
    if source.resolve() == target.resolve():
        raise ValueError('Le rapport ne peut pas remplacer la revue source')
    if target.exists():
        raise FileExistsError(f'Rapport existant, aucun écrasement : {target}')
    frame = pd.read_csv(source, dtype=str, encoding='utf-8-sig', keep_default_na=False)
    audit = audit_review_v319(frame)
    target.parent.mkdir(parents=True, exist_ok=True)
    audit.to_csv(target, index=False, encoding='utf-8-sig')
    return audit
