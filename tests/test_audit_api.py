import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from screener.audit.routes import router

@pytest.mark.parametrize('route',['numbers','consistency','failover-tests','failover-events','crosscheck','test-plan','coverage','data-lock'])
def test_audit_get_schema(route):
 app=FastAPI();app.include_router(router);r=TestClient(app).get('/audit/'+route)
 assert r.status_code==200
 body=r.json();assert isinstance(body['run_id'],str) and isinstance(body['generated_at'],str) and isinstance(body['data'],dict)
 assert TestClient(app).post('/audit/'+route).status_code==405

def test_faults_and_real_events_are_not_combined():
 app=FastAPI();app.include_router(router);c=TestClient(app)
 assert all(r['mode'] in ('fault_injection','drill') for r in c.get('/audit/failover-tests').json()['data']['rows'])
 real=c.get('/audit/failover-events').json()['data'];assert real['mode']=='production';assert all('scenario_id' not in r for r in real['rows'])

def test_audit_numbers_missing_is_404(monkeypatch):
 import screener.audit.routes as module
 monkeypatch.setattr(module,'load',lambda name:None)
 app=FastAPI();app.include_router(router);assert TestClient(app).get('/audit/numbers').status_code==404
