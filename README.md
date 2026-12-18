# EduAI Observatory: calculation engine prototype

**Stage: early engineering prototype.** This is not the Observatory platform. It demonstrates one transparent calculation (reading-fluency growth) on **entirely synthetic data**. It provides no evidence that any AI tool improves learning.

## Purpose
EduAI Observatory is proposed as open-source, independent AI evaluation and audit infrastructure for education, with outcome-neutral reporting ("Evaluate impact. Never presume it."). This repo shows that the core calculation can be written openly, tested, and reproduced.

It reports one of four classifications: `improvement`, `regression`, `no_measurable_change`, `insufficient_evidence`, and distinguishes *practical equivalence* (a precise estimate near zero) from *insufficient evidence* (an interval too wide to say).

## Run it
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py --list                          # scenarios
python generate_data.py --scenario improvement --seed 42 --out data/my_run.csv
python engine.py data/sample_improvement.csv            # one analysis (add --json, --delta 0.15)
python validate.py --sims 1000                          # writes results/validation_results.{md,json} (~40 s)
pytest -q                                               # 35 tests (~6 s)
```
Python 3.11+ (developed on 3.13). Data columns: `student_id, group (ai|comparison), pre_wcpm, post_wcpm`.

## Actual results (from running this code; seed 2026, 1000 simulated cohorts per scenario)
| scenario | n/group | true effect in data | improvement | regression | no measurable change | insufficient | 95% interval covers true effect |
|---|---|---|---|---|---|---|---|
| improvement | 150 | +0.30 SD | 99.8% | 0.0% | 0.0% | 0.2% | 93.4% |
| regression | 150 | −0.30 SD | 0.0% | 100.0% | 0.0% | 0.0% | 93.1% |
| negligible, large | 800 | 0 | 0.0% | 0.0% | 96.1% | 3.9% | 95.4% |
| negligible, school-scale | 150 | 0 | 2.9% | 3.7% | 0.1% | 93.3% | 93.4% |
| underpowered | 25 | +0.30 SD | 59.4% | 0.0% | 0.0% | 40.6% | 92.6% |
| confounded (known limitation) | 150 | +0.30 SD in data, 0 caused by the tool | 99.8% | 0.0% | 0.0% | 0.2% | 93.4% |

Reading these honestly:
- With school-scale groups (150) and a true effect of zero, the engine almost never claims equivalence (0.1%); it says `insufficient_evidence` 93.3% of the time. Showing "no measurable change" at δ = 0.10 SD needed far larger groups (800 each).
- Under a true null, 6.6% of school-scale cohorts were called improvement or regression (nominal 5% two-sided plus the δ rule; observed value from this run).
- Intervals cover slightly under 95% (92.6–95.4%), a bit low with bootstrap percentile intervals.
- Small-group runs that *do* reach `improvement` tend to overestimate the effect (see `data/sample_underpowered.csv`: estimate +0.47 vs. true +0.30).
- The `confounded` row is a **failure the engine cannot see**: extra growth unrelated to the tool is classified as improvement. See LIMITATIONS.md.

Full tables: `results/validation_results.md`. Tests: 35 passed (boundaries, edge cases, reproducibility, accuracy guards).

## Files
`engine.py` calculations and classification · `generate_data.py` synthetic scenarios · `validate.py` simulation validation · `tests/` pytest suite · `METRIC_SPEC.md` formulas, thresholds, rules · `LIMITATIONS.md` what this does and does not show · `data/` sample synthetic CSVs · MIT `LICENSE`.

## What this does not claim
Synthetic validation shows the code behaves as specified under its own generative model. It does not establish educational effectiveness, causation, or real-world performance. Thresholds are placeholders for community co-design.
