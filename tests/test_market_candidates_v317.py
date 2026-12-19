from datetime import date
import pandas as pd
from portfolio_intelligence.market_candidates_v317 import expand_variants, probe_variant_candidates


def test_variants_and_suffixes():
    assert expand_variants('TSTP FP / TSTG GY') == ['TSTP.PA', 'TSTG.DE']
    assert expand_variants('TSTL LN') == ['TSTL.L']
    assert expand_variants('TSTN') == ['TSTN']


def test_repli_and_no_certification():
    data = pd.DataFrame([
        {'symbol':'IE0000000001','ticker_candidat':'','provider_symbol':'TSTN','decision':'A_VERIFIER'},
        {'symbol':'IE0000000002','ticker_candidat':'TSTP FP / TSTG GY','provider_symbol':'','decision':'A_VERIFIER'},
        {'symbol':'IE0000000003','ticker_candidat':'','provider_symbol':'','decision':'A_VERIFIER'},
    ])
    seen=[]
    def fetch(ticker):
        seen.append(ticker)
        return (10.0,'EUR','2026-11-12')
    result=probe_variant_candidates(data,fetcher=fetch,today=date(2026,11,12))
    assert seen == ['TSTN','TSTP.PA','TSTG.DE']
    assert len(result)==4
    assert result.iloc[0]['ticker_source']=='provider_symbol (repli)'
    assert result.iloc[-1]['statut_test']=='SANS_CANDIDAT'
    assert not result['utilisable_pour_valorisation'].any()
    assert not result['identite_certifiee_fournisseur'].any()


def test_rejected_never_queried():
    data=pd.DataFrame([{'symbol':'ABC','ticker_candidat':'ABC','decision':'REJETE'}])
    result=probe_variant_candidates(data,fetcher=lambda _: (_ for _ in ()).throw(AssertionError('called')))
    assert result.iloc[0]['statut_test']=='EXCLU'
