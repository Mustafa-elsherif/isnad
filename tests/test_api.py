import pytest

pytest.importorskip("starlette")
from starlette.testclient import TestClient

from isnad.api import RateLimiter, create_app, key_for

KEY = "k" * 32


@pytest.fixture
def client(engine):
    return TestClient(create_app(engine))


def test_answer_over_http(client):
    body = client.post("/api/ask", json={"question": "متى ولد طه حسين؟"}).json()
    assert "1889" in body["answers"][0]["answer"]


@pytest.mark.parametrize(
    ("kwargs", "status"),
    [
        ({"json": {"question": ""}}, 422),
        ({"json": {"question": ["x"]}}, 422),
        ({"json": []}, 422),
        ({"content": b"{", "headers": {"content-type": "application/json"}}, 400),
        ({"content": b"x"}, 415),
        ({"json": {"question": "x" * 9000}}, 413),
    ],
)
def test_bad_requests(client, kwargs, status):
    assert client.post("/api/ask", **kwargs).status_code == status


def test_key_is_checked(engine):
    client = TestClient(create_app(engine, api_key=KEY))
    question = {"question": "مصر"}
    assert client.post("/api/ask", json=question).status_code == 401
    ok = client.post("/api/ask", json=question, headers={"Authorization": f"Bearer {KEY}"})
    assert ok.status_code == 200


def test_rate_limit_also_covers_key_guessing(engine):
    client = TestClient(create_app(engine, api_key=KEY, per_minute=2))
    codes = [client.post("/api/ask", json={"question": "مصر"}).status_code for _ in range(3)]
    assert codes == [401, 401, 429]


def test_window_slides():
    limiter = RateLimiter(1, window=10)
    assert limiter.allow("a", 0)
    assert not limiter.allow("a", 5)
    assert limiter.allow("a", 10)


def test_limiter_memory_is_bounded():
    limiter = RateLimiter(1, clients=3)
    for n in range(50):
        limiter.allow(str(n), 0)
    assert len(limiter._seen) == 3


def test_every_page_gets_a_fresh_nonce(client):
    first, second = client.get("/"), client.get("/")
    policy = first.headers["content-security-policy"]
    assert "unsafe-inline" not in policy
    assert policy != second.headers["content-security-policy"]
    assert "__NONCE__" not in first.text
    assert "content-security-policy" in client.get("/missing").headers


def test_public_address_needs_a_strong_key(monkeypatch):
    monkeypatch.delenv("ISNAD_API_KEY", raising=False)
    assert key_for("127.0.0.1") is None
    with pytest.raises(SystemExit):
        key_for("0.0.0.0")
    monkeypatch.setenv("ISNAD_API_KEY", "short")
    with pytest.raises(SystemExit):
        key_for("0.0.0.0")


def test_failures_do_not_leak_details(engine, monkeypatch):
    def fail(self, question):
        raise RuntimeError("/secret/path")

    monkeypatch.setattr("isnad.api.Agent.run", fail)
    reply = TestClient(create_app(engine)).post("/api/ask", json={"question": "مصر"})
    assert reply.status_code == 500
    assert "secret" not in reply.text
