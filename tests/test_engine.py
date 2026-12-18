import hashlib, json, pathlib, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import engine
from engine import classify, Config, analyze, IMPROVEMENT, REGRESSION, NO_CHANGE, INSUFFICIENT
from generate_data import SCENARIOS, generate
from validate import run_scenario

D = 0.10

# ---- decision rule boundaries (pure function) ----
@pytest.mark.parametrize("est,lo,hi,ok,want", [
    (0.30, 0.15, 0.45, True, IMPROVEMENT),
    (-0.30, -0.45, -0.15, True, REGRESSION),
    (0.00, -0.05, 0.05, True, NO_CHANGE),
    (0.00, -0.10, 0.10, True, NO_CHANGE),          # edges of the band count as inside
    (0.00, -0.11, 0.05, True, INSUFFICIENT),       # wide interval: cannot rule out a meaningful effect
    (0.05, 0.01, 0.09, True, NO_CHANGE),           # significant but smaller than delta: practically negligible
    (0.08, 0.01, 0.30, True, INSUFFICIENT),        # excludes 0 but estimate < delta and interval not inside band
    (0.30, -0.05, 0.65, True, INSUFFICIENT),       # interval includes 0
    (0.30, 0.15, 0.45, False, INSUFFICIENT),       # sample too small overrides everything
    (-0.08, -0.30, -0.01, True, INSUFFICIENT),
])
def test_classify_boundaries(est, lo, hi, ok, want):
    assert classify(est, lo, hi, D, ok)[0] == want

def test_equivalence_differs_from_insufficient():
    # Same point estimate (0), different precision: only the narrow one shows equivalence.
    assert classify(0, -0.04, 0.04, D, True)[0] == NO_CHANGE
    assert classify(0, -0.30, 0.30, D, True)[0] == INSUFFICIENT

# ---- engine on known data ----
def test_clear_improvement_and_regression():
    assert analyze(generate(SCENARIOS["improvement"], 1))["classification"] == IMPROVEMENT
    assert analyze(generate(SCENARIOS["regression"], 1))["classification"] == REGRESSION

def test_small_sample_is_insufficient():
    df = generate(SCENARIOS["improvement"], 3)
    small = pd.concat([df[df.group == "ai"].head(10), df[df.group == "comparison"].head(10)])
    assert analyze(small)["classification"] == INSUFFICIENT

def test_delta_is_configurable():
    df = generate(SCENARIOS["improvement"], 5)       # true effect +0.30
    assert analyze(df, Config(delta=0.10))["classification"] == IMPROVEMENT
    assert analyze(df, Config(delta=0.60))["classification"] != IMPROVEMENT

def test_single_group_mode_is_labelled_descriptive():
    df = generate(SCENARIOS["improvement"], 2)
    r = analyze(df[df.group == "ai"])
    assert r["mode"] == "single_group_descriptive"
    assert any("not an impact estimate" in n for n in r["notes"])

def test_never_claims_causation():
    r = analyze(generate(SCENARIOS["improvement"], 2))
    assert any("does not establish" in n for n in r["notes"])

# ---- edge cases ----
def base():
    return generate(SCENARIOS["improvement"], 7)

def test_missing_column():
    with pytest.raises(ValueError, match="missing required"):
        analyze(base().drop(columns=["post_wcpm"]))

def test_missing_values():
    df = base(); df.loc[0, "pre_wcpm"] = np.nan
    with pytest.raises(ValueError, match="missing values"):
        analyze(df)

def test_negative_scores():
    df = base(); df.loc[0, "post_wcpm"] = -5
    with pytest.raises(ValueError, match="negative"):
        analyze(df)

def test_bad_group_label():
    df = base(); df.loc[0, "group"] = "control"
    with pytest.raises(ValueError, match="invalid group"):
        analyze(df)

def test_duplicate_ids():
    df = base(); df.loc[1, "student_id"] = df.loc[0, "student_id"]
    with pytest.raises(ValueError, match="duplicate"):
        analyze(df)

def test_zero_pre_variance():
    df = base(); df["pre_wcpm"] = 80
    with pytest.raises(ValueError, match="zero variance"):
        analyze(df)

def test_too_few_in_ai_group():
    df = base(); df = pd.concat([df[df.group == "ai"].head(1), df[df.group == "comparison"]])
    with pytest.raises(ValueError, match="at least 2"):
        analyze(df)

def test_bad_config():
    for kw in ({"delta": 0}, {"confidence": 1.2}, {"n_min_per_group": 1}, {"n_boot": 10}):
        with pytest.raises(ValueError):
            Config(**kw)

# ---- reproducibility ----
def h(df): return hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()

def test_generator_reproducible():
    sc = SCENARIOS["improvement"]
    assert h(generate(sc, 42)) == h(generate(sc, 42))
    assert h(generate(sc, 42)) != h(generate(sc, 43))

def test_engine_reproducible():
    df = generate(SCENARIOS["negligible_school_scale"], 11)
    assert json.dumps(analyze(df)) == json.dumps(analyze(df))

def test_validation_reproducible():
    cfg = Config(n_boot=200)
    a = run_scenario("improvement", 20, 100, cfg)
    b = run_scenario("improvement", 20, 100, cfg)
    assert a == b

# ---- classification accuracy (simulation regression guards; thresholds set below observed results) ----
SIMS, CFG = 200, Config(n_boot=500)

@pytest.fixture(scope="module")
def sims():
    return {n: run_scenario(n, SIMS, 5000, CFG) for n in SCENARIOS}

def test_accuracy_improvement(sims):
    assert sims["improvement"]["classification_rate"][IMPROVEMENT] >= 0.95

def test_accuracy_regression(sims):
    assert sims["regression"]["classification_rate"][REGRESSION] >= 0.95

def test_accuracy_negligible_large(sims):
    assert sims["negligible_large"]["classification_rate"][NO_CHANGE] >= 0.85

def test_false_positive_rate_under_null(sims):
    for n in ("negligible_large", "negligible_school_scale"):
        r = sims[n]["classification_rate"]
        assert r[IMPROVEMENT] + r[REGRESSION] <= 0.12

def test_school_scale_null_is_mostly_insufficient_not_equivalent(sims):
    r = sims["negligible_school_scale"]["classification_rate"]
    assert r[INSUFFICIENT] >= 0.80 and r[NO_CHANGE] <= 0.10

def test_underpowered_is_not_reliably_detected(sims):
    r = sims["underpowered"]["classification_rate"]
    assert r[INSUFFICIENT] >= 0.20 and r[REGRESSION] == 0

def test_interval_coverage_near_nominal(sims):
    for n, s in sims.items():
        assert 0.88 <= s["interval_coverage_of_data_effect"] <= 0.995, n

def test_known_limitation_confounding_is_not_detected(sims):
    # Documents (does not fix) a limitation: unrelated extra growth in the AI group looks like improvement.
    assert sims["confounded"]["classification_rate"][IMPROVEMENT] >= 0.90
