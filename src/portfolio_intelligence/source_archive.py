"""Archive issuer reference PDFs separately from composition evidence."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from pypdf import PdfReader
from .official_sources import SOURCES
from .evidence_review import registry_content
import pandas as pd
import json
import re


def archive_reference(folder, symbol, file):
    symbol = symbol.strip().upper()
    if symbol not in SOURCES:
        raise ValueError('ISIN absent du catalogue')
    file = Path(file)
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 25 * 1024**2:
        raise ValueError("Fichier absent, symbolique ou trop volumineux")
    data = file.read_bytes()
    reader = PdfReader(BytesIO(data), strict=True)
    if reader.is_encrypted or not reader.pages:
        raise ValueError('PDF inexploitable')
    digest = sha256(data).hexdigest()
    root = Path(folder) / 'etf_evidence'
    if root.is_symlink(): raise ValueError('Répertoire symbolique interdit')
    root.mkdir(parents=True, exist_ok=True)
    name = f'{symbol}_reference_{digest}.pdf'
    manifest = root / f'{symbol}_reference.json'
    if manifest.exists() or manifest.is_symlink(): raise ValueError('Référence déjà archivée')
    p = root / name
    with p.open('xb') as f: f.write(data)
    try:
        with manifest.open('x', encoding='utf-8') as f:
            json.dump({'filename':name,'sha256':digest,'source_url':SOURCES[symbol][3]}, f)
    except Exception:
        p.unlink(missing_ok=True)
        raise
    return digest


def reference_status(folder, symbol):
    root = Path(folder) / 'etf_evidence'
    manifest = root / f'{symbol}_reference.json'
    if root.is_symlink() or manifest.is_symlink(): return 'CHEMIN_INVALIDE', '', ''
    if not manifest.exists(): return 'ABSENTE', '', ''
    try:
        m = json.loads(manifest.read_text(encoding='utf-8'))
        digest = m['sha256']
        if not re.fullmatch('[a-f0-9]{64}', digest) or m['filename'] != f'{symbol}_reference_{digest}.pdf' or m['source_url'] != SOURCES[symbol][3]:
            return 'METADONNEES_INVALIDES', '', ''
        status = registry_content(pd.DataFrame([m]), folder, symbol, SOURCES[symbol][1])
        return status, digest, m['filename']
    except (OSError, ValueError, KeyError, TypeError):
        return 'METADONNEES_INVALIDES', '', ''


def archive_catalog(audit, folder=None):
    from .utils.paths import IMPORTS_DIR
    from .official_sources import source_catalog
    frame = source_catalog(audit)
    records = [reference_status(IMPORTS_DIR if folder is None else folder, s) for s in frame.symbol]
    for i, col in enumerate(['archive_status','archive_sha256','archive_filename']):
        frame[col] = [r[i] for r in records]
    return frame
