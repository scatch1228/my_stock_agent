import pytest

from stockagent.brokers.kiwoom.client import KiwoomAPIError, KiwoomClient


class FakeTokens:
    def __init__(self):
        self.invalidated = 0

    def get_token(self):
        return "tok"

    def invalidate(self):
        self.invalidated += 1


class Resp:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self._body = body or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._body


class Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.sent = []

    def post(self, url, **kwargs):
        self.sent.append(kwargs["headers"])
        return self.responses.pop(0)


def client(responses, tokens=None):
    return KiwoomClient("https://x", tokens or FakeTokens(), min_interval=0,
                        session=Session(responses))


def test_sends_headers_and_returns_body():
    c = client([Resp(200, {"return_code": 0, "stk_nm": "A"})])
    assert c.call("/p", "ka10001", {})["stk_nm"] == "A"
    h = c._session.sent[0]
    assert h["api-id"] == "ka10001" and h["authorization"] == "Bearer tok"


def test_nonzero_return_code_on_http_200_raises():
    c = client([Resp(200, {"return_code": 1, "return_msg": "bad"})])
    with pytest.raises(KiwoomAPIError):
        c.call("/p", "ka10001", {})


def test_401_refreshes_token_once():
    tokens = FakeTokens()
    c = client([Resp(401), Resp(200, {"return_code": 0})], tokens)
    c.call("/p", "ka10001", {})
    assert tokens.invalidated == 1


def test_429_is_retried(monkeypatch):
    monkeypatch.setattr("stockagent.brokers.kiwoom.client.time.sleep", lambda s: None)
    c = client([Resp(429), Resp(200, {"return_code": 0})])
    assert c.call("/p", "ka10001", {})["return_code"] == 0
