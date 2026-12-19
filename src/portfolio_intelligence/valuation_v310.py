"""v3.0.10 — contrôle conservateur de couverture et rapprochement.

Aucun résiduel n'est imputé automatiquement à une plus-value.
"""
from __future__ import annotations

from pathlib import Path
import math
import pandas as pd
from .demo import pdf_status


def build_coverage_audit(detail: pd.DataFrame, net_worth, journal: pd.DataFrame | None = None):
    """Retourne indicateurs et lignes d'audit; les montants partiels ne sont pas des totaux."""
    positions = detail.copy()
    total = len(positions)
    prices = pd.to_numeric(positions['market_price_eur'], errors='coerce')
    quantities = pd.to_numeric(positions['quantity_reconstructed'], errors='coerce')
    valid = prices.gt(0) & prices.map(lambda v: math.isfinite(v) if pd.notna(v) else False) & quantities.gt(0)
    covered = int(valid.sum())
    value = float((prices[valid] * quantities[valid]).sum()) if covered else None
    official = getattr(net_worth, 'total_value', None)
    cash = getattr(net_worth, 'cash_value', None)
    # Les positions reconstruites peuvent contenir des titres non cotés et des cryptoactifs.
    # On ne compare pas une sous-catégorie au total du patrimoine comme si elle était exhaustive.
    complete = total > 0 and covered == total
    residual = (float(official) - float(cash) - value
                if complete and official is not None and cash is not None else None)
    journal = journal if journal is not None else pd.DataFrame()
    statuses = journal['status'].astype(str) if 'status' in journal else pd.Series(dtype=str)
    checks = [
        ('POSITIONS_TOTAL', total, 'INFO', 'Positions ouvertes reconstruites'),
        ('POSITIONS_COTEES', covered, 'INFO', 'Cours EUR valides avec quantité positive'),
        ('COUVERTURE_NOMBRE_PCT', round(100 * covered / total, 2) if total else None,
         'PARTIEL' if not complete else 'OK', 'Couverture en nombre; pas une couverture pondérée par la valeur'),
        ('COURS_NON_MAPPES', int((statuses == 'NON_MAPPE').sum()), 'INFO', 'Ticker Yahoo non renseigné'),
        ('COURS_ECHECS', int((statuses == 'ECHEC').sum()), 'INFO', 'Échec fournisseur ou conversion FX'),
        ('COURS_DATES_DIFFERENTES', int((statuses == 'DATE_DIFFERENTE').sum()), 'INFO', 'Cours écartés pour dates divergentes'),
        ('COURS_DECALAGES_ACCEPTES', int((statuses == 'OK_DECALE').sum()), 'INFO', 'Cours acceptés avec décalage documenté'),
        ('COURS_FX_ECHECS', int((statuses == 'ECHEC_FX').sum()), 'INFO', 'Conversion FX rejetée'),
        ('COURS_FOURNISSEUR_ECHECS', int((statuses == 'ECHEC_COURS').sum()), 'INFO', 'Erreur fournisseur ou prix invalide'),
        ('COURS_TROP_ANCIENS', int((statuses == 'COURS_TROP_ANCIEN').sum()), 'INFO', 'Cours trop anciens pour la tolérance'),
        ('VALORISATION_PARTIELLE_EUR', value, 'PARTIEL' if not complete else 'CALCULE',
         'Somme des seules positions avec cours; ne pas assimiler au patrimoine'),
        ('PATRIMOINE_PDF_EUR', official, pdf_status(net_worth) if official is not None else 'NON_VERIFIABLE', 'Total extrait du PDF'),
        ('LIQUIDITES_PDF_EUR', cash, pdf_status(net_worth) if cash is not None else 'NON_VERIFIABLE', 'Liquidités déjà comprises dans le total'),
        ('RESIDUEL_PDF_EUR', residual, 'A_VERIFIER' if residual is not None else 'NON_VERIFIABLE',
         'Calculable seulement si toutes les positions ont un cours; peut refléter un périmètre différent'),
    ]
    audit = pd.DataFrame(checks, columns=['controle', 'valeur', 'statut', 'interpretation'])
    return audit


def export_coverage_audit(detail, net_worth, journal, export_dir, workbook_path=None):
    audit = build_coverage_audit(detail, net_worth, journal)
    target = Path(export_dir)
    target.mkdir(parents=True, exist_ok=True)
    audit.to_csv(target / 'couverture_cours_v310.csv', index=False, encoding='utf-8-sig')
    if workbook_path is not None:
        from openpyxl import load_workbook
        from openpyxl.styles import Font, PatternFill
        wb = load_workbook(workbook_path)
        if 'Couverture cours v310' in wb:
            del wb['Couverture cours v310']
        ws = wb.create_sheet('Couverture cours v310')
        ws.freeze_panes = 'A2'
        for i, row in enumerate([list(audit.columns)] + audit.astype(object).where(pd.notna(audit), None).values.tolist(), 1):
            for j, cell_value in enumerate(row, 1):
                cell = ws.cell(i, j, cell_value)
                if i == 1:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = PatternFill('solid', fgColor='1F2937')
        for col, width in [('A', 35), ('B', 23), ('C', 20), ('D', 85)]:
            ws.column_dimensions[col].width = width
        ws.auto_filter.ref = ws.dimensions
        wb.save(workbook_path)
    return audit
