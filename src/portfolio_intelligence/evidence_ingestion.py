"""Offline intake of manually obtained issuer documents; never certifies authenticity."""
import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
from .etf_evidence import COLUMNS, source_status
from .official_etf import REGISTRY, HOLDINGS, fresh, read_input


def ingest(folder, *, symbol, issuer, benchmark, registry_url, publication_date,
           registry_file, holdings_url, as_of, holdings_file, today=None):
    """Import a new ISIN only. Holdings must be a normalized issuer CSV.

    Validate everything before writing; manual review remains pending.
    """
    today = today or date.today()
    symbol = symbol.strip().upper()
    if not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]', symbol):
        raise ValueError('Format ISIN invalide')
    digits = ''.join(str(ord(c)-55) if c.isalpha() else c for c in symbol)
    if sum(sum(map(int,str(int(c)*(2 if i%2 else 1)))) for i,c in enumerate(reversed(digits))) % 10:
        raise ValueError('Clé ISIN invalide')
    if not benchmark.strip() or any(source_status(u,issuer) != 'DOMAINE_COHERENT' for u in (registry_url, holdings_url)):
        raise ValueError('Mandat ou domaine incohérent')
    if not fresh(publication_date,today,365) or not fresh(as_of,today,90):
        raise ValueError('Date future, invalide ou ancienne')
    registry_bytes = Path(registry_file).read_bytes()
    holdings_bytes = Path(holdings_file).read_bytes()
    if not registry_bytes.startswith(b'%PDF-'):
        raise ValueError('Justificatif PDF attendu')
    reader = csv.DictReader(io.StringIO(holdings_bytes.decode('utf-8-sig')), strict=True)
    if reader.fieldnames != ['constituent_id','weight_pct']:
        raise ValueError('Colonnes attendues : constituent_id,weight_pct')
    rows=[]; seen=set(); total=Decimal(0)
    for r in reader:
        if None in r or any(v is None for v in r.values()): raise ValueError('Ligne CSV invalide')
        key=r['constituent_id'].strip().upper()
        try: w=Decimal(r['weight_pct'])
        except InvalidOperation: raise ValueError('Pondération invalide') from None
        if not key or key in seen or not w.is_finite() or not 0 < w <= 100:
            raise ValueError('Constituant ou pondération invalide')
        seen.add(key); total+=w
        rows.append([symbol,key,str(w),as_of,holdings_url])
    if not rows or total > Decimal('100.01'):
        raise ValueError('Somme des pondérations invalide')
    folder=Path(folder); root=folder/'etf_evidence'
    specs=[('etf_official_registry.csv',REGISTRY,[[symbol,issuer,benchmark,registry_url,publication_date,'non','non']]),('etf_official_holdings.csv',HOLDINGS,rows)]
    evidence=[]; documents=[]
    for kind,url,data,ext in [('registry',registry_url,registry_bytes,'pdf'),('holdings',holdings_url,holdings_bytes,'csv')]:
        digest=sha256(data).hexdigest(); name=f'{symbol}_{kind}_{digest}.{ext}'
        evidence.append([symbol,kind,url,name,digest,'non']); documents.append((root/name,data))
    specs.append(('etf_evidence_manifest.csv',COLUMNS,evidence))
    staged=[]
    for name,cols,new in specs:
        p=folder/name
        if p.is_symlink(): raise ValueError('Registre symbolique interdit')
        old=read_input(p,cols)
        if old.symbol.str.upper().eq(symbol).any(): raise ValueError('ISIN déjà présent : aucune modification')
        out=io.StringIO(newline=''); writer=csv.writer(out); writer.writerow(cols); writer.writerows(old.itertuples(index=False,name=None)); writer.writerows(new)
        staged.append((p,out.getvalue().encode('utf-8-sig')))
    if root.is_symlink() or any(p.exists() or p.is_symlink() for p,_ in documents): raise ValueError('Destination documentaire invalide ou existante')
    root.mkdir(parents=True,exist_ok=True)
    backups={p:p.read_bytes() if p.exists() else None for p,_ in staged}
    created=[]
    try:
        for p,data in documents:
            with p.open('xb') as f:
                created.append(p); f.write(data)
        for p,data in staged: p.write_bytes(data)
    except OSError:
        for p in created: p.unlink(missing_ok=True)
        for p,data in backups.items():
            if data is None: p.unlink(missing_ok=True)
            else: p.write_bytes(data)
        raise
    return {'symbol':symbol,'constituents':len(rows),'weight_sum_pct':str(total),'status':'REVUE_MANUELLE_REQUISE'}
