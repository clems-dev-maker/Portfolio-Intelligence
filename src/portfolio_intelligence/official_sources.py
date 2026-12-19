"""Public issuer references, not archived evidence or composition certification."""
from .private_catalog import catalog_value
import pandas as pd

# Reviewed online on 2026-12-01; reference dates are document/data dates.
SOURCES = catalog_value("SOURCES")

COLUMNS = ['symbol','reference_issuer','reference_benchmark','reference_date','reference_url','replication','reference_status']

def source_catalog(audit):
    rows = []
    for r in audit.itertuples():
        if r.symbol not in SOURCES:
            continue
        issuer, benchmark, day, url, replication = SOURCES[r.symbol]
        rows.append([r.symbol, issuer, benchmark, day, url, replication, 'REFERENCE_OFFICIELLE_IDENTIFIEE' if r.factor != 'À vérifier' else 'IDENTITE_LOCALE_A_VERIFIER'])
    return pd.DataFrame(rows, columns=COLUMNS)
