from datetime import date
import pandas as pd
import pytest
from portfolio_intelligence.market_candidates_v316 import probe_candidates


def reviews():
    return pd.DataFrame([
        {'symbol':'IE1','ticker_candidat':'AAA.DE','decision':'A_VERIFIER'},
        {'symbol':'IE2','ticker_candidat':'','decision':'A_VERIFIER'},
        {'symbol':'IE3','ticker_candidat':'BAD','decision':'A_VERIFIER'},
        {'symbol':'IE4','ticker_candidat':'AAA.DE','decision':'A_VERIFIER'},
        {'symbol':'IE5','ticker_candidat':'FUT','decision':'A_VERIFIER'},
        {'symbol':'IE6','ticker_candidat':'AAA.DE','decision':'REJETE'},
    ])


def test_diagnostics_no_certification_and_cache():
    calls=[]
    def fetcher(ticker):
        calls.append(ticker)
        if ticker=='BAD': raise ValueError('404')
        if ticker=='FUT': return (10,'USD','2026-11-13')
        return (15,'EUR','2026-11-11')
    out=probe_candidates(reviews(),fetcher=fetcher,today=date(2026,11,12))
    assert out.statut_test.tolist()==['COURS_DISPONIBLE_NON_CERTIFIE','SANS_CANDIDAT','ECHEC_FOURNISSEUR','COURS_DISPONIBLE_NON_CERTIFIE','DATE_FUTURE','EXCLU']
    assert calls.count('AAA.DE')==1
    assert not out.identite_certifiee_fournisseur.any()
    assert not out.utilisable_pour_valorisation.any()


def test_old_quotes_and_duplicate_ids():
    one=reviews().iloc[:1].copy()
    out=probe_candidates(one,fetcher=lambda _: (4,'CHF','2026-11-01'),today=date(2026,11,12))
    assert out.iloc[0].statut_test=='COURS_ANCIEN'
    duplicated=pd.concat([one,one],ignore_index=True)
    with pytest.raises(ValueError,match='dupliqués'):
        probe_candidates(duplicated)
