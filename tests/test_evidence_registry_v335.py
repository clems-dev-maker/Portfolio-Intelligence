import pandas as pd
from portfolio_intelligence.evidence_registry import COLUMNS, evidence_registry, registry_progress


def sample():
    rows = []
    for symbol, status in [('QZCASE000237','A_COMPLETER'), ('QZCASE000716','REVUE_LOCALE_COMPLETE')]:
        row = dict.fromkeys(COLUMNS, '')
        row.update(symbol=symbol, documentary_readiness=status, certification='NON_CERTIFIEE')
        rows.append(row)
    return pd.DataFrame(rows)


def test_priority_and_no_promotion():
    result = evidence_registry(sample())
    assert result.iloc[0].priority == 'P0_SMART_BETA'
    assert result.certification.eq('NON_CERTIFIEE').all()


def test_progress():
    result = registry_progress(sample())
    assert result.local_complete_pct.tolist() == [50,0]
    assert result.pending.tolist() == [1,1]


def test_empty():
    result = registry_progress(sample().iloc[:0])
    assert result.local_complete_pct.isna().all()
