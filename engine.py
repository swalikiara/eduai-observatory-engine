"""EduAI Observatory prototype: transparent academic-growth calculation engine.

Measures change in oral reading fluency (words correct per minute, WCPM) and reports ONE
of four outcome-neutral classifications:

    improvement | regression | no_measurable_change | insufficient_evidence

This is an early prototype demonstrated on SYNTHETIC data only. It does not establish
that any AI tool caused any change. See METRIC_SPEC.md and LIMITATIONS.md.

Usage:
    python engine.py data/improvement.csv
    python engine.py data/improvement.csv --delta 0.15 --json
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

IMPROVEMENT = "improvement"
REGRESSION = "regression"
NO_CHANGE = "no_measurable_change"
INSUFFICIENT = "insufficient_evidence"
CLASSES = (IMPROVEMENT, REGRESSION, NO_CHANGE, INSUFFICIENT)

REQUIRED_COLUMNS = ("student_id", "group", "pre_wcpm", "post_wcpm")
VALID_GROUPS = ("ai", "comparison")


@dataclass(frozen=True)
class Config:
    """All thresholds are configurable. Defaults are PLACEHOLDERS to be set with educators."""
    delta: float = 0.10            # practical-equivalence margin, in pre-test SD units
    confidence: float = 0.95       # two-sided confidence level of the interval
    n_min_per_group: int = 20      # below this, we do not classify
    n_boot: int = 2000             # bootstrap resamples
    seed: int = 0                  # bootstrap seed (reproducibility)

    def __post_init__(self):
        if not self.delta > 0:
            raise ValueError("delta must be > 0")
        if not 0.5 < self.confidence < 1:
            raise ValueError("confidence must be in (0.5, 1)")
        if self.n_min_per_group < 2:
            raise ValueError("n_min_per_group must be >= 2")
        if self.n_boot < 100:
            raise ValueError("n_boot must be >= 100")


def classify(estimate: float, ci_low: float, ci_high: float, delta: float, sample_ok: bool) -> tuple[str, str]:
    """Pure decision rule (see METRIC_SPEC.md section 5). Returns (classification, reason).

    Order matters:
      0. sample too small            -> insufficient_evidence
      1. CI wholly above 0 AND estimate >= +delta -> improvement
      2. CI wholly below 0 AND estimate <= -delta -> regression
      3. CI wholly inside [-delta, +delta]        -> no_measurable_change  (practical equivalence)
      4. otherwise                                -> insufficient_evidence (interval too wide / ambiguous)
    """
    if not sample_ok:
        return INSUFFICIENT, "sample below the configured minimum"
    if ci_low > 0 and estimate >= delta:
        return IMPROVEMENT, "interval excludes 0 and point estimate is at least +delta"
    if ci_high < 0 and estimate <= -delta:
        return REGRESSION, "interval excludes 0 and point estimate is at most -delta"
    if ci_low >= -delta and ci_high <= delta:
        return NO_CHANGE, "whole interval lies inside the practical-equivalence band [-delta, +delta]"
    return INSUFFICIENT, "interval is too wide or ambiguous to place the effect relative to +/-delta"


def validate_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Check schema and values; return a clean copy. Raises ValueError with a clear message."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"missing required column(s): {missing}")
    df = df.loc[:, list(REQUIRED_COLUMNS)].copy()
    if df[["group", "pre_wcpm", "post_wcpm"]].isna().any().any():
        raise ValueError("missing values found; this prototype does not impute (drop or fix rows first)")
    df["group"] = df["group"].astype(str).str.strip().str.lower()
    bad = sorted(set(df["group"]) - set(VALID_GROUPS))
    if bad:
        raise ValueError(f"invalid group label(s) {bad}; allowed: {list(VALID_GROUPS)}")
    for c in ("pre_wcpm", "post_wcpm"):
        df[c] = pd.to_numeric(df[c], errors="raise").astype(float)
        if (df[c] < 0).any():
            raise ValueError(f"{c} contains negative scores")
    if df["student_id"].duplicated().any():
        raise ValueError("duplicate student_id values")
    if (df["group"] == "ai").sum() < 2:
        raise ValueError("need at least 2 students in the 'ai' group")
    return df


def _pooled_sd_pre(df: pd.DataFrame) -> float:
    """Pooled within-group SD of pre-test scores (the standardizer)."""
    num, den = 0.0, 0
    for _, g in df.groupby("group"):
        if len(g) > 1:
            num += (len(g) - 1) * g["pre_wcpm"].var(ddof=1)
            den += len(g) - 1
    sd = float(np.sqrt(num / den))
    if not sd > 0:
        raise ValueError("pre-test scores have zero variance; cannot standardize")
    return sd


def _boot_means(x: np.ndarray, idx: np.ndarray) -> np.ndarray:
    return x[idx].mean(axis=1)


def analyze(df: pd.DataFrame, config: Config = Config()) -> dict:
    """Compute the growth metric, its interval and the four-way classification."""
    df = validate_frame(df)
    df["gain"] = df["post_wcpm"] - df["pre_wcpm"]
    ai = df.loc[df["group"] == "ai", "gain"].to_numpy()
    cmp_ = df.loc[df["group"] == "comparison", "gain"].to_numpy()
    has_comparison = len(cmp_) >= 2
    sd_pre = _pooled_sd_pre(df)
    rng = np.random.default_rng(config.seed)
    alpha = 1.0 - config.confidence

    if has_comparison:
        mode = "comparison"
        est_raw = ai.mean() - cmp_.mean()
        ia = rng.integers(0, len(ai), (config.n_boot, len(ai)))
        ic = rng.integers(0, len(cmp_), (config.n_boot, len(cmp_)))
        boot = (_boot_means(ai, ia) - _boot_means(cmp_, ic)) / sd_pre
        sample_ok = min(len(ai), len(cmp_)) >= config.n_min_per_group
    else:
        mode = "single_group_descriptive"
        est_raw = ai.mean()
        ia = rng.integers(0, len(ai), (config.n_boot, len(ai)))
        boot = _boot_means(ai, ia) / sd_pre
        sample_ok = len(ai) >= config.n_min_per_group

    estimate = float(est_raw / sd_pre)
    lo, hi = (float(v) for v in np.quantile(boot, [alpha / 2, 1 - alpha / 2]))
    label, reason = classify(estimate, lo, hi, config.delta, sample_ok)

    notes = ["Association only: this result does not establish that an AI tool caused any change."]
    if mode == "single_group_descriptive":
        notes.append("No comparison group: scores normally rise during a school year with or without any tool, "
                     "so this is descriptive growth, not an impact estimate.")

    return {
        "mode": mode,
        "n_ai": int(len(ai)),
        "n_comparison": int(len(cmp_)),
        "mean_gain_ai_wcpm": round(float(ai.mean()), 3),
        "mean_gain_comparison_wcpm": round(float(cmp_.mean()), 3) if has_comparison else None,
        "pooled_sd_pre_wcpm": round(sd_pre, 3),
        "estimate_sd_units": round(estimate, 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "confidence": config.confidence,
        "classification": label,
        "reason": reason,
        "config": asdict(config),
        "notes": notes,
    }


def format_report(r: dict) -> str:
    lines = [
        "EduAI Observatory prototype: academic growth (SYNTHETIC DATA DEMONSTRATION)",
        "-" * 72,
        f"mode            : {r['mode']}",
        f"students        : ai={r['n_ai']}  comparison={r['n_comparison']}",
        f"mean gain (wcpm): ai={r['mean_gain_ai_wcpm']}  comparison={r['mean_gain_comparison_wcpm']}",
        f"estimate        : {r['estimate_sd_units']:+.3f} SD of pre-test (difference in gains)" if r["mode"] == "comparison"
        else f"estimate        : {r['estimate_sd_units']:+.3f} SD of pre-test (mean gain)",
        f"{int(r['confidence']*100)}% interval    : [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]",
        f"practical margin: +/-{r['config']['delta']} SD (configurable placeholder)",
        f"classification  : {r['classification'].upper()}",
        f"why             : {r['reason']}",
    ]
    lines += [f"note            : {n}" for n in r["notes"]]
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="Analyze a (synthetic) reading-fluency CSV.")
    p.add_argument("csv")
    p.add_argument("--delta", type=float, default=Config.delta)
    p.add_argument("--confidence", type=float, default=Config.confidence)
    p.add_argument("--n-min", type=int, default=Config.n_min_per_group)
    p.add_argument("--n-boot", type=int, default=Config.n_boot)
    p.add_argument("--seed", type=int, default=Config.seed)
    p.add_argument("--json", action="store_true", help="print machine-readable JSON")
    a = p.parse_args()
    cfg = Config(a.delta, a.confidence, a.n_min, a.n_boot, a.seed)
    r = analyze(pd.read_csv(a.csv), cfg)
    print(json.dumps(r, indent=2) if a.json else format_report(r))


if __name__ == "__main__":
    main()
