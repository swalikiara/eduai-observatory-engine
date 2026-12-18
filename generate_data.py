"""Synthetic reading-fluency data generator for the EduAI Observatory prototype.

ALL DATA PRODUCED HERE IS SYNTHETIC. No real student information is used or needed.

Generative model (documented so results can be checked against it):

    pre_i   ~ Normal(mean_pre, sd_pre)                      (words correct per minute)
    post_i  = pre_i + baseline_gain
              + effect * sd_pre * 1[group_i == "ai"]        (the true, known effect)
              + selection_gap * sd_pre * 1[group_i == "ai"] (optional unrelated advantage)
              + Normal(0, gain_noise_ratio * sd_pre)

`effect` is the true difference-in-gains between groups in units of the pre-test SD,
which is exactly the quantity engine.py estimates. `selection_gap` lets us build a
deliberately confounded scenario to show what the engine cannot detect.

Usage:
    python generate_data.py --scenario improvement --seed 42 --out data/improvement.csv
    python generate_data.py --list
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    n_ai: int
    n_comparison: int
    effect: float            # true difference-in-gains, in pre-test SD units
    selection_gap: float = 0.0   # extra AI-group gain NOT caused by the tool (confounding)
    mean_pre: float = 90.0
    sd_pre: float = 25.0
    baseline_gain: float = 10.0  # typical within-year growth in wcpm, both groups
    gain_noise_ratio: float = 0.5  # SD of individual gain noise, relative to sd_pre


SCENARIOS = {
    s.name: s
    for s in [
        Scenario("improvement", "True positive effect, adequately sized groups", 150, 150, +0.30),
        Scenario("regression", "True negative effect, adequately sized groups", 150, 150, -0.30),
        Scenario("negligible_large", "No true effect, very large groups (equivalence can be shown)", 800, 800, 0.0),
        Scenario("negligible_school_scale", "No true effect, school-scale groups (usually insufficient evidence)", 150, 150, 0.0),
        Scenario("underpowered", "Real positive effect but small groups", 25, 25, +0.30),
        Scenario("confounded", "No true effect, but AI group had unrelated extra growth (KNOWN LIMITATION)", 150, 150, 0.0, selection_gap=+0.30),
    ]
}


def generate(scenario: Scenario, seed: int) -> pd.DataFrame:
    """Return a synthetic cohort as a DataFrame. Fully determined by (scenario, seed)."""
    rng = np.random.default_rng(seed)
    n = scenario.n_ai + scenario.n_comparison
    group = np.array(["ai"] * scenario.n_ai + ["comparison"] * scenario.n_comparison)
    is_ai = (group == "ai").astype(float)

    pre = rng.normal(scenario.mean_pre, scenario.sd_pre, n)
    noise = rng.normal(0.0, scenario.gain_noise_ratio * scenario.sd_pre, n)
    post = (
        pre
        + scenario.baseline_gain
        + (scenario.effect + scenario.selection_gap) * scenario.sd_pre * is_ai
        + noise
    )
    pre = np.clip(np.round(pre), 0, None)
    post = np.clip(np.round(post), 0, None)
    return pd.DataFrame(
        {
            "student_id": [f"SYN{i:05d}" for i in range(1, n + 1)],
            "group": group,
            "pre_wcpm": pre.astype(int),
            "post_wcpm": post.astype(int),
        }
    )


def main() -> None:
    p = argparse.ArgumentParser(description="Generate synthetic reading-fluency data (synthetic only).")
    p.add_argument("--scenario", choices=sorted(SCENARIOS), default="improvement")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--n-per-group", type=int, default=None, help="override group size")
    p.add_argument("--out", default=None, help="CSV path (default: print summary only)")
    p.add_argument("--list", action="store_true", help="list scenarios and exit")
    a = p.parse_args()
    if a.list:
        for s in SCENARIOS.values():
            print(f"{s.name:26s} n={s.n_ai}+{s.n_comparison:<4d} true_effect={s.effect:+.2f} "
                  f"selection_gap={s.selection_gap:+.2f}  {s.description}")
        return
    sc = SCENARIOS[a.scenario]
    if a.n_per_group:
        sc = replace(sc, n_ai=a.n_per_group, n_comparison=a.n_per_group)
    df = generate(sc, a.seed)
    if a.out:
        df.to_csv(a.out, index=False)
        print(f"wrote {len(df)} synthetic rows to {a.out} (scenario={sc.name}, seed={a.seed})")
    else:
        print(df.head(), f"\n... {len(df)} synthetic rows (scenario={sc.name}, seed={a.seed})")


if __name__ == "__main__":
    main()
