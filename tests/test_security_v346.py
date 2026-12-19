from zipfile import ZipFile, ZipInfo
import pytest
from portfolio_intelligence.privacy_guard import audit_archive
from portfolio_intelligence.release import release_audit
from portfolio_intelligence.reports.excel import _freeze_formulas_as_text, _write_df
from openpyxl import Workbook, load_workbook
import pandas as pd

@pytest.mark.parametrize('name', ['src/CON.py','src/AUX.md','src/a\x01.py','src/../a.py'])
def test_unsafe_names(tmp_path,name):
    p=tmp_path/'a.zip'
    with ZipFile(p,'w') as z: z.writestr(name,'text')
    assert audit_archive(p)

def test_invalid_zip(tmp_path):
    p=tmp_path/'a.zip'; p.write_bytes(b'not a zip')
    assert release_audit(p)['status']=='BLOQUE'
    assert audit_archive(p)

def test_special_file(tmp_path):
    p=tmp_path/'a.zip'; entry=ZipInfo('src/a.py'); entry.create_system=3; entry.external_attr=0o010644 << 16
    with ZipFile(p,'w') as z: z.writestr(entry,'text')
    assert audit_archive(p)

def test_archive_budget(tmp_path):
    p=tmp_path/'a.zip'
    with ZipFile(p,'w') as z:
        for i in range(2001): z.writestr(f'src/a{i}.py','')
    assert audit_archive(p)==[('archive','ARCHIVE_LIMIT')]

def test_excel_literal_roundtrip(tmp_path):
    w=Workbook(); _write_df(w.active,pd.DataFrame({'=1+1':['=2+2','#REF!',-10]}))
    _freeze_formulas_as_text(w); p=tmp_path/'a.xlsx'; w.save(p)
    s=load_workbook(p).active
    assert s['A1'].data_type==s['A2'].data_type==s['A3'].data_type=='s'
    assert s['A2'].value=='=2+2' and s['A4'].value==-10
