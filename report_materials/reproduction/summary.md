# Reproduction record

Status: **All six computational stages executed; Stage 6 replays saved judgments.**

- Source commit: `65a9666da0a6ce9c1ade30234337b93ca7f19b40`.
- Working branch: `snigdha-nov-28-work`. During the recorded reproduction run, no commits or pushes were made; master was preserved. Later publication of report materials is recorded in branch history.
- `origin/master` was fetched with temporary `snig678` authentication and had no new commits since the earlier audit. Default `spalamari08` authentication and global Git settings were unchanged.
- Dataset: course archive `inta6450-emails.zip`, 392,280,489 bytes, 251,734 JSON files, 251,734 unique message IDs. All files passed structure checks.
- Archive SHA-256: `3f30e6d97b9d8dcee14d04044bb99d0818c3dafc0a645c30fe4b034999d4b611`.
- Course source, supplied by the user/team: https://gatech.instructure.com/courses/542454/pages/data-access; download URL: https://s3.amazonaws.com/inta.gatech/inta6450-emails.zip. No Canvas access was attempted.
- Extraction: exact archive members written to `../enron_emails/dataset`. One canonical extraction is linked into the isolated run; no duplicate corpus was created.
- Platform: macOS 14.3, x86_64, Intel(R) Core(TM) i9-9880H CPU @ 2.30GHz, 16 GiB RAM; Python 3.11.14.
- Original modules ran from `report_materials/reproduction/local/run/project`. Original committed labels were copied, then original queue/report writes occurred only in the ignored copy.
- Model revision and file hashes: `model.json`. Environment versions: `environment.json` and `environment-freeze.txt`.

## Tests

| command | tests | passed | failed | errors | skipped | seconds | exit_code | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| .venv-py311/bin/python -m pytest -q tests --junitxml=report_materials/reproduction/test_results.xml | 35 | 35 | 0 | 0 | 0 | 5.04096496000011 | 0 | Reproduced during this run |

## Stage execution

| stage | command | seconds | exit_code | input_count | output_count | status | log |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 3.3607461630003854 | 1 | unavailable | unavailable | Failed attempt | report_materials/reproduction/logs/s1.log |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 256.73835017500005 | 0 | 251734 | 242552 | Completed | report_materials/reproduction/logs/s1.log |
| s2 | .venv-py311/bin/python -u -m src.s2_scope | 1.2115107240001635 | 0 | 242552 | 89580 | Completed | report_materials/reproduction/logs/s2.log |
| s3 | .venv-py311/bin/python -u -m src.s3_score | 2596.519030997 | 0 | 89580 | 89580 | Completed | report_materials/reproduction/logs/s3.log |
| s4 | .venv-py311/bin/python -u -m src.s4_lookalike | 6.634861455000646 | 0 | 89580 | 85589 | Completed | report_materials/reproduction/logs/s4.log |
| s5 | .venv-py311/bin/python -u -m src.s5_rank | 1.9727942970002914 | 0 | 85589 | 50 | Completed | report_materials/reproduction/logs/s5.log |
| s6 | .venv-py311/bin/python -u -m src.s6_review | 2.2811383139996906 | 0 | 50 | 5 | Completed | report_materials/reproduction/logs/s6.log |

Times are observed subprocess wall times, not repeated benchmark estimates. Failed attempts are retained. Environment installation, extraction, and model download are not counted as pipeline stages.

The command column displays the interpreter relative to the repository root. The wrapper resolves it to an absolute executable and runs each module with working directory `report_materials/reproduction/local/run/project`, `HF_HOME` pointing to the repository's `data/model_cache`, and `HF_HUB_OFFLINE=1`. The corresponding commands to launch from the repository root are `.venv-py311/bin/python report_materials/scripts/run_stage.py s1` through `s6`; the wrapper preserves completed runs and refuses a second successful-stage invocation.

| stage | source | purpose | new_tables | artifacts_in_isolated_project | note |
| --- | --- | --- | --- | --- | --- |
| s1 | src/s1_prepare.py | Stage 1. Load the JSON dump, clean it, and dedupe by body hash into DuckDB. | emails | data/stats.json; reports/funnel.md | Statistics/funnel are updated cumulatively; temporary ingestion Parquet is deleted |
| s2 | src/s2_scope.py | Stage 2. Keep the date window and the west-desk neighborhood. | people, scope, seed_address, seed_mailbox | data/stats.json; reports/funnel.md; reports/stage2.md | Original source behavior; see configuration_parameters.csv and execution log |
| s3 | src/s3_score.py | Stage 3. Lexicon, semantic contrast, and the classifier when labels exist. | scored | data/stats.json; reports/funnel.md; reports/classifier.md; reports/lexicon_counts.md; data/semantic.parquet; labels/to_label.csv; labels/uncertain.csv | Original source behavior; see configuration_parameters.csv and execution log |
| s4 | src/s4_lookalike.py | Stage 4. Flag look-alikes and drop sign-2 points that lack a fictional cue. | filtered | data/stats.json; reports/funnel.md | Original source behavior; see configuration_parameters.csv and execution log |
| s5 | src/s5_rank.py | Stage 5. Weighted score, one row per thread, top 50. | top_threads | data/stats.json; reports/funnel.md; reports/top50.md | Original source behavior; see configuration_parameters.csv and execution log |
| s6 | src/s6_review.py | Stage 6. Export review sheets, merge two reviewers, Cohen's kappa, pick five. | final_five | data/stats.json; reports/funnel.md; reports/stage6.md; reports/final5.md; labels/review_r1.csv; labels/review_r2.csv | Stage 6 retains filled saved reviewer sheets; all outputs are in the ignored copy |


