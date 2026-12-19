import json
from pathlib import Path
from zipfile import ZipFile
from portfolio_intelligence.release import write_manifest
from portfolio_intelligence.manifest_verify import verify_manifest


def test_manifest_verification(tmp_path):
    root = Path(__file__).resolve().parents[1]
    archive = tmp_path / 'source.zip'
    manifest = tmp_path / 'manifest.json'
    from portfolio_intelligence.privacy_guard import allowed
    with ZipFile(archive, 'w') as z:
        for p in root.rglob('*'):
            if p.is_file() and allowed(p.relative_to(root).as_posix()):
                z.write(p, p.relative_to(root).as_posix())
    result = write_manifest(archive, manifest)
    assert not result['findings']
    assert verify_manifest(archive, manifest) == []
    result['files'][0]['bytes'] += 1
    manifest.write_text(json.dumps(result))
    assert 'files' in verify_manifest(archive, manifest)
    manifest.write_text('[]')
    assert verify_manifest(archive, manifest) == ['MANIFEST_INVALID']
    manifest.write_text('invalid')
    assert verify_manifest(archive, manifest) == ['MANIFEST_UNREADABLE']
