import pandas as pd
import pytest
from portfolio_intelligence.market_certification_v318 import prepare_certification_review, audit_certification_review, export_certification_review


def diagnostic():
    return pd.DataFrame([{'symbol': 'QZCASE000823', 'variante_testee': 'TSTN',
        'ticker_source': 'ticker_candidat', 'statut_test': 'COURS_DISPONIBLE_NON_CERTIFIE',
        'cours_brut': '42.50', 'devise': 'USD'}])


def test_review_never_auto_certifies():
    review = prepare_certification_review(diagnostic())
    assert review.iloc[0]['decision_humaine'] == 'A_VERIFIER'
    assert audit_certification_review(review).iloc[0]['utilisable_pour_valorisation'] == False


def test_documented_remains_not_certified():
    review = prepare_certification_review(diagnostic())
    review.loc[0, ['nom_instrument_verifie', 'isin_verifie', 'place_cotation_verifiee',
        'devise_verifiee', 'source_officielle_url', 'date_verification', 'decision_humaine']] = [
        'Instrument', 'QZCASE000823', 'XETRA', 'USD', 'https://example.org', '2026-11-12', 'CONFIRME']
    result = audit_certification_review(review).iloc[0]
    assert result['statut_audit'] == 'DOCUMENTE_A_CONTROLER'
    assert not result['utilisable_pour_valorisation']


def test_mismatch_detected():
    review = prepare_certification_review(diagnostic())
    review.loc[0, 'decision_humaine'] = 'CONFIRME'
    review.loc[0, 'isin_verifie'] = 'OTHER'
    for col in ('nom_instrument_verifie', 'place_cotation_verifiee', 'devise_verifiee', 'source_officielle_url', 'date_verification'):
        review.loc[0, col] = 'USD' if col == 'devise_verifiee' else 'https://example.org'
    assert audit_certification_review(review).iloc[0]['statut_audit'] == 'INCOHERENT'


def test_no_overwrite(tmp_path):
    src, dst = tmp_path / 'diag.csv', tmp_path / 'review.csv'
    diagnostic().to_csv(src, index=False)
    export_certification_review(src, dst)
    with pytest.raises(FileExistsError):
        export_certification_review(src, dst)
