"""Simulation-based validation of engine.py on SYNTHETIC scenarios.

For each scenario we generate many independent synthetic cohorts (known true effect),
run the engine on each, and report how often each classification occurs and how often
the interval covers the true effect. This checks that the code behaves as specified
under the generator's assumptions. It does NOT show the tool works on real students.

Usage:
    python validate.py                 # 1000 simulations per scenario (default)
    python validate.py --sims 200      # quicker
    python validate.py --out results   # where to write validation_results.{json,md}
"""
from __future__ import annotations

import argparse
import json
import pathlib

import numpy as np

import engine
from generate_data import SCENARIOS, generate

# What a *correct* engine would mostly say for each scenario (None = no single "right" answer).
EXPECTED = {
    "improvement": engine.IMPROVEMENT,
    "regression": engine.REGRESSION,
    "negligible_large": engine.NO_CHANGE,
    "negligible_school_scale": None,   # honest answer is usually "insufficient"; we report, not grade
    "underpowered": engine.INSUFFICIENT,
    "confounded": None,                # known limitation: see LIMITATIONS.md
}


def run_scenario(name: str, sims: int, base_seed: int, config: engine.Config) -> dict:
    sc = SCENARIOS[name]
    counts = {c: 0 for c in engine.CLASSES}
    covered = 0
    est_sum = 0.0
    for i in range(sims):
        df = generate(sc, seed=base_seed + i)
        r = engine.analyze(df, engine.Config(**{**config.__dict__, "seed": base_seed + i}))
        counts[r["classification"]] += 1
        est_sum += r["estimate_sd_units"]
        # coverage target for the interval: the TRUE effect for the generated model
        covered += r["ci_low"] <= sc.effect + sc.selection_gap <= r["ci_high"]
    out = {
        "scenario": name,
        "description": sc.description,
        "n_per_group": f"{sc.n_ai}/{sc.n_comparison}",
        "true_effect_in_data": sc.effect + sc.selection_gap,
        "true_effect_caused_by_tool": sc.effect,
        "sims": sims,
        "classification_rate": {c: counts[c] / sims for c in engine.CLASSES},
        "mean_estimate": est_sum / sims,
        "interval_coverage_of_data_effect": covered / sims,
        "expected": EXPECTED[name],
    }
    out["agreement_with_expected"] = (
        out["classification_rate"][EXPECTED[name]] if EXPECTED[name] else None
    )
    return out


def to_markdown(results: list[dict], sims: int, seed: int, cfg: engine.Config) -> str:
    L = [
        "# Validation results (synthetic data only)",
        "",
        f"Simulations per scenario: **{sims}** · base seed: **{seed}** · delta: **{cfg.delta}** SD · "
        f"confidence: **{cfg.confidence}** · bootstrap resamples: **{cfg.n_boot}** · min n/group: **{cfg.n_min_per_group}**",
        "",
        "These numbers describe how the engine behaves under the generator's assumptions. "
        "They do not show that the tool works on real students or that any AI tool is effective.",
        "",
        "| scenario | n/group | true effect in data | improvement | regression | no measurable change | insufficient | interval covers true effect |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        c = r["classification_rate"]
        L.append(
            f"| {r['scenario']} | {r['n_per_group']} | {r['true_effect_in_data']:+.2f} | "
            f"{c['improvement']:.1%} | {c['regression']:.1%} | {c['no_measurable_change']:.1%} | "
            f"{c['insufficient_evidence']:.1%} | {r['interval_coverage_of_data_effect']:.1%} |"
        )
    L += ["", "Scenario notes:"] + [f"- **{r['scenario']}**: {r['description']}" for r in results]
    return "\n".join(L) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sims", type=int, default=1000)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--out", default="results")
    a = p.parse_args()
    cfg = engine.Config(n_boot=a.n_boot)
    results = [run_scenario(n, a.sims, a.seed, cfg) for n in SCENARIOS]
    md = to_markdown(results, a.sims, a.seed, cfg)
    print(md)
    out = pathlib.Path(a.out)
    out.mkdir(exist_ok=True)
    (out / "validation_results.json").write_text(json.dumps(results, indent=2))
    (out / "validation_results.md").write_text(md)
    print(f"wrote {out}/validation_results.json and .md")


if __name__ == "__main__":
    main()
