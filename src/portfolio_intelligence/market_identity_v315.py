"""v3.0.15: piste d'audit des correspondances, sans inférer d'ISIN depuis un ticker.

Les attestations sont manuelles et exigent une référence vérifiable. Elles ne
modifient jamais automatiquement le cours ni le ticker de récupération.
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd

REVIEW_COLUMNS = ['symbol', 'provider_symbol', 'statut_api', 'priorite',
                  'nom_instrument', 'classe_actif', 'place_cotation',
                  'ticker_candidat', 'source_identite', 'date_verification',
                  'decision', 'commentaire']
DECISIONS = {'', 'A_VERIFIER', 'CONFIRME_MANUELLEMENT', 'REJETE'}


def build_identity_worklist(diagnostic: pd.DataFrame) -> pd.DataFrame:
    if not {'symbol', 'provider_symbol', 'statut'}.issubset(diagnostic.columns):
        raise ValueError('Diagnostic incomplet : symbol, provider_symbol, statut requis')
    if diagnostic['symbol'].isna().any() or diagnostic['symbol'].astype(str).str.strip().eq('').any():
        raise ValueError('ISIN / identifiant vide')
    if diagnostic['symbol'].astype(str).str.strip().duplicated().any():
        raise ValueError('Identifiants dupliqués')
    rows = []
    for r in diagnostic.to_dict('records'):
        status = str(r['statut']).strip()
        priority = ('1_NON_MAPPE' if status == 'NON_MAPPE' else
                    '2_ERREUR_FOURNISSEUR' if status == 'ECHEC_COURS' else
                    '3_IDENTITE_A_VERIFIER' if status in {'OK', 'OK_DECALE'} else
                    '4_AUTRE')
        rows.append({'symbol': str(r['symbol']).strip(),
                     'provider_symbol': '' if pd.isna(r['provider_symbol']) else str(r['provider_symbol']).strip(),
                     'statut_api': status, 'priorite': priority,
                     'nom_instrument': '', 'classe_actif': '', 'place_cotation': '',
                     'ticker_candidat': '', 'source_identite': '',
                     'date_verification': '', 'decision': 'A_VERIFIER', 'commentaire': ''})
    return pd.DataFrame(rows, columns=REVIEW_COLUMNS).sort_values(['priorite', 'symbol']).reset_index(drop=True)


def validate_identity_reviews(reviews: pd.DataFrame, diagnostic: pd.DataFrame) -> pd.DataFrame:
    """Vérifie les attestations documentées; n'implique aucune certification fournisseur."""
    if not set(REVIEW_COLUMNS).issubset(reviews.columns):
        raise ValueError('Colonnes de revue manquantes')
    if not {'symbol', 'provider_symbol', 'statut'}.issubset(diagnostic.columns):
        raise ValueError('Diagnostic incomplet')
    df = reviews[REVIEW_COLUMNS].fillna('').astype(str).copy()
    for c in REVIEW_COLUMNS:
        df[c] = df[c].str.strip()
    if df.symbol.eq('').any() or df.symbol.duplicated().any():
        raise ValueError('Identifiants de revue vides ou dupliqués')
    expected = diagnostic.set_index('symbol')
    if expected.index.duplicated().any() or set(df.symbol) != set(expected.index.astype(str)):
        raise ValueError('La revue ne correspond pas exactement au diagnostic courant')
    if not df.decision.isin(DECISIONS).all():
        raise ValueError('Décision inconnue')
    for r in df.itertuples(index=False):
        old = expected.loc[r.symbol]
        old_ticker = '' if pd.isna(old['provider_symbol']) else str(old['provider_symbol']).strip()
        if r.provider_symbol != old_ticker or r.statut_api != str(old['statut']).strip():
            raise ValueError(f'Diagnostic modifié pour {r.symbol} : régénérer la revue')
        if r.decision == 'CONFIRME_MANUELLEMENT':
            if not all([r.nom_instrument, r.place_cotation, r.ticker_candidat,
                        r.source_identite, r.date_verification]):
                raise ValueError(f'Preuves insuffisantes pour {r.symbol}')
            try:
                pd.Timestamp(r.date_verification).date()
            except (ValueError, TypeError, OverflowError):
                raise ValueError(f'Date de vérification invalide pour {r.symbol}') from None
    df['identite_confirmee_manuellement'] = df.decision.eq('CONFIRME_MANUELLEMENT')
    df['identite_certifiee_fournisseur'] = False
    return df


def export_identity_worklist(diagnostic_path, destination):
    diag = pd.read_csv(diagnostic_path, dtype=str, encoding='utf-8-sig').fillna('')
    worklist = build_identity_worklist(diag)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    worklist.to_csv(target, index=False, encoding='utf-8-sig')
    return worklist


def export_review_results(review_path, diagnostic_path, destination):
    review = pd.read_csv(review_path, dtype=str, encoding='utf-8-sig').fillna('')
    diagnostic = pd.read_csv(diagnostic_path, dtype=str, encoding='utf-8-sig').fillna('')
    validated = validate_identity_reviews(review, diagnostic)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    validated.to_csv(target, index=False, encoding='utf-8-sig')
    return validated
