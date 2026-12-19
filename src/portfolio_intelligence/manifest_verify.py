"""Compare a source archive against a previously generated release manifest."""
import json
from pathlib import Path
from .release import release_audit


def verify_manifest(archive, manifest):
    try:
        expected = json.loads(Path(manifest).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return ['MANIFEST_UNREADABLE']
    actual = release_audit(archive)
    if actual['findings']:
        return ['ARCHIVE_BLOCKED']
    if not isinstance(expected, dict):
        return ['MANIFEST_INVALID']
    return [key for key in ('status', 'findings', 'archive_sha256', 'files', 'manual_checks')
            if expected.get(key) != actual[key]]
