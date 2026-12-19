"""Independent, non-certified private-market observations; never feeds global valuation."""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ['isin','name','date','quantity','cost_eur','unit_value','currency','eur_per_currency','source','kind','liquidity','fees_note']

def template(path):
    with open(path,'x',encoding='utf-8-sig',newline='') as f:
        csv.DictWriter(f,fieldnames=FIELDS).writeheader()

def number(value):
    try:
        n=Decimal(value)
        if not n.is_finite() or n < 0: raise ValueError('Nombre invalide')
        return n
    except InvalidOperation as exc:
        raise ValueError('Nombre invalide') from exc

def load_observations(path, as_of=None):
    as_of=as_of or date.today()
    rows=[]; seen=set()
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []): raise ValueError('Colonnes manquantes : utiliser le modèle')
        for line,r in enumerate(reader,2):
            try:
                if not all(r.get(k,'').strip() for k in FIELDS[:9]) or not r['kind'].strip(): raise ValueError('Champ obligatoire vide')
                d=date.fromisoformat(r['date']); isin=r['isin'].strip().upper()
                if len(isin)!=12 or not isin.isalnum(): raise ValueError('ISIN invalide')
                if d>as_of: raise ValueError('Date future')
                if r['kind'] not in ('NAV','BROKER'): raise ValueError('Type NAV ou BROKER requis')
                key=(isin,d,r['kind'])
                if key in seen: raise ValueError('Observation dupliquée')
                seen.add(key)
                currency=r['currency']; fx=number(r['eur_per_currency'])
                if len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or fx<=0 or (currency=='EUR' and fx!=1): raise ValueError('Devise ou conversion invalide')
                q,c,u=map(number,(r['quantity'],r['cost_eur'],r['unit_value']))
                if q<=0: raise ValueError('Quantité positive requise')
                value=q*u*fx
                rows.append({**r,'isin':isin,'value_eur':value,'pnl_eur':value-c,'return_pct':(value/c-1)*100 if c else None,'age_days':(as_of-d).days,'status':'ANCIENNE' if (as_of-d).days>90 else 'NON_CERTIFIE','certification':'NON_CERTIFIE'})
            except (ValueError,TypeError,AttributeError) as exc: raise ValueError(f'Ligne {line}: {exc}') from exc
    return sorted(rows,key=lambda r:(r['isin'],r['date'],r['kind']))

def latest(rows):
    # One observation per instrument; broker preferred on equal date, never sum history.
    result={}
    for r in sorted(rows,key=lambda r:(r['date'],r['kind']=='BROKER')): result[r['isin']]=r
    return list(result.values())

def export_csv(path,rows):
    with open(path,'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS+['value_eur','pnl_eur','return_pct','age_days','status','certification'])
        writer.writeheader(); writer.writerows(rows)
