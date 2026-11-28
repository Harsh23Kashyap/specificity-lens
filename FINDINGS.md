# Findings

The source-specific selector did not beat the stronger fixed control on the frozen primary experiment. It chose raw confidence for all three sources, so development-time score selection spent ten examples per source without producing a different representation. Calibrating on the remaining fifteen retained slightly less content than the fixed raw policy calibrated on all twenty-five.

## Frozen primary comparison

The nominal output-error target was 20%. The held-out set contains 25 examples per source, 75 total. Retention is the mean per-example fraction of claims kept, averaged equally across sources.

| Policy | Claim fraction retained | Output failure | Nonempty coverage | Worst-source failure |
|---|---:|---:|---:|---:|
| Source selector, 10 choose + 15 calibrate | 85.2464% | 30.6667% | 100.0% | 40.0% |
| Fixed raw, 25 calibrate | 85.4131% | 30.6667% | 100.0% | 40.0% |
| Fixed rank, 25 calibrate | 72.4498% | 22.6667% | 100.0% | 40.0% |
| Pooled raw, 75 calibrate together | 71.0438% | 24.0% | 93.3333% | 48.0% |
| Raw source envelope | 62.8703% | 17.3333% | 93.3333% | 28.0% |
| Fixed raw score > 4.5, uncalibrated | 55.3255% | 10.6667% | 89.3333% | 16.0% |
| Keep everything | 100.0% | 48.0% | 100.0% | 80.0% |

The selector’s content advantage over the better full-budget raw/rank control was **−1/600**, or **−0.1667 percentage points**. The paired source-stratified bootstrap interval was **[−0.500, 0.000] percentage points**, with the best comparator recomputed in every one of 1,000 draws. This missed the frozen +3-point target and positive lower endpoint. It also missed the observed source-risk and control-risk conditions; all four primary conditions were false.

| Source | Selector failures | Raw-control failures | Rank-control failures | Selector retention |
|---|---:|---:|---:|---:|
| Biographies / FActScore | 7/25 | 7/25 | 3/25 | 55.7392% |
| Short answers / NQ | 6/25 | 6/25 | 4/25 | 100.0% |
| MATH | 10/25 | 10/25 | 10/25 | 100.0% |

These are descriptive errors for a single fixed calibration draw on a small released slice. The finite-sample marginal guarantee averages over calibration and test draws; it is not a guarantee for each realized calibration set or each answer. These observations do not, on their own, refute the paper’s theorem.

## What the extension contributes

The extension tests a practical allocation question: with the same 75 labeled training examples, does choosing a source-specific representation justify leaving fewer examples for calibration? Here it did not. The development utilities favored raw for biographies and short answers; raw won the prespecified tie for MATH. No alternative representation, favorable split or secondary label interpretation replaced the primary afterward.

The application turns the saved results into a workload-composition tool. At the primary selector setting, a balanced mix has 30.6667% observed output failure; an 80% MATH mix with 10% from each other source has 37.2%. Its worst source remains 40%. Reweighting illustrates how averages can hide source differences; the workloads reuse the same 75 observations, and the calculation is not a new deployment experiment.

At a 5% nominal target the selector’s fifteen calibrators yield an infinite upper cutoff and empty outputs. The application reports zero coverage and undefined selective failure, rather than presenting this as useful perfect accuracy. Threshold equality always removes a claim in the proposed study’s strict-comparison track.

## Source fidelity and secondary checks

All three stored source thresholds matched exactly within tolerance 10⁻¹²: biographies at 15%, MATH at 15%, and NQ at 10%. Source-native settings, saved noise and the original non-strict predicate are kept separate from the extension’s strict predicate. Twelve thousand source-native 25/25 split replays were independently recounted. The original random seeds, model generations, scorer calls and prose-merging behavior were not reproduced.

The prespecified trimmed-label sensitivity corrects a padded Y string in MATH. At the primary setting it reduces the selector’s retained unsupported-claim count from 20 to 19 in MATH but leaves its 10 failed outputs, source risks and retention unchanged. It is not a new annotation or a substitute primary result.

Across twenty prespecified alternative hash splits of the same 150 examples, the selector’s retention difference versus the stronger fixed control ranged from −16.0047 to +5.5922 percentage points (median −2.5013); three were positive and seventeen negative. These repeated uses of the same examples describe sensitivity, not twenty independent replications.

## Limits and the next useful experiment

The slice contains fifty examples per source and 995 claims. It is neither a new annotation study nor a representative deployment sample. Labels retain the source’s literal Y/S rule in the primary analysis. Unsupported-claim detection is limited by those annotations. Retained claim count ignores semantic importance; selecting the most restrictive raw cutoff can also reflect source score units rather than meaningful difficulty.

A worthwhile follow-up would measure whether choosing between more distinct, independently obtained score representations can recover enough content to pay for development labels. That needs fresh, licensed annotations and a new frozen protocol with a larger independent calibration pool. The current negative result does not justify deployment, a better-generation claim or a new factual-safety guarantee.
