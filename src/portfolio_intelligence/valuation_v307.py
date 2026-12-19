"""Valorisation explicite v3.0.7 : aucun cours ni prix de revient n'est deviné.

Fichier facultatif data/imports/valorisations_positions.csv :
 symbol,market_price_eur,cost_basis_per_unit_eur,as_of
Les prix sont unitaires, en EUR. Le PRU est ajusté des opérations sur titres.
"""
from pathlib import Path
import math
import pandas as pd
from .demo import pdf_status

COLUMNS = ['symbol', 'name', 'quantity_reconstructed', 'market_price_eur',
           'cost_basis_per_unit_eur', 'market_value_eur', 'cost_basis_eur',
           'unrealized_pnl_eur', 'as_of', 'status', 'note']


def value_positions(holdings, snapshot: pd.DataFrame | None, net_worth) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie détail et synthèse ; une couverture partielle n'est jamais dite réconciliée."""
    positions = holdings.open_positions.copy()
    if snapshot is None:
        snapshot = pd.DataFrame(columns=['symbol', 'market_price_eur', 'cost_basis_per_unit_eur', 'as_of'])
    required = {'symbol', 'market_price_eur', 'cost_basis_per_unit_eur', 'as_of'}
    if not required.issubset(snapshot.columns):
        raise ValueError('Colonnes valorisation manquantes : ' + ', '.join(sorted(required - set(snapshot.columns))))
    snap = snapshot.copy()
    snap['symbol'] = snap['symbol'].astype(str).str.strip()
    if snap.symbol.eq('').any() or snap.symbol.duplicated().any():
        raise ValueError('Identifiants vides ou doublons dans les valorisations.')
    for col in ('market_price_eur', 'cost_basis_per_unit_eur'):
        snap[col] = pd.to_numeric(snap[col], errors='coerce')
        if snap[col].notna().any() and ((snap[col].dropna() < 0) | ~snap[col].dropna().map(math.isfinite)).any():
            raise ValueError(f'Valeur négative ou non finie interdite : {col}')
    if snap['market_price_eur'].notna().any() and snap.loc[snap['market_price_eur'].notna(), 'market_price_eur'].le(0).any():
        raise ValueError('Cours de marché nul interdit.')
    snap['as_of'] = pd.to_datetime(snap['as_of'], errors='coerce')
    if snap['as_of'].isna().any():
        raise ValueError('Date de valorisation absente ou invalide.')
    if not snap.empty and snap['as_of'].dt.normalize().nunique() != 1:
        raise ValueError('Dates de cours différentes : utiliser un instantané homogène.')
    detail = positions.merge(snap, on='symbol', how='left', validate='one_to_one')
    for col in ('market_price_eur', 'cost_basis_per_unit_eur'):
        if col not in detail:
            detail[col] = float('nan')
    detail['market_value_eur'] = detail.quantity_reconstructed * detail.market_price_eur
    detail['cost_basis_eur'] = detail.quantity_reconstructed * detail.cost_basis_per_unit_eur
    detail['unrealized_pnl_eur'] = detail.market_value_eur - detail.cost_basis_eur
    # Les opérations complexes requièrent une validation manuelle des quantités et PRU.
    reviewed = detail.get('review_reason', pd.Series('', index=detail.index)).fillna('').astype(str).ne('')
    complete_price = detail.market_price_eur.notna()
    complete_cost = detail.cost_basis_per_unit_eur.notna()
    detail['status'] = 'PRIX_MANQUANT'
    detail.loc[complete_price & ~complete_cost, 'status'] = 'PRU_MANQUANT'
    detail.loc[complete_price & complete_cost, 'status'] = 'CALCULE_A_VERIFIER'
    detail.loc[complete_price & complete_cost & ~reviewed, 'status'] = 'CALCULE'
    detail['note'] = ''
    detail.loc[reviewed, 'note'] = 'Opération sur titres/transfert : vérifier quantité et PRU ajusté'
    detail['as_of'] = detail['as_of'].dt.strftime('%Y-%m-%d')
    for col in COLUMNS:
        if col not in detail:
            detail[col] = None
    detail = detail[COLUMNS]
    valued = detail.loc[complete_price]
    covered = len(valued)
    total = len(detail)
    cash = getattr(net_worth, 'cash_value', None)
    official = getattr(net_worth, 'total_value', None)
    market = float(valued.market_value_eur.sum()) if covered else None
    cost_rows = detail.loc[complete_price & complete_cost]
    pnl = float(cost_rows.unrealized_pnl_eur.sum()) if len(cost_rows) else None
    all_prices = covered == total and total > 0
    all_costs = bool(total) and bool((complete_price & complete_cost).all())
    unresolved = bool(reviewed.any())
    # L'écart n'est interprétable que si toutes les lignes ont un prix.
    residual = float(official - cash - market) if all_prices and official is not None and cash is not None else None
    summary = pd.DataFrame([
        ('Positions ouvertes', total, 'OBSERVE', 'Quantités reconstruites depuis le CSV'),
        ('Positions avec cours EUR', covered, 'OBSERVE', 'Prix fournis explicitement'),
        ('Valeur des positions renseignées', market, 'PARTIEL' if not all_prices else 'CALCULE', 'Aucune estimation des cours absents'),
        ('Prix de revient des lignes renseignées', float(cost_rows.cost_basis_eur.sum()) if len(cost_rows) else None, 'PARTIEL' if not all_costs else 'CALCULE', 'PRU explicitement fourni et ajusté'),
        ('Plus-value latente des lignes renseignées', pnl, 'PARTIEL' if not all_costs else 'CALCULE_A_VERIFIER' if unresolved else 'CALCULE', 'Hors dividendes et frais non intégrés au PRU'),
        ('Liquidités PDF', cash, pdf_status(net_worth) if cash is not None else 'NON_VERIFIABLE', 'Déjà incluses dans le patrimoine'),
        ('Patrimoine PDF', official, pdf_status(net_worth) if official is not None else 'NON_VERIFIABLE', 'Référence de comparaison'),
        ('Écart PDF moins cash moins positions', residual, 'NON_VERIFIABLE' if residual is None else 'A_VERIFIER', 'Ne pas qualifier automatiquement cet écart de gain ou perte'),
    ], columns=['controle', 'montant', 'statut', 'interpretation'])
    return detail, summary


def write_valuation_v307(holdings, net_worth, import_dir: str | Path, export_dir: str | Path):
    source = Path(import_dir) / 'valorisations_positions.csv'
    snapshot = pd.read_csv(source) if source.exists() else None
    detail, summary = value_positions(holdings, snapshot, net_worth)
    target = Path(export_dir)
    target.mkdir(parents=True, exist_ok=True)
    detail.to_csv(target / 'valorisation_positions_v307.csv', index=False, encoding='utf-8-sig')
    summary.to_csv(target / 'synthese_valorisation_v307.csv', index=False, encoding='utf-8-sig')
    return detail, summary
