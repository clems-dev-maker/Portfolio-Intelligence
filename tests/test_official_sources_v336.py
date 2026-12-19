import pandas as pd
from portfolio_intelligence.official_sources import SOURCES, source_catalog, COLUMNS
from portfolio_intelligence.etf_evidence import source_status

def test_catalog_scope_and_no_promotion():
    audit = pd.DataFrame({'symbol':list(SOURCES)+['OTHER'], 'factor':['Quality','Growth','Momentum','Value','Low Volatility','Other'], 'certification':['NON_CERTIFIEE']*6})
    original = audit.copy(deep=True)
    result = source_catalog(audit)
    assert len(result)==5
    assert result.reference_status.eq('REFERENCE_OFFICIELLE_IDENTIFIEE').all()
    pd.testing.assert_frame_equal(audit, original)
    assert 'certification' not in result.columns

def test_domains_and_replication():
    for issuer, benchmark, day, url, replication in SOURCES.values():
        assert source_status(url,issuer)=='DOMAINE_COHERENT'
    assert SOURCES['QZCASE000948'][-1]=='SYNTHETIQUE'

def test_conflict_and_empty():
    audit=pd.DataFrame({'symbol':['QZCASE000237'],'factor':['À vérifier']})
    assert source_catalog(audit).reference_status.iloc[0]=='IDENTITE_LOCALE_A_VERIFIER'
    assert list(source_catalog(audit.iloc[:0]).columns)==COLUMNS
