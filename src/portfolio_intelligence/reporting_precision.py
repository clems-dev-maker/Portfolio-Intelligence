"""Formats d’affichage, sans modification des données numériques."""
import pandas as pd


def mc_display(frame):
    result = frame.astype(object).copy()
    for i, row in result.iterrows():
        label, value = row["Indicateur"], row["Valeur"]
        if isinstance(value, (int, float)) and pd.notna(value):
            if any(k in label for k in ("Rendement", "Volatilité", "Probabilité", "Drawdown")):
                value = f"{value:.2%}"
            elif "Nombre" in label or "Horizon" in label:
                value = str(int(value))
            else:
                value = f"{value:,.2f} €".replace(",", " ")
            result.loc[i, "Valeur"] = value
    return result
