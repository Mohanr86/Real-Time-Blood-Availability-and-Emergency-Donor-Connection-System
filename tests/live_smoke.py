"""Run only against an empty disposable PostgreSQL database via TEST_URL."""
import os
import secrets
from pathlib import Path

assert os.environ.get('TEST_URL'), 'Provide an empty, disposable TEST_URL'
os.environ['DATABASE_URL'] = os.environ['TEST_URL']
os.environ['LIFELINK_KEY'] = secrets.token_hex(32)
os.environ['LIFELINK_ADMIN_EMAIL'] = 'owner@example.invalid'
os.environ['LIFELINK_ADMIN_PASSWORD'] = secrets.token_urlsafe(24)
os.environ['LIFELINK_STATIC'] = str(Path('frontend/dist').resolve())
from backend.live import create_app
from backend import main as core
from fastapi.testclient import TestClient
app = create_app()
with TestClient(app) as client:
    assert client.get('/healthz').json() == {'status':'ok'}
    assert client.get('/').status_code == 200
    assert client.get('/api/dashboard').status_code == 401
    assert client.post('/api/demo', json={'role':'admin'}).status_code in (404,405)
    creds={'email':os.environ['LIFELINK_ADMIN_EMAIL'],'password':os.environ['LIFELINK_ADMIN_PASSWORD']}
    response=client.post('/api/auth/login',json=creds)
    assert response.status_code == 200,response.text
    assert response.headers['cache-control']=='no-store'
    token=response.json()['access']
    assert client.get('/api/dashboard',headers={'Authorization':'Bearer '+token}).json()['me']['role']=='admin'
# Restart must preserve the admin password rather than overwrite it.
os.environ['LIFELINK_ADMIN_PASSWORD']=secrets.token_urlsafe(24)
with TestClient(app) as client:
    assert client.post('/api/auth/login',json=creds).status_code==200
    with core.transaction(False) as s:
        assert len([u for u in core.rows(s,core.User) if u['role']=='admin'])==1
print('PASS: shared PostgreSQL startup, static frontend, health, protected dashboard, admin bootstrap and restart persistence')
