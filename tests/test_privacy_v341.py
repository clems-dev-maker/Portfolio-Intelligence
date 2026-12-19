from zipfile import ZipFile
from portfolio_intelligence.privacy_guard import audit_archive

def test_private_archive(tmp_path):
    p = tmp_path / 'test.zip'
    with ZipFile(p, 'w') as z:
        z.writestr('data/imports/transactions.csv', 'private')
        z.writestr('src/example.py', 'email = "person' + '@example.org"')
    assert {code for _, code in audit_archive(p)} == {'PATH_FORBIDDEN', 'EMAIL'}

def test_clean_archive(tmp_path):
    p = tmp_path / 'test.zip'
    with ZipFile(p, 'w') as z:
        z.writestr('src/example.py', 'x = 1')
    assert audit_archive(p) == []
