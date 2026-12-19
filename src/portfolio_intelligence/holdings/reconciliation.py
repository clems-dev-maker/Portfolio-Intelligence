"""Audit du périmètre des expositions, sans inventer de valorisation."""
from pathlib import Path
import pandas as pd


def audit_exposure_scope(transactions, holdings, exposures):
    columns = ['symbol','name','quantity_reconstructed','buy_amount','sell_amount',
               'private_market_buy_amount','net_flow_proxy','included','reason','review_reason']
    rows = []
    tx = transactions.copy()
    tx['symbol'] = tx['symbol'].fillna('').astype(str).str.strip()
    tx['type'] = tx['type'].fillna('').astype(str).str.upper().str.strip()
    tx['amount'] = pd.to_numeric(tx.get('amount', pd.Series(index=tx.index, dtype=float)), errors='coerce')
    included = set(exposures['symbol'])
    for p in holdings.open_positions.itertuples(index=False):
        group = tx.loc[tx.symbol.eq(p.symbol)]
        def amount(kind):
            return float(group.loc[group.type.eq(kind), 'amount'].abs().sum())
        buy, sell, private = amount('BUY'), amount('SELL'), amount('PRIVATE_MARKET_BUY')
        proxy = buy - sell
        if p.symbol in included:
            reason = 'INCLUDED_FLOW_PROXY'
        elif private > 0:
            reason = 'PRIVATE_MARKET_FLOW_OUTSIDE_PROXY'
        elif buy == 0 and sell == 0:
            reason = 'NO_MONETARY_BUY_SELL'
        elif proxy <= 0:
            reason = 'NON_POSITIVE_NET_FLOW'
        else:
            reason = 'UNEXPLAINED_EXCLUSION'
        rows.append([p.symbol,p.name,p.quantity_reconstructed,buy,sell,private,proxy,
                     p.symbol in included,reason,p.review_reason])
    return pd.DataFrame(rows, columns=columns)


def scope_summary(audit):
    included = int(audit['included'].sum())
    return pd.DataFrame({'Indicateur':['Positions ouvertes estimées','Positions avec proxy positif',
        'Positions hors proxy','Exclusions inexpliquées'], 'Nombre':[len(audit),included,len(audit)-included,
        int(audit.reason.eq('UNEXPLAINED_EXCLUSION').sum())]})


def export_scope(audit, directory):
    path = Path(directory) / 'rapprochement_holdings_v323.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    audit.to_csv(path,index=False,encoding='utf-8-sig')
    return path


def exposure_integrity(audit, net_worth):
    """Inventaire exhaustif, sans imputation de valeur aux lignes non cotées."""
    detail = audit.copy()
    detail['exposure_status'] = detail['included'].map({True: 'FLOW_PROXY_ONLY', False: 'UNWEIGHTED_OPEN'})
    detail['market_value_eur'] = float('nan')
    detail['proxy_weight'] = detail['net_flow_proxy'].where(detail['included'])
    total = detail['proxy_weight'].sum()
    detail['proxy_weight'] = detail['proxy_weight'] / total if total > 0 else float('nan')
    count = len(detail)
    summary = pd.DataFrame({'Indicateur': ['Positions ouvertes', 'Positions avec proxy', 'Positions sans poids', 'Couverture en nombre (%)', 'Valeurs de marché individuelles disponibles', 'Couverture en valeur (%)', 'Flux proxy positifs (EUR)', 'Achats Private Markets (EUR, hors proxy)', 'Patrimoine investi agrégé (EUR)', 'Private Markets PDF (EUR, agrégé)'],
        'Valeur': [count, int(detail.included.sum()), int((~detail.included).sum()), 100*detail.included.sum()/count if count else float('nan'), 0, float('nan'), total, detail.private_market_buy_amount.sum(), float(net_worth.total_value)-float(net_worth.cash_value) if net_worth.total_value is not None and net_worth.cash_value is not None else float('nan'), net_worth.non_listed_value]})
    return detail, summary
