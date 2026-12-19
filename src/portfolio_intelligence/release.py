"""Synthetic demonstration and source release checks; no certification."""
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from .privacy_guard import audit_archive
from . import __version__


def source_archive_name():
    """Distribution filename derived from the package version (no local data)."""
    return "Portfolio_Intelligence_v" + __version__.replace(".", "_") + "_source.zip"


def generate_demo(directory, *, enriched=False):
    from reportlab.pdfgen import canvas
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    tx, pdf = directory / 'demo_transactions.csv', directory / 'demo_valeur_nette.pdf'
    targets = [tx, pdf] + ([directory / n for n in ("demo_private_markets.csv", "demo_credit_risk.csv")] if enriched else [])
    if any(t.exists() for t in targets):
        raise FileExistsError('Demo existante : choisir un autre dossier')
    rows = [
        ('2025-01-02','BUY','DEMO_A','Demo Alpha',-500,5,100),
        ('2025-02-02','BUY','DEMO_B','Demo Beta',-300,3,100),
        ('2025-03-02','DIVIDEND','DEMO_A','Demo Alpha',10,0,0),
        ('2025-04-02','SELL','DEMO_A','Demo Alpha',120,-1,120),
        ('2025-05-02','BUY','DEMO_C','Demo Gamma',-200,2,100),
    ]
    if enriched:
        rows += [
            ('2025-05-03','BUY','DEMO_ETF','Demo World Quality',-400,4,100),
            ('2025-05-04','BUY','DEMO_BOND','Demo Europe Bond',-200,2,100),
            ('2025-05-05','BUY','DEMO_PRIVATE','Demo Private Industrial',-150,1,150),
            ('2025-05-06','BUY','DEMO_CRYPTO','Demo Crypto',-100,1,100),
        ]
    classes = {'DEMO_ETF':'ETF','DEMO_BOND':'BOND','DEMO_PRIVATE':'PRIVATE_FUND','DEMO_CRYPTO':'CRYPTO'}
    with tx.open('x', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['date','type','symbol','name','amount','shares','price','fee','currency','category','asset_class'])
        writer.writerows([(*r,0,'EUR',classes.get(r[2],'STOCK'),classes.get(r[2],'STOCK')) for r in rows])
    with pdf.open('xb') as f:
        c = canvas.Canvas(f, invariant=1)
        lines = ['DEMONSTRATION - DONNEES ENTIEREMENT FICTIVES','TOTAL 1 200,00 EUR','Compte-Titres 1 050,00 EUR','Compte courant 150,00 EUR','Non Coté 0,00 EUR','Obligataire 0,00 EUR','Wallet Crypto 0,00 EUR']
        if enriched:
            lines = [lines[0], 'TOTAL 2 200,00 EUR','Compte-Titres 1 550,00 EUR','Compte courant 150,00 EUR','Non Coté 170,00 EUR','Obligataire 220,00 EUR','Wallet Crypto 110,00 EUR']
        for i, line in enumerate(lines):
            c.drawString(50, 780-i*25, line)
        c.save()
    if enriched:
        from .private_markets import FIELDS as private_fields
        from .credit_risk import FIELDS as credit_fields
        observations = [
            ('demo_private_markets.csv', private_fields, ['DEMOPRIVATE1','Demo Private Industrial','2025-05-06',1,150,170,'EUR',1,'Simulation fictive','NAV','Illiquide','Hypothèse fictive']),
            ('demo_credit_risk.csv', credit_fields, ['DEMOBOND0001','Demo Europe Bond','BOND','Demo Issuer','EUR','2025-05-06','Simulation fictive','','','','','','2030-05-06',3,220,4,3.5]),
        ]
        for filename, fields, row in observations:
            with (directory / filename).open('x', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(fields)
                writer.writerow(row)
    return tx, pdf


def release_audit(path):
    path = Path(path)
    findings = audit_archive(path)
    if findings:
        return {"status": "BLOQUE", "findings": findings, "archive_sha256": None, "files": [], "manual_checks": ["Corriger les anomalies avant publication"]}
    required = {'README.md','pyproject.toml','requirements.txt','main.py','create_zip.py','.gitignore','src/portfolio_intelligence/release.py','tests/test_release_v342.py','docs/ROADMAP.md','CHANGELOG.md','SECURITY.md','constraints-local.txt','.github/workflows/ci.yml','docs/ARCHITECTURE.md','docs/RELEASE_CHECKLIST.md','migrate_heuristics.py','src/portfolio_intelligence/private_heuristics.py'}
    with ZipFile(path) as z:
        names = set(z.namelist())
        findings.extend((n,'MISSING_REQUIRED') for n in sorted(required-names))
        if not findings:
            bad = z.testzip()
            if bad: findings.append((bad,'CRC_ERROR'))
        files = [] if findings else [{'path': n,'sha256': hashlib.sha256(z.read(n)).hexdigest(),'bytes': z.getinfo(n).file_size} for n in sorted(names)]
    return {'status': 'BLOQUE' if findings else 'REVUE_HUMAINE_REQUISE', 'findings': findings, 'archive_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'files': files, 'manual_checks': ['Confidentialite du code et historique Git','Licence et droits de redistribution','Tests sur environnement cible','Verification des donnees et limites financieres']}


def write_manifest(path, output):
    result = release_audit(path)
    with Path(output).open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result
