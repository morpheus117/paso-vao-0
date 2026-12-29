import asyncio
from pathlib import Path
import httpx, pytest
from adapters import DGT
from nap import FEEDS
from rules import decide


@pytest.fixture(autouse=True)
def config(monkeypatch):
    for n in FEEDS:
        monkeypatch.delenv(f"NAP_{n}_URL", raising=False)
    monkeypatch.setenv("NAP_STATUS_URL", "https://nap.dgt.es/mock")
    monkeypatch.setenv("NAP_BEARER_TOKEN", "mock-secret")
    monkeypatch.setenv("NAP_MAX_BYTES", "1000")
    monkeypatch.setenv("NAP_TIMEOUT_SECONDS", "1")


def run(handler):
    snap = asyncio.run(DGT(httpx.MockTransport(handler)).fetch("A6-IN"))
    assert (
        not snap.complete
        and not snap.panels
        and "mock-secret" not in snap.model_dump_json()
    )
    assert decide("A6-IN", None, "DGT", snap, frozenset()).status == "UNKNOWN"
    return snap.error


def test_get():
    def handler(r):
        assert r.method == "GET" and r.headers["authorization"] == "Bearer mock-secret"
        return httpx.Response(200, content=Path("fixtures/demo3.xml").read_bytes())

    assert "2 candidatos, 1 con texto" in run(handler)


@pytest.mark.parametrize("code", [403, 302, 307])
def test_refuse(code):
    calls = []

    def handler(r):
        calls.append(r)
        return httpx.Response(
            code, headers={"Location": "https://example.invalid/"}, text="mock-secret"
        )

    assert f"HTTP {code}" in run(handler)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "url",
    [
        "http://nap.dgt.es/x",
        "https://nap.dgt.es.example.invalid/x",
        "https://nap.dgt.es@127.0.0.1/x",
        "https://127.0.0.1/x",
        "https://nap.dgt.es/x?secret=1",
    ],
)
def test_origin(monkeypatch, url):
    monkeypatch.setenv("NAP_STATUS_URL", url)
    assert "no admitidos" in run(lambda r: pytest.fail("Unexpected request"))


def test_limit():
    assert "Tamaño" in run(lambda r: httpx.Response(200, content=b"a" * 1001))


def test_stream():
    async def chunks():
        yield b"a" * 501
        yield b"b" * 500

    assert "Tamaño" in run(lambda r: httpx.Response(200, content=chunks()))


def test_timeout(monkeypatch):
    monkeypatch.setenv("NAP_TIMEOUT_SECONDS", "0.1")

    async def slow(r):
        await asyncio.sleep(1)

    assert "Tiempo agotado" in run(slow)


def test_hide_error():
    def fail(r):
        raise ValueError("mock-secret")

    assert "Error de configuración" in run(fail)


def test_disabled(monkeypatch):
    monkeypatch.delenv("NAP_STATUS_URL")
    assert "sin configurar" in run(lambda r: pytest.fail("Unexpected request"))


def test_503_then_recovery(monkeypatch):
    """El NAP reaparece, pero el XML aún no está validado para el acceso."""
    from fastapi.testclient import TestClient
    import api

    replies = iter(
        [
            httpx.Response(503, text="dato privado"),
            httpx.Response(200, content=Path("fixtures/demo3.xml").read_bytes()),
        ]
    )
    provider = DGT(httpx.MockTransport(lambda request: next(replies)))
    monkeypatch.setitem(api.providers, "DGT", provider)
    monkeypatch.setattr(api, "cache", {})
    url = "/api/vao-status?corridor=A6-IN"
    with TestClient(api.app) as client:
        down = client.get(url)
        assert down.status_code == 200
        assert down.json()["status"] == "UNKNOWN"
        assert "dato privado" not in down.text
        assert "503" in down.json()["reason"], down.json()
        assert client.get(url).json() == down.json()
        start, snapshot = api.cache["A6-IN"]
        api.cache["A6-IN"] = (start - api.CACHE_TTL - 1, snapshot)
        recovered = client.get(url)
        assert recovered.json()["status"] == "UNKNOWN"
        assert "503" not in recovered.json()["reason"]
        assert "2 candidatos" in recovered.json()["evidence"]["error"]
        assert not recovered.json()["fresh"]
