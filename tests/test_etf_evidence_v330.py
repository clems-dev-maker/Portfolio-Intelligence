from hashlib import sha256
import pandas as pd
import pytest
from portfolio_intelligence.etf_evidence import source_status, evidence_status, COLUMNS

@pytest.mark.parametrize('url,expected', [('https://www.issuer.example/a','DOMAINE_COHERENT'),('https://issuer.example.evil.org','DOMAINE_NON_RECONNU'),('https://evilissuer.example','DOMAINE_NON_RECONNU'),('http://issuer.example','URL_INVALIDE'),('https://x' + '@issuer.example','URL_INVALIDE'),('https://issuer.example:81','URL_INVALIDE')])
def test_domain(url,expected):
    assert source_status(url,'Fixture Issuer') == expected

def test_evidence(tmp_path):
    root=tmp_path/'etf_evidence'; root.mkdir(); p=root/'doc.pdf'; p.write_bytes(b'fixture')
    url='https://issuer.example/a'
    rows=pd.DataFrame([['X','registry',url,p.name,sha256(b'fixture').hexdigest(),'oui']],columns=COLUMNS)
    assert evidence_status(rows,url,tmp_path)=='REVUE_DECLAREE'
    assert evidence_status(rows,'https://issuer.example/b',tmp_path)=='URL_INCOHERENTE'
    assert evidence_status(pd.concat([rows,rows]),url,tmp_path)=='DOUBLON'
    p.write_bytes(b'changed')
    assert evidence_status(rows,url,tmp_path)=='EMPREINTE_DIFFERENTE'
    rows.loc[0,'filename']='../doc.pdf'
    assert evidence_status(rows,url,tmp_path)=='CHEMIN_INVALIDE'
