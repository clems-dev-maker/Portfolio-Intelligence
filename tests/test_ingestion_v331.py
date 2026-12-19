from datetime import date
import pytest
from portfolio_intelligence.evidence_ingestion import ingest
from portfolio_intelligence.etf_evidence import evidence_status, COLUMNS
from portfolio_intelligence.official_etf import read_input

@pytest.fixture
def args(tmp_path):
    p=tmp_path/'source.pdf'; p.write_bytes(b'%PDF-1.4\nfixture')
    h=tmp_path/'source.csv'; h.write_text('constituent_id,weight_pct\nA,60\nB,40\n')
    return dict(folder=tmp_path/'imports',symbol='QZCASE000716',issuer='Fixture Issuer',benchmark='Fixture',registry_url='https://issuer.example/a',publication_date='2026-11-01',registry_file=p,holdings_url='https://issuer.example/b',as_of='2026-11-01',holdings_file=h,today=date(2026,11,30))

def test_ingest(args):
    assert ingest(**args)['weight_sum_pct']=='100'
    f=args['folder']; rows=read_input(f/'etf_evidence_manifest.csv',COLUMNS)
    assert evidence_status(rows[rows.kind.eq('registry')],args['registry_url'],f)=='EMPREINTE_OK'
    (f/'etf_evidence'/rows.iloc[0].filename).write_bytes(b'changed')
    assert evidence_status(rows[rows.kind.eq('registry')],args['registry_url'],f)=='EMPREINTE_DIFFERENTE'
    with pytest.raises(ValueError): ingest(**args)

@pytest.mark.parametrize('content',['A,101','A,NaN','A,50\nA,50','A,-1','A,inf','A,60\nB,60'])
def test_invalid_weights(args,content):
    args['holdings_file'].write_text('constituent_id,weight_pct\n'+content+'\n')
    with pytest.raises(ValueError): ingest(**args)
    assert not args['folder'].exists()

@pytest.mark.parametrize('key,value',[('symbol','QZCASE005078'),('as_of','2027-01-01'),('publication_date','2020-01-01'),('holdings_url','https://issuer.example.evil.org/a')])
def test_invalid_metadata(args,key,value):
    args[key]=value
    with pytest.raises(ValueError): ingest(**args)
    assert not args['folder'].exists()

def test_partial(args):
    args['holdings_file'].write_text('constituent_id,weight_pct\nA,60\n')
    assert ingest(**args)['weight_sum_pct']=='60'
