"""Local reference checks; textual matches are not issuer authentication."""
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import pandas as pd
from pypdf import PdfReader
from .official_sources import SOURCES
from .source_archive import archive_catalog


def documentary_catalog(audit, folder=None):
    from .utils.paths import IMPORTS_DIR
    folder = Path(IMPORTS_DIR if folder is None else folder)
    frame = archive_catalog(audit, folder)
    counts = frame.loc[frame.archive_sha256 != '', 'archive_sha256'].value_counts()
    records = []
    for r in frame.itertuples():
        issuer, benchmark, day, url, replication = SOURCES[r.symbol]
        checks = dict(symbol=r.symbol, integrity=r.archive_status, sha256=r.archive_sha256,
                      duplicate_reference='OUI' if counts.get(r.archive_sha256, 0) > 1 else 'NON' if r.archive_sha256 else 'N/D',
                      issuer_mention='N/D', benchmark_mention='N/D', isin_mention='N/D',
                      reference_date_mention='N/D', replication_mention='N/D',
                      expected_replication=replication, exposure_basis='INDICE_ECONOMIQUE' if replication == 'SYNTHETIQUE' else 'COMPOSITION_A_VERIFIER',
                      certification='NON_CERTIFIE')
        if r.archive_status in {'MENTIONS_RETROUVEES','ISIN_NON_RETROUVE','MANDAT_NON_RETROUVE','PDF_SANS_TEXTE'}:
            try:
                p = folder / 'etf_evidence' / r.archive_filename
                if p.is_symlink(): raise ValueError('symlink')
                data = p.read_bytes()
                if sha256(data).hexdigest() != r.archive_sha256: raise ValueError('hash')
                text = ' '.join(page.extract_text() or '' for page in PdfReader(BytesIO(data), strict=True).pages)
                norm = lambda s: ' '.join(re.findall(r'\w+', s.casefold()))
                t = norm(text)
                def mention(s): return 'RETROUVEE' if re.search(r'(?<!\w)'+re.escape(norm(s))+r'(?!\w)', t) else 'NON_RETROUVEE'
                checks.update(issuer_mention=mention(issuer), benchmark_mention=mention(benchmark), isin_mention=mention(r.symbol))
                d = date.fromisoformat(day)
                checks['reference_date_mention'] = 'RETROUVEE' if any(mention(s)=='RETROUVEE' for s in (day,d.strftime('%d/%m/%Y'))) else 'NON_RETROUVEE'
                terms = {'SYNTHETIQUE': ('synthétique','synthetic'), 'PHYSIQUE': ('physique','physical'), 'PHYSIQUE_OPTIMISEE': ('optimisée','optimized','optimised')}[replication]
                checks['replication_mention'] = 'RETROUVEE' if any(mention(s)=='RETROUVEE' for s in terms) else 'NON_RETROUVEE'
            except Exception:
                checks['integrity'] = 'RELECTURE_IMPOSSIBLE'
        records.append(checks)
    columns = ['symbol','integrity','sha256','duplicate_reference','issuer_mention','benchmark_mention','isin_mention','reference_date_mention','replication_mention','expected_replication','exposure_basis','certification']
    return pd.DataFrame(records, columns=columns)
