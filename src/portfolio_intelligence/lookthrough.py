from __future__ import annotations

from dataclasses import dataclass, field
import math

from .private_catalog import catalog_value
from .private_heuristics import rules as heuristic_rules, model_key
import pandas as pd
from portfolio_intelligence.instrument_classification import classify_instrument, coverage_rows, enrich_coverage

from portfolio_intelligence.analytics import estimated_position_exposures, invested_asset_value


@dataclass(frozen=True)
class LookThroughBundle:
    company_exposure: pd.DataFrame
    sector_exposure: pd.DataFrame
    geography_exposure: pd.DataFrame
    currency_exposure: pd.DataFrame
    theme_exposure: pd.DataFrame
    hidden_concentration: pd.DataFrame
    coverage: pd.DataFrame
    mapping_audit: pd.DataFrame = field(default_factory=pd.DataFrame)


# Modèle look-through volontairement déterministe et local.
# Les pondérations sont des approximations prudentes pour donner une vision consolidée.
# Dans une version ultérieure, elles pourront être remplacées par les CSV officiels des émetteurs.
ETF_HOLDINGS = catalog_value("ETF_HOLDINGS")

DIRECT_COMPANY_META = catalog_value("DIRECT_COMPANY_META")


# Correspondances et modèles sectoriels configurés localement, non certifiés.
ISIN_MODELS = catalog_value("ISIN_MODELS")
ETF_HOLDINGS.update(heuristic_rules("ETF_SECTOR_MODELS"))


def _name_key(name):
    return model_key(name)


ETF_HOLDINGS['demo quality'] = [
    {'company':'Demo Alpha','weight':0.6,'sector':'Technologie','geography':'Europe','currency':'EUR','theme':'Quality'},
    {'company':'Demo Beta','weight':0.4,'sector':'Santé','geography':'États-Unis','currency':'EUR','theme':'Quality'},
]

def resolve_etf(name, symbol=""):
    symbol = str(symbol).strip().upper()
    if symbol == "DEMO_ETF":
        return ("demo quality", "ISIN_LOCAL") if name == "Demo World Quality" else (None, "IDENTITY_CONFLICT")
    if symbol.startswith("DEMO_"):
        return None, "UNMAPPED_IDENTITY"
    key = _name_key(name)
    if symbol in ISIN_MODELS:
        expected = ISIN_MODELS[symbol]
        if key != expected:
            return None, "IDENTITY_CONFLICT"
        key, status = expected, "ISIN_LOCAL"
    elif symbol:
        return None, "UNMAPPED_IDENTITY"
    else:
        status = "NAME_ONLY_LOCAL"
    if key is None:
        return None, "UNMAPPED_NAME"
    model = ETF_HOLDINGS.get(key)
    if model is None:
        return None, "UNMAPPED_NAME"
    weights = [float(h["weight"]) for h in model]
    allowed = heuristic_rules("ETF_MODEL_CONSTRAINTS")
    if (not weights or any(not math.isfinite(w) or w < 0 for w in weights)
        or not math.isclose(sum(weights), 1.0, abs_tol=1e-6)
        or (key in allowed and any(h["sector"] not in allowed[key] for h in model))):
        return None, "INVALID_MODEL"
    return key, "SECTOR_ONLY_LOCAL" if key in heuristic_rules("ETF_SECTOR_MODELS") else status


def _match_etf_model(name):
    key, _ = resolve_etf(name)
    return ETF_HOLDINGS.get(key)


def _direct_meta(name: str, asset_class: str) -> dict[str, str]:
    lower = name.lower()
    for key, meta in DIRECT_COMPANY_META.items():
        if key in lower:
            return meta
    if asset_class.upper() == "CRYPTO" or any(token in lower for token in heuristic_rules("DIRECT_CRYPTO_KEYWORDS")):
        return {"company": name, "sector": "Crypto", "geography": "Décentralisé", "currency": "Crypto", "theme": "Crypto"}
    if "gold" in lower or "silver" in lower or "palladium" in lower:
        return {"company": name, "sector": "Métaux précieux", "geography": "Monde", "currency": "USD", "theme": "Métaux précieux"}
    if "bond" in lower or "dez." in lower or "aug." in lower or "sept." in lower:
        return {"company": name, "sector": "Obligations", "geography": "Mixte", "currency": "Mixte", "theme": "Obligations"}
    return {"company": name, "sector": "Autres", "geography": "Autres", "currency": "Autres", "theme": "Autres"}


def _allocation(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[group_col, "amount", "weight"])
    grouped = df.groupby(group_col, as_index=False)["lookthrough_value"].sum()
    grouped = grouped.rename(columns={"lookthrough_value": "amount"})
    total = grouped["amount"].sum()
    grouped["weight"] = grouped["amount"] / total if total else 0.0
    return grouped.sort_values("amount", ascending=False).reset_index(drop=True)


