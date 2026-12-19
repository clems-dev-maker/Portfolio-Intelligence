from types import SimpleNamespace
import pandas as pd
from portfolio_intelligence.audit_v306 import build_position_review, build_valuation_bridge
from portfolio_intelligence.holdings.engine import reconstruct_holdings


def test_bridge_cash_is_not_added_twice():
    pdf = SimpleNamespace(total_value=3477.41, cash_value=66.26)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame({'amount': [2983.64]}))
    bridge = build_valuation_bridge(pdf, analytics).set_index('controle')
    assert round(bridge.loc['Placements hors liquidités PDF', 'montant_eur'], 2) == 3411.15
    assert round(bridge.loc['Écart PDF moins expositions CSV', 'montant_eur'], 2) == 493.77
    assert bridge.loc['Écart PDF moins expositions CSV', 'statut'] == 'NON_RECONCILIE'
    assert pd.isna(bridge.loc['Plus-values latentes par position', 'montant_eur'])


def test_bridge_missing_cash_is_explicit():
    pdf = SimpleNamespace(total_value=100)
    analytics = SimpleNamespace(class_allocation=pd.DataFrame())
    bridge = build_valuation_bridge(pdf, analytics).set_index('controle')
    assert pd.isna(bridge.loc['Placements hors liquidités PDF', 'montant_eur'])
    assert pd.isna(bridge.loc['Écart PDF moins expositions CSV', 'montant_eur'])


def test_position_review_flags_corporate_action():
    tx = pd.DataFrame({'type': ['BUY', 'SPLIT'], 'symbol': ['AAA', 'AAA'], 'shares': [2., 2.], 'name': ['Test', 'Test']})
    review = build_position_review(reconstruct_holdings(tx))
    assert len(review) == 1
    assert review.iloc[0]['operations_a_verifier'] == 'SPLIT'
    assert 'relevé' in review.iloc[0]['action_recommandee']


def test_position_review_empty_schema():
    tx = pd.DataFrame({'type': ['BUY'], 'symbol': ['AAA'], 'shares': [2.]})
    review = build_position_review(reconstruct_holdings(tx))
    assert review.empty and 'motif' in review.columns
