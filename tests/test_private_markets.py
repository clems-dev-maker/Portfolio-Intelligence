import csv
from datetime import date
from decimal import Decimal
import pytest
from portfolio_intelligence.private_markets import FIELDS,load_observations,latest,template

def make(tmp_path, **changes):
    p=tmp_path/'nav.csv'; r=dict(zip(FIELDS,['QZCASE005046','Test','2026-01-01','2','100','60','EUR','1','fixture','BROKER','',''])); r.update(changes)
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerow(r)
    return p

def test_value(tmp_path):
    r=load_observations(make(tmp_path),date(2026,1,2))[0]; assert r['value_eur']==120 and r['pnl_eur']==20 and r['certification']=='NON_CERTIFIE'
@pytest.mark.parametrize('changes',[{'eur_per_currency':'2'},{'unit_value':'NaN'},{'source':''},{'date':'2027-01-01'},{'quantity':'-1'}])
def test_reject(tmp_path,changes):
    with pytest.raises(ValueError): load_observations(make(tmp_path,**changes),date(2026,1,2))
def test_fx(tmp_path):
    r=load_observations(make(tmp_path,currency='USD',eur_per_currency='0.9'),date(2026,5,1))[0]; assert r['value_eur']==108 and r['status']=='ANCIENNE'
def test_latest(tmp_path):
    r=load_observations(make(tmp_path),date(2026,1,2))[0]; assert len(latest([r,r]))==1
