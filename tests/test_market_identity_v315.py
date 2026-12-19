import pandas as pd
import pytest
from portfolio_intelligence.market_identity_v315 import build_identity_worklist, validate_identity_reviews


def diagnostic():
    return pd.DataFrame([{'symbol':'QZCASE001136','provider_symbol':'TSTB','statut':'ECHEC_COURS'},
                         {'symbol':'QZCASE005053','provider_symbol':'','statut':'NON_MAPPE'},
                         {'symbol':'QZCASE005061','provider_symbol':'TSTA','statut':'OK_DECALE'}])


def test_priorities_and_no_automatic_certification():
    df = build_identity_worklist(diagnostic())
    assert df.priorite.tolist() == ['1_NON_MAPPE','2_ERREUR_FOURNISSEUR','3_IDENTITE_A_VERIFIER']
    validated = validate_identity_reviews(df, diagnostic())
    assert not validated.identite_confirmee_manuellement.any()
    assert not validated.identite_certifiee_fournisseur.any()


def test_manual_confirmation_requires_documented_evidence():
    df = build_identity_worklist(diagnostic())
    df.loc[0, 'decision'] = 'CONFIRME_MANUELLEMENT'
    with pytest.raises(ValueError, match='Preuves insuffisantes'):
        validate_identity_reviews(df, diagnostic())
    for col, val in {'nom_instrument':'Instrument A', 'place_cotation':'XETRA',
                     'ticker_candidat':'AAA.DE', 'source_identite':'https://example.org/prospectus',
                     'date_verification':'2026-11-12'}.items():
        df.loc[0, col] = val
    result = validate_identity_reviews(df, diagnostic())
    assert result.identite_confirmee_manuellement.sum() == 1
    assert not result.identite_certifiee_fournisseur.any()


def test_rejects_modified_mapping_and_duplicates():
    df = build_identity_worklist(diagnostic())
    df.loc[0,'provider_symbol'] = 'WRONG'
    with pytest.raises(ValueError, match='modifié'):
        validate_identity_reviews(df, diagnostic())
    bad = diagnostic()
    bad.loc[1,'symbol'] = bad.loc[0,'symbol']
    with pytest.raises(ValueError, match='dupliqués'):
        build_identity_worklist(bad)
