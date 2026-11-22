import pytest
from app.catalog import FACTORS
from app.engine import ValidationError, assess
from app.main import app


def payload(levels, controls=None):
    return {"name": "X", "factors": dict(zip(["data", "privilege", "exposure", "impact"], levels)),
            "controls": controls or {}}


def all_full():
    return {c["id"]: "full" for f in FACTORS for c in f["controls"]}


def test_low_stays_low():
    r = assess(payload([1, 1, 1, 1]))
    assert r["inherent"]["tier"] == r["residual"]["tier"] == "Low"


def test_single_extreme_factor_floors_to_high():
    assert assess(payload([4, 1, 1, 1]))["inherent"]["tier"] == "High"


def test_two_extremes_are_critical():
    assert assess(payload([4, 4, 1, 1]))["inherent"]["tier"] == "Critical"


def test_controls_reduce_but_never_to_low_for_critical_factor():
    r = assess(payload([4, 4, 4, 4], all_full()))
    assert r["inherent"]["tier"] == "Critical"
    assert r["residual"]["tier"] != "Critical"
    assert r["residual"]["tier"] != "Low"
    assert all(f["control_effectiveness"] <= 0.70 for f in r["factors"])


def test_partial_between_none_and_full():
    s = lambda m: assess(payload([3, 3, 3, 3], {c["id"]: m for f in FACTORS for c in f["controls"]}))["residual"]["score"]
    assert s("full") < s("partial") < s("none")


def test_recommendations_sorted():
    r = assess(payload([4, 3, 3, 2]))["recommendations"]
    gains = [x["score_reduction"] for x in r]
    assert gains == sorted(gains, reverse=True) and gains[0] > 0


@pytest.mark.parametrize("bad", [
    {}, {"name": "x"}, {"name": "x", "factors": {"data": 5, "privilege": 1, "exposure": 1, "impact": 1}},
    {"name": "x", "factors": {"data": True, "privilege": 1, "exposure": 1, "impact": 1}},
    {"name": "x", "factors": {"data": 1, "privilege": 1, "exposure": 1, "impact": 1}, "controls": {"nope": "full"}},
    {"name": "x", "factors": {"data": 1, "privilege": 1, "exposure": 1, "impact": 1}, "controls": {"data_dlp": "max"}},
])
def test_validation(bad):
    with pytest.raises(ValidationError):
        assess(bad)


def test_api():
    c = app.test_client()
    assert c.get("/healthz").status_code == 200
    assert len(c.get("/api/catalog").json["factors"]) == 4
    assert c.post("/api/assess", json=payload([2, 2, 2, 2])).json["residual"]["tier"]
    assert c.post("/api/assess", data="junk").status_code == 400
    assert "frame-ancestors 'none'" in c.get("/").headers["Content-Security-Policy"]
