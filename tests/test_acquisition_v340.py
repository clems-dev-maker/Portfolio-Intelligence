import pytest
from portfolio_intelligence.acquisition import review_queue, acquire
from portfolio_intelligence.official_sources import SOURCES


def test_empty_queue(tmp_path):
    frame = review_queue(tmp_path)
    assert set(frame.symbol) == set(SOURCES)
    assert set(frame.next_action) == {'OBTENIR_PDF_EMETTEUR'}
    assert set(frame.certification) == {'NON_CERTIFIE'}
    assert set(frame.composition_status) == {'NON_CERTIFIE'}


def test_missing_file(tmp_path):
    with pytest.raises(ValueError):
        acquire(tmp_path, next(iter(SOURCES)), tmp_path / 'missing.pdf')
    assert not (tmp_path / 'etf_evidence').exists()
