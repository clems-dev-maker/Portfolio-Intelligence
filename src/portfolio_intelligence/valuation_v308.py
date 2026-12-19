"""v3.0.8 — import local de cours/PRU, sans données inventées ni réseau."""
from pathlib import Path
import pandas as pd
from portfolio_intelligence.valuation_v307 import value_positions

INPUT_COLUMNS = ['symbol', 'market_price_eur', 'cost_basis_per_unit_eur', 'as_of']


def create_price_template(holdings, destination: str | Path) -> Path:
    """Génère une ligne par position ouverte, sans prix fictif."""
    positions = holdings.open_positions
    template = pd.DataFrame({
        'symbol': positions['symbol'].astype(str).str.strip(),
        'market_price_eur': [''] * len(positions),
        'cost_basis_per_unit_eur': [''] * len(positions),
        'as_of': [''] * len(positions),
    })
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    template.to_csv(path, index=False, encoding='utf-8-sig')
    return path


def read_price_csv(path: str | Path, holdings) -> pd.DataFrame:
    """Valide le schéma, les identifiants et les valeurs, sans tolérer de prix implicites."""
    try:
        frame = pd.read_csv(path, dtype={'symbol': 'string'}, encoding='utf-8-sig', sep=None, engine='python')
    except pd.errors.EmptyDataError as exc:
        raise ValueError('Le fichier de cours est vide.') from exc
    frame.columns = frame.columns.str.strip()
    missing = set(INPUT_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError('Colonnes manquantes : ' + ', '.join(sorted(missing)))
    frame = frame[INPUT_COLUMNS].copy()
    frame['symbol'] = frame['symbol'].fillna('').str.strip()
    if frame.symbol.eq('').any() or frame.symbol.duplicated().any():
        raise ValueError('Symboles vides ou doublons dans le fichier de cours.')
    known = set(holdings.open_positions['symbol'].astype(str).str.strip())
    unknown = sorted(set(frame.symbol) - known)
    if unknown:
        raise ValueError('Symboles inconnus (positions non ouvertes) : ' + ', '.join(unknown[:10]))
    for col in ('market_price_eur', 'cost_basis_per_unit_eur'):
        raw = frame[col].astype('string').str.strip()
        invalid = raw.notna() & raw.ne('') & pd.to_numeric(raw, errors='coerce').isna()
        if invalid.any():
            raise ValueError(f'Valeur non numérique dans {col} : lignes {list(frame.index[invalid] + 2)}')
        frame[col] = pd.to_numeric(raw, errors='coerce')
    has_price = frame['market_price_eur'].notna()
    dates = pd.to_datetime(frame['as_of'], format='%Y-%m-%d', errors='coerce')
    if (has_price & dates.isna()).any():
        raise ValueError('Chaque cours renseigné doit avoir une date as_of au format AAAA-MM-JJ.')
    # Les lignes vides du modèle sont permises, mais toute date fournie doit être valide.
    supplied_dates = frame['as_of'].notna() & frame['as_of'].astype(str).str.strip().ne('')
    if (supplied_dates & dates.isna()).any():
        raise ValueError('Date as_of invalide : format AAAA-MM-JJ requis.')
    if dates.dropna().nunique() > 1:
        raise ValueError('Dates de cours différentes : un seul instantané est accepté.')
    # Le moteur v307 exige une date pour chaque ligne présente : seules les lignes avec
    # un cours ou un PRU sont transmises, les autres restent PRIX_MANQUANT.
    active = has_price | frame['cost_basis_per_unit_eur'].notna()
    if (active & dates.isna()).any():
        raise ValueError('Date as_of obligatoire pour chaque ligne renseignée.')
    frame = frame.loc[active].copy()
    frame['as_of'] = dates.loc[active].dt.strftime('%Y-%m-%d')
    return frame


def write_valuation_v308(holdings, net_worth, price_csv: str | Path | None, export_dir: str | Path):
    snapshot = read_price_csv(price_csv, holdings) if price_csv is not None else None
    detail, summary = value_positions(holdings, snapshot, net_worth)
    target = Path(export_dir)
    target.mkdir(parents=True, exist_ok=True)
    detail.to_csv(target / 'valorisation_positions_v308.csv', index=False, encoding='utf-8-sig')
    summary.to_csv(target / 'synthese_valorisation_v308.csv', index=False, encoding='utf-8-sig')
    return detail, summary
