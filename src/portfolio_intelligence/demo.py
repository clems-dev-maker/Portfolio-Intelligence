"""Synthetic input detection and isolated report destinations."""
from pathlib import Path
LABEL = "MODE DEMONSTRATION - DONNEES FICTIVES"

MARKER = 'DEMONSTRATION - DONNEES ENTIEREMENT FICTIVES'

def homogeneous_mode(values, prefix='DEMO_'):
    flags = [str(v).strip().upper().startswith(prefix) for v in values]
    if any(flags) and not all(flags):
        raise ValueError('Ne pas mélanger données réelles et fictives')
    return any(flags)

def transaction_mode(transactions):
    return homogeneous_mode(transactions.get('symbol', []))

def pdf_mode(net_worth):
    return MARKER in getattr(net_worth, "raw_text_excerpt", "")

def demo_mode(transactions, net_worth):
    csv_demo = transaction_mode(transactions)
    if csv_demo != pdf_mode(net_worth):
        raise ValueError('Ne pas mélanger données réelles et fictives')
    return csv_demo

def observation_mode(rows):
    return homogeneous_mode((r['isin'] for r in rows), 'DEMO')

def pdf_status(net_worth):
    return 'FICTIF' if pdf_mode(net_worth) else 'OFFICIEL'

def export_destination(path, demo, root=None):
    root = Path.cwd() if root is None else Path(root)
    data = root.resolve() / 'data'
    folder = data / 'demo_exports'
    if Path(path).is_symlink():
        raise ValueError("Destination symbolique interdite")
    target = Path(path).resolve()
    if demo:
        if data.is_symlink() or folder.is_symlink():
            raise ValueError('Dossier de démonstration redirigé')
        if target.parent != folder or not target.name.startswith('demo_'):
            raise ValueError('Export fictif : utiliser data/demo_exports/demo_*')
    elif target.is_relative_to(folder.resolve()) or target.name.lower().startswith('demo_'):
        raise ValueError('Export réel interdit dans le périmètre fictif')
    return target

def export_default(name, demo):
    if not demo:
        return name
    folder = Path.cwd() / 'data' / 'demo_exports'
    target = export_destination(folder / ('demo_' + name), True)
    folder.mkdir(parents=True, exist_ok=True)
    return str(target)

def report_paths(demo, root):
    folder = Path(root) / 'data' / ('demo_exports' if demo else 'exports')
    prefix = 'demo_' if demo else ''
    return tuple(export_destination(folder / (prefix + name), demo, root) for name in ('rapport_portefeuille.xlsx', 'rapport_portefeuille.pdf'))

DEMO_META = {
    'DEMO_A': ('Technologie', 'Europe', 'EUR'),
    'DEMO_B': ('Santé', 'États-Unis', 'EUR'),
    'DEMO_C': ('Industrie', 'Europe', 'EUR'),
    'DEMO_ETF': ('ETF actions diversifiés', 'Monde développé', 'EUR'),
    'DEMO_BOND': ('Obligations', 'Europe', 'EUR'),
    'DEMO_PRIVATE': ('Non coté', 'Europe', 'EUR'),
    'DEMO_CRYPTO': ('Crypto', 'Décentralisé', 'EUR'),
}
