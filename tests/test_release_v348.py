from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from portfolio_intelligence.privacy_guard import allowed, audit_archive


def test_sensitive_nested_paths():
    assert not allowed('tests/imports/example.py')
    assert not allowed('docs/Secrets/example.md')


def test_unix_user_path(tmp_path):
    p = tmp_path / 'sample.zip'
    with ZipFile(p, 'w') as z:
        z.writestr('README.md', '/home/' + 'example_user/project')
    assert ('README.md', 'UNIX_USER_PATH') in audit_archive(p)


def test_deterministic_archive(tmp_path):
    import shutil
    root = Path(__file__).resolve().parents[1]
    for name in ('create_zip.py', 'src'):
        source = root / name
        if source.is_dir():
            shutil.copytree(source, tmp_path / name, ignore=shutil.ignore_patterns('__pycache__'))
        else:
            shutil.copyfile(source, tmp_path / name)
    command = [sys.executable, str(tmp_path / 'create_zip.py')]
    subprocess.run(command, check=True)
    archive = tmp_path / 'Portfolio_Intelligence_v3_0_54_1_source.zip'
    with ZipFile(archive) as z:
        assert 'src/portfolio_intelligence/imports/net_worth_pdf.py' in z.namelist()
        assert 'src/portfolio_intelligence/imports/trade_republic.py' in z.namelist()
    first = archive.read_bytes()
    subprocess.run(command, check=True)
    assert first == archive.read_bytes()


def test_source_imports_preserved():
    assert allowed('src/portfolio_intelligence/imports/net_worth_pdf.py')
    assert allowed('src/portfolio_intelligence/imports/trade_republic.py')
    assert not allowed('data/imports/transactions.csv')
    assert not allowed('src/portfolio_intelligence/imports/transactions.csv')


def test_python314_constraints_allowlist():
    from portfolio_intelligence.privacy_guard import allowed

    assert allowed("requirements.txt")
    assert allowed("constraints-local.txt")
    assert allowed("constraints-py314.txt")

    # Vérification du maintien des restrictions de sécurité.
    assert not allowed("constraints-private.txt")
    assert not allowed("data/constraints-py314.txt")
    assert not allowed("private_data/constraints-py314.txt")
    assert not allowed("secrets/constraints-py314.txt")
    assert not allowed("../constraints-py314.txt")
    assert not allowed("transactions.csv")
    assert not allowed("valeur_nette.pdf")
