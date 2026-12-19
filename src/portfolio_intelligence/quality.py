"""Contrôles conservateurs de qualité des transactions et des positions."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

COLUMNS = ["severity", "code", "symbol", "count", "message", "action"]

@dataclass
class QualityResult:
    alerts: pd.DataFrame
    summary: pd.DataFrame


def audit_transactions(transactions: pd.DataFrame, holdings=None) -> QualityResult:
    alerts = []
    def add(severity, code, symbol, count, message, action):
        alerts.append([severity, code, str(symbol), int(count), message, action])
    if transactions is None:
        raise ValueError("Transactions manquantes")
    df = transactions.copy()
    if df.empty:
        add("HIGH", "EMPTY", "", 0, "Aucune transaction disponible", "Importer un CSV valide")
    for col in ("date", "type", "symbol", "shares"):
        if col not in df.columns:
            add("HIGH", "MISSING_COLUMN", "", 1, f"Colonne absente : {col}", "Vérifier le format du CSV")
    if "date" in df:
        invalid = pd.to_datetime(df["date"], errors="coerce").isna()
        if invalid.any():
            add("MEDIUM", "INVALID_DATE", "", invalid.sum(), "Dates absentes ou invalides", "Contrôler les dates source")
    if "type" in df:
        typ = df["type"].fillna("").astype(str).str.upper().str.strip()
        if typ.eq("").any():
            add("MEDIUM", "MISSING_TYPE", "", typ.eq("").sum(), "Types d'opérations absents", "Contrôler la classification")
        if "shares" in df:
            shares = pd.to_numeric(df["shares"], errors="coerce")
            wrong = (typ.eq("BUY") & shares.lt(0)) | (typ.eq("SELL") & shares.gt(0))
            if wrong.any():
                add("HIGH", "SHARE_SIGN", "", wrong.sum(), "Sens BUY/SELL incohérent avec les quantités signées attendues", "Contrôler la convention de signe du CSV")
            missing = typ.isin(["BUY", "SELL"]) & shares.isna()
            if missing.any():
                add("HIGH", "MISSING_SHARES", "", missing.sum(), "Quantités d'achat/vente manquantes", "Vérifier les transactions concernées")
    if "type" in df and "symbol" in df:
        trades = df["type"].astype(str).str.upper().isin(["BUY", "SELL"])
        missing_id = trades & df["symbol"].fillna("").astype(str).str.strip().eq("")
        if missing_id.any():
            add("HIGH", "MISSING_TRADE_ID", "", missing_id.sum(), "Transactions sans identifiant exclues des allocations par position", "Vérifier les identifiants source")
    if holdings is not None:
        positions = holdings.positions
        if not positions.empty:
            negative = positions.loc[positions["quantity_reconstructed"].lt(-1e-5)]
            for _, row in negative.iterrows():
                add("HIGH", "NEGATIVE_HOLDING", row["symbol"], 1, "Position reconstituée négative", "Rapprocher avec le relevé de positions")
            review = positions.loc[positions["review_reason"].fillna("").ne("")]
            for _, row in review.iterrows():
                add("MEDIUM", "CORPORATE_ACTION", row["symbol"], 1, str(row["review_reason"]), "Vérifier opérations sur titres et transferts")
    frame = pd.DataFrame(alerts, columns=COLUMNS)
    summary = pd.DataFrame([
        {"indicator": "Transactions analysées", "value": len(df)},
        {"indicator": "Alertes élevées", "value": int(frame.severity.eq("HIGH").sum())},
        {"indicator": "Alertes moyennes", "value": int(frame.severity.eq("MEDIUM").sum())},
        {"indicator": "Alertes totales", "value": len(frame)},
    ])
    return QualityResult(frame, summary)
