
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .utils.paths import INSTRUMENT_REFERENCE_FILE


SCHEMA_VERSION = 2

EXPECTED_SECTIONS = {
    "classification": {
        "equity_ids",
        "bond_ids",
        "commodity_ids",
        "mandates",
    },
    "lookthrough": {
        "etf_holdings",
        "direct_company_meta",
        "isin_models",
    },
}


class InstrumentReferenceError(ValueError):
    """Erreur de validation du référentiel privé."""


def _reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result = {}

    for key, value in pairs:
        if key in result:
            raise InstrumentReferenceError(
                "Clé JSON dupliquée."
            )

        result[key] = value

    return result


def _reject_non_finite(value: str) -> None:
    raise InstrumentReferenceError(
        "Valeur numérique JSON non autorisée."
    )

def _parse_finite_float(value: str) -> float:
    """Convertit un nombre JSON en flottant fini."""

    number = float(value)

    if not math.isfinite(number):
        raise InstrumentReferenceError(
            "Valeur numérique JSON non autorisée."
        )

    return number


def _decode_set(value: Any) -> set[str]:
    """Reconstruit un ensemble de chaînes validé."""

    if not isinstance(value, dict):
        raise InstrumentReferenceError(
            "Structure d'ensemble invalide."
        )

    if set(value) != {"__type__", "items"}:
        raise InstrumentReferenceError(
            "Contrat de sérialisation invalide."
        )

    if value["__type__"] != "set":
        raise InstrumentReferenceError(
            "Marqueur de sérialisation invalide."
        )

    items = value["items"]

    if not isinstance(items, list):
        raise InstrumentReferenceError(
            "Liste d'éléments invalide."
        )

    if not all(isinstance(item, str) for item in items):
        raise InstrumentReferenceError(
            "Type d'élément invalide."
        )

    if len(items) != len(set(items)):
        raise InstrumentReferenceError(
            "Doublons détectés dans un ensemble."
        )

    return set(items)


def load_instrument_reference(
    path: Path | None = None,
) -> dict[str, Any]:
    """Charge et valide le référentiel privé."""

    reference_path = (
        INSTRUMENT_REFERENCE_FILE
        if path is None
        else Path(path)
    )

    try:
        data = json.loads(
            reference_path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite,
            parse_float=_parse_finite_float,
    )

    except FileNotFoundError:
        raise InstrumentReferenceError(
            "Référentiel privé absent."
        ) from None

    except (OSError, UnicodeError, ValueError, RecursionError):
        raise InstrumentReferenceError(
            "Référentiel privé illisible ou invalide."
        ) from None

    if not isinstance(data, dict):
        raise InstrumentReferenceError(
        "Racine JSON invalide."
    )

    expected_root_keys = {
        "schema_version",
        *EXPECTED_SECTIONS,
    }

    if set(data) != expected_root_keys:
        raise InstrumentReferenceError(
            "Contrat de racine JSON invalide."
        )

    version = data.get("schema_version")

    if type(version) is not int or version != SCHEMA_VERSION:
        raise InstrumentReferenceError(
            "Version du schéma non prise en charge."
        )

    for section, expected_keys in EXPECTED_SECTIONS.items():
        content = data.get(section)

        if not isinstance(content, dict):
            raise InstrumentReferenceError(
            "Section obligatoire absente ou invalide."
        )

        if set(content) != expected_keys:
            raise InstrumentReferenceError(
            "Contrat de section invalide."
        )

    classification = data["classification"]
    lookthrough = data["lookthrough"]

    if not isinstance(classification["mandates"], dict):
        raise InstrumentReferenceError(
            "Structure de dictionnaire métier invalide."
        )

    

    for field in (
        "etf_holdings",
        "direct_company_meta",
        "isin_models",
    ):
        if not isinstance(lookthrough[field], dict):
            raise InstrumentReferenceError(
                "Structure de dictionnaire métier invalide."
            )

    classification["equity_ids"] = _decode_set(
        classification["equity_ids"]
    )

    classification["bond_ids"] = _decode_set(
        classification["bond_ids"]
    )

    classification["commodity_ids"] = _decode_set(
        classification["commodity_ids"]
    )

    return data
