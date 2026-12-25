import json, pytest
from inventory import validate_inventory
from adapters import inspect_feed
from fastapi.testclient import TestClient
import api

entry = dict(
    route="A6-IN", id="X", label="TEST", panels=["p"], revision="TEST", validated=True
)


@pytest.mark.parametrize(
    "bad",
    [
        dict(label=" "),
        dict(panels=[]),
        dict(panels=["p", "p"]),
        dict(route="OTHER"),
        dict(validated="yes"),
        dict(latitude=95, longitude=0),
        dict(latitude=0),
        dict(coordinatesVerified=True),
        dict(url="x"),
    ],
)
def test_bad_entry(bad):
    with pytest.raises(ValueError):
        validate_inventory(json.dumps([{**entry, **bad}]))


def test_duplicate():
    for other in (entry, dict(entry, id="Y")):
        with pytest.raises(ValueError):
            validate_inventory(json.dumps([entry, other]))
    assert (
        len(validate_inventory(json.dumps([entry, dict(entry, route="A6-OUT")]))) == 2
    )


def test_nested_records():
    data = b'<payload modelBaseVersion="3.7"><vmsUnitRecord id="u"><vmsStatus><vmsTextLine>one</vmsTextLine></vmsStatus><vmsStatus><vmsTextLine>two</vmsTextLine></vmsStatus></vmsUnitRecord></payload>'
    assert [x["lines"] for x in inspect_feed(data)] == [[], ["one"], ["two"]]


@pytest.mark.parametrize("v", ["30", "2.30", "3bad", "4"])
def test_bad_version(v):
    with pytest.raises(ValueError):
        inspect_feed(f'<payload modelBaseVersion="{v}"/>'.encode())


def test_limit(monkeypatch):
    monkeypatch.setattr(api, "hits", {})
    with TestClient(api.app) as c:
        with monkeypatch.context() as patch:
            patch.setattr(api, "minute_bucket", lambda: 1)
            for i in range(61):
                r = c.get(
                    "/api/vao-status?corridor=A6-IN",
                    headers={"X-Forwarded-For": f"10.0.0.{i}"},
                )
                if i == 0:
                    assert r.headers["X-VAO-Reason"] == "source_unavailable"
            assert r.status_code == 429


def test_ttl():
    assert 0 < api.CACHE_TTL < 60
