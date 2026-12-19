
from __future__ import annotations

import hashlib
import json

import pytest

from portfolio_intelligence import instrument_reference
from portfolio_intelligence.instrument_reference import (
    InstrumentReferenceError,
    load_instrument_reference,
)


@pytest.fixture
def reference_data():
    """Référentiel entièrement synthétique."""
    return {
        "schema_version": 2,
        "classification": {
            "equity_ids": {
                "__type__": "set",
                "items": ["DEMO_EQUITY_A", "DEMO_EQUITY_B"],
            },
            "bond_ids": {
                "__type__": "set",
                "items": ["DEMO_BOND_A"],
            },
            "mandates": {},
            "commodity_ids": {
                "__type__": "set",
                "items": ["DEMO_COMMODITY_A"],
            },
        },
        "lookthrough": {
            "etf_holdings": {},
            "direct_company_meta": {},
            "isin_models": {},
        },
    }


@pytest.fixture
def reference_file(tmp_path, reference_data):
    path = tmp_path / "synthetic_reference.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )
    return path


# ==================================================
# CHARGEMENT NOMINAL
# ==================================================

def test_valid_reference(reference_file):
    result = load_instrument_reference(reference_file)

    assert result["schema_version"] == 2

    classification = result["classification"]
    lookthrough = result["lookthrough"]

    assert classification["equity_ids"] == {
        "DEMO_EQUITY_A",
        "DEMO_EQUITY_B",
    }

    assert classification["bond_ids"] == {
        "DEMO_BOND_A",
    }
    assert classification["commodity_ids"] == {
        "DEMO_COMMODITY_A",
    }

    assert isinstance(classification["equity_ids"], set)
    assert isinstance(classification["bond_ids"], set)
    assert isinstance(classification["mandates"], dict)
    assert isinstance(classification["commodity_ids"], set)

    assert isinstance(lookthrough["etf_holdings"], dict)
    assert isinstance(lookthrough["direct_company_meta"], dict)
    assert isinstance(lookthrough["isin_models"], dict)


def test_default_path_isolated(reference_file, monkeypatch):
    monkeypatch.setattr(
        instrument_reference,
        "INSTRUMENT_REFERENCE_FILE",
        reference_file,
    )

    assert load_instrument_reference() == (
        load_instrument_reference(reference_file)
    )


def test_empty_sets(tmp_path, reference_data):
    classification = reference_data["classification"]

    classification["equity_ids"]["items"] = []
    classification["bond_ids"]["items"] = []

    path = tmp_path / "empty_sets.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    result = load_instrument_reference(path)

    assert result["classification"]["equity_ids"] == set()
    assert result["classification"]["bond_ids"] == set()


# ==================================================
# STABILITE ET INTEGRITE
# ==================================================

def test_independent_loads(reference_file):
    first = load_instrument_reference(reference_file)
    second = load_instrument_reference(reference_file)

    assert first == second
    assert first is not second

    assert first["classification"] is not second["classification"]
    assert first["lookthrough"] is not second["lookthrough"]

    assert (
        first["classification"]["equity_ids"]
        is not second["classification"]["equity_ids"]
    )

    assert (
        first["classification"]["bond_ids"]
        is not second["classification"]["bond_ids"]
    )

    first["classification"]["equity_ids"].add(
        "DEMO_MUTATION"
    )

    assert (
        "DEMO_MUTATION"
        not in second["classification"]["equity_ids"]
    )

    assert second == load_instrument_reference(reference_file)


def test_file_integrity(reference_file):
    before = hashlib.sha256(
        reference_file.read_bytes()
    ).digest()

    load_instrument_reference(reference_file)

    after = hashlib.sha256(
        reference_file.read_bytes()
    ).digest()

    assert before == after


# ==================================================
# GESTION DES ERREURS
# ==================================================

def test_missing_reference(tmp_path):
    path = tmp_path / "missing_reference.json"

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{",
        '{"schema_version":',
        '{"schema_version": 1,}',
    ],
)
def test_malformed_json(tmp_path, content):
    path = tmp_path / "malformed.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


def test_invalid_encoding(tmp_path):
    path = tmp_path / "invalid_encoding.json"
    path.write_bytes(b"\xff\xfe\xff")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "root",
    [[], None, 42, "DEMO_ROOT"],
)
def test_invalid_root(tmp_path, root):
    path = tmp_path / "invalid_root.json"
    path.write_text(json.dumps(root), encoding="utf-8")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


# ==================================================
# VALIDATION DU SCHEMA
# ==================================================

@pytest.mark.parametrize(
    "version",
    [0, 1, 3, -1, "2", True, 2.0, None],
)
def test_invalid_schema_version(
    tmp_path,
    reference_data,
    version,
):
    reference_data["schema_version"] = version

    path = tmp_path / "invalid_version.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