def build_lookthrough(transactions: pd.DataFrame, net_worth) -> LookThroughBundle:
    positions = estimated_position_exposures(transactions)
    if positions.empty:
        empty = pd.DataFrame(columns=["company", "amount", "weight"])
        audit_frame = pd.DataFrame(columns=["symbol", "name", "model", "status", "source", "proxy_eur", "notional_eur", "instrument_type", "classification_source"])
        audit_frame = enrich_coverage(audit_frame)
        return LookThroughBundle(empty, empty, empty, empty, empty, empty, pd.DataFrame(coverage_rows(audit_frame), columns=["Indicateur", "Valeur"]), audit_frame)

    rows: list[dict[str, object]] = []
    audit = []
    for _, pos in positions.iterrows():
        name = str(pos.get("name", ""))
        asset_class = str(pos.get("asset_class", ""))
        position_value = float(pos["net_cost_estimate"])
        # Les ETF à levier sont traités en notionnel pour visualiser l'exposition économique.
        leverage = 2.0 if "2x" in name.lower() or "leveraged" in name.lower() else 1.0
        is_fund = asset_class.upper() in {"FUND", "ETF", "PRIVATE_FUND", "ETC", "ETP"}
        key, status = resolve_etf(name, pos.get("symbol", "")) if is_fund else (None, "DIRECT")
        model = ETF_HOLDINGS.get(key)
        instrument_type, classification_source = classify_instrument(pos.get("symbol", ""), name, asset_class)
        if is_fund:
            audit.append({"symbol": pos.get("symbol", ""), "name": name, "model": key or "—",
                          "status": status, "source": ("Modèle fictif" if key == "demo quality" else "Local non certifié") if model else "Composition inconnue",
                          "proxy_eur": position_value, "notional_eur": position_value * leverage,
                          "instrument_type": instrument_type, "classification_source": classification_source})
        if model:
            for holding in model:
                h_weight = float(holding["weight"]) / sum(float(h["weight"]) for h in model)
                rows.append({
                    "source_position": name,
                    "source_id": str(pos.get("symbol", "") or name),
                    "company_eligible": (status != "SECTOR_ONLY_LOCAL" and not holding["company"].startswith("Autres ")),
                    "company": holding["company"],
                    "sector": holding["sector"],
                    "geography": holding["geography"],
                    "currency": holding["currency"],
                    "theme": holding["theme"],
                    "source_value": position_value,
                    "holding_weight": h_weight,
                    "lookthrough_value": position_value * leverage * h_weight,
                    "leverage_factor": leverage,
                    "mode": "ETF look-through",
                })
        else:
            meta = ({"company": "Non ventilé : " + name, "sector": "Inconnu", "geography": "Inconnue", "currency": "Inconnue", "theme": "Inconnu"}
                    if is_fund else _direct_meta(name, asset_class))
            if not is_fund:
                from .demo import DEMO_META
                if pos.get("symbol") in DEMO_META:
                    sector, geography, currency = DEMO_META[pos.get("symbol")]
                    meta = dict(company=name, sector=sector, geography=geography, currency=currency, theme=sector)
            rows.append({
                "source_position": name,
                "source_id": str(pos.get("symbol", "") or name),
                "company_eligible": asset_class.upper() == "STOCK",
                "company": meta["company"],
                "sector": meta["sector"],
                "geography": meta["geography"],
                "currency": meta["currency"],
                "theme": meta["theme"],
                "source_value": position_value,
                "holding_weight": 1.0,
                "lookthrough_value": position_value * leverage,
                "leverage_factor": leverage,
                "mode": "Direct / non modélisé",
            })

    detail = pd.DataFrame(rows)
    company = _allocation(detail, "company").rename(columns={"company": "Société"})
    sector = _allocation(detail, "sector").rename(columns={"sector": "Secteur modélisé"})
    geography = _allocation(detail, "geography").rename(columns={"geography": "Zone modélisée"})
    currency = _allocation(detail, "currency").rename(columns={"currency": "Devise modélisée"})
    theme = _allocation(detail, "theme").rename(columns={"theme": "Thème"})
    hidden = (
        detail.loc[detail.company_eligible].groupby("company", as_index=False)
        .agg(sources=("source_position", lambda x: ", ".join(sorted(set(map(str, x)))[:5])), amount=("lookthrough_value", "sum"), source_count=("source_id", "nunique"))
        .sort_values("amount", ascending=False)
        .reset_index(drop=True)
    )
    total = detail["lookthrough_value"].sum()
    hidden = hidden.loc[hidden.source_count.ge(2)].copy()
    hidden["weight"] = hidden["amount"] / total if total else 0.0
    hidden = hidden.rename(columns={"company": "Société", "sources": "Sources"})
    base = float(positions["net_cost_estimate"].sum())
    coverage = pd.DataFrame([["Base proxy positif (EUR)", base], ["Base notionnelle avec levier (EUR)", total], ["Surcroît notionnel (EUR)", total - base], ["Couverture en valeur de marché", "Inconnue"], ["Composition ETF", "Modèle fictif non certifié" if any(a["model"] == "demo quality" for a in audit) else "Modèle local non certifié ; inconnus non ventilés"], ["Levier", "Hypothèse x2 ; pas un rendement long terme x2"]], columns=["Indicateur", "Valeur"])
    audit_frame = pd.DataFrame(audit, columns=["symbol", "name", "model", "status", "source", "proxy_eur", "notional_eur", "instrument_type", "classification_source"])
    audit_frame = enrich_coverage(audit_frame)
    coverage = pd.concat([coverage, pd.DataFrame(coverage_rows(audit_frame), columns=coverage.columns)], ignore_index=True)
    return LookThroughBundle(company, sector, geography, currency, theme, hidden, coverage, audit_frame)


def lookthrough_value(frame: pd.DataFrame, label_col: str) -> str:
    if frame.empty or label_col not in frame.columns:
        return "—"
    row = frame.iloc[0]
    return f"{row[label_col]} ({row['weight'] * 100:.1f}%)"
