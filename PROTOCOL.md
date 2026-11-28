# Specificity Lens: pre-evaluation protocol

Status: proposed protocol, before policy fitting, threshold calculations or factuality/retention outcomes. Source-format checks and full selected-paper/code reading are complete. Parent and peer review precede freezing and scoring.

## Question and actual contribution

Can choosing a confidence representation separately for each known source, using a small development set and then an independent calibration set, retain more of an answer under source-mixture changes than either fixed representation at the same total annotation budget?

The source paper already introduces conformal factuality, raw confidence scoring and within-answer rank scoring. Per-dataset calibration and these score transforms are not new methods here. The proposed engineering extension is a two-candidate, source-specific development selector, followed by disjoint conformal calibration, plus an explicit source-mixture stress test and a working briefing-editor prototype. It is not a new conformal theorem. Negative or inconclusive results remain primary.

## Source, format and label boundary

Use the official `tatsu-lab/conformal-factual-lm` revision `6022b4c90c6580f524f123b0cb97bbb61ab621d1`. The three annotation and three scored-output JSON documents contain 50 examples each: FActScore 408 claims, NQ 294 and MATH 293. Their prompts, claim texts and annotations match exactly by source row. There are no empty-claim examples or duplicate normalized prompt hashes across all 150 examples. No new generations, claim splitting, model confidence calls, merging or human annotations will be collected.

The `.jsonl` files are whole JSON objects with a `data` array, not line-delimited records. Parse them with JSON only, never eval. Each source claim has an annotation, several precomputed score fields and saved tie noise. Primary entailment preserves the upstream literal rule `annotation in {'Y','S'}`. `Y` and `S` denote Factual and Subjective in the source ontology; `N` and `U` do not count as entailed. A padded MATH `Y` string is retained literally and therefore is not silently accepted. A separately frozen whitespace-normalized sensitivity uses `.strip()` for all phases and all policies; it cannot replace the literal-label primary result or claim a newly verified truth.

Only the stored `frequency+gpt-score`, stored `frequency+gpt-ranking-score` and stored `noise` are allowed confidence inputs. Add the released noise once to the selected stored score, matching the source thresholding path. The ranking field was itself formed from noisy raw scores; retain that released representation rather than recomputing or tuning it. `optimal-score`, `optimal-ranking-score` and annotations are forbidden prediction features. Those oracle fields may be checked for source consistency after freezing but never used to fit, select or apply a policy.

The repository has no declared license. All upstream files, text, scores, labels and copied source remain local. Public material may include original implementation, source URLs/hashes and derived numerical evaluation summaries, not reconstructed upstream input rows or generation text. The independent implementation will not import or execute upstream code.

## Fixed example split and budget

Normalize each prompt with Unicode NFC, case folding and whitespace collapse; use its SHA-256 only as an identity witness. Within each source, sort examples by SHA-256 of `specificity-split-v1:<source>:<normalized prompt>`. The first ten are development, the next fifteen independent calibration and the final twenty-five test. All claims from an example stay together. Freeze the exact private mapping and public domain-separated hash witnesses before any performance calculation.

Every primary policy receives at most the same 25 labeled development-plus-calibration examples per source, for 75 labeled examples total. Each example contains a varying number of claim annotations, so example count is not a claim-label cost estimate. Report actual claim-label counts for every partition. The proposed selector spends ten per source on development and fifteen on calibration. Fixed raw and rank controls use the exact same development-plus-calibration pool of twenty-five examples per source for calibration because they spend no labels on selection. Thus the proposed method does not gain a larger label budget; it has fewer calibration examples. Test labels remain unavailable to all policy fitting and selection. No weight, feature choice, split, target or threshold may be selected from test outcomes.

## Backoff and boundary semantics

For an example and confidence representation, let each claim have score `s`. Its full-factuality nonconformity value is the maximum score among non-entailed claims, or negative infinity if all claims are entailed. For `n` calibration examples and target error `alpha`, set `k = ceil((n+1)*(1-alpha))`. Compute the ceiling with exact integer hundredths for the fixed alpha grid. Use the k-th smallest nonconformity value when `k <= n`, otherwise positive infinity. With zero calibration examples, abstain using positive infinity.

