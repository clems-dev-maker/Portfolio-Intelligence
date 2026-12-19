from hashlib import sha256
import pandas as pd
import pytest
from portfolio_intelligence.evidence_integration import compare_holdings
from portfolio_intelligence.etf_evidence import COLUMNS

@pytest.mark.parametrize('content,expected',[
 ('A,60\nB,40','CONCORDANCE_OK'),('b,40.0\na,60.00','CONCORDANCE_OK'),
 ('A,50\nB,50','CONTRADICTION'),('A,60\nC,40','CONTRADICTION'),
 ('A,60','CONTRADICTION'),('A,60\nA,40','CONTENU_INVALIDE'),
 ('A,NaN','CONTENU_INVALIDE'),('A,101','CONTENU_INVALIDE'),
 ('A,-1','CONTENU_INVALIDE'),('A,60,extra','CONTENU_INVALIDE')])
def test_comparison(tmp_path,content,expected):
    root=tmp_path/'etf_evidence'; root.mkdir()
    data=('constituent_id,weight_pct\n'+content+'\n').encode()
    (root/'doc.csv').write_bytes(data)
    manifest=pd.DataFrame([['X','holdings','https://issuer.example/a','doc.csv',sha256(data).hexdigest(),'oui']],columns=COLUMNS)
    rows=pd.DataFrame({'constituent_id':['A','B'],'weight_pct':['60','40']})
    assert compare_holdings(rows,manifest,tmp_path)==expected
    (root/'doc.csv').write_bytes(b'changed')
    assert compare_holdings(rows,manifest,tmp_path)=='EMPREINTE_DIFFERENTE'
