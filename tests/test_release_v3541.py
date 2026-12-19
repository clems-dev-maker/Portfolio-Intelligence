"""Release audits and versioned CI workflow must be independent of private data."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

from portfolio_intelligence import __version__
from portfolio_intelligence.release import source_archive_name
from portfolio_intelligence.private_catalog import SET_KEYS, MAP_KEYS
from portfolio_intelligence.private_heuristics import PUBLIC

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'main.py'


def run_python(args, cwd):
    env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, *args], cwd=cwd, env=env,
                          capture_output=True, text=True, encoding='utf-8', check=False)


@pytest.fixture
def distribution(tmp_path):
    """Build the release from the public tree, not the current runtime data."""
    project = tmp_path / 'project'
    project.mkdir()
    for name in ('src', 'tests', 'docs', '.github'):
        shutil.copytree(ROOT / name, project / name, ignore=shutil.ignore_patterns(
            '__pycache__', '*.pyc', '*.egg-info'))
    for name in ('main.py', 'create_zip.py', 'migrate_catalog.py', 'migrate_heuristics.py',
                 'README.md', 'SECURITY.md', 'CHANGELOG.md', '.gitignore',
                 'pyproject.toml', 'requirements.txt', 'constraints-local.txt', 'constraints-py314.txt'):
        shutil.copyfile(ROOT / name, project / name)
    # Guard the archive builder itself against packaging a private or generated file.
    sentinel = 'SYNTHETIC_LOCAL_' + 'SENTINEL'
    for rel in ('private_data/legacy_catalog.json', 'private_data/legacy_heuristics.json',
                'data/imports/transactions.csv', 'data/exports/rapport_portefeuille.pdf'):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sentinel, encoding='utf-8')
    result = run_python([str(project / 'create_zip.py')], project)
    assert result.returncode == 0, result.stderr
    archive = project / source_archive_name()
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert not any(n.startswith(('private_data/', 'data/')) for n in z.namelist())
        assert not any(sentinel.encode('utf-8') in z.read(n) for n in z.namelist())
    return archive


@pytest.mark.parametrize('state', ['absent', 'invalid', 'valid'])
def test_release_commands_do_not_load_private_config(tmp_path, distribution, state):
    cwd = tmp_path / 'runtime'
    cwd.mkdir()
    folder = cwd / 'private_data'
    if state != 'absent':
        folder.mkdir()
        catalog = ({**{k: [] for k in SET_KEYS}, **{k: {} for k in MAP_KEYS}}
                   if state == 'valid' else 'SYNTHETIC_INVALID_CATALOG')
        heuristics = PUBLIC if state == 'valid' else 'SYNTHETIC_INVALID_HEURISTICS'
        # Invalid scenario is deliberately malformed JSON, not actual user data.
        for filename, value in (('legacy_catalog.json', catalog), ('legacy_heuristics.json', heuristics)):
            (folder / filename).write_text(json.dumps(value) if state == 'valid' else value,
                                           encoding='utf-8')
    snapshots = {p.name: p.read_bytes() for p in folder.iterdir()} if folder.exists() else {}
    manifest = cwd / 'manifest.json'
    # Fresh process: block all access to private paths, and assert no finance
    # packages were imported even when the local configurations are valid.
    bootstrap = """
import sys
import io
from pathlib import Path
original_open = io.open
def no_private_read(file, *args, **kwargs):
    if not isinstance(file, int) and 'private_data' in Path(file).parts:
        raise AssertionError('Private file accessed by archive audit')
    return original_open(file, *args, **kwargs)
io.open = no_private_read
from portfolio_intelligence.cli import main
archive, manifest = sys.argv[1:]
assert main(['privacy-audit', '--file', archive]) == 0
assert main(['release-audit', '--file', archive, '--manifest', manifest]) == 0
assert main(['manifest-verify', '--file', archive, '--manifest', manifest]) == 0
assert all(not any(module == p or module.startswith(p + '.') for p in (
    'portfolio_intelligence.private_catalog', 'portfolio_intelligence.private_heuristics',
    'portfolio_intelligence.reports', 'pandas', 'PySide6'
)) for module in sys.modules)
"""
    result = run_python(['-c', bootstrap, str(distribution), str(manifest)], cwd)
    assert result.returncode == 0, result.stderr
    assert 'AUCUN_SIGNAL_DETECTE' in result.stdout
    assert 'REVUE_HUMAINE_REQUISE' in result.stdout
    assert 'MANIFESTE_CONFORME' in result.stdout
    assert 'SYNTHETIC_INVALID' not in result.stdout + result.stderr
    assert not (cwd / 'data').exists()
    assert folder.exists() == (state != 'absent')
    if folder.exists():
        assert snapshots == {p.name: p.read_bytes() for p in folder.iterdir()}


@pytest.mark.parametrize('entrypoint', [[str(SCRIPT)], ['-m', 'portfolio_intelligence']])
def test_rejected_archive_propagates_exit_status(tmp_path, entrypoint):
    folder = tmp_path / 'private_data'
    folder.mkdir()
    (folder / 'legacy_catalog.json').write_text('INVALID_SYNTHETIC')
    archive = tmp_path / 'blocked.zip'
    with ZipFile(archive, 'w') as z:
        z.writestr('private_data/placeholder.txt', 'invented')
    manifest = tmp_path / 'manifest.json'
    for command in (['privacy-audit', '--file', str(archive)],
                    ['release-audit', '--file', str(archive), '--manifest', str(manifest)],
                    ['manifest-verify', '--file', str(archive), '--manifest', str(manifest)]):
        result = run_python(entrypoint + command, tmp_path)
        assert result.returncode == 1
        assert 'Traceback' not in result.stderr
        assert 'INVALID_SYNTHETIC' not in result.stdout + result.stderr


def test_workflow_uses_same_versioned_archive():
    assert __version__ == '3.0.54.1'
    assert source_archive_name() == 'Portfolio_Intelligence_v3_0_54_1_source.zip'
    assert f'version = "{__version__}"' in (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    workflow = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    assert 'from portfolio_intelligence.release import source_archive_name; print(source_archive_name())' in workflow
    assert '"$P" create_zip.py' in workflow
    for cmd in ('-m zipfile -t "$ARCHIVE"', 'main.py privacy-audit --file "$ARCHIVE"',
                'main.py release-audit --file "$ARCHIVE" --manifest "$MANIFEST"',
                'main.py manifest-verify --file "$ARCHIVE" --manifest "$MANIFEST"'):
        assert cmd in workflow
    assert '_source.zip' not in workflow