## Documented versus reproduced

| measurement | documented | actual | comparison | actual_status | documented_source |
| --- | --- | --- | --- | --- | --- |
| Raw emails | 251734 | 251734 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Deduplicated emails | 242552 | 242552 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Date-bounded emails | 240617 | 240617 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Network-scoped emails | 89580 | 89580 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Look-alike exclusions | 3991 | 3991 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Ranking-eligible emails | 85589 | 85589 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Normalized-subject groups | 51963 | 51963 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Top candidates | 50 | 50 | Matches | Reproduced during this run | WORKFLOW.md:127,170 |
| Final selected emails | 5 | 5 | Matches | Replayed aligned saved judgments | WORKFLOW.md:127,170 |
| Completed labels | 219 | 219 | Matches | Derived from committed repository records | WORKFLOW.md:127,170 |
| Positive labels | 20 | 20 | Matches | Derived from committed repository records | WORKFLOW.md:127,170 |
| Negative labels | 199 | 199 | Matches | Derived from committed repository records | WORKFLOW.md:127,170 |
| Classifier precision | 0.692 | 0.769 | Differs; environment/version or original nondeterminism requires investigation | Reproduced during this run | WORKFLOW.md:127,170 |
| Classifier recall | 0.45 | 0.5 | Differs; environment/version or original nondeterminism requires investigation | Reproduced during this run | WORKFLOW.md:127,170 |
| Classifier F1 | 0.545 | 0.606 | Differs; environment/version or original nondeterminism requires investigation | Reproduced during this run | WORKFLOW.md:127,170 |

Comparison targets are extracted from the old workflow documentation. Actual values come from the new run or explicitly labeled saved annotation records; they were not hardcoded into plots.

| measurement | count | source |
| --- | --- | --- |
| Saved queue rows found in current scored table | 220 | Saved labels.csv joined to reproduced scored |
| Lexical values matching saved three-decimal precision | 220 | Tolerance 0.00050001 for saved rounding |
| Semantic values matching saved three-decimal precision | 220 | Tolerance 0.00050001 for saved rounding |

All saved lexical and semantic values match at their recorded precision. This does not explain the differing classifier metrics: historical dependency versions and fold predictions are unavailable, so an exact cause cannot be established. No parameters were tuned to obtain agreement.

## Review provenance

Saved sheets have 50 records each, are byte-identical, and contain 6 all-yes candidates. Their implied selection spans 4 sender addresses and 5 primary lexical categories. Those statements describe saved judgments, not independent human reviews.

All candidate IDs match: **True**. Exact rank list matches: **False**. All qualifying ranks match: **True**. Selection replay is supported: **True**. 16 rejected-row ranks changed; the original selector considers only qualifying rows, so these changes do not alter its result. Full comparison: `review_alignment.json` and `../tables/review_alignment.csv`.

| criterion | paired_records | reviewer1_yes | reviewer1_no | disagreements | kappa | status | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scheme | 50 | 31 | 19 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |
| people | 50 | 42 | 8 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |
| time | 50 | 50 | 0 | 0 | unavailable | Derived from committed repository records | Undefined: no variation |
| conduct | 50 | 6 | 44 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |

## Evidence provenance

All five messages implied by the saved records were found in the actual course JSON archive. `../tables/evidence_provenance.csv` records original paths, IDs, headers, recipients, source hashes and current top-50 scores where available. Complete, unchanged JSON messages and bodies, plus related normalized-subject messages, are under ignored `local/evidence/`.

The original messages substantiate their actual subjects and senders; this does not independently validate the saved scheme/conduct decisions. Exact subject checks for the paper's five descriptions are in `../tables/paper_email_subject_checks.csv`.

## Regeneration

From the repository root, use the commands in `../README.md`. Each figure's own command, data sources and factual caption appear in `../figures/README.md`. Code-image commands and source line ranges appear in `../code_snippets/README.md`.

## Remaining work

Confirm human-review independence and evidence interpretations with the team; reproducing saved decisions does not resolve those questions.

Read `issues.md`, `errors_and_adjustments.md`, and `transfer_summary.md` for methodological qualifications. Large/private local artifacts are ignored; review all proposed small report files before approving a commit or push.
