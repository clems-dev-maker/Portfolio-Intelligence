"""Contrôles de cohérence des agrégats, sans inventer de cours historiques."""
from __future__ import annotations
from dataclasses import dataclass
import math
import pandas as pd

@dataclass(frozen=True)
class ReconciliationResult:
    checks: pd.DataFrame
    summary: str


def reconcile(transactions, net_worth, metrics, analytics, performance, holdings=None, tolerance=0.02):
    rows = []
    def add(code, observed, expected, status, note):
        rows.append(dict(code=code, observed=observed, expected=expected, status=status, note=note))
    value = float(metrics.portfolio_value)
    invested = float(metrics.invested_estimate)
    pnl = float(metrics.pnl_estimate)
    add('PDF_VS_DASHBOARD', value, float(net_worth.total_value),
        'OK' if math.isclose(value, float(net_worth.total_value), abs_tol=tolerance) else 'ECART',
        'La valeur du dashboard doit correspondre au total extrait du PDF.')
    # Rapprochement par compartiment : les plus-values latentes sont déjà
    # incluses dans la valeur de marché des titres et ne sont jamais ajoutées.
    components = (
        ('TITRES_COTES_PDF', 'account_value', 'Compte-titres cotés'),
        ('NON_COTE_PDF', 'non_listed_value', 'Private markets'),
        ('OBLIGATIONS_PDF', 'bonds_value', 'Obligations'),
        ('CRYPTO_PDF', 'crypto_value', 'Cryptomonnaies'),
        ('CASH_PDF', 'cash_value', 'Liquidités'),
    )
    known = []
    for code, attr, label in components:
        amount = getattr(net_worth, attr, None)
        if amount is None:
            add(code, None, None, 'NON_VERIFIABLE', f'{label} absent du PDF ou non extrait.')
        else:
            known.append(float(amount))
            add(code, float(amount), None, 'INFO', f'{label} : valeur officielle du PDF, pas une estimation du CSV.')
    if len(known) == len(components):
        total_parts = sum(known)
        add('PDF_COMPONENTS_TOTAL', round(total_parts, 2), value,
            'OK' if math.isclose(total_parts, value, abs_tol=tolerance) else 'ECART',
            'Somme des cinq compartiments du relevé officiel.')
    else:
        add('PDF_COMPONENTS_TOTAL', None, value, 'NON_VERIFIABLE',
            'Une ou plusieurs poches du PDF ne sont pas disponibles.')
    if getattr(net_worth, 'cash_value', None) is not None:
        securities = value - float(net_worth.cash_value)
        add('TITRES_HORS_CASH', round(securities, 2), None, 'INFO',
            'Valeur totale des placements, cash exclu ; les gains latents sont déjà inclus.')
    add('PNL_IDENTITY', pnl, value - invested,
        'OK' if math.isclose(pnl, value - invested, abs_tol=tolerance) else 'ECART',
        'Plus-value estimée = valeur totale moins capital net estimé.')
    add('TRANSACTION_COUNT', int(metrics.transaction_count), len(transactions),
        'OK' if metrics.transaction_count == len(transactions) else 'ECART',
        'Nombre de lignes analysées dans le CSV.')
    allocations = analytics.class_allocation
    if not allocations.empty and 'weight' in allocations:
        weight_sum = float(pd.to_numeric(allocations['weight'], errors='coerce').sum())
        add('ALLOCATION_WEIGHTS', weight_sum, 1.0,
            'OK' if math.isclose(weight_sum, 1.0, abs_tol=1e-6) else 'ECART',
            'Somme des poids des classes d’actifs (base estimée).')
    else:
        add('ALLOCATION_WEIGHTS', None, 1.0, 'NON_VERIFIABLE', 'Aucune allocation disponible.')
    monthly = performance.monthly_returns
    if not monthly.empty and 'estimated_value' in monthly:
        final = pd.to_numeric(monthly['estimated_value'], errors='coerce').iloc[-1]
        if pd.notna(final) and math.isfinite(float(final)):
            add('MONTHLY_END_VALUE', float(final), value,
                'OK' if math.isclose(float(final), value, abs_tol=tolerance) else 'ECART',
                'Dernière valorisation mensuelle disponible contre le PDF.')
        else:
            add('MONTHLY_END_VALUE', None, value, 'NON_VERIFIABLE',
                'Aucune valorisation de marché mensuelle datée : les seuls flux ne permettent pas de reconstituer la valeur finale.')
    else:
        add('MONTHLY_END_VALUE', None, value, 'NON_VERIFIABLE', 'Historique mensuel absent.')
    add('HISTORICAL_RETURNS', None, None, 'NON_VERIFIABLE',
        'Rendements mensuels, annuels, CAGR, XIRR et benchmark : ne constituent pas une performance historique certifiée sans valorisations datées et flux externes qualifiés.')
    # Audit d'écart : comparer deux bases distinctes sans prétendre qu'elles sont
    # réconciliées. Les flux d'achats/ventes ne sont pas des cours de clôture.
    if not allocations.empty and 'amount' in allocations:
        allocation_total = float(pd.to_numeric(allocations['amount'], errors='coerce').fillna(0).sum())
        add('ALLOCATION_ESTIMATED_TOTAL', round(allocation_total, 2), value, 'INFO',
            'Total des expositions calculées à partir des flux, comparé à la valeur nette officielle ; bases non équivalentes.')
        add('ALLOCATION_UNEXPLAINED_GAP', round(value - allocation_total, 2), 0.0,
            'NON_VERIFIABLE', 'Écart descriptif uniquement : impossible de l’attribuer au cash, aux cours ou aux plus-values sans valorisation par position.')
    else:
        add('ALLOCATION_UNEXPLAINED_GAP', None, 0.0, 'NON_VERIFIABLE',
            'Allocation indisponible ; écart impossible à calculer.')
    add('UNREALIZED_PNL_BY_POSITION', None, None, 'NON_VERIFIABLE',
        'Plus-values latentes non certifiables sans prix de revient ajusté et valeur de marché par ligne.')
    add('PORTFOLIO_PNL_NOT_CERTIFIED', pnl, None, 'INFO',
        'La différence patrimoine moins capital investi estimé n’est pas une plus-value latente certifiée.')
    add('ALLOCATION_MARKET_VALUES', None, value, 'NON_VERIFIABLE',
        'Les allocations sont dérivées des flux BUY/SELL, non de prix de marché par ligne ; elles ne prouvent pas la répartition actuelle.')
    if holdings is not None and hasattr(holdings, 'review_positions'):
        n = len(holdings.review_positions)
        add('HOLDINGS_REVIEW', n, 0, 'A_VERIFIER' if n else 'OK',
            'Positions signalées par le moteur de reconstruction.')
    checks = pd.DataFrame(rows, columns=['code', 'observed', 'expected', 'status', 'note'])
    n_bad = int(checks.status.eq('ECART').sum())
    n_review = int(checks.status.eq('A_VERIFIER').sum())
    n_unknown = int(checks.status.eq('NON_VERIFIABLE').sum())
    return ReconciliationResult(checks, f'{n_bad} écart(s) | {n_review} contrôle(s) à vérifier | {n_unknown} non vérifiable(s)')
