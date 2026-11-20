"""Read-only acceptance checks for ranking presentation API additions."""
from fastapi.testclient import TestClient
from screener.api.main import app

with TestClient(app) as client:
    response = client.get('/quotes')
    assert response.status_code == 200
    result = response.json()
    assert result['dates'] and result['data']
    assert {'symbol', 'close', 'previous_close'} <= result['data'][0].keys()
    for params in ({}, {'w_foreign': 0.7, 'w_momentum': 0.1, 'w_liquidity': 0.1, 'w_supply_demand': 0.1}):
        response = client.get('/rank', params={'top': 2000, **params})
        assert response.status_code == 200
        for row in response.json()['data']:
            contributions = sum(row['c_' + g] or 0 for g in ('momentum','liquidity','foreign','supply_demand'))
            assert abs(contributions - row['composite']) < 1e-7
    response = client.options('/quotes', headers={'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'GET'})
    assert response.headers['access-control-allow-origin'] == 'http://localhost:5173'
    response = client.options('/quotes', headers={'Origin': 'https://untrusted.example', 'Access-Control-Request-Method': 'GET'})
    assert 'access-control-allow-origin' not in response.headers
print('PASS: quotes, contribution sums, custom weights, explicit CORS origins')
