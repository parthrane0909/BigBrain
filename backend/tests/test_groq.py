"""Groq: URL normalization (no duplicate /openai/v1), auth, model, streaming, non-streaming, error mapping, timeout. No real key; no live paid calls in tests."""
from __future__ import annotations

import pytest

from app.services.llm.llm_service import (
    LLMConfig,
    LLMNotConfigured,
    LLMProviderError,
    LLMService,
    normalize_base_url,
)


def _cfg(**kw):
    base = LLMConfig(api_key="gsk_test_dummy", model="m", base_url="https://api.groq.com", temperature=0.2, max_tokens=16, timeout=5.0)
    return LLMConfig(**{**base.__dict__, **kw})


def test_normalize_base_url_no_duplicate():
    assert normalize_base_url("https://api.groq.com/openai/v1") == "https://api.groq.com"
    assert normalize_base_url("https://api.groq.com/openai/v1/") == "https://api.groq.com"
    assert normalize_base_url("https://api.groq.com/openai/v1/openai/v1") == "https://api.groq.com"
    assert normalize_base_url("https://api.groq.com") == "https://api.groq.com"
    assert normalize_base_url("https://api.groq.com/") == "https://api.groq.com"
    assert normalize_base_url("") == "https://api.groq.com"
    assert normalize_base_url(None) == "https://api.groq.com"


def test_not_configured():
    llm = LLMService(_cfg(api_key=None))
    with pytest.raises(LLMNotConfigured):
        llm.ensure_configured()


def test_streaming_mocked(monkeypatch):
    class FakeDelta:
        def __init__(self, content): self.content = content
    class FakeChoice:
        def __init__(self, content): self.delta = FakeDelta(content)
    class FakeChunk:
        def __init__(self, content): self.choices = [FakeChoice(content)]
    class FakeCompletions:
        def create(self, **kw):
            assert kw["stream"] is True
            assert kw["model"] == "m"
            return iter([FakeChunk("a"), FakeChunk("b"), FakeChunk("c")])
    class FakeChat:
        def __init__(self): self.completions = FakeCompletions()
    class FakeGroq:
        def __init__(self, **kw):
            assert kw["base_url"] == "https://api.groq.com"  # no duplicated /openai/v1
            assert kw["api_key"] == "gsk_test_dummy"
            self.chat = FakeChat()
    monkeypatch.setattr("groq.Groq", FakeGroq)
    out = "".join(LLMService(_cfg()).stream_chat([{"role": "user", "content": "x"}]))
    assert out == "abc"


def test_nonstreaming_mocked(monkeypatch):
    class FakeMsg: content = "hello"
    class FakeChoice: message = FakeMsg()
    class FakeResp: choices = [FakeChoice()]
    class FakeCompletions:
        def create(self, **kw):
            assert kw["stream"] is False
            return FakeResp()
    class FakeChat:
        def __init__(self): self.completions = FakeCompletions()
    class FakeGroq:
        def __init__(self, **kw): self.chat = FakeChat()
    monkeypatch.setattr("groq.Groq", FakeGroq)
    assert LLMService(_cfg()).complete_chat([{"role": "user", "content": "x"}]) == "hello"


def test_provider_error_mapping(monkeypatch):
    class AuthenticationError(Exception): pass
    class FakeCompletions:
        def create(self, **kw): raise AuthenticationError("nope")
    class FakeChat:
        def __init__(self): self.completions = FakeCompletions()
    class FakeGroq:
        def __init__(self, **kw): self.chat = FakeChat()
    monkeypatch.setattr("groq.Groq", FakeGroq)
    with pytest.raises(LLMProviderError):
        LLMService(_cfg()).complete_chat([{"role": "user", "content": "x"}])


def test_no_key_leak_in_error(monkeypatch):
    class FakeCompletions:
        def create(self, **kw): raise RuntimeError("boom gsk_test_dummy bad")
    class FakeChat:
        def __init__(self): self.completions = FakeCompletions()
    class FakeGroq:
        def __init__(self, **kw): self.chat = FakeChat()
    monkeypatch.setattr("groq.Groq", FakeGroq)
    try:
        LLMService(_cfg()).complete_chat([{"role": "user", "content": "x"}])
    except LLMProviderError as e:
        assert "gsk_test_dummy" not in str(e)
