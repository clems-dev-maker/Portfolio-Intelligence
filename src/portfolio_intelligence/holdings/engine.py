"""Reconstitution prudente des quantités depuis les transactions signées Trade Republic.

Ne prétend pas établir le prix de revient fiscal ou la valeur de marché.
"""
from dataclasses import dataclass
import pandas as pd

MOVEMENTS = ("BUY", "SELL", "SPLIT", "MERGER", "MERGER_CANCELLED",
             "FREE_RECEIPT", "FREE_DELIVERY", "CORRECTION")
EPS = 1e-5

@dataclass
class HoldingsResult:
    positions: pd.DataFrame
    open_positions: pd.DataFrame
    closed_positions: pd.DataFrame
    review_positions: pd.DataFrame
    warnings: list[str]


def reconstruct_holdings(transactions: pd.DataFrame, tolerance: float = EPS) -> HoldingsResult:
    required = {"type", "symbol", "shares"}
    missing = required.difference(transactions.columns)
    if missing:
        raise ValueError("Colonnes nécessaires au suivi des positions manquantes : " + ", ".join(sorted(missing)))
    df = transactions.copy()
    df["type"] = df["type"].fillna("").astype(str).str.upper().str.strip()
    df["symbol"] = df["symbol"].fillna("").astype(str).str.strip()
    df["shares"] = pd.to_numeric(df["shares"], errors="coerce")
    movements = df.loc[df["type"].isin(MOVEMENTS)].copy()
    warnings = []
    unknown = movements.loc[movements["symbol"].eq("") | movements["shares"].isna()]
    if not unknown.empty:
        warnings.append(f"{len(unknown)} mouvement(s) sans identifiant ou quantité : exclus du rapprochement.")
    movements = movements.loc[movements["symbol"].ne("") & movements["shares"].notna()].copy()
    if movements.empty:
        empty = pd.DataFrame(columns=["symbol", "name", "asset_class", "quantity_reconstructed", "status", "review_reason"])
        return HoldingsResult(empty, empty.copy(), empty.copy(), empty.copy(), warnings + ["Aucun mouvement exploitable."])
    # Les ventes ont déjà une quantité négative dans l'export observé.
    invalid_sign = movements.loc[(movements.type.eq("SELL") & (movements.shares > 0)) |
                                 (movements.type.eq("BUY") & (movements.shares < 0))]
    if not invalid_sign.empty:
        raise ValueError("Sens des quantités BUY/SELL inattendu : rapprochement interrompu pour éviter une erreur de signe.")
    totals = movements.pivot_table(
    index="symbol",
    columns="type",
    values="shares",
    aggfunc="sum",
)

    totals = totals.reindex(columns=MOVEMENTS).fillna(0.0)
    totals["quantity_reconstructed"] = totals[list(MOVEMENTS)].sum(axis=1)
    totals["quantity_reconstructed"] = totals[list(MOVEMENTS)].sum(axis=1)
    # Noms et classes issus du dernier mouvement, sans créer de titres fictifs.
    if "date" in movements:
        movements = movements.sort_values("date", kind="stable")
    metadata = movements.drop_duplicates("symbol", keep="last").copy()
    for col in ("name", "asset_class"):
        if col not in metadata:
            metadata[col] = ""
    totals = totals.merge(metadata[["symbol", "name", "asset_class"]], on="symbol", how="left")
    adjustments = ["SPLIT", "MERGER", "MERGER_CANCELLED", "FREE_RECEIPT", "FREE_DELIVERY", "CORRECTION"]
    totals["review_reason"] = totals.apply(lambda r: "Opérations sur titres/transferts à vérifier" if any(abs(r[t]) > tolerance for t in adjustments) else "", axis=1)
    totals["status"] = totals.apply(lambda r: ("À vérifier (quantité négative)" if r.quantity_reconstructed < -tolerance else
        "Ouverte (à confirmer)" if r.quantity_reconstructed > tolerance else "Clôturée (à confirmer)"), axis=1)
    totals.loc[totals.quantity_reconstructed.abs() <= tolerance, "quantity_reconstructed"] = 0.0
    ordered = ["symbol", "name", "asset_class", *MOVEMENTS, "quantity_reconstructed", "status", "review_reason"]
    totals = totals[ordered].sort_values(["status", "name"], kind="stable").reset_index(drop=True)
    opened = totals.loc[totals.quantity_reconstructed > tolerance].copy()
    closed = totals.loc[totals.quantity_reconstructed.eq(0)].copy()
    review = totals.loc[totals.review_reason.ne("") | (totals.quantity_reconstructed < -tolerance)].copy()
    if not review.empty:
        warnings.append(f"{len(review)} instrument(s) nécessitent une vérification des opérations sur titres/transferts.")
    warnings.append("Les quantités sont estimées à partir du CSV ; comparer avec le relevé actuel avant toute prévision de dividendes.")
    return HoldingsResult(totals, opened, closed, review, warnings)