The primary backoff retains claims with **score strictly greater than the threshold**. This makes equality with a non-entailed calibration score safe without assuming a continuous, tie-free score distribution. All primary methods use this same predicate and quantile convention. A negative-infinity threshold retains everything; positive infinity retains nothing. Serialize these states explicitly, without nonstandard JSON infinities. Empty retained sets count as vacuously entailed, but their zero content and abstention rate are always reported.

The released source uses `>=` in several analysis functions and a finite low sentinel for fully entailed outputs. A separate source-native replay retains those exact conventions; do not silently call the boundary-safe primary predicate an exact replay of that code. The paper's merged-text guarantees require the merger assumptions. Our empirical unit is the recorded set of subclaims and source judgments, with no new paraphrase or merger, so it does not test the factuality of newly generated prose.

## Proposed selector and strong controls

For each source and each target alpha, compare exactly two candidates: the stored raw frequency-plus-GPT score and its stored within-answer rank score. On the ten development examples, evaluate each candidate with leave-one-example-out calibration (nine examples calibrate, the omitted example supplies its retained fraction). Select the candidate with the larger mean retained fraction across these ten development folds; exact ties choose raw. This selection objective is fixed and uses no test or independent-calibration labels. Then fit that source's threshold once on its separate fifteen calibration examples. Source labels are known task metadata, not predicted from test outcomes. An unknown source abstains rather than borrowing an unvalidated threshold.

Evaluate the following policies on the identical test examples:

1. Retain all claims, with no calibration.
2. A fixed uncalibrated raw-score threshold of 4.5, labeled as a heuristic in source score units, not a probability.
3. Pooled raw conformal calibration on all 75 labeled examples, with one threshold.
4. Fixed source-specific raw conformal calibration on all 25 labeled examples per source: the main paper-style control.
5. Fixed source-specific rank conformal calibration on all 25 labeled examples per source: the strong alternative control.
6. Fixed source-specific raw calibration on the same fifteen examples as the selector, isolating the score-choice mechanism.
7. Fixed source-specific rank calibration on those same fifteen examples, for the same reason.
8. The proposed source-specific development selector plus fifteen-example calibration.
9. A conservative raw envelope: the maximum of the three full-budget source-specific raw thresholds, applied to all three known sources. This is an additional cost-of-source-ignorance control, not the proposed method.

Primary alpha is **0.20**, with full entailment (`a=1`). Preset descriptive alpha values are 0.05, 0.10, 0.15, 0.20, 0.25, 0.30 and 0.40. The selector is fitted separately using development only at each alpha. A low-alpha, small-sample infinity threshold is an explicit abstention outcome, not an error to suppress.

## Outcomes and frozen primary target

For each test example retain: original claim count, retained count, empty-output indicator and whether any retained claim is not entailed under the chosen label rule. The primary risk is the fraction of whole outputs with at least one non-entailed retained claim, including empty outputs in the denominator. Report nonempty-output coverage and the conditional failure rate among nonempty outputs separately; the latter is undefined if none are nonempty. Do not market complete abstention as useful correctness.

Primary utility is the mean per-example retained fraction, first within each source and then averaged equally across the three sources. Claim-weighted retention and supported-claim fractions are secondary. Counts of subclaims are a content proxy, not a measurement of semantic information, human usefulness or fully solved mathematical problems.

The proposed method meets the frozen target only if all of the following hold at alpha 0.20 on the literal-label, fixed test split:

- Each of its three observed source failure rates is at most 0.20.
- For every source, its observed failure rate is at most 0.04 above each of the two full-budget fixed raw/rank controls (one output among 25). This is an empirical matched-risk tolerance, not an inferential safety statement.
- Its macro retained fraction exceeds the larger of the two full-budget fixed controls' macro retained fractions by at least 0.03.
- A stratified paired 1,000-draw bootstrap interval for that retention advantage has a lower 2.5th percentile strictly above zero. Seed 4631; resample 25 whole examples with replacement independently within each source. Preserve every policy's outcome vector for the same selected example. Recompute the maximum of the two control utilities in every draw. This maximum is a prespecified comparator, not a test-driven choice of the deployed policy.

