"""Audits v3.0.6 : faits observables, écarts descriptifs et actions de revue.

Aucune plus-value latente ou valorisation par titre n'est inférée des flux CSV.
"""
from pathlib import Path
import pandas as pd
from .demo import pdf_status

ADJUSTMENTS = ('SPLIT', 'MERGER', 'MERGER_CANCELLED', 'FREE_RECEIPT', 'FREE_DELIVERY', 'CORRECTION')


def build_position_review(holdings) -> pd.DataFrame:
    """Liste actionnable des seules positions à revoir, sans masquer les motifs."""
    columns = ['symbol', 'name', 'quantity_reconstructed', 'status', 'operations_a_verifier', 'motif', 'action_recommandee']
    if holdings is None or holdings.review_positions.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for _, position in holdings.review_positions.iterrows():
        ops = [op for op in ADJUSTMENTS if abs(float(position.get(op, 0) or 0)) > 1e-5]
        qty = float(position['quantity_reconstructed'])
        reasons = []
        if ops:
            reasons.append('Mouvement non standard : ' + ', '.join(ops))
        if qty < -1e-5:
            reasons.append('Quantité reconstruite négative')
        rows.append({
            'symbol': position['symbol'], 'name': position.get('name', ''),
            'quantity_reconstructed': qty, 'status': position['status'],
            'operations_a_verifier': ', '.join(ops),
            'motif': ' ; '.join(reasons),
            'action_recommandee': 'Comparer les quantités et événements avec le relevé du courtier ; vérifier dates et ratios de conversion.',
        })
    return pd.DataFrame(rows, columns=columns)


def build_valuation_bridge(net_worth, analytics) -> pd.DataFrame:
    """Rapprochement descriptif entre la valeur PDF et les expositions CSV."""
    value = float(net_worth.total_value)
    cash = getattr(net_worth, 'cash_value', None)
    allocations = getattr(analytics, 'class_allocation', pd.DataFrame())
    estimated = None
    if allocations is not None and not allocations.empty and 'amount' in allocations:
        estimated = float(pd.to_numeric(allocations['amount'], errors='coerce').fillna(0).sum())
    rows = [
        ('Patrimoine fictif PDF' if pdf_status(net_worth) == 'FICTIF' else 'Patrimoine officiel PDF', value, pdf_status(net_worth), 'Total du PDF, liquidités incluses'),
        ('Liquidités PDF', float(cash) if cash is not None else None,
         pdf_status(net_worth) if cash is not None else 'NON_VERIFIABLE', 'Composante déjà incluse dans le patrimoine'),
        ('Placements hors liquidités PDF', value - float(cash) if cash is not None else None,
         'CALCULE' if cash is not None else 'NON_VERIFIABLE', 'Patrimoine moins liquidités, sans double comptage'),
        ('Expositions estimées CSV', estimated, 'ESTIME' if estimated is not None else 'NON_VERIFIABLE',
         'Somme des flux reconstitués, pas une valorisation de marché'),
        ('Écart PDF moins expositions CSV', value - estimated if estimated is not None else None,
         'NON_RECONCILIE', 'Différence entre bases non équivalentes ; ne pas interpréter comme une plus-value latente'),
        ('Plus-values latentes par position', None, 'NON_VERIFIABLE',
         'Nécessite valeur de marché et prix de revient ajusté par ligne'),
    ]
    return pd.DataFrame(rows, columns=['controle', 'montant_eur', 'statut', 'interpretation'])


def write_audit_v306(holdings, net_worth, analytics, export_dir: str | Path):
    target = Path(export_dir)
    target.mkdir(parents=True, exist_ok=True)
    positions = target / 'audit_positions_v306.csv'
    bridge = target / 'pont_valorisation_v306.csv'
    build_position_review(holdings).to_csv(positions, index=False, encoding='utf-8-sig')
    build_valuation_bridge(net_worth, analytics).to_csv(bridge, index=False, encoding='utf-8-sig')
    return positions, bridge
