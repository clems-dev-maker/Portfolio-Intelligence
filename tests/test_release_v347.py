from zipfile import ZipFile
import pytest
from portfolio_intelligence.privacy_guard import allowed, audit_archive

@pytest.mark.parametrize("name", [".github/workflows/ci.yml", "CHANGELOG.md", "SECURITY.md", "constraints-local.txt", "LICENSE"])
def test_release_files_allowed(name):
    assert allowed(name)

@pytest.mark.parametrize("name", [".github/workflows/unknown.yml", ".github/token.txt", "data/demo/a.csv", "requirements-platform.lock"])
def test_other_files_blocked(name):
    assert not allowed(name)

def test_workflow_scanned(tmp_path):
    path = tmp_path / "test.zip"
    with ZipFile(path, "w") as z:
        z.writestr(".github/workflows/ci.yml", "ghp_" + "x" * 36)
    assert (".github/workflows/ci.yml", "GITHUB_TOKEN") in audit_archive(path)
