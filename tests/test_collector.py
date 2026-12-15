import pytest

from stockagent.brokers.base import Quote
from stockagent.collectors.prices import collect_prices
from stockagent.db import Repository


class FakeAdapter:
    def get_quote(self, code):
        if code == "999999":
            raise RuntimeError("boom")
        return Quote(code, f"name-{code}", 70000, -500, -0.71, 1000, 12.3, 1.1, {"x": code})


@pytest.fixture
def repo():
    r = Repository(":memory:")
    yield r
    r.close()


def test_collect_saves_ok_and_continues_after_failure(repo):
    for c in ("005930", "999999", "000660"):
        repo.add_watch(c)
    res = collect_prices(FakeAdapter(), repo)
    assert sorted(res.ok) == ["000660", "005930"]
    assert "999999" in res.failed
    assert [r["stock_code"] for r in repo.latest_quotes()] == ["000660", "005930"]


def test_latest_returns_most_recent_snapshot(repo):
    repo.add_watch("005930")
    collect_prices(FakeAdapter(), repo)
    collect_prices(FakeAdapter(), repo)
    assert len(repo.latest_quotes()) == 1


def test_invalid_code_rejected(repo):
    with pytest.raises(ValueError):
        repo.add_watch("12345")
