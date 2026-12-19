from zipfile import ZipFile
import pytest
from portfolio_intelligence.release import generate_demo, release_audit
from portfolio_intelligence.imports.trade_republic import load_transactions
from portfolio_intelligence.imports.net_worth_pdf import load_net_worth


def test_demo(tmp_path):
    a,b = generate_demo(tmp_path/'a')
    c,d = generate_demo(tmp_path/'b')
    assert a.read_bytes()==c.read_bytes()
    assert b.read_bytes()==d.read_bytes()
    assert len(load_transactions(a))==5
    assert load_net_worth(b).total_value==1200
    with pytest.raises(FileExistsError): generate_demo(tmp_path/'a')


def test_incomplete_release(tmp_path):
    p=tmp_path/'a.zip'
    with ZipFile(p,'w') as z: z.writestr('README.md','demo')
    assert release_audit(p)['status']=='BLOQUE'


def test_release_manifest(tmp_path):
    from pathlib import Path
    from portfolio_intelligence.release import write_manifest
    root=Path(__file__).resolve().parents[1]
    p=tmp_path/'a.zip'
    with ZipFile(p,'w') as z:
        for n in ['README.md','pyproject.toml','requirements.txt','main.py','create_zip.py','.gitignore','src/portfolio_intelligence/release.py','tests/test_release_v342.py','docs/ROADMAP.md','CHANGELOG.md','SECURITY.md','constraints-local.txt','.github/workflows/ci.yml','docs/ARCHITECTURE.md','docs/RELEASE_CHECKLIST.md','migrate_heuristics.py','src/portfolio_intelligence/private_heuristics.py']:
            z.write(root/n,n)
    result=write_manifest(p,tmp_path/'manifest.json')
    assert result['status']=='REVUE_HUMAINE_REQUISE'
    assert len(result['files'])==17
    with pytest.raises(FileExistsError): write_manifest(p,tmp_path/'manifest.json')
