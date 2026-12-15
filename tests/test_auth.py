from datetime import datetime, timedelta

from stockagent.brokers.kiwoom.auth import KST, TokenManager, parse_expires_dt


class FakeResp:
    def __init__(self, body):
        self._body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, expires_dt):
        self.calls = 0
        self.expires_dt = expires_dt

    def post(self, url, **kwargs):
        self.calls += 1
        return FakeResp({"return_code": 0, "token": f"tok{self.calls}",
                         "token_type": "bearer", "expires_dt": self.expires_dt})


def make(tmp_path, session, now):
    return TokenManager("https://mockapi.kiwoom.com", "key", "secret",
                        tmp_path / "t.json", session=session, clock=lambda: now[0])


def test_parse_expires_dt():
    assert parse_expires_dt("20241107083713") == datetime(2024, 11, 7, 8, 37, 13, tzinfo=KST)


def test_token_cached_then_refreshed_before_expiry(tmp_path):
    now = [datetime(2026, 12, 11, 9, 0, tzinfo=KST)]
    session = FakeSession("20261212090000")
    tm = make(tmp_path, session, now)
    assert tm.get_token() == "tok1"
    assert tm.get_token() == "tok1"          # cached, no new call
    assert session.calls == 1
    now[0] = datetime(2026, 12, 12, 8, 59, 0, tzinfo=KST)  # inside the 120s margin
    assert tm.get_token() == "tok2"
    assert session.calls == 2


def test_disk_cache_reused_by_new_instance(tmp_path):
    now = [datetime(2026, 12, 11, 9, 0, tzinfo=KST)]
    session = FakeSession("20261212090000")
    make(tmp_path, session, now).get_token()
    other = make(tmp_path, FakeSession("20261212090000"), now)
    assert other.get_token() == "tok1"
    assert other._session.calls == 0


def test_cache_ignored_for_different_key(tmp_path):
    now = [datetime(2026, 12, 11, 9, 0, tzinfo=KST)]
    make(tmp_path, FakeSession("20261212090000"), now).get_token()
    other = TokenManager("https://mockapi.kiwoom.com", "otherkey", "secret",
                         tmp_path / "t.json", session=FakeSession("20261212090000"),
                         clock=lambda: now[0])
    other.get_token()
    assert other._session.calls == 1
