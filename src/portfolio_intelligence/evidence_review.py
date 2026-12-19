"""Local documentary review: explicit metadata and PDF text checks, not authentication."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
import re
from pypdf import PdfReader


def registry_content(rows, folder, symbol, benchmark):
    if rows.empty: return 'ABSENTE'
    if len(rows) != 1: return 'DOUBLON'
    r = rows.iloc[0]
    root = Path(folder) / 'etf_evidence'
    if root.is_symlink() or not r.filename or '/' in r.filename or '\\' in r.filename or r.filename in ('.','..'):
        return 'CHEMIN_INVALIDE'
    p = root / r.filename
    if p.is_symlink() or not p.is_file(): return 'FICHIER_INVALIDE'
    try:
        if p.stat().st_size > 25 * 1024**2: return "PDF_INEXPLOITABLE"
        data = p.read_bytes()
        if sha256(data).hexdigest() != r.sha256.lower(): return 'EMPREINTE_DIFFERENTE'
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted: return 'PDF_INEXPLOITABLE'
        text = ' '.join(page.extract_text() or '' for page in reader.pages)
    except Exception:
        return 'PDF_INEXPLOITABLE'
    if not text.strip(): return 'PDF_SANS_TEXTE'
    norm = lambda s: ' '.join(re.findall(r'\w+', str(s).casefold()))
    if not re.search(r'(?<![A-Z0-9])'+re.escape(symbol.upper())+r'(?![A-Z0-9])', text.upper()): return 'ISIN_NON_RETROUVE'
    if not norm(benchmark) or norm(benchmark) not in norm(text): return 'MANDAT_NON_RETROUVE'
    return 'MENTIONS_RETROUVEES'
