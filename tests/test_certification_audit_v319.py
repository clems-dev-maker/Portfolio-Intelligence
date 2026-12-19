import pandas as pd
import pytest
from portfolio_intelligence.certification_audit_v319 import audit_review_v319, export_review_audit_v319
from portfolio_intelligence.market_certification_v318 import REVIEW_COLUMNS


def sample():
    r = dict.fromkeys(REVIEW_COLUMNS, '')
    r.update(symbol='QZCASE005012', variante_testee='TSTX', nom_instrument_verifie='Test Issuer',
             isin_verifie='QZCASE005012', place_cotation_verifiee='NYSE', devise='USD',
             devise_verifiee='USD', source_officielle_url='https://issuer.example/fixture',
             date_verification='2026-11-17', decision_humaine='A_VERIFIER',
             statut_certification='NON_CERTIFIE')
    return pd.DataFrame([r])


def test_clean_record_has_no_structural_flags():
    assert audit_review_v319(sample()).empty


def test_shifted_fields_and_mismatch():
    f = sample()
    f.loc[0, 'isin_verifie'] = 'QZCASE005020'
    f.loc[0, 'place_cotation_verifiee'] = 'USD'
    f.loc[0, 'devise_verifiee'] = 'https://issuer.example/fixture'
    f.loc[0, 'source_officielle_url'] = ''
    flags = set(audit_review_v319(f)['code'])
    assert {'ISIN_DIVERGENT', 'PLACE_SUSPECTE', 'DEVISE_SUSPECTE', 'SOURCE_MANQUANTE'} <= flags


def test_no_overwrite_and_preserve_input(tmp_path):
    source, output = tmp_path/'review.csv', tmp_path/'audit.csv'
    sample().to_csv(source, index=False)
    original = source.read_bytes()
    export_review_audit_v319(source, output)
    assert source.read_bytes() == original
    with pytest.raises(FileExistsError):
        export_review_audit_v319(source, output)


def test_crypto_no_isin_not_falsely_flagged():
    f = sample()
    f.loc[0, 'symbol'] = 'TSTCOIN'
    f.loc[0, 'isin_verifie'] = ''
    f.loc[0, 'place_cotation_verifiee'] = 'Cryptoactif — plateforme'
    assert 'ISIN_VERIFIE_MANQUANT' not in set(audit_review_v319(f)['code'])
