from fastapi.testclient import TestClient
from main import app
import pytest
import httpx
from unittest.mock import patch

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "a"*40)
    return TestClient(app)

HEADERS = {"X-API-Key":"a"*40}

def test_health(client):
    assert client.get("/health").json() == {"status":"alive"}

def test_auth(client):
    assert client.post("/api/v1/ai/chat", json={"messages":[{"role":"user","content":"test"}]}).status_code == 401

def test_invalid_role(client):
    assert client.post("/api/v1/ai/chat",headers=HEADERS,json={"messages":[{"role":"system","content":"test"}]}).status_code == 422

def test_invalid_order(client):
    assert client.post("/api/v1/ai/chat",headers=HEADERS,json={"messages":[{"role":"assistant","content":"test"}]}).status_code == 422

def test_unconfigured(client, monkeypatch):
    monkeypatch.delenv("AI_API_KEY")
    assert client.get("/api/v1/ai/status",headers=HEADERS).status_code == 503

def test_chat(client):
    async def post(self, url, **kwargs):
        assert kwargs["json"]["messages"][0]["role"] == "system"
        assert kwargs["json"]["chat_template_kwargs"]["enable_thinking"] is False
        return httpx.Response(200,request=httpx.Request("POST",url),json={"choices":[{"message":{"content":"إجابة تجريبية"}}]})
    with patch.object(httpx.AsyncClient,"post",post):
        r=client.post("/api/v1/ai/chat",headers=HEADERS,json={"messages":[{"role":"user","content":"غنمة مريضة"}]})
    assert r.status_code == 200
    assert r.json()["reply"] == "إجابة تجريبية"
