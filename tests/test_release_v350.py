from zipfile import ZipFile
import pytest
from portfolio_intelligence.privacy_guard import allowed, audit_archive

@pytest.mark.parametrize('value,label', [('AK'+'IA'+'X'*16,'AWS_ACCESS_KEY'), ('Bearer '+'x'*30,'BEARER_LITERAL')])
def test_extra_secret_patterns(tmp_path,value,label):
    p=tmp_path/'sample.zip'
    with ZipFile(p,'w') as z:
        z.writestr('README.md',value)
    assert ('README.md',label) in audit_archive(p)

def test_delete_control_character():
    assert not allowed('src/a\x7f.py')
