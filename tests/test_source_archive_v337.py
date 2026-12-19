from pathlib import Path
import pytest
from reportlab.pdfgen.canvas import Canvas
from portfolio_intelligence.source_archive import archive_reference, reference_status
from portfolio_intelligence.official_sources import SOURCES

S = 'QZCASE000237'

def sample(tmp_path):
    p = tmp_path / 'fixture.pdf'
    c = Canvas(str(p)); c.drawString(20, 700, S); c.drawString(20, 680, SOURCES[S][1]); c.save()
    return p

def test_archive(tmp_path):
    assert reference_status(tmp_path, S)[0] == 'ABSENTE'
    p = sample(tmp_path)
    digest = archive_reference(tmp_path, S, p)
    status, actual, name = reference_status(tmp_path, S)
    assert status == 'MENTIONS_RETROUVEES' and actual == digest
    with pytest.raises(ValueError): archive_reference(tmp_path, S, p)
    (tmp_path/'etf_evidence'/name).write_bytes(b'tampered')
    assert reference_status(tmp_path, S)[0] == 'EMPREINTE_DIFFERENTE'

def test_unknown(tmp_path):
    with pytest.raises(ValueError): archive_reference(tmp_path, 'UNKNOWN', sample(tmp_path))

def test_wrong_document(tmp_path):
    p = tmp_path/'wrong.pdf'; c=Canvas(str(p)); c.drawString(20,700,' unrelated '); c.save()
    archive_reference(tmp_path,S,p)
    assert reference_status(tmp_path,S)[0]=='ISIN_NON_RETROUVE'