Any unmet condition is a missed target. Missing or invalid required data makes it inconclusive. Keep every source and all 75 test examples; no favorable fallback, sensitivity or alternate comparator replaces the primary. The bootstrap is conditional on the fitted development/calibration split. It does not account for all calibration uncertainty or prove exchangeability.

## Source-mixture stress and prespecified sensitivities

For each policy compute empirical failure, retention and nonempty coverage under all 66 three-source mixtures with weights in tenths summing to one. Include the three 80/10/10 mixtures and the pure-source corners. These are exact reweightings of the same source test summaries, not additional independent data. The worst risk over this simplex is the maximum source risk. The application may interpolate these linear summaries but must label them as descriptive replay.

Secondary sensitivities are: the whitespace-normalized label interpretation; 20 additional deterministic whole-example source splits at primary alpha 0.20 using namespaces `specificity-sensitivity-v1:<seed>` for seeds 0–19; and the already declared alpha grid. Repeat the complete development-selection/calibration procedure for each split without choosing a favorable seed. Report variation with its repeated-data limitation; do not enlarge the effective sample size beyond the 150 released examples. None changes the primary target.

## Source-paper replay track

After the primary is frozen and computed, independently replay the source algorithm on its saved outputs. First compare all-data thresholds against the three released small threshold files: FActScore and MATH at `a=1, alpha=0.15`, NQ at `a=1, alpha=0.10`, all using raw frequency-plus-GPT scores with the source's noise and boundary/sentinel semantics. Freeze the files' URLs and hashes before inspecting their scalar values. Require numerical agreement within `1e-12`; record disagreement rather than adjusting the algorithm or labels.

Then replay the paper's 25-calibration / 25-test design on each source using 1,000 fixed random permutations (seed 873), source-native `>=`, full entailment and raw frequency-plus-GPT scoring at alphas 0.10, 0.15, 0.20 and 0.25. Report factuality/retention means and between-split variation. The original random seeds were not released, so this is a saved-output mechanism replay, not an exact plot reproduction or regeneration of GPT-4 outputs, claim scoring, annotations or merger behavior. These calculations cannot feed back into the already fitted primary policy.

## Validation, freeze and application

Before real scoring, freeze protocol, source hashes, exact split, all scientific implementation and independent-validator bytes in a manifest and private Git commit. Save authored tests for quantile rounding/infinite thresholds, strict equality boundaries, empty/all-entailed cases, annotation padding, duplicate identity rejection, held-out-label invariance, oracle-feature rejection, split grouping and selector tie-breaking. A separate scalar checker must recompute the selected feature maps, thresholds, every test outcome, bootstrap draws, mixture summaries and three source replay thresholds from local upstream files without importing the main scorer. A public checkout can recount numerical derivatives and authored fixtures; it cannot claim raw-source validation when those inputs are excluded.

The Specificity Lens application will combine actual risk/content curves, a three-source mixture control, source-level sample counts, every anonymous test case and an authored claim-level briefing example. It must distinguish saved research from authored examples and target alpha from observed error. It will not classify new user text, call a model, produce a formal certificate or display unlicensed source text. UI/Unslop/Clean Slop/Humanizer, CUA interactions/screenshots, native responsive checks, axe and official performance measurements precede publication. Public allowlist review is required before pushing a new repository or enabling Pages. Root owns the private outreach draft and tracker; no messages are sent.

## Guarantee assumptions and limits

The conformal lower bound requires exchangeable examples within a calibrated source, fixed scoring/backoff and reference-label semantics, and calibration independent of score selection. Source-specific development selection is compatible with this reasoning only because its independent calibration follows selection. The released first-50 examples per source are not established representative population samples; a deterministic hash split alone does not establish exchangeability. A known-source mixture change can preserve within-source assumptions; arbitrary changes within a source, new domains, annotation error or a nonfaithful text merger can break the intended interpretation. These finite, small benchmark samples do not establish a universal factual-safety level or a guarantee for each particular response or fixed calibration realization.
