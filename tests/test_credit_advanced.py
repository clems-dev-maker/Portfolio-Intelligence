import csv
from datetime import date
from decimal import Decimal
from portfolio_intelligence.credit_risk import FIELDS, OPTIONAL, load, classify

def test_advanced(tmp_path):
    p=tmp_path/'credit.csv'
    base=dict(isin='US0000000001',name='Synthetic',kind='BOND',issuer='Synthetic',currency='USD',date='2026-01-01',source='fixture',value_eur='100',modified_duration='4')
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS+OPTIONAL);w.writeheader();w.writerow(base);w.writerow(dict(base,isin='US0000000002',value_eur='0'));w.writerow(dict(base,isin='US0000000003',kind='BOND_ETF',effective_duration='6',yield_type='YTW'));w.writerow(dict(base,isin='US0000000004',agency='SP',rating='D',rating_scope='ISSUE',rating_date='2024-01-01',rating_source='fixture'))
    a,b,c,d=load(p,date(2026,1,2))
    assert a['combined_shock_eur']==Decimal('-22')
    assert b['rate_shock_100bp_eur'] is None
    assert c['rate_shock_100bp_eur']==Decimal('-6') and c['combined_shock_eur'] is None
    assert d['classification']=='DEFAULT' and d['rating_freshness']=='STALE' and d['combined_shock_eur'] is None
    assert classify('FITCH','RD')=='DEFAULT'
