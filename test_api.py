from datetime import timedelta
from pathlib import Path
import asyncio, pytest
from defusedxml.common import DefusedXmlException
from fastapi.testclient import TestClient
from rules import *
from adapters import inspect_feed
import api

yes = "PERMITIDO 0 EMISIONES CON 1 OCUPANTE"
two = "SOLO VAO 2+ OCUPANTES"


def example(a=yes, b=yes, **changes):
    p = [
        Panel(
            id=i, access="D", corridor="TEST", text=t, observed=now(), operational=True
        )
        for i, t in zip("XY", [a, b])
    ]
    for k, v in changes.items():
        setattr(p[1], k, v)
    return decide(
        "TEST",
        "D",
        "DEMO",
        Snapshot(updated=now(), panels=p, complete=True),
        frozenset("XY"),
        True,
        "DEMO",
    )


@pytest.mark.parametrize(
    "msg",
    [
        "NO " + yes,
        yes + " EXCEPTO ETIQUETA 0",
        "0 EMIS.",
        "BUS-VAO ABIERTO",
        "VAO 2+",
        "PERMITIDO 0 EMISIONES",
        "EXCEPTO ETIQUETA 0",
        "NO CERRADO",
        "",
        yes + " " + two,
        "MANTENIMIENTO",
    ],
)
def test_ambiguous(msg):
    assert example(msg, msg).status == "UNKNOWN"


@pytest.mark.parametrize(
    "change",
    [
        dict(id="X"),
        dict(access="Z"),
        dict(corridor="otro"),
        dict(operational=False),
        dict(pictograms=["?"]),
        dict(observed=now() - timedelta(seconds=61)),
        dict(observed=now() + timedelta(minutes=1)),
    ],
)
def test_bad(change):
    assert example(**change).status == "UNKNOWN"


def test_rules():
    assert example().status == "SOLO"
    assert example(two, two).status == "TWO"
    assert example(b=two).status == "UNKNOWN"
    assert example(b="ACCESO CERRADO").status == "CLOSED"
    assert example(b="SENTIDO CONTRARIO").status == "REVERSE"
    assert not policy_valid("DGT", "BOE-A-2026-1255:C1")


def test_feed():
    read = lambda n: inspect_feed(Path("fixtures/demo" + n).read_bytes())
    assert read("23.xml")[0]["icons"] == ["DEMO"]
    assert read("3.xml")[1]["incident"] == ["demo"]
    assert read(".json")[0]["lines"] == ["VAO 2+"]
    with pytest.raises(DefusedXmlException):
        inspect_feed(b"<!DOCTYPE x><x/>")


def test_http():
    with TestClient(api.app) as c:
        for k in api.routes:
            r = c.get("/api/vao-status", params={"corridor": k})
            assert (
                r.json()["status"] == "UNKNOWN"
                and r.headers["cache-control"] == "no-store"
            )
        assert c.get("/api/vao-status?corridor=TEST").status_code == 422


def test_flight(monkeypatch):
    calls = []

    async def fake(k):
        calls.append(k)
        await asyncio.sleep(0.01)
        return Snapshot(updated=now())

    async def run():
        api.cache.clear()
        await asyncio.gather(*(api.load("A6-IN") for i in range(10)))
        assert len(calls) == 1

    monkeypatch.setattr(api.providers["DGT"], "fetch", fake)
    asyncio.run(run())
    api.cache.clear()


if __name__ == "__main__":
    print(example().model_dump_json(indent=2))


def test_missing_operational():
    panel = Panel(id="A", corridor="TEST", access="X", observed=now(), text=yes)
    assert not panel.operational


def test_two_accesses(monkeypatch):
    # Proveedor en memoria. Nunca habilita rutas demo en el servidor desplegado.
    import rules
    from datetime import date

    monkeypatch.setitem(rules.POLICIES, "DGT", ("TEST", date.min, date.max))
    for k in ("X", "Y"):
        monkeypatch.setitem(
            api.inventory,
            ("A6-IN", k),
            dict(panels=[k], revision="TEST", validated=True),
        )
    ps = [
        Panel(
            id=k, access=k, corridor="A6-IN", text=t, observed=now(), operational=True
        )
        for k, t in zip("XY", [yes, "CERRADO"])
    ]
    snapshot = Snapshot(updated=now(), panels=ps, complete=True)

    async def fake(key):
        return snapshot

    monkeypatch.setattr(api, "load", fake)
    with TestClient(api.app) as c:

        def read(k):
            return c.get(
                "/api/vao-status", params={"corridor": "A6-IN", "access": k}
            ).json()

        assert read("X")["status"] == "SOLO"
        assert read("Y")["status"] == "CLOSED"
        snapshot.incidents.append("TEST")
        assert read("X")["status"] == "UNKNOWN"
        snapshot.incidents.clear()
        ps[1].access = "X"
        snapshot.panels[1].access = "X"
        assert read("X")["status"] == "UNKNOWN"
