from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from portfolio_intelligence.risk.engine import build_risk, risk_value
from portfolio_intelligence.performance.dashboard import build_performance, perf_value


@dataclass(frozen=True)
class MonteCarloBundle:
    summary: pd.DataFrame
    percentiles: pd.DataFrame
    scenarios: pd.DataFrame
    objective_probabilities: pd.DataFrame
    sample_paths: pd.DataFrame


def _safe_float(value: object, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def run_monte_carlo(
    transactions: pd.DataFrame,
    net_worth,
    metrics,
    years: int = 30,
    monthly_contribution: float = 300.0,
    simulations: int = 5000,
    seed: int = 42,
) -> MonteCarloBundle:
    """Run a deterministic Monte Carlo projection for the portfolio.

    This is a planning model, not a market prediction. Expected return and volatility
    are inferred from the existing performance/risk modules so the dashboard remains
    consistent with previous versions.
    """
    if years < 1 or simulations < 1 or monthly_contribution < 0:
        raise ValueError("Horizon, simulations et versements invalides")
    portfolio_value = float(getattr(net_worth, "total_value", 0.0) or 0.0)
    risk = build_risk(transactions, net_worth, metrics)
    perf = build_performance(transactions, net_worth, metrics)

    expected_return = risk_value(risk.summary, "Rendement attendu annualisé") or perf_value(perf.summary, "CAGR estimé") or 0.065
    volatility = risk_value(risk.summary, "Volatilité annualisée estimée") or 0.20
    expected_return = float(np.clip(expected_return, -0.05, 0.18))
    volatility = float(np.clip(volatility, 0.03, 0.65))

    months = max(1, int(years * 12))
    rng = np.random.default_rng(seed)
    monthly_mu = (1.0 + expected_return) ** (1.0 / 12.0) - 1.0
    monthly_vol = volatility / math.sqrt(12.0)
    returns = rng.normal(monthly_mu, monthly_vol, size=(simulations, months))
    values = np.empty((simulations, months + 1), dtype=float)
    values[:, 0] = portfolio_value
    for m in range(months):
        values[:, m + 1] = np.maximum(0.0, values[:, m] * (1.0 + returns[:, m]) + monthly_contribution)

    horizons = sorted(set([h for h in (5, 10, 20, 30) if h <= years] + [years]))
    rows = []
    for horizon in horizons:
        month = min(horizon * 12, months)
        terminal = values[:, month]
        rows.append(
            {
                "horizon_years": horizon,
                "p05": float(np.percentile(terminal, 5)),
                "p25": float(np.percentile(terminal, 25)),
                "median": float(np.percentile(terminal, 50)),
                "p75": float(np.percentile(terminal, 75)),
                "p95": float(np.percentile(terminal, 95)),
            }
        )
    percentiles = pd.DataFrame(rows)

    terminal = values[:, -1]
    invested_total = portfolio_value + monthly_contribution * months
    loss_probability = float(np.mean(terminal < invested_total))
    peaks = np.maximum.accumulate(values, axis=1)
    drawdowns = np.divide(values, peaks, out=np.ones_like(values), where=peaks > 0) - 1.0
    max_drawdown = drawdowns.min(axis=1)
    scenarios = pd.DataFrame(
        [
            ["Nature du scénario", "Patrimonial conditionnel ; non calibré sur les valeurs de marché"],
            ["Source des paramètres", "Proxy positif / hypothèses de repli ; appliqués au patrimoine total"],
            ["Valeur initiale", portfolio_value],
            ["Versement mensuel", monthly_contribution],
            ["Rendement attendu annualisé", expected_return],
            ["Volatilité annualisée estimée", volatility],
            ["Nombre de simulations", simulations],
            ["Horizon années", years],
            ["Capital total versé projeté", invested_total],
            ["Valeur médiane finale", float(np.percentile(terminal, 50))],
            ["Valeur prudente P5", float(np.percentile(terminal, 5))],
            ["Valeur optimiste P95", float(np.percentile(terminal, 95))],
            ["Probabilité finale < capital versé", loss_probability],
            ["Drawdown médian simulé", float(np.percentile(max_drawdown, 50))],
            ["Drawdown sévère P5", float(np.percentile(max_drawdown, 5))],
        ],
        columns=["Indicateur", "Valeur"],
    )

    objectives = [10_000, 25_000, 50_000, 100_000, 250_000, 500_000]
    objective_probabilities = pd.DataFrame(
        [{"Objectif": obj, "Probabilité": float(np.mean(terminal >= obj))} for obj in objectives]
    )

    sample_indices = np.linspace(0, simulations - 1, num=min(10, simulations), dtype=int)
    sample_paths = pd.DataFrame({"month": np.arange(months + 1)})
    for i, idx in enumerate(sample_indices, start=1):
        sample_paths[f"scenario_{i}"] = values[idx]
    sample_paths["median"] = np.percentile(values, 50, axis=0)
    sample_paths["p05"] = np.percentile(values, 5, axis=0)
    sample_paths["p95"] = np.percentile(values, 95, axis=0)

    summary = pd.DataFrame(
        [
            ["Valeur médiane à 10 ans", _safe_float(percentiles.loc[percentiles["horizon_years"].eq(10), "median"].iloc[0]) if 10 in percentiles["horizon_years"].values else float("nan")],
            ["Valeur médiane à 20 ans", _safe_float(percentiles.loc[percentiles["horizon_years"].eq(20), "median"].iloc[0]) if 20 in percentiles["horizon_years"].values else float("nan")],
            ["Valeur médiane à 30 ans", float(percentiles.loc[percentiles["horizon_years"].eq(30), "median"].iloc[0]) if 30 in percentiles["horizon_years"].values else float("nan")],
            ["Probabilité objectif 100k", float(np.mean(terminal >= 100_000))],
            ["Probabilité finale < capital versé", loss_probability],
            ["Drawdown sévère P5", float(np.percentile(max_drawdown, 5))],
        ],
        columns=["Indicateur", "Valeur"],
    )
    return MonteCarloBundle(summary, percentiles, scenarios, objective_probabilities, sample_paths)


def mc_value(summary: pd.DataFrame, label: str) -> float:
    if summary is None or summary.empty:
        return 0.0
    row = summary[summary["Indicateur"].eq(label)]
    if row.empty:
        return 0.0
    return _safe_float(row.iloc[0]["Valeur"], 0.0)