def test_missing_schema_version(tmp_path, reference_data):
    del reference_data["schema_version"]

    path = tmp_path / "missing_version.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "section",
    ["classification", "lookthrough"],
)
def test_missing_section(tmp_path, reference_data, section):
    del reference_data[section]

    path = tmp_path / "missing_section.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "section",
    ["classification", "lookthrough"],
)
def test_invalid_section_type(
    tmp_path,
    reference_data,
    section,
):
    reference_data[section] = []

    path = tmp_path / "invalid_section.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "section,key",
    [
        ("classification", "equity_ids"),
        ("classification", "bond_ids"),
        ("classification", "mandates"),
        ("classification", "commodity_ids"),
        ("lookthrough", "etf_holdings"),
        ("lookthrough", "direct_company_meta"),
        ("lookthrough", "isin_models"),
    ],
)
def test_missing_section_key(
    tmp_path,
    reference_data,
    section,
    key,
):
    del reference_data[section][key]

    path = tmp_path / "missing_key.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "section",
    ["classification", "lookthrough"],
)
def test_unexpected_section_key(
    tmp_path,
    reference_data,
    section,
):
    reference_data[section]["unexpected"] = {}

    path = tmp_path / "unexpected_key.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


# ==================================================
# VALIDATION DE LA SERIALISATION
# ==================================================

@pytest.mark.parametrize(
    "field",
    ["equity_ids", "bond_ids"],
)
@pytest.mark.parametrize(
    "invalid_value",
    [
        [],
        None,
        {},
        {"__type__": "set"},
        {"items": []},
        {"__type__": "list", "items": []},
        {"__type__": "set", "items": "DEMO"},
        {"__type__": "set", "items": [123]},
        {"__type__": "set", "items": [True]},
        {"__type__": "set", "items": ["DEMO", "DEMO"]},
        {"__type__": "set", "items": [], "extra": True},
    ],
)
def test_invalid_set(
    tmp_path,
    reference_data,
    field,
    invalid_value,
):
    reference_data["classification"][field] = invalid_value

    path = tmp_path / "invalid_set.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


# ==================================================
# ROBUSTESSE JSON
# ==================================================

@pytest.mark.parametrize(
    "duplicate_fragment",
    [
        '"schema_version": 1,',
        '"lookthrough": {},',
    ],
)
def test_duplicate_json_keys(
    tmp_path,
    reference_data,
    duplicate_fragment,
):
    content = json.dumps(reference_data)
    content = "{" + duplicate_fragment + content[1:]

    path = tmp_path / "duplicate_keys.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "constant",
    ["NaN", "Infinity", "-Infinity"],
)
def test_non_finite_json_constants(
    tmp_path,
    reference_data,
    constant,
):
    content = json.dumps(reference_data)
    content = content[:-1] + ', "numeric": ' + constant + "}"

    path = tmp_path / "non_finite.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


# ==================================================
# CONFIDENTIALITE DES ERREURS
# ==================================================

def test_error_message_does_not_expose_path(tmp_path):
    path = tmp_path / "DEMO_CONFIDENTIAL_PATH.json"

    with pytest.raises(InstrumentReferenceError) as error:
        load_instrument_reference(path)

    assert str(path) not in str(error.value)
    assert path.name not in str(error.value)


def test_error_message_does_not_expose_content(tmp_path):
    marker = "DEMO_CONFIDENTIAL_CONTENT"

    path = tmp_path / "invalid_content.json"
    path.write_text(
        '{"' + marker + '":',
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError) as error:
        load_instrument_reference(path)

    assert marker not in str(error.value)


# ==================================================
# RENFORCEMENT DU CONTRAT DE VALIDATION
# ==================================================

def test_unexpected_root_key(tmp_path, reference_data):
    reference_data["unexpected"] = {}

    path = tmp_path / "unexpected_root.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "section,field,invalid_value",
    [
        ("classification", "mandates", []),
        ("classification", "commodity_ids", {}),
        ("classification", "commodity_ids", []),
        ("classification", "commodity_ids", "DEMO_INVALID"),
        ("classification", "commodity_ids", None),
        ("lookthrough", "etf_holdings", []),
        ("lookthrough", "direct_company_meta", []),
        ("lookthrough", "isin_models", []),
    ],
)
def test_invalid_field_type(
    tmp_path,
    reference_data,
    section,
    field,
    invalid_value,
):
    reference_data[section][field] = invalid_value

    path = tmp_path / "invalid_field_type.json"
    path.write_text(
        json.dumps(reference_data),
        encoding="utf-8",
    )

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)


@pytest.mark.parametrize(
    "numeric_value",
    ["1e999", "-1e999"],
)
def test_numeric_overflow(
    tmp_path,
    reference_data,
    numeric_value,
):
    reference_data["classification"]["mandates"] = {
        "DEMO_NUMERIC": "DEMO_OVERFLOW"
    }

    content = json.dumps(reference_data).replace(
        '"DEMO_OVERFLOW"',
        numeric_value,
    )

    path = tmp_path / "numeric_overflow.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(InstrumentReferenceError):
        load_instrument_reference(path)
