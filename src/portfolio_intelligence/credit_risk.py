"""Independent sourced credit observations; no automatic portfolio valuation."""
import csv
from datetime import date
from decimal import Decimal

FIELDS = ['isin','name','kind','issuer','currency','date','source','agency','rating_scope','rating','rating_date','rating_source','maturity','coupon_pct','value_eur','modified_duration','yield_pct']
OPTIONAL = ["effective_duration", "yield_type", "valuation_status", "credit_event"]
EXTRA = ['classification','days_to_maturity','rate_shock_100bp_eur','spread_shock_200bp_eur','status', 'rating_age_days', 'rating_freshness', 'liquidity_alert', 'duration_used', 'duration_basis', 'fx_shock_minus10pct_eur', 'combined_shock_eur', 'alerts']

def template(path):
    with open(path,'x',encoding='utf-8-sig',newline='') as f:
        csv.DictWriter(f,fieldnames=FIELDS+OPTIONAL).writeheader()

def classify(agency,rating):
    scales = {'SP':('AAA AA+ AA AA- A+ A A- BBB+ BBB BBB-','BB+ BB BB- B+ B B- CCC+ CCC CCC- CC C D SD'), 'FITCH':('AAA AA+ AA AA- A+ A A- BBB+ BBB BBB-','BB+ BB BB- B+ B B- CCC+ CCC CCC- CC C RD D'), 'MOODYS':('Aaa Aa1 Aa2 Aa3 A1 A2 A3 Baa1 Baa2 Baa3','Ba1 Ba2 Ba3 B1 B2 B3 Caa1 Caa2 Caa3 Ca C')}
    if (agency=='SP' and rating in ('D','SD')) or (agency=='FITCH' and rating in ('D','RD')): return 'DEFAULT'
    ig,hy=scales.get(agency,('',''))
    return 'INVESTMENT_GRADE' if rating in ig.split() else 'HIGH_YIELD' if rating in hy.split() else 'NON_CLASSE'

def load(path,as_of=None):
    as_of=as_of or date.today(); rows=[]; seen=set()
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []): raise ValueError('Colonnes manquantes')
        for i,raw in enumerate(reader,2):
            try:
                r={k:raw[k].strip() for k in FIELDS}
                if not all(r[k] for k in FIELDS[:7]): raise ValueError('Champs obligatoires manquants')
                if len(r['isin'])!=12 or not r['isin'].isascii() or not r['isin'].isalnum(): raise ValueError('ISIN invalide')
                r['isin']=r['isin'].upper()
                if r['isin'] in seen: raise ValueError('ISIN dupliqué')
                seen.add(r['isin'])
                if r['kind'] not in ('BOND','BOND_ETF'): raise ValueError('Type invalide')
                if len(r['currency'])!=3 or not r['currency'].isascii() or not r['currency'].isalpha() or not r['currency'].isupper(): raise ValueError('Devise invalide')
                if date.fromisoformat(r['date'])>as_of: raise ValueError('Date future')
                if any(r[k] for k in FIELDS[7:12]):
                    if not all(r[k] for k in FIELDS[7:12]): raise ValueError('Notation incomplète')
                    if r['rating_scope'] not in ('ISSUER','ISSUE','FUND'): raise ValueError('Périmètre notation invalide')
                    if date.fromisoformat(r['rating_date'])>as_of: raise ValueError('Notation future')
                for k in FIELDS[13:]:
                    n=Decimal(r[k]) if r[k] else None
                    if n is not None and (not n.is_finite() or (k!='yield_pct' and n<0)): raise ValueError('Nombre invalide')
                    r[k]=n
                if r['kind']=='BOND_ETF' and (r['coupon_pct'] is not None or r['maturity']): raise ValueError('ETF : coupon et échéance contractuelle non applicables')
                v,d=r['value_eur'],r['modified_duration']
                shock=-v*d*Decimal('.01') if v is not None and d is not None else None
                r.update(classification=classify(r['agency'],r['rating']) if r['kind']=='BOND' and r['rating_scope']=='ISSUE' else 'NON_CLASSE',days_to_maturity=(date.fromisoformat(r['maturity'])-as_of).days if r['maturity'] else None,rate_shock_100bp_eur=shock,spread_shock_200bp_eur=shock*2 if shock is not None and r['kind']=='BOND' else None,status='NON_CERTIFIE')
                enrich(r, raw, as_of)
                rows.append(r)
            except (ValueError,ArithmeticError,AttributeError,TypeError) as e: raise ValueError(f'Ligne {i}: {e}') from e
    return rows

def export(path,rows):
    with open(path,'x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS+OPTIONAL+EXTRA); w.writeheader(); w.writerows(rows)


def enrich(r, raw, as_of):
    """Indicative scenarios, not certified prices or default probabilities."""
    for k in OPTIONAL:
        r[k]=(raw.get(k) or '').strip()
    ed=Decimal(r['effective_duration']) if r['effective_duration'] else None
    if ed is not None and (not ed.is_finite() or ed<0): raise ValueError('Duration effective invalide')
    r['effective_duration']=ed
    if r['yield_type'] not in ('','YTM','YTW','OTHER'): raise ValueError('Type de rendement invalide')
    if r['valuation_status'] not in ('','OBSERVED','UNAVAILABLE','SUSPECT'): raise ValueError('Statut valorisation invalide')
    if r['credit_event'] not in ('','DISTRESSED','DEFAULT','NONE'): raise ValueError('Événement crédit invalide')
    age=(as_of-date.fromisoformat(r['rating_date'])).days if r['rating_date'] else None
    r['rating_age_days']=age
    r['rating_freshness']='MISSING' if age is None else 'STALE' if age>365 else 'RECENT'
    v=r['value_eur']; d=r['modified_duration']; basis='MODIFIED' if d is not None else ''
    if r['kind']=='BOND_ETF' and ed is not None: d=ed; basis='EFFECTIVE'
    r['duration_used']=d; r['duration_basis']=basis
    r['liquidity_alert']='UNAVAILABLE' if v is None or r['valuation_status']=='UNAVAILABLE' else 'ZERO_OR_SUSPECT' if v==0 or r['valuation_status']=='SUSPECT' else 'NOT_ASSESSED'
    usable=r['liquidity_alert']=='NOT_ASSESSED' and r['classification']!='DEFAULT' and r['credit_event'] not in ('DEFAULT','DISTRESSED')
    rate=-v*d*Decimal('.01') if usable and d is not None else None
    spread=rate*2 if rate is not None and r['kind']=='BOND' else None
    fx=-v*Decimal('.10') if usable and r['kind']=='BOND' and r['currency']!='EUR' else Decimal(0) if usable and r['kind']=='BOND' and r['currency']=='EUR' else None
    r.update(rate_shock_100bp_eur=rate,spread_shock_200bp_eur=spread,fx_shock_minus10pct_eur=fx,combined_shock_eur=rate+spread+fx if None not in (rate,spread,fx) else None)
    alerts=[]
    if r['rating_freshness']!='RECENT': alerts.append('RATING_'+r['rating_freshness'])
    if r['classification']=='DEFAULT' or r['credit_event']=='DEFAULT': alerts.append('DEFAULT_REPORTED')
    if r['credit_event']=='DISTRESSED': alerts.append('DISTRESSED_REPORTED')
    if r['liquidity_alert']!='NOT_ASSESSED': alerts.append(r['liquidity_alert'])
    if r['yield_pct'] is not None and not r['yield_type']: alerts.append('YIELD_TYPE_UNKNOWN')
    r['alerts']=';'.join(alerts)
