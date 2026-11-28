# Sources and reading coverage

The selected published source is Christopher Mohri and Tatsunori Hashimoto, *Language Models with Conformal Factuality Guarantees*, ICML 2024, PMLR 235:36029–36047. [Publication page](https://proceedings.mlr.press/v235/mohri24a.html) · [Official PDF](https://raw.githubusercontent.com/mlresearch/v235/main/assets/mohri24a/mohri24a.pdf).

The entire 19-page camera-ready PDF was read through EOF: all 1,251 lines of layout extraction, including theory, experimental setup, references, appendices, prompts, example tables and figure captions. This does not mean that every figure was separately visually inspected. SHA-256: `6cfdf3a4037d23d367438bb6dbaaee3adfdef9315e1976fb6005d7dd0911f9a5`, 6,874,665 bytes. The 22-page arXiv v1 was acquired earlier but is not the selected full-reading version.

The Reader converter first returned the literal `PDF: no extractable text` because its available environment lacked PyMuPDF. Layout extraction with pdftotext succeeded. Installing PyMuPDF 1.26.6 in this project's private reading environment enabled the Reader converter to extract 1,953 lines as a second engine. No global skill environment was changed.

## Official artifact

Repository: https://github.com/tatsu-lab/conformal-factual-lm

Pinned revision: `6022b4c90c6580f524f123b0cb97bbb61ab621d1`. The complete tree inventory was checked; it was not truncated. No declared repository license was found. Eighteen selected files, including three held-unread scalar reference thresholds, total 1,222,460 bytes, below a fixed 4 MiB intake cap; raw source files stay local. The following selected code was read completely, never imported or executed:

| Path | Coverage |
| --- | ---: |
| `README.md` | Through EOF |
| `requirements.txt` | Through EOF |
| `src/calibrate_thresh.py` | All 629 lines |
| `src/factscore.py` | All 65 lines |
| `src/nq.py` | All 74 lines |
| `src/math_data.py` | All 79 lines |
| `src/factscore_survey.py` | All 43 lines |
| `src/main.py` | All 30 lines |
| `src/sayless.py` | All 145 lines |

All 1,065 selected Python lines were read. The remaining upstream files and generated images are inventoried but not claimed as full reads. No upstream code or paper text is redistributed or executed.

## Source format before scoring

The three annotation files and three scored-output files have `.jsonl` suffixes but each is one JSON document with a `data` array. Safe JSON parsing is sufficient; line-by-line JSON parsing is not their format. Each source has 50 examples. FActScore has 408 claims, NQ 294 and MATH 293, for 150 examples and 995 claims. There are no empty-claim examples and no duplicated normalized prompts across the selected collections. Annotation/scored files agree exactly in prompt, claim text, annotation and released row order.

The source uses literal annotation membership in `Y` or `S` as entailed. The paper calls these Factual and Subjective; False and Unverifiable do not count as entailed. A MATH annotation is a padded `Y` string. Primary analysis preserves the source's literal membership semantics. Whitespace normalization is a separately declared sensitivity, not a silent correction or a new human judgment.

Scored files also contain `optimal` features derived directly from labels. Those fields are forbidden inputs to policy selection or inference. Primary features are restricted to the released frequency-plus-GPT score, its released within-answer ranking version and the released tie noise. Source-native and boundary-safe threshold semantics are identified separately in the protocol.

The acquisition manifest records source URLs, byte counts, Git blob hashes and SHA-256 values. The format ledger records only source structure and consistency; no factuality, retention or threshold outcomes were computed during intake.

## Contact and provenance boundary

The official Stanford faculty pages identify Tatsunori Hashimoto as Assistant Professor of Computer Science. The personal homepage and official faculty-development contact page publish `thashim@stanford.edu`. Only checked contact/recruiting text is used to determine an outreach route; a public contact address does not establish availability or admissions interest. Application and SOP claims require the owner's separate verified context. No correspondence is sent from this project.

Public publication will contain independently authored implementation, source hashes and derived numerical results. Raw annotations, generations, prompts, subclaims, copied source, papers, contact records and private QA remain local. No GPT generation, new human annotation, model training or paid inference is planned.
