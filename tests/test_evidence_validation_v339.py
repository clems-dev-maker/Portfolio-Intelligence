import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from portfolio_intelligence.evidence_validation import validation_catalog
from portfolio_intelligence.source_archive import archive_reference
S='QZCASE000948'
O='QZCASE000237'
def result(tmp): return validation_catalog(pd.DataFrame({'symbol':[S]}),tmp).iloc[0]
def pdf(tmp,text):
    p=tmp/'sample.pdf'; c=Canvas(str(p)); c.drawString(20,700,text); c.save(); return p
def test_absent(tmp_path): assert result(tmp_path).validation=='ABSENTE'
def test_matching(tmp_path):
    archive_reference(tmp_path,S,pdf(tmp_path,f'{S} Fixture Issuer Fixture Benchmark Momentum 15/06/2024 synthetic'))
    r=result(tmp_path); assert r.validation=='REVUE_HUMAINE_REQUISE' and r.certification=='NON_CERTIFIE'
def test_missing_date(tmp_path):
    archive_reference(tmp_path,S,pdf(tmp_path,f'{S} Fixture Issuer Fixture Benchmark Momentum synthetic'))
    assert result(tmp_path).validation=='MENTIONS_INSUFFISANTES'
def test_duplicate(tmp_path):
    p=pdf(tmp_path,f'{S} Fixture Issuer Fixture Benchmark Momentum 15/06/2024 synthetic'); archive_reference(tmp_path,S,p); archive_reference(tmp_path,O,p)
    assert result(tmp_path).validation=='DOUBLON_A_REVOIR'
def test_tamper(tmp_path):
    digest=archive_reference(tmp_path,S,pdf(tmp_path,S)); (tmp_path/'etf_evidence'/f'{S}_reference_{digest}.pdf').write_bytes(b'bad')
    assert result(tmp_path).validation=='INTEGRITE_INSUFFISANTE'
