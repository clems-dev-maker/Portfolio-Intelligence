"""Compare normalized holdings against archived evidence, without authenticating issuer claims."""
import csv
import io
from decimal import Decimal, InvalidOperation
from pathlib import Path
from hashlib import sha256


def compare_holdings(rows, manifest, folder):
    if rows.empty or manifest.empty:
        return 'ABSENTE'
    if len(manifest) != 1:
        return 'DOUBLON'
    m = manifest.iloc[0]
    root = Path(folder) / 'etf_evidence'
    if root.is_symlink() or not m.filename or '/' in m.filename or '\\' in m.filename or m.filename in ('.', '..'):
        return 'CHEMIN_INVALIDE'
    p = root / m.filename
    if p.is_symlink() or not p.is_file():
        return 'FICHIER_INVALIDE'
    try:
        data = p.read_bytes()
        if sha256(data).hexdigest() != m.sha256.lower():
            return 'EMPREINTE_DIFFERENTE'
        reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig')), strict=True)
        if reader.fieldnames != ['constituent_id', 'weight_pct']:
            return 'FORMAT_NON_SUPPORTE'
        def normalize(records):
            result = {}
            for r in records:
                if None in r or any(v is None for v in r.values()):
                    raise ValueError('Invalid row')
                key = r['constituent_id'].strip().upper()
                weight = Decimal(str(r['weight_pct']))
                if not key or key in result or not weight.is_finite() or not 0 < weight <= 100:
                    raise ValueError('Invalid holding')
                result[key] = weight
            if not result or sum(result.values()) > Decimal('100.01'):
                raise ValueError('Invalid total')
            return result
        actual = normalize(reader)
        expected = normalize(rows[['constituent_id','weight_pct']].to_dict('records'))
        return 'CONCORDANCE_OK' if actual == expected else 'CONTRADICTION'
    except (OSError, UnicodeError, csv.Error, ValueError, InvalidOperation):
        return 'CONTENU_INVALIDE'
