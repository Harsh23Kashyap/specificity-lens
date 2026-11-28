# Validation record

## Scientific run and independent checks

The scientific implementation was frozen before real policy fitting or outcomes at commit `47cfd201f389b34d4f9f1a0b927606f89985c446`. `analysis/freeze.json` records the timestamp and ledger digest; `before-score.sha256` covers 20 public scientific paths and 18 local-only source snapshots. A reference commit, `3a3fd6fc1296eadc280702b86d48652c573913f8`, preserved the ledger before the run. Frozen bytes were verified afterward; no scoring rule, split, target or test changed after scoring.

The one measured analysis started at 2026-11-28 01:03:07 UTC with Python 3.11.14 and NumPy 2.4.6 on macOS arm64. It took 15.7908 seconds on the shared machine. This is an offline analysis duration, not a policy-serving benchmark or isolated CPU comparison.

The independent scalar checker imports none of the study's data, fitting or evaluation functions. With local upstream inputs available it separately parsed the source annotations, reconstructed grouped splits and score choices, fitted thresholds and recounted all outcomes. `results/validation.json` records:

| Check | Actual count |
|---|---:|
| Policy summaries | 63 |
| Paired bootstrap draws recounted | 1,000 |
| Source-mixture records recounted | 462 |
| Source-native replay draws recounted | 12,000 |
| Held-out outcomes independently rederived | 22,950 |
| Source settings independently refitted | 102 |
| Stored threshold matches | 3/3 |

The 13 authored unit tests passed. They exercise exact quantile ranks, infinite cutoffs, equality removal, finite exchangeable fixture pools, source abstention, grouped identities, selector ties, input noise and noninterference from held-out/oracle fields. They do not establish representativeness of the released slice.

A second reviewer read `src/data.py`, `src/core.py`, `src/study.py` and `src/validate_results.py` through EOF before the run and found no scientific must-fix. That review did not execute the real experiment. Root also read the protocol before freeze; the annotation budget was clarified to 75 **labeled examples**, carrying 465 training claim annotations, before fitting.

## Public reproducibility boundary

The public repository excludes unlicensed upstream code, text and raw scored/annotated inputs. A public checkout can validate the saved primary metrics, bootstrap differences and quantiles, mixture arithmetic, source-replay draws and website export. It cannot independently rederive the original score selection, normalized-label fits or all secondary split outcomes without acquiring the pinned upstream files locally. The validator reports `local_source_available: false` in that environment instead of claiming the stronger local check ran in CI.

The static application export contains numeric summaries and per-example retained/unsupported counts. `node scripts/check_site.mjs` independently recounts 189 source-policy-target cells across all 75 test IDs, checks balanced-mixture arithmetic, 1,515 weight-boundary transformations, eight authored strict-cutoff assertions, unique HTML IDs and the absence of oracle/text fields in the case export. Those checks passed.

## Browser and delivery checks

Browser evidence is recorded in [UI-REVIEW.md](UI-REVIEW.md). Private development screenshots and harness reports are ignored. The README records successful CI/Pages runs, ten hosted asset hash matches and official mobile/desktop PageSpeed results. The performance-measured application head and the later skip-link publication correction are identified separately; a local check is not deployment evidence.

Spoken VoiceOver, a physical-device run, a rendered print/PDF inspection and OS-level reduced-motion activation are not covered by the automated numerical checks. They must not be described as completed.
