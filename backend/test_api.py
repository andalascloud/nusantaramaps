import os
os.environ['API_KEY']='test-key'
os.environ['DATABASE_URL']='postgresql+asyncpg://test:test@127.0.0.1:1/test'
os.environ['CACHE_ENABLED']='false'
from fastapi.testclient import TestClient
from app.main import app

def test_liveness_is_public():
    with TestClient(app) as client:
        r=client.get('/healthz')
        assert r.status_code==200 and r.json()['status']=='ok'

def test_metrics_summary_requires_key():
    with TestClient(app) as client:
        r=client.get('/api/v1/metrics/summary')
        assert r.status_code==401

def test_readiness_fails_when_database_is_unavailable():
    with TestClient(app) as client:
        r=client.get('/readyz')
        assert r.status_code==503
