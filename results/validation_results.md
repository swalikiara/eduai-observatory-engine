# Validation results (synthetic data only)

Simulations per scenario: **1000** · base seed: **2026** · delta: **0.1** SD · confidence: **0.95** · bootstrap resamples: **1000** · min n/group: **20**

These numbers describe how the engine behaves under the generator's assumptions. They do not show that the tool works on real students or that any AI tool is effective.

| scenario | n/group | true effect in data | improvement | regression | no measurable change | insufficient | interval covers true effect |
|---|---|---|---|---|---|---|---|
| improvement | 150/150 | +0.30 | 99.8% | 0.0% | 0.0% | 0.2% | 93.4% |
| regression | 150/150 | -0.30 | 0.0% | 100.0% | 0.0% | 0.0% | 93.1% |
| negligible_large | 800/800 | +0.00 | 0.0% | 0.0% | 96.1% | 3.9% | 95.4% |
| negligible_school_scale | 150/150 | +0.00 | 2.9% | 3.7% | 0.1% | 93.3% | 93.4% |
| underpowered | 25/25 | +0.30 | 59.4% | 0.0% | 0.0% | 40.6% | 92.6% |
| confounded | 150/150 | +0.30 | 99.8% | 0.0% | 0.0% | 0.2% | 93.4% |

Scenario notes:
- **improvement**: True positive effect, adequately sized groups
- **regression**: True negative effect, adequately sized groups
- **negligible_large**: No true effect, very large groups (equivalence can be shown)
- **negligible_school_scale**: No true effect, school-scale groups (usually insufficient evidence)
- **underpowered**: Real positive effect but small groups
- **confounded**: No true effect, but AI group had unrelated extra growth (KNOWN LIMITATION)
