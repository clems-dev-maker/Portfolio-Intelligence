import pandas as pd
from portfolio_intelligence.holdings import reconstruct_holdings

def test_signed_sales_and_closed():
    df = pd.DataFrame([dict(type="BUY",symbol="AAA",shares=5,name="A"),dict(type="SELL",symbol="AAA",shares=-5,name="A"),dict(type="BUY",symbol="BBB",shares=2,name="B")])
    r = reconstruct_holdings(df)
    assert len(r.open_positions) == 1
    assert len(r.closed_positions) == 1
    assert r.open_positions.iloc[0].quantity_reconstructed == 2

def test_corporate_actions_flagged():
    df = pd.DataFrame([dict(type="BUY",symbol="AAA",shares=1),dict(type="SPLIT",symbol="AAA",shares=1)])
    r = reconstruct_holdings(df)
    assert len(r.review_positions) == 1
    assert r.open_positions.iloc[0].quantity_reconstructed == 2

def test_wrong_sale_sign_rejected():
    df = pd.DataFrame([dict(type="SELL",symbol="AAA",shares=3)])
    try:
        reconstruct_holdings(df)
        assert False
    except ValueError:
        pass
