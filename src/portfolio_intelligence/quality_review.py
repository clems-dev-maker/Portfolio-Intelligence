"""Local review statuses for data-quality alerts; no financial data is persisted."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

STATUSES = ("À vérifier", "En cours", "Vérifié")

def alert_key(row) -> str:
    return f"{row['code']}::{row['symbol']}"

def load_reviews(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(k): v for k, v in data.items() if v in STATUSES} if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}

def save_reviews(path: Path, reviews: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in reviews.items() if v in STATUSES}
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)

def filter_alerts(alerts: pd.DataFrame, query: str, severity: str, status: str, reviews: dict[str, str]) -> pd.DataFrame:
    frame = alerts.copy()
    if severity in ('HIGH', 'MEDIUM'):
        frame = frame.loc[frame['severity'].eq(severity)]
    if query.strip():
        cols = ['code', 'symbol', 'message', 'action']
        mask = frame[cols].fillna('').astype(str).apply(lambda c: c.str.contains(query.strip(), case=False, regex=False)).any(axis=1)
        frame = frame.loc[mask]
    if status in STATUSES:
        frame = frame.loc[frame.apply(lambda r: reviews.get(alert_key(r), 'À vérifier') == status, axis=1)]
    return frame
