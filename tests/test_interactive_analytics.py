import pandas as pd
import pytest
pytest.importorskip("PySide6")
from portfolio_intelligence.gui.interactive_analytics import prepare_allocation


def test_allocation_aggregates_and_reweights():
    df = pd.DataFrame({'Secteur': ['A', 'A', 'B', 'C'], 'amount': [10, 20, 30, 40]})
    result = prepare_allocation(df, 'Secteur', 2)
    assert result['amount'].sum() == 100
    assert abs(result['weight'].sum() - 1) < 1e-10
    assert 'Autres' in result['Secteur'].tolist()


def test_allocation_empty():
    assert prepare_allocation(pd.DataFrame(), 'Secteur').empty
