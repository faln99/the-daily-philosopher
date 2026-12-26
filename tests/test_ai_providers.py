import json

import pytest

from app.research import ResearchError, ResearchProviders, TransientProviderError


class FakeResponse:
    def __init__(self, payload, status_code=200, text=""):
        self._payload = payload
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self.text = text

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def clear_provider_env(monkeypatch):
    names = [
        "AI_PROVIDER", "TAVILY_API_KEY", "GEMINI_API_KEY", "GEMINI_MODEL",
        "GROQ_API_KEY", "GROQ_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
        "OPENAI_API_KEY", "OPENAI_MODEL",
    ]
    for name in names:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("TAVILY_API_KEY", "tavily-test-key")


def test_gemini_provider_uses_native_generate_content(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse({"candidates": [{"content": {"parts": [{"text": '{"answer":"ok"}'}]}}]})

    monkeypatch.setattr("app.research.requests.post", fake_post)
    provider = ResearchProviders()
    assert provider.ready() is True
    assert provider.chat_json("system", "user") == {"answer": "ok"}
    assert calls[0][0].endswith("/models/gemini-test-model:generateContent")
    assert calls[0][1]["params"] == {"key": "gemini-secret"}
    assert calls[0][1]["json"]["generationConfig"]["responseMimeType"] == "application/json"


def test_groq_provider_retries_without_json_mode_if_unsupported(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GROQ_MODEL", "groq-test-model")
    calls = []

    def fake_post(url, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) == 1:
            return FakeResponse({"error": {"message": "response_format json_object unsupported"}}, 400,
                                "response_format json_object unsupported")
        return FakeResponse({"choices": [{"message": {"content": '{"answer":"fallback"}'}}]})

    monkeypatch.setattr("app.research.requests.post", fake_post)
    provider = ResearchProviders()
    assert provider.chat_json("system", "user") == {"answer": "fallback"}
    assert "response_format" in calls[0]
    assert "response_format" not in calls[1]


def test_openrouter_uses_provider_headers_and_model(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "router-secret")
    monkeypatch.setenv("OPENROUTER_MODEL", "vendor/model:free")
    monkeypatch.setenv("OPENROUTER_SITE_URL", "https://example.test")
    captured = {}

    def fake_post(url, **kwargs):
        captured.update({"url": url, **kwargs})
        return FakeResponse({"choices": [{"message": {"content": '{"answer":"router"}'}}]})

    monkeypatch.setattr("app.research.requests.post", fake_post)
    provider = ResearchProviders()
    assert provider.chat_json("system", "user") == {"answer": "router"}
    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer router-secret"
    assert captured["headers"]["HTTP-Referer"] == "https://example.test"
    assert captured["json"]["model"] == "vendor/model:free"


def test_readiness_requires_tavily_ai_key_and_model(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    provider = ResearchProviders()
    assert provider.ready() is False
    assert "TAVILY_API_KEY" in provider.configuration_note()

    monkeypatch.setenv("TAVILY_API_KEY", "tavily-secret")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    provider = ResearchProviders()
    assert provider.ready() is False
    assert "GEMINI_MODEL" in provider.configuration_note()


def test_invalid_provider_does_not_silently_mark_ready(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "unknown")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    provider = ResearchProviders()
    assert provider.ready() is False
    assert "AI_PROVIDER" in provider.configuration_note()


def test_invalid_ai_json_is_rejected():
    with pytest.raises(json.JSONDecodeError):
        ResearchProviders._parse_json_response("not-json")


def test_gemini_json_parser_normalizes_philosopher_array():
    parsed = ResearchProviders._parse_json_response(
        '[{"name":"Hypatia","biography":"Historical philosopher","major_works":[]}]'
    )
    assert parsed["philosophers"][0]["name"] == "Hypatia"


def test_json_parser_extracts_object_after_short_preamble():
    parsed = ResearchProviders._parse_json_response(
        'Berikut hasilnya:\n```json\n{"decision":"insufficient"}\n```'
    )
    assert parsed == {"decision": "insufficient"}


def test_provider_retries_temporary_503(monkeypatch):
    monkeypatch.setenv("AI_REQUEST_RETRIES", "2")
    replies = [FakeResponse({"error": {"message": "busy"}}, 503), FakeResponse({"ok": True})]
    calls = []

    def fake_post(url, **kwargs):
        calls.append(url)
        return replies.pop(0)

    sleeps = []
    monkeypatch.setattr("app.research.requests.post", fake_post)
    monkeypatch.setattr("app.research.time.sleep", lambda seconds: sleeps.append(seconds))
    response = ResearchProviders()._post_with_retries("https://example.test", "Test provider", timeout=1)
    assert response.ok is True
    assert len(calls) == 2
    assert sleeps == [1]


def test_temporary_http_503_is_marked_transient():
    provider = ResearchProviders()
    with pytest.raises(TransientProviderError):
        provider._raise_provider_error(FakeResponse({"error": {"message": "high demand"}}, 503), "Gemini")
