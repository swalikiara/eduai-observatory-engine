# Metric specification (prototype v0.1)

Status: **draft for community co-design.** Every threshold below is a configurable placeholder, not a validated standard.

## 1. Measure
Oral reading fluency, words correct per minute (WCPM), at a pre-test and a post-test, for students in an `ai` group and (optionally) a `comparison` group. Synthetic data only.

## 2. Formulas
- Gain per student: `gain_i = post_i − pre_i`
- Standardizer: pooled within-group pre-test SD, `SD_pre = sqrt( Σ_g (n_g−1)·s_g² / Σ_g (n_g−1) )` (ddof = 1)
- **Estimate (comparison mode):** `θ̂ = ( mean(gain | ai) − mean(gain | comparison) ) / SD_pre` — a difference in gains, in pre-test SD units
- **Single-group mode** (no comparison rows): `θ̂ = mean(gain | ai) / SD_pre`. Descriptive growth only; scores normally rise over a school year without any tool.
- **Interval:** percentile bootstrap (default 2000 resamples, 95%), resampling students within each group. `SD_pre` is held fixed across resamples (simplifying assumption).

## 3. Configurable thresholds (`engine.Config`)
| name | default | meaning |
|---|---|---|
| `delta` | 0.10 SD | practical-equivalence margin: the largest effect considered negligible. **Placeholder** to be set with educators. |
| `confidence` | 0.95 | interval level |
| `n_min_per_group` | 20 | below this, no classification is made |
| `n_boot` | 2000 | bootstrap resamples |
| `seed` | 0 | bootstrap seed (reproducibility) |

## 4. Four outcome classes (outcome-neutral wording)
`improvement`, `regression`, `no_measurable_change`, `insufficient_evidence`.

## 5. Decision rules (evaluated in this order), with interval `[L, U]` and margin δ
0. Fewer than `n_min_per_group` students in a group → `insufficient_evidence`.
1. `L > 0` and `θ̂ ≥ +δ` → `improvement`.
2. `U < 0` and `θ̂ ≤ −δ` → `regression`.
3. `−δ ≤ L` and `U ≤ +δ` → `no_measurable_change`.
4. Otherwise → `insufficient_evidence`.

## 6. Practical equivalence vs. insufficient evidence
These are deliberately different outcomes.
- **No measurable change** is a positive finding: the data are precise enough to rule out any effect larger than ±δ.
- **Insufficient evidence** means the interval is too wide to say. A point estimate near zero with a wide interval is *not* "no effect".
- A statistically detectable effect smaller than δ is not called improvement or regression; if its whole interval sits inside ±δ it is `no_measurable_change`.

## 7. Rationale
- Standardizing by pre-test SD makes results comparable across grades and instruments and keeps δ interpretable.
- Difference-in-gains removes growth that both groups share, but only if the groups are comparable (see LIMITATIONS.md).
- The equivalence-style rule follows the common practice of specifying a smallest effect of interest in advance (as in TOST / ROPE approaches), so "nothing happened" must be earned by precision.
- δ = 0.10 SD is a placeholder in the range often discussed for small effects in education research (e.g., Kraft, 2020 — *citation to be verified before use*). The Observatory proposal intends for educators and families to set this margin.
- The bootstrap avoids normality assumptions and keeps the calculation inspectable (`engine.py` is ~200 lines).
