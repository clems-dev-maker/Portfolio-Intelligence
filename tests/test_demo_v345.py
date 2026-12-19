import pandas as pd
import pytest
from portfolio_intelligence.evidence_registry import COLUMNS, registry_progress, evidence_registry
from portfolio_intelligence.documentary import smart_beta_queue
from portfolio_intelligence.official_etf import build_official_audit
from portfolio_intelligence.demo import export_destination


def frame():
    row = dict.fromkeys(COLUMNS, '')
    return pd.DataFrame([dict(row, symbol='DEMO_ETF', name='Demo', factor='Quality (fictif)', documentary_readiness='FICTIF_NON_APPLICABLE', certification='NON_CERTIFIEE')])


def test_demo_progress():
    a = frame()
    p = registry_progress(a)
    assert p.status.eq('NON_APPLICABLE').all()
    assert p.local_complete_pct.isna().all()
    assert p.pending.eq(0).all()
    assert evidence_registry(a).priority.eq('NON_APPLICABLE').all()
    assert smart_beta_queue(a).empty


def test_empty_demo_progress():
    assert registry_progress(frame().iloc[:0], demo=True).status.eq('NON_APPLICABLE').all()


def test_mixed_audit_rejected(tmp_path):
    with pytest.raises(ValueError):
        build_official_audit(pd.DataFrame({'symbol':['DEMO_ETF','QZCASE000237']}), tmp_path)


def test_real_progress_unchanged():
    a = frame().assign(symbol='QZCASE000237', documentary_readiness='A_COMPLETER')
    assert registry_progress(a).pending.tolist() == [1,1]
    assert len(smart_beta_queue(a)) == 1


def test_real_export_demo_folder_rejected(tmp_path):
    with pytest.raises(ValueError):
        export_destination(tmp_path/'data/demo_exports/real.csv', False, tmp_path)

@pytest.mark.parametrize('name', ['src/unsafe:stream.py', 'src/folder./test.py', 'src/folder /test.py'])
def test_windows_archive_alias_rejected(name):
    from portfolio_intelligence.privacy_guard import allowed
    assert not allowed(name)
