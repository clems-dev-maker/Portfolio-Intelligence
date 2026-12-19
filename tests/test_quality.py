import pandas as pd
from portfolio_intelligence.quality import audit_transactions
from portfolio_intelligence.holdings import reconstruct_holdings


def test_valid_transaction_no_alert():
    df = pd.DataFrame([{"date":"2026-01-01", "type":"BUY", "symbol":"ABC", "shares":2}])
    result = audit_transactions(df, reconstruct_holdings(df))
    assert result.alerts.empty


def test_invalid_sign_flagged():
    df = pd.DataFrame([{"date":"2026-01-01", "type":"SELL", "symbol":"ABC", "shares":2}])
    assert "SHARE_SIGN" in audit_transactions(df).alerts.code.tolist()


def test_missing_columns_flagged():
    assert "MISSING_COLUMN" in audit_transactions(pd.DataFrame({"amount":[1]})).alerts.code.tolist()


def test_negative_holding_flagged():
    df = pd.DataFrame([{"date":"2026-01-01", "type":"SELL", "symbol":"ABC", "shares":-2}])
    result = audit_transactions(df, reconstruct_holdings(df))
    assert "NEGATIVE_HOLDING" in result.alerts.code.tolist()
