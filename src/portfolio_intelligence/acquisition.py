"""Offline acquisition queue; no network or automatic certification."""
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from .official_sources import SOURCES
from .evidence_validation import validation_catalog
from .source_archive import archive_reference


def acquire(folder, symbol, file):
    """Explicit local PDF intake, retaining the original archive gate."""
    file = Path(file)
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 25 * 1024**2:
        raise ValueError('Fichier absent, symbolique ou supérieur à 25 Mio')
    return archive_reference(folder, symbol, file)


def review_queue(folder):
    frame = validation_catalog(pd.DataFrame({'symbol': list(SOURCES)}), folder)
    frame['source_url'] = frame.symbol.map(lambda s: SOURCES[s][3])
    frame['reviewed_at_utc'] = datetime.now(timezone.utc).isoformat()
    frame['next_action'] = frame.validation.map(lambda s: 'OBTENIR_PDF_EMETTEUR' if s == 'ABSENTE' else 'REVUE_HUMAINE' if s == 'REVUE_HUMAINE_REQUISE' else 'CONTROLER_PREUVE')
    frame['composition_status'] = 'NON_CERTIFIE'
    return frame
