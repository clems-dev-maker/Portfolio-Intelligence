import pandas as pd
from portfolio_intelligence.quality_review import alert_key, filter_alerts, load_reviews, save_reviews

def test_review_persistence(tmp_path):
    path = tmp_path / 'reviews.json'
    save_reviews(path, {'CORPORATE_ACTION::BTC': 'Vérifié', 'bad': 'invalid'})
    assert load_reviews(path) == {'CORPORATE_ACTION::BTC': 'Vérifié'}

def test_filters():
    frame = pd.DataFrame([{'severity':'MEDIUM','code':'CORPORATE_ACTION','symbol':'BTC','count':1,'message':'Transfer','action':'Check'}, {'severity':'HIGH','code':'MISSING','symbol':'ETH','count':1,'message':'Missing','action':'Check'}])
    reviews = {'CORPORATE_ACTION::BTC':'Vérifié'}
    assert len(filter_alerts(frame, 'btc', 'MEDIUM', 'Vérifié', reviews)) == 1
    assert filter_alerts(frame, 'BTC', 'HIGH', 'Tous statuts', reviews).empty
    assert alert_key(frame.iloc[0]) == 'CORPORATE_ACTION::BTC'
