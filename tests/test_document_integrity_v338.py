import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from portfolio_intelligence.document_integrity import documentary_catalog
from portfolio_intelligence.source_archive import archive_reference
from portfolio_intelligence.official_sources import SOURCES

S='QZCASE000948'
def audit(*symbols):
    return pd.DataFrame([{'symbol':s,'factor':'Momentum'} for s in symbols])
def fixture(tmp_path):
    p=tmp_path/'doc.pdf'; c=Canvas(str(p)); c.drawString(20,700, f'{S} Fixture Issuer Fixture Benchmark Momentum 15/06/2024 synthetic'); c.save(); return p

def test_missing(tmp_path):
    r=documentary_catalog(audit(S),tmp_path).iloc[0]
    assert r.integrity=='ABSENTE' and r.certification=='NON_CERTIFIE'
    assert r.exposure_basis=='INDICE_ECONOMIQUE'

def test_mentions(tmp_path):
    archive_reference(tmp_path,S,fixture(tmp_path))
    r=documentary_catalog(audit(S),tmp_path).iloc[0]
    assert all(r[k]=='RETROUVEE' for k in ['issuer_mention','benchmark_mention','isin_mention','reference_date_mention','replication_mention'])
    assert r.certification=='NON_CERTIFIE'

def test_duplicate_and_tamper(tmp_path):
    other='QZCASE000237'; p=fixture(tmp_path)
    digest=archive_reference(tmp_path,S,p); archive_reference(tmp_path,other,p)
    assert set(documentary_catalog(audit(S,other),tmp_path).duplicate_reference)=={'OUI'}
    (tmp_path/'etf_evidence'/f'{S}_reference_{digest}.pdf').write_bytes(b'changed')
    assert documentary_catalog(audit(S),tmp_path).iloc[0].integrity=='EMPREINTE_DIFFERENTE'
