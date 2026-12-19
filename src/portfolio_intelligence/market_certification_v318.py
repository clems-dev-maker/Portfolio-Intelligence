"""v3.0.18 — revue documentaire des identités de marché, sans certification automatique.

Les réponses de l'API ne prouvent pas l'identité ISIN du titre.
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd

REQUIRED = {'symbol', 'variante_testee', 'statut_test', 'cours_brut', 'devise'}
REVIEW_COLUMNS = ['symbol', 'variante_testee', 'ticker_source', 'statut_test',
                  'cours_brut', 'devise', 'date_cours', 'age_jours',
                  'nom_instrument_verifie', 'isin_verifie', 'place_cotation_verifiee',
                  'devise_verifiee', 'source_officielle_url', 'date_verification',
                  'decision_humaine', 'commentaire', 'statut_certification']
VALID_DECISIONS = {'A_VERIFIER', 'CONFIRME', 'REJETE'}


def prepare_certification_review(diagnostic: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED - set(diagnostic.columns)
    if missing:
        raise ValueError('Colonnes diagnostic manquantes : ' + ', '.join(sorted(missing)))
    if diagnostic.empty:
        raise ValueError('Diagnostic vide')
    frame = diagnostic.fillna('').astype(str)
    if frame['symbol'].str.strip().eq('').any():
        raise ValueError('Identifiant instrument vide')
    rows = []
    for record in frame.to_dict('records'):
        row = {col: record.get(col, '') for col in REVIEW_COLUMNS}
        row['decision_humaine'] = 'A_VERIFIER'
        row['statut_certification'] = 'NON_CERTIFIE'
        rows.append(row)
    return pd.DataFrame(rows, columns=REVIEW_COLUMNS)


def audit_certification_review(review: pd.DataFrame) -> pd.DataFrame:
    """Vérifie la complétude documentaire, jamais la vérité des sources externes."""
    required = set(REVIEW_COLUMNS) - {'statut_certification'}
    if required - set(review.columns):
        raise ValueError('Colonnes revue manquantes : ' + ', '.join(sorted(required - set(review.columns))))
    frame = review.fillna('').astype(str)
    rows = []
    for record in frame.to_dict('records'):
        decision = record['decision_humaine'].strip().upper()
        if decision not in VALID_DECISIONS:
            status, reason = 'INCOHERENT', 'Décision inconnue'
        elif decision == 'REJETE':
            status, reason = 'REJETE', 'Correspondance rejetée par le réviseur'
        elif decision == 'A_VERIFIER':
            status, reason = 'NON_CERTIFIE', 'Vérification documentaire en attente'
        elif record['statut_test'] != 'COURS_DISPONIBLE_NON_CERTIFIE':
            status, reason = 'INCOHERENT', 'Cours absent ou non disponible dans le diagnostic'
        elif not all(record[k].strip() for k in ('nom_instrument_verifie', 'isin_verifie',
                'place_cotation_verifiee', 'devise_verifiee', 'source_officielle_url', 'date_verification')):
            status, reason = 'INCOMPLET', 'Preuves documentaires obligatoires manquantes'
        elif record['isin_verifie'].strip().upper() != record['symbol'].strip().upper():
            status, reason = 'INCOHERENT', 'ISIN vérifié différent de l’instrument demandé'
        elif record['devise_verifiee'].strip().upper() != record['devise'].strip().upper():
            status, reason = 'INCOHERENT', 'Devise de cotation différente du cours récupéré'
        elif not record['source_officielle_url'].strip().lower().startswith('https://'):
            status, reason = 'INCOMPLET', 'URL HTTPS de source officielle nécessaire'
        else:
            status, reason = 'DOCUMENTE_A_CONTROLER', 'Champs complets ; source et identité à contrôler indépendamment'
        rows.append({'symbol': record['symbol'], 'variante_testee': record['variante_testee'],
                     'decision_humaine': decision, 'statut_audit': status, 'motif': reason,
                     'utilisable_pour_valorisation': False})
    return pd.DataFrame(rows)


def export_certification_review(diagnostic_path, destination):
    frame = pd.read_csv(diagnostic_path, dtype=str, encoding='utf-8-sig').fillna('')
    result = prepare_certification_review(frame)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f'Revue déjà présente, aucune modification : {target}')
    result.to_csv(target, index=False, encoding='utf-8-sig')
    return result


def export_certification_audit(review_path, destination):
    review = pd.read_csv(review_path, dtype=str, encoding='utf-8-sig').fillna('')
    result = audit_certification_review(review)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(target, index=False, encoding='utf-8-sig')
    return result
