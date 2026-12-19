"""Conservative source archive gate; not a guarantee of anonymisation."""
from pathlib import PurePosixPath
import re
from zipfile import ZipFile, BadZipFile
import stat

ROOT_FILES = {'README.md', 'create_zip.py', 'main.py', 'pyproject.toml', 'requirements.txt', '.gitignore', 'CHANGELOG.md', 'SECURITY.md', 'constraints-local.txt', 'constraints-py314.txt', 'LICENSE', 'migrate_catalog.py', 'migrate_heuristics.py'}
WORKFLOW_FILES = {'.github/workflows/ci.yml'}
PATTERNS = {
    'AWS_ACCESS_KEY': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'BEARER_LITERAL': r'(?i)\bBearer[ \t]+[A-Za-z0-9._~+/-]{24,}={0,2}',
    'GITHUB_TOKEN': r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b',
    'PRIVATE_KEY': r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    'LOCAL_USER_PATH': r'(?i)[A-Z]:[\\/]+Users[\\/]+[\w.-]+',
    'UNIX_USER_PATH': r'(?i)/(?:home|Users)/[\w.-]+/',
    'EMAIL': r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',
    'IBAN_CANDIDATE': r'\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){14,30}\b',
    'STRIPE_SECRET': r'\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b',
    'SLACK_TOKEN': r'\bxox[baprs]-[A-Za-z0-9-]{16,}\b',
    'SECRET_LITERAL': r'''(?i)\b(?:api_key|password|access_token|secret_key)\s*=\s*["'][^"'\n]{8,}["']''',
}

def allowed(name):
    p = PurePosixPath(name)
    if any(ord(c) < 32 or ord(c) == 127 for c in name) or any(':' in part or part.rstrip(' .') != part or PurePosixPath(part).stem.upper().split(".")[0] in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1,10)), *(f"LPT{i}" for i in range(1,10))} for part in p.parts):
        return False
    if any(part.casefold() in {'exports', 'demo_exports', 'credentials', 'secrets', 'private_data', 'data', 'backups', 'logs'} for part in p.parts):
        return False
    if any(part.casefold() == 'imports' for part in p.parts) and p.parts[:3] != ('src', 'portfolio_intelligence', 'imports'):
        return False
    if '\\' in name or p.is_absolute() or '..' in p.parts or str(p) != name:
        return False
    if name in WORKFLOW_FILES:
        return True
    if len(p.parts) == 1:
        return name in ROOT_FILES
    return (p.parts[0] in {'src','tests','docs'} and p.suffix in {'.py','.md'}
            and not any(x.startswith('.') or x == '__pycache__' for x in p.parts))

def _audit_archive(path):
    findings = []
    with ZipFile(path) as z:
        if len(z.infolist()) > 2000 or sum(e.file_size for e in z.infolist()) > 32 * 1024**2:
            return [("archive", "ARCHIVE_LIMIT")]
        seen = set()
        for entry in z.infolist():
            name = entry.filename
            if name.casefold() in seen or not allowed(name) or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG) or entry.is_dir():
                findings.append((name, 'PATH_FORBIDDEN'))
                continue
            seen.add(name.casefold())
            if entry.file_size > 2 * 1024**2:
                findings.append((name, 'SIZE_LIMIT'))
                continue
            try:
                content = z.read(entry).decode('utf-8-sig')
            except (UnicodeError, OSError, ValueError, BadZipFile, RuntimeError, NotImplementedError):
                findings.append((name, 'UNREADABLE'))
                continue
            for label, pattern in PATTERNS.items():
                if re.search(pattern, content):
                    findings.append((name, label))
    return findings


def audit_archive(path):
    try:
        return _audit_archive(path)
    except (BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError):
        return [("archive", "UNREADABLE_ARCHIVE")]
