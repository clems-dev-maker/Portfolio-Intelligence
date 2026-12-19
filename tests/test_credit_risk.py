import csv
from datetime import date
from decimal import Decimal
import pytest
from portfolio_intelligence.credit_risk import FIELDS,load,classify,template,export

def test_scales():
    assert classify('SP','BBB-')=='INVESTMENT_GRADE'
    assert classify('MOODYS','Ba1')=='HIGH_YIELD'
    assert classify('UNKNOWN','AAA')=='NON_CLASSE'

def test_observation(tmp_path):
    p=tmp_path/'credit.csv'; template(p)
    r=dict(isin='QZCASE005038',name='Synthetic',kind='BOND',issuer='Synthetic',currency='USD',date='2026-01-01',source='fixture',agency='SP',rating_scope='ISSUE',rating='BBB-',rating_date='2026-01-01',rating_source='fixture',maturity='2027-01-01',value_eur='100',modified_duration='4')
    with p.open('a',encoding='utf-8',newline='') as f: csv.DictWriter(f,fieldnames=FIELDS).writerow(r)
    rows=load(p,date(2026,1,2)); assert rows[0]['rate_shock_100bp_eur']==Decimal('-4'); assert rows[0]['spread_shock_200bp_eur']==Decimal('-8'); assert rows[0]['classification']=='INVESTMENT_GRADE'; export(tmp_path/'out.csv',rows)
    with p.open('a',encoding='utf-8',newline='') as f: csv.DictWriter(f,fieldnames=FIELDS).writerow(r)
    with pytest.raises(ValueError,match='dupliqué'): load(p,date(2026,1,2))
