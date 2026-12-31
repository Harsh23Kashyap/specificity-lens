# Specificity Lens

[Interactive review](https://harsh23kashyap.github.io/specificity-lens/upgraded/)

An independent saved-output study of **Language Models with Conformal Factuality Guarantees** by Christopher Mohri and Tatsunori Hashimoto (ICML 2024), with an interactive filtering-policy and source-mixture workbench.

[Explore the application](https://harsh23kashyap.github.io/specificity-lens/) · [Source paper](https://proceedings.mlr.press/v235/mohri24a.html) · [Frozen protocol](PROTOCOL.md) · [Findings](FINDINGS.md)

The proposed extension **did not improve retained content**. A development-only score selector retained 85.2464% of claims on the fixed test split, versus 85.4131% for the stronger fixed raw-score control. The difference was −0.1667 percentage points; the paired 95% interval was [−0.500, 0.000] points. All three sources selected raw confidence. The original split and decision rule were kept after scoring.

## What is here

- An independently written implementation of example-level conformal claim filtering, with exact infinite cutoffs, strict threshold comparisons and a separate scalar validator.
- A prespecified source-aware score-selection extension, compared with equal-annotation-budget raw and rank controls, reduced-calibration controls, a pooled policy, a restrictive source envelope, an unfiltered baseline and a fixed heuristic.
- Actual results for 150 released examples and 995 annotated claims across biographies, short answers and math; 75 examples form the fixed held-out split.
- A static application that replays nine policies at seven targets, reweights source traffic, inspects all 75 anonymous test examples and explains the method with an authored fictional exercise. It makes no model calls.
- A source-native threshold replay: all three stored reference thresholds matched within 10⁻¹². This checks arithmetic on saved outputs, not original model generation, all paper experiments or a prose merger.

## Run the checks

Python 3.11 and Node 24 were used locally. Install only the required analysis dependency:


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python src/validate_results.py
.venv/bin/python scripts/build_site.py
node scripts/check_site.mjs
.venv/bin/python -m http.server 8830 --bind 127.0.0.1
```

Open `http://127.0.0.1:8830/website/`. Public validation recounts the numeric artifacts, bootstrap, mixtures and source-replay draws. It cannot rederive every fit from source text that is intentionally excluded. Local validation with the acquired inputs separately rebuilt 22,950 held-out outcomes and 102 fitted settings. See [VALIDATION.md](VALIDATION.md) for that distinction.

## Optional source acquisition

The authors’ repository at pinned revision `6022b4c90c6580f524f123b0cb97bbb61ab621d1` had no declared license when checked. Its files stay local and are never executed or redistributed here. `scripts/acquire.py` lists immutable URLs and hashes for the 18 selected inputs, with a four-MiB cap. The local scientific run used 1,222,460 bytes of those source artifacts. Access and downstream use remain subject to the source’s terms.

```sh
.venv/bin/python scripts/acquire.py
.venv/bin/python scripts/prepare.py
```

The measured `src/study.py` run refuses to overwrite existing result JSON. Its pre-score code and input ledger are recorded in `analysis/freeze.json` and `before-score.sha256`; all frozen bytes were verified after scoring. Repeating a future experiment requires a separate results directory and an explicit amended protocol, not replacing this measured run.

Optional publication figures use `requirements-figures.txt` and `scripts/make_figures.py`. PDF-reading tools in `requirements-reading.txt` are unnecessary for the application or public numeric checks.

## How to interpret the results

A failed output retains at least one claim marked unsupported by the released annotations. An empty output has zero unconditional failure but gives no content; its selective failure is undefined. Claim-count retention does not measure meaning, usefulness or solved math tasks.

The paper’s guarantee averages over calibration and test draws under exchangeability and annotation assumptions. Observed errors on one fixed, small calibration/test split neither certify each answer nor refute that marginal guarantee. The source-mixture application reweights the same test outputs and creates no new independent evidence. The source slice and hash split do not establish representativeness or safety for unseen sources.

The full [source coverage ledger](SOURCE_COVERAGE.md), [protocol](PROTOCOL.md), [findings](FINDINGS.md), [validation record](VALIDATION.md), [UI review](UI-REVIEW.md) and [third-party notices](THIRD_PARTY.md) document these boundaries. Built by Harsh Kashyap. Independent work, without author affiliation or endorsement.

## Hosted quality checks

The corrected application was measured with official PageSpeed Insights through the browser on 28 November 2026, using Lighthouse 13.6.0. These are single lab runs, not field-traffic guarantees. The service reported no CrUX field data.

| Device | Performance | Accessibility | Best practices | SEO |
|---|---:|---:|---:|---:|
| Mobile | 99 | 100 | 100 | 100 |
| Desktop | 100 | 100 | 100 | 100 |

[Open the measured report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-specificity-lens/nh05kxcgi270rsrzsoky9x?form_factor=mobile). The measured application commit is `05607bf2533dc4f1bb56387da391e17b58e72a33`, with [successful validation and deployment](https://github.com/Harsh23Kashyap/specificity-lens/actions/runs/46094368610). Mobile FCP/LCP were 945 ms, TBT 0 ms and CLS 0; desktop FCP/LCP were 271 ms, TBT 0 ms and CLS 0.002. The unnecessary button-border animation diagnostic was absent from the fresh report. Pages serves the checked assets with `max-age=600`; its cache-lifetime recommendation remains visible.

A later correction hides the skip link by its full height at enlarged text, in commit `bd7f6fa24c53cf6563d445c7cfabf92a542b7d8d` ([successful deployment](https://github.com/Harsh23Kashyap/specificity-lens/actions/runs/46094622411)). Performance measurements are kept attached to the code actually measured. Ten known hosted assets, including the application, evidence, figures and fonts, returned HTTP 200 and matched local SHA-256 hashes after that correction. Subsequent delivery-note commits do not alter the scientific experiment.

The native keyboard/viewport checks, expanded and source-dialog axe scans, fixes and manual assistive-technology gaps are described in [UI-REVIEW.md](UI-REVIEW.md). An accessibility score of 100 does not replace spoken screen-reader testing.
