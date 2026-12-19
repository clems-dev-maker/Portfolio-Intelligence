"""v3.0.11 — audit explicite, sans imputation arbitraire du résiduel."""
from __future__ import annotations
from pathlib import Path
import math
import pandas as pd
from .demo import pdf_status


def build_position_bridge(detail: pd.DataFrame, net_worth, tolerance: float = 0.02):
    """Retourne (détail annoté, synthèse). Un prix absent reste absent."""
    required = {'symbol', 'quantity_reconstructed', 'market_price_eur'}
    missing = required - set(detail.columns)
    if missing:
        raise ValueError('Colonnes de valorisation manquantes : ' + ', '.join(sorted(missing)))
    positions = detail.copy()
    quantity = pd.to_numeric(positions['quantity_reconstructed'], errors='coerce')
    price = pd.to_numeric(positions['market_price_eur'], errors='coerce')
    valid = quantity.gt(0) & price.gt(0) & quantity.map(lambda x: math.isfinite(x) if pd.notna(x) else False) & price.map(lambda x: math.isfinite(x) if pd.notna(x) else False)
    positions['market_value_verified_eur'] = (quantity * price).where(valid)
    positions['price_coverage_status'] = 'COURS_MANQUANT_OU_INVALIDE'
    positions.loc[valid, 'price_coverage_status'] = 'COURS_DISPONIBLE'
    if 'review_reason' in positions:
        flagged = positions['review_reason'].fillna('').astype(str).str.strip().ne('')
    else:
        flagged = positions.get('note', pd.Series('', index=positions.index)).fillna('').astype(str).str.contains('transfert|opération sur titres', case=False, regex=True)
    positions['quantity_review_status'] = flagged.map({True: 'A_VERIFIER', False: 'NON_SIGNALE'})
    total = len(positions)
    covered = int(valid.sum())
    partial = float(positions['market_value_verified_eur'].sum()) if covered else None
    official = getattr(net_worth, 'total_value', None)
    cash = getattr(net_worth, 'cash_value', None)
    full = total > 0 and covered == total
    residual = float(official) - float(cash) - partial if full and official is not None and cash is not None else None
    rows = [
        ('POSITIONS_TOTAL', total, None, 'INFO', 'Positions reconstruites à partir des transactions'),
        ('POSITIONS_AVEC_COURS', covered, total, 'OK' if full else 'PARTIEL', 'Couverture en nombre, non pondérée'),
        ('POSITIONS_A_VERIFIER', int(flagged.sum()), 0, 'A_VERIFIER' if flagged.any() else 'OK', 'Quantités ou opérations sur titres à examiner dans le périmètre de valorisation (positions ouvertes)'),
        ('VALORISATION_POSITIONS_EUR', partial, None, 'CALCULE' if full else 'PARTIEL', 'Valeur des seules positions avec cours valides'),
        ('PATRIMOINE_PDF_EUR', official, None, pdf_status(net_worth) if official is not None else 'NON_VERIFIABLE', 'Valeur du relevé PDF'),
        ('CASH_PDF_EUR', cash, None, pdf_status(net_worth) if cash is not None else 'NON_VERIFIABLE', 'Liquidités incluses dans le patrimoine PDF'),
        ('RESIDUEL_PDF_MOINS_POSITIONS_ET_CASH', residual, 0.0,
         ('OK' if abs(residual) <= tolerance else 'A_VERIFIER') if residual is not None else 'NON_VERIFIABLE',
         'Ne pas attribuer le résiduel aux plus-values; vérifier périmètre, dates et opérations'),
    ]
    summary = pd.DataFrame(rows, columns=['code', 'observed', 'expected', 'status', 'note'])
    return positions, summary


def export_position_bridge(detail, net_worth, export_dir, workbook_path=None):
    positions, summary = build_position_bridge(detail, net_worth)
    target = Path(export_dir)
    target.mkdir(parents=True, exist_ok=True)
    positions.to_csv(target / 'rapprochement_positions_v311.csv', index=False, encoding='utf-8-sig')
    summary.to_csv(target / 'synthese_rapprochement_v311.csv', index=False, encoding='utf-8-sig')
    if workbook_path is not None:
        from openpyxl import load_workbook
        from openpyxl.styles import Font, PatternFill
        wb = load_workbook(workbook_path)
        for name, frame in [('Rapprochement v311', summary), ('Positions audit v311', positions)]:
            if name in wb:
                del wb[name]
            ws = wb.create_sheet(name)
            ws.freeze_panes = 'A2'
            for j, header in enumerate(frame.columns, 1):
                c = ws.cell(1, j, header)
                c.font = Font(bold=True, color='FFFFFF')
                c.fill = PatternFill('solid', fgColor='1F2937')
            for i, values in enumerate(frame.itertuples(index=False, name=None), 2):
                for j, value in enumerate(values, 1):
                    ws.cell(i, j, None if pd.isna(value) else value)
            ws.auto_filter.ref = ws.dimensions
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(55, max(16, max(len(str(c.value or '')) for c in col[:100]) + 2))
        wb.save(workbook_path)
    return positions, summary
