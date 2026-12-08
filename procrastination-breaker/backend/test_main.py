from fastapi.testclient import TestClient
from main import app
import uuid
client=TestClient(app)
def test_health(): assert client.get('/api/health').status_code==200
def test_empty(): assert client.post('/api/chat',json={'session_id':str(uuid.uuid4()),'message':' '}).status_code==400
def test_privacy(): assert client.post('/api/chat',json={'session_id':str(uuid.uuid4()),'message':'test@example.com'}).status_code==400
def test_history(): assert client.get('/api/history/'+str(uuid.uuid4())).json()==[]
def test_missing_key(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    sid = str(uuid.uuid4())
    def ask(message):
        response = client.post('/api/chat',json={'session_id':sid,'message':message})
        assert response.status_code == 200
        return response.json()['reply']
    assert '40-minute plan' in ask('I have 40 minutes to study networks')
    shorter = ask('Make that plan shorter')
    assert '20-minute plan' in shorter and 'networks' in shorter
    assert client.post('/api/reset/'+sid).status_code == 200
