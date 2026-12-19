from hashlib import sha256
import pandas as pd
import pytest
from reportlab.pdfgen import canvas
from portfolio_intelligence.evidence_review import registry_content
from portfolio_intelligence.etf_evidence import COLUMNS

@pytest.mark.parametrize('text,expected', [('QZCASE000716 Fixture Index','MENTIONS_RETROUVEES'),('QZCASE005079 Fixture Index','ISIN_NON_RETROUVE'),('QZCASE000716 Other','MANDAT_NON_RETROUVE'),('', 'PDF_SANS_TEXTE')])
def test_pdf_mentions(tmp_path,text,expected):
    root=tmp_path/'etf_evidence'; root.mkdir(); p=root/'doc.pdf'
    c=canvas.Canvas(str(p)); c.drawString(40,700,text); c.showPage(); c.save()
    rows=pd.DataFrame([['QZCASE000716','registry','https://issuer.example/a',p.name,sha256(p.read_bytes()).hexdigest(),'oui']],columns=COLUMNS)
    assert registry_content(rows,tmp_path,'QZCASE000716','Fixture Index')==expected
    p.write_bytes(b'changed')
    assert registry_content(rows,tmp_path,'QZCASE000716','Fixture Index')=='EMPREINTE_DIFFERENTE'

def test_invalid_pdf(tmp_path):
    root=tmp_path/'etf_evidence'; root.mkdir(); p=root/'doc.pdf'; p.write_bytes(b'%PDF-1.4 fake')
    rows=pd.DataFrame([['X','registry','',p.name,sha256(p.read_bytes()).hexdigest(),'oui']],columns=COLUMNS)
    assert registry_content(rows,tmp_path,'X','Index')=='PDF_INEXPLOITABLE'
