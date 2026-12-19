"""Offline evidence checks. A matching digest is not proof of authenticity."""
from pathlib import Path
from hashlib import sha256
from urllib.parse import urlparse
import re
import pandas as pd

COLUMNS = ['symbol','kind','source_url','filename','sha256','reviewed']
# Configured only locally; a matching domain is not proof of authenticity.
from .private_heuristics import rules as heuristic_rules
DOMAINS = heuristic_rules('ISSUER_DOMAINS')

def source_status(url, issuer):
    try:
        p = urlparse(url)
        host = p.hostname or ''
        if p.scheme != 'https' or p.username or p.password or p.port not in (None,443):
            return 'URL_INVALIDE'
    except ValueError:
        return 'URL_INVALIDE'
    domains = DOMAINS.get(str(issuer).strip().casefold(), ())
    if not domains:
        return 'EMETTEUR_NON_CONFIGURE'
    return 'DOMAINE_COHERENT' if any(host == d or host.endswith('.'+d) for d in domains) else 'DOMAINE_NON_RECONNU'

def evidence_status(rows, url, folder):
    if len(rows) == 0: return 'ABSENTE'
    if len(rows) != 1: return 'DOUBLON'
    r = rows.iloc[0]
    if not url or r.source_url != url: return 'URL_INCOHERENTE'
    if not re.fullmatch(r'[0-9a-fA-F]{64}', r.sha256): return 'EMPREINTE_INVALIDE'
    if (Path(folder)/'etf_evidence').is_symlink(): return 'CHEMIN_INVALIDE'
    root = (Path(folder)/'etf_evidence').resolve()
    if not r.filename or '/' in r.filename or '\\' in r.filename or r.filename in ('.','..'):
        return 'CHEMIN_INVALIDE'
    p = root/r.filename
    if p.is_symlink() or p.resolve().parent != root: return 'CHEMIN_INVALIDE'
    if not p.is_file(): return 'FICHIER_ABSENT'
    try:
        with p.open('rb') as f:
            digest = sha256()
            for chunk in iter(lambda: f.read(65536), b''): digest.update(chunk)
    except OSError: return 'LECTURE_IMPOSSIBLE'
    if digest.hexdigest() != r.sha256.lower(): return 'EMPREINTE_DIFFERENTE'
    return 'REVUE_DECLAREE' if r.reviewed.casefold() == 'oui' else 'EMPREINTE_OK'

def enrich(frame, folder, holdings):
    from .official_etf import read_input
    evidence = read_input(Path(folder)/'etf_evidence_manifest.csv', COLUMNS)
    result = frame.copy()
    from .evidence_integration import compare_holdings
    from .evidence_review import registry_content
    records = []
    for r in frame.itertuples():
        e = evidence[evidence.symbol.str.upper().eq(r.symbol)]
        h = holdings[holdings.symbol.str.upper().eq(r.symbol)]
        hurl = h.source_url.iloc[0] if not h.empty and h.source_url.nunique()==1 else ''
        source = source_status(r.source_url,r.issuer) if r.source_url else 'ABSENTE'
        hs = source_status(hurl,r.issuer) if hurl else 'ABSENTE'
        doc = evidence_status(e[e.kind.eq('registry')],r.source_url,folder)
        comp = evidence_status(e[e.kind.eq('holdings')],hurl,folder)
        concordance = compare_holdings(h, e[e.kind.eq('holdings')], folder)
        registry_check = registry_content(e[e.kind.eq('registry')], folder, r.symbol, r.benchmark)
        ready = (registry_check == 'MENTIONS_RETROUVEES' and concordance == 'CONCORDANCE_OK' and source == hs == 'DOMAINE_COHERENT' and doc == comp == 'REVUE_DECLAREE' and r.identity_status == r.mandate_status == 'REVUE_MANUELLE' and r.composition_status == 'CONTROLE_STRUCTURE_OK')
        records.append((source,hs,doc,comp,'REVUE_LOCALE_COMPLETE' if ready else 'A_COMPLETER', concordance, registry_check))
    cols = ['registry_source_status','holdings_source_status','registry_evidence_status','holdings_evidence_status','documentary_readiness','holdings_content_status','registry_content_status']
    for i,c in enumerate(cols): result[c] = [r[i] for r in records]
    return result

def summary(frame):
    return frame.groupby('documentary_readiness',as_index=False).agg(instruments=('symbol','count'),proxy_eur=('proxy_eur','sum'))
