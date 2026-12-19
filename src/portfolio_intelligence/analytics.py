from __future__ import annotations

from dataclasses import dataclass
import math

import pandas as pd


@dataclass(frozen=True)
class AnalyticsBundle:
    class_allocation: pd.DataFrame
    sector_allocation: pd.DataFrame
    geography_allocation: pd.DataFrame
    currency_allocation: pd.DataFrame
    positions_estimated: pd.DataFrame
    monthly_evolution: pd.DataFrame
    top_positions: pd.DataFrame


from .private_heuristics import rules as heuristic_rules


def _normalize_name(value: object) -> str:
    return str(value or "").strip()


def _rule_lookup(name: object, rules: list[tuple[tuple[str, ...], str]], default: str) -> str:
    lower = _normalize_name(name).lower()
    for keywords, label in rules:
        if any(keyword in lower for keyword in keywords):
            return label
    return default


def _amount_series(df: pd.DataFrame) -> pd.Series:
    if "amount" not in df.columns:
        return pd.Series([0.0] * len(df), index=df.index, dtype=float)
    return pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)


def _type_series(df: pd.DataFrame) -> pd.Series:
    if "type" not in df.columns:
        return pd.Series([""] * len(df), index=df.index, dtype=str)
    return df["type"].fillna("").astype(str).str.upper().str.strip()


def _name_series(df: pd.DataFrame) -> pd.Series:
    if "name" not in df.columns:
        return pd.Series(["Non renseigné"] * len(df), index=df.index, dtype=str)
    return df["name"].fillna("Non renseigné").astype(str)


def _asset_class_series(df: pd.DataFrame) -> pd.Series:
    if "asset_class" not in df.columns:
        return pd.Series(["Non classé"] * len(df), index=df.index, dtype=str)
    return df["asset_class"].fillna("Non classé").astype(str).str.upper()


def _weights_from_flows(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[group_col, "amount", "weight"])
    grouped = df.groupby(group_col, as_index=False)["exposure_amount"].sum()
    grouped["amount"] = grouped["exposure_amount"].abs()
    total = grouped["amount"].sum()
    grouped["weight"] = grouped["amount"] / total if total else 0.0
    return grouped[[group_col, "amount", "weight"]].sort_values("amount", ascending=False).reset_index(drop=True)


def estimated_position_exposures(transactions: pd.DataFrame) -> pd.DataFrame:
    df = transactions.copy()
    df["name"] = _name_series(df)
    df["asset_class"] = _asset_class_series(df)
    df["type_norm"] = _type_series(df)
    df["amount_num"] = _amount_series(df)
    # Les achats sont généralement négatifs dans les exports bancaires ; on prend la valeur absolue.
    df["buy_amount"] = df["amount_num"].where(df["type_norm"].eq("BUY"), 0.0).abs()
    df["sell_amount"] = df["amount_num"].where(df["type_norm"].eq("SELL"), 0.0).abs()
    keys = ["name", "asset_class"]
    if {"symbol", "shares"}.issubset(df.columns):
        from portfolio_intelligence.holdings import reconstruct_holdings
        holdings = reconstruct_holdings(df)
        df = df[df["symbol"].fillna("").astype(str).str.strip().isin(holdings.open_positions["symbol"])].copy()
        df["symbol"] = df["symbol"].astype(str).str.strip()
        keys = ["symbol"]
    grouped = (
        df.groupby(keys, as_index=False)
        .agg(buy_amount=("buy_amount", "sum"), sell_amount=("sell_amount", "sum"))
    )
    if keys == ["symbol"]:
        grouped = grouped.merge(holdings.open_positions[["symbol", "name", "asset_class"]], on="symbol", how="left")
    grouped["net_cost_estimate"] = (grouped["buy_amount"] - grouped["sell_amount"]).clip(lower=0.0)
    grouped = grouped[grouped["net_cost_estimate"] > 0].copy()
    total = grouped["net_cost_estimate"].sum()
    grouped["weight"] = grouped["net_cost_estimate"] / total if total else 0.0
    # Demonstration rows never use private heuristic rules.
    demo = "symbol" in grouped and not grouped.empty and grouped["symbol"].str.startswith("DEMO_").all()
    for column, key in (("sector", "SECTOR_RULES"), ("geography", "GEO_RULES"), ("currency", "CURRENCY_RULES")):
        selected = heuristic_rules(key, public=demo)
        grouped[column] = grouped["name"].map(lambda x: _rule_lookup(x, selected, "Autres"))
    if "symbol" in grouped:
        from .demo import DEMO_META
        for idx, row in grouped.iterrows():
            if row.symbol in DEMO_META:
                grouped.loc[idx, ["sector", "geography", "currency"]] = DEMO_META[row.symbol]
    return grouped.sort_values("net_cost_estimate", ascending=False).reset_index(drop=True)


def monthly_evolution(transactions: pd.DataFrame, portfolio_value: float) -> pd.DataFrame:
    if "date" not in transactions.columns:
        return pd.DataFrame(columns=["month", "net_flow", "capital_invested", "estimated_value", "estimated_pnl"])
    df = transactions.dropna(subset=["date"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["month", "net_flow", "capital_invested", "estimated_value", "estimated_pnl"])
    df["type_norm"] = _type_series(df)
    df["amount_num"] = _amount_series(df)
    from portfolio_intelligence.performance.dashboard import build_monthly_performance
    monthly = build_monthly_performance(transactions, portfolio_value).rename(columns={"net_contribution": "net_flow"})
    monthly["estimated_pnl"] = float("nan")
    monthly = monthly[["month", "net_flow", "capital_invested", "estimated_value", "estimated_pnl"]]
    return monthly


def invested_asset_value(net_worth) -> float:
    total = float(getattr(net_worth, "total_value", 0) or 0)
    cash = getattr(net_worth, "cash_value", None)
    return max(0.0, total - float(cash)) if cash is not None else total


def build_analytics(transactions: pd.DataFrame, net_worth) -> AnalyticsBundle:
    positions = estimated_position_exposures(transactions)
    exposure = positions.rename(columns={"net_cost_estimate": "exposure_amount"}).copy()
    portfolio_value = float(net_worth.total_value or 0.0)

    # Aucun cours individuel vérifié : ne pas transformer les flux en valeur de marché.
    positions["estimated_current_value"] = float("nan")

    class_alloc = _weights_from_flows(exposure, "asset_class").rename(columns={"asset_class": "Classe d'actifs"})
    sector_alloc = _weights_from_flows(exposure, "sector").rename(columns={"sector": "Secteur"})
    geo_alloc = _weights_from_flows(exposure, "geography").rename(columns={"geography": "Zone"})
    currency_alloc = _weights_from_flows(exposure, "currency").rename(columns={"currency": "Devise"})
    monthly = monthly_evolution(transactions, portfolio_value)
    top = positions[["name", "asset_class", "sector", "geography", "estimated_current_value", "weight"]].head(15).copy()
    return AnalyticsBundle(class_alloc, sector_alloc, geo_alloc, currency_alloc, positions, monthly, top)


def top_label(frame: pd.DataFrame, label_col: str) -> str:
    if frame.empty or label_col not in frame.columns:
        return "—"
    row = frame.iloc[0]
    return f"{row[label_col]} ({row['weight'] * 100:.1f}%)"
