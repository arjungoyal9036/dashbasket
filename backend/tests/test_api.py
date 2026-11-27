import httpx
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.database import initialize_databases
from backend.app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHBASKET_DATA_DIR", str(tmp_path))
    initialize_databases()
    with TestClient(app) as test_client:
        yield test_client


def test_catalog_can_filter_by_category_and_search(client):
    response = client.get("/api/v1/catalog/products", params={"category": "Fruits", "search": "mango"})

    assert response.status_code == 200
    assert [product["name"] for product in response.json()] == ["Alphonso Mangoes"]


def test_cart_checkout_and_notification_flow(client):
    cart_id = "test-guest"
    response = client.post(
        f"/api/v1/cart/{cart_id}/items",
        json={"product_id": 1, "quantity": 2},
    )
    assert response.status_code == 200
    assert response.json()["subtotal"] == 298

    response = client.post(
        "/api/v1/orders",
        json={"cart_id": cart_id, "address": "12 Market Street, Bengaluru", "payment_method": "upi"},
    )
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "confirmed"
    assert order["total"] == 323
    assert len(order["items"]) == 1

    assert client.get(f"/api/v1/cart/{cart_id}").json()["item_count"] == 0
    notifications = client.get("/api/v1/notifications").json()
    assert notifications[0]["order_id"] == order["id"]


def test_cart_rejects_quantity_above_stock(client):
    response = client.post(
        "/api/v1/cart/test-guest/items",
        json={"product_id": 1, "quantity": 21},
    )

    assert response.status_code == 422


def test_chat_requires_a_server_side_api_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = client.post(
        "/api/v1/chat",
        json={"messages": [{"role": "user", "content": "What fruit do you have?"}]},
    )

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_chat_uses_catalog_context_and_returns_assistant_reply(client, monkeypatch):
    calls = {}

    class FakeResponses:
        def create(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(output_text="Alphonso mangoes are Rs 149 for 2 pcs.")

    class FakeOpenAI:
        def __init__(self, api_key):
            calls["api_key"] = api_key
            self.responses = FakeResponses()

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("backend.app.services.chat.OpenAI", FakeOpenAI)

    response = client.post(
        "/api/v1/chat",
        json={"messages": [{"role": "user", "content": "What fruits are available?"}]},
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Alphonso mangoes are Rs 149 for 2 pcs."}
    assert calls["api_key"] == "test-key"
    assert "Alphonso Mangoes" in calls["instructions"]


def test_chat_prefers_gemini_when_both_providers_are_configured(client, monkeypatch):
    calls = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": "Mangoes are fresh today."}]}}
                ]
            }

    class FakeGeminiClient:
        def __init__(self, timeout):
            calls["timeout"] = timeout

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def post(self, url, headers, json):
            calls.update(url=url, headers=headers, payload=json)
            return FakeResponse()

    def unexpected_openai(*args, **kwargs):
        raise AssertionError("OpenAI should not be called when Gemini succeeds.")

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-test-key")
    monkeypatch.setenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash")
    monkeypatch.setattr("backend.app.services.chat.httpx.Client", FakeGeminiClient)
    monkeypatch.setattr("backend.app.services.chat.OpenAI", unexpected_openai)

    response = client.post(
        "/api/v1/chat",
        json={"messages": [{"role": "user", "content": "What fruit do you have?"}]},
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Mangoes are fresh today."}
    assert calls["headers"]["x-goog-api-key"] == "gemini-test-key"
    assert calls["url"].endswith("/gemini-3.5-flash:generateContent")
    assert calls["payload"]["contents"][0]["role"] == "user"
    assert "Alphonso Mangoes" in calls["payload"]["system_instruction"]["parts"][0]["text"]


def test_chat_falls_back_to_openai_when_gemini_is_unavailable(client, monkeypatch):
    calls = {}

    class FailedGeminiResponse:
        def raise_for_status(self):
            request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
            response = httpx.Response(503, request=request)
            raise httpx.HTTPStatusError("Gemini unavailable", request=request, response=response)

    class FailedGeminiClient:
        def __init__(self, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def post(self, *args, **kwargs):
            return FailedGeminiResponse()

    class FakeResponses:
        def create(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(output_text="OpenAI fallback reply.")

    class FakeOpenAI:
        def __init__(self, api_key):
            calls["api_key"] = api_key
            self.responses = FakeResponses()

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-test-key")
    monkeypatch.setattr("backend.app.services.chat.httpx.Client", FailedGeminiClient)
    monkeypatch.setattr("backend.app.services.chat.OpenAI", FakeOpenAI)

    response = client.post(
        "/api/v1/chat",
        json={"messages": [{"role": "user", "content": "What fruit do you have?"}]},
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "OpenAI fallback reply."}
    assert calls["api_key"] == "openai-test-key"


def test_chat_requires_the_last_message_to_be_from_the_user(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    response = client.post(
        "/api/v1/chat",
        json={"messages": [{"role": "assistant", "content": "Hello"}]},
    )

    assert response.status_code == 422
