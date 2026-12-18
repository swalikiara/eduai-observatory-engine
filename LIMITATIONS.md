# Limitations

## What synthetic validation establishes
`validate.py` generates cohorts from a known model with a known effect and checks that `engine.py` behaves as specified: the arithmetic is right, the four classes fire where the decision rules say they should, intervals cover the true effect at roughly the nominal rate, and results are reproducible from a seed.

## What it does **not** establish
- It does not show that any AI tool improves (or harms) learning. The effects are put in by the generator.
- It does not show the engine works on real classroom data, which is messier than the generator.
- It does not establish causation. Even on real data this engine reports an association between group membership and growth.
- Agreement between generator and engine is partly built in: both use the same simple model (normal scores, independent students).

## Known methodological limitations
1. **Confounding / selection.** If AI-group students differ in ways that affect growth, the engine cannot tell. The `confounded` scenario shows this: extra, unrelated growth is classified as `improvement` (see results). Random assignment or careful matching is outside this prototype.
2. **Clustering.** Students share classrooms and teachers. The bootstrap resamples students independently, so real intervals would be wider; classifications would be overconfident.
3. **Measurement error, missing data, ceiling/floor effects, form differences** between pre- and post-tests are not modeled. Missing values are rejected, not imputed.
4. **Regression to the mean** when groups are selected on low pre-scores is not addressed.
5. **Small samples.** Below `n_min_per_group` no classification is made; above it, intervals can still be wide (hence `insufficient_evidence`). In small samples, results that do clear the thresholds tend to overstate the true effect (see the underpowered scenario).
6. **Single-group mode** is descriptive only.
7. **Thresholds are placeholders** (δ, minimum n) pending community co-design.
8. **Coverage of the platform.** This prototype implements one metric in one subject. It does not implement privacy-preserving local processing, dashboards, reports, or the other measurement areas described in the proposal.
9. The bootstrap treats the pooled pre-test SD as fixed.
10. Multiple outcomes, subgroups and repeated looks at the data are not corrected for.

## Not a substitute
This code is an early engineering prototype for discussion. It is not a validated evaluation instrument and should not be used for decisions about students, teachers or products.
