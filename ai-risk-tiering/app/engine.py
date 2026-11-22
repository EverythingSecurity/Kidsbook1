"""Risk-tiering engine.

Method
------
1. Inherent: each factor gets a level 1-4. The composite is the weighted mean,
   mapped to a tier, then *floored* by a worst-factor rule so one extreme
   factor cannot be averaged away (1 factor at 4 => at least High,
   2+ factors at 4 => Critical).
2. Controls: each factor has a catalog of controls with a weight w and an
   implementation maturity m (none=0, partial=0.5, full=1).
   Factor control effectiveness  E = min(CAP, 1 - prod(1 - w_i * m_i)).
3. Residual: residual_level = max(floor, 1 + (inherent - 1) * (1 - E)), where
   floor = 2 for an inherent 4 (critical exposure is never reduced to Low
   by controls alone). Composite + worst-factor rule are re-applied.
"""

from .catalog import FACTORS, TIERS, TIER_GUIDANCE

CAP = 0.70  # controls can never remove more than 70% of a factor's exposure
MATURITY = {"none": 0.0, "partial": 0.5, "full": 1.0}

_FACTORS = {f["id"]: f for f in FACTORS}
_CONTROLS = {c["id"]: (f["id"], c) for f in FACTORS for c in f["controls"]}


class ValidationError(ValueError):
    pass


def tier_from_score(score: float) -> str:
    if score < 1.75:
        return "Low"
    if score < 2.5:
        return "Medium"
    if score < 3.25:
        return "High"
    return "Critical"


def factor_tier(level: float) -> str:
    if level < 1.5:
        return "Low"
    if level < 2.5:
        return "Medium"
    if level < 3.5:
        return "High"
    return "Critical"


def _rank(tier: str) -> int:
    return TIERS.index(tier)


def aggregate(levels: dict) -> dict:
    score = sum(_FACTORS[f]["weight"] * v for f, v in levels.items())
    tier = tier_from_score(score)
    extreme = [f for f, v in levels.items() if v >= 3.5]
    floor = "Critical" if len(extreme) >= 2 else "High" if extreme else "Low"
    overridden = _rank(floor) > _rank(tier)
    if overridden:
        tier = floor
    return {"score": round(score, 2), "tier": tier, "floor_applied": overridden,
            "extreme_factors": [_FACTORS[f]["name"] for f in extreme]}


def effectiveness(factor_id: str, controls: dict) -> float:
    remaining = 1.0
    for c in _FACTORS[factor_id]["controls"]:
        remaining *= 1 - c["weight"] * MATURITY[controls.get(c["id"], "none")]
    return min(CAP, 1 - remaining)


def residual_level(inherent: int, eff: float) -> float:
    floor = 2.0 if inherent == 4 else 1.0
    return max(floor, 1 + (inherent - 1) * (1 - eff))


def _compute(levels: dict, controls: dict):
    effs = {f: effectiveness(f, controls) for f in levels}
    resid = {f: residual_level(levels[f], effs[f]) for f in levels}
    return effs, resid


def validate(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValidationError("Body must be a JSON object.")
    meta = {}
    for key, limit in (("name", 120), ("owner", 120), ("description", 1000)):
        val = payload.get(key, "")
        if not isinstance(val, str) or len(val) > limit:
            raise ValidationError(f"'{key}' must be a string of at most {limit} characters.")
        meta[key] = val.strip()
    if not meta["name"]:
        raise ValidationError("'name' is required.")

    answers = payload.get("factors")
    if not isinstance(answers, dict) or set(answers) != set(_FACTORS):
        raise ValidationError("'factors' must provide a level for each of: " + ", ".join(_FACTORS))
    levels = {}
    for fid, v in answers.items():
        if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 4:
            raise ValidationError(f"Factor '{fid}' must be an integer 1-4.")
        levels[fid] = v

    controls = payload.get("controls", {})
    if not isinstance(controls, dict):
        raise ValidationError("'controls' must be an object.")
    for cid, m in controls.items():
        if cid not in _CONTROLS:
            raise ValidationError(f"Unknown control '{cid}'.")
        if m not in MATURITY:
            raise ValidationError(f"Control '{cid}' must be one of: none, partial, full.")
    return {"meta": meta, "levels": levels, "controls": controls}


def assess(payload: dict) -> dict:
    data = validate(payload)
    levels, controls = data["levels"], data["controls"]

    inherent = aggregate(levels)
    effs, resid = _compute(levels, controls)
    residual = aggregate(resid)

    factors_out = []
    for f in FACTORS:
        fid = f["id"]
        factors_out.append({
            "id": fid, "name": f["name"], "weight": f["weight"],
            "inherent_level": levels[fid], "inherent_tier": TIERS[levels[fid] - 1],
            "control_effectiveness": round(effs[fid], 2),
            "residual_level": round(resid[fid], 2), "residual_tier": factor_tier(resid[fid]),
            "controls": [{"id": c["id"], "name": c["name"], "weight": c["weight"],
                          "maturity": controls.get(c["id"], "none")} for c in f["controls"]],
        })

    # Recommendations: marginal residual-score gain from fully implementing each gap.
    recs = []
    for cid, (fid, c) in _CONTROLS.items():
        cur = controls.get(cid, "none")
        if cur == "full":
            continue
        trial = dict(controls, **{cid: "full"})
        _, r2 = _compute(levels, trial)
        gain = residual["score"] - aggregate(r2)["score"]
        recs.append({"control_id": cid, "factor": _FACTORS[fid]["name"], "control": c["name"],
                     "current": cur, "desc": c["desc"], "ref": c["ref"],
                     "score_reduction": round(gain, 3)})
    recs.sort(key=lambda r: (-r["score_reduction"], r["control"]))

    return {
        "initiative": data["meta"],
        "inherent": inherent,
        "residual": residual,
        "tier_reduced": _rank(residual["tier"]) < _rank(inherent["tier"]),
        "factors": factors_out,
        "recommendations": recs[:6],
        "guidance": TIER_GUIDANCE[residual["tier"]],
        "method_version": "1.0",
    }
