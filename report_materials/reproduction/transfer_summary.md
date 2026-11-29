# Transferable technical facts for report organization

This is a technical evidence record, not final report prose. Source commit `65a9666da0a6ce9c1ade30234337b93ca7f19b40`; branch `snigdha-nov-28-work`. All six computational stages executed; Stage 6 replays saved judgments.

Dataset source identified by the team: https://gatech.instructure.com/courses/542454/pages/data-access; downloadable course archive https://s3.amazonaws.com/inta.gatech/inta6450-emails.zip. The pre-existing local archive contains 251,734 JSON files, is 392,280,489 bytes, and has SHA-256 `3f30e6d97b9d8dcee14d04044bb99d0818c3dafc0a645c30fe4b034999d4b611`. It was extracted unchanged to `../enron_emails/dataset`; Canvas and the hosted Elasticsearch service were not accessed.

Reproduction environment: Python 3.11.14, macOS 14.3, x86_64, Intel(R) Core(TM) i9-9880H CPU @ 2.30GHz, 16 GiB RAM. Key versions: DuckDB 2.0.1, PyArrow 15.0.2, NumPy 1.26.4, Torch 2.2.2, Sentence Transformers 3.4.1, Transformers 4.48.3, scikit-learn 1.9.1. Intel compatibility pins are separate from the unchanged original requirements; the historical environment is unknown.

## Implemented architecture

Python orchestrates a local DuckDB database. PyArrow handles temporary Parquet and Arrow transfer. Stage 2 uses NetworkX; Stage 3 uses regex/RapidFuzz, all-MiniLM-L6-v2, and TF-IDF/logistic regression. YAML controls scope, lexicons, reference descriptions, exclusion rules, ranking weights and review selection. There is no Elasticsearch, Neo4j, sentiment classifier or LLM classifier in the implementation.

1. `s1_prepare.py` reads flat JSON files. It normalizes mailbox/address fields, separates authored text heuristically, parses dates, and hashes normalized full bodies. Bodies shorter than 80 normalized characters remain distinct by ID. The earliest dated body copy wins. Temporary Parquet batches are loaded into `emails` and then removed.
2. `s2_scope.py` infers owner addresses from Sent folders or a participant fallback; it uses a ten-message undirected edge threshold to expansion seeds. Mailboxes with expansion disabled still qualify directly. Scope accepts messages held in enabled mailboxes or involving any seed/admitted neighbor, within the configured period. The graph uses all plausible dates, not only the investigation window.
3. `s3_score.py` calculates lexical points, semantic contrast, and classifier probabilities for all scoped messages. TF-IDF/logistic regression is here, not in Stage 5. Lexical quote weight is 0.35 and fuzzy threshold is 92. MiniLM inputs are authored text, falling back to the full body below 40 characters, then truncated to 1,500 characters. Normalized vector dot products give maximum scheme similarity minus maximum routine similarity, floored at zero. The cache stores scalar margins, not embedding vectors.
4. `s4_lookalike.py` flags sender/subject/authored-body look-alikes. Flagged records remain in `filtered` but are not rank-eligible. Sign 2 lexical points require a fictional cue; zeroing those points alone does not exclude a message.
5. `s5_rank.py` combines retained lexical points, semantic margins, classifier probabilities and three bonuses. Re/Fw/Fwd prefixes are stripped and subjects normalized. Each group keeps its maximum-scoring message; the first 50 group representatives become `top_threads`.
6. `s6_review.py` exports/retains review sheets, merges four Boolean criteria, reports per-criterion kappa and greedily selects up to five. Primary scheme is the first lexical hit. A two-per-scheme cap is enforced; minimum-three-senders is only a warning. The original merge trusts CSV metadata without current ranking validation. The new reproduction wrapper checks alignment before invoking it.

## Counts and evaluation

| step | count | unit | source | status |
| --- | --- | --- | --- | --- |
| Raw corpus | 251734 | JSON email files | dataset.json; extracted directory | Reproduced during this run |
| Deduplicated | 242552 | emails | DuckDB emails | Reproduced during this run |
| Date window | 240617 | emails | Date predicate on emails; verified against stats | Reproduced during this run |
| Network scope | 89580 | emails | DuckDB scope | Reproduced during this run |
| Ranking eligible | 85589 | emails | filtered.rank_eligible (flagged rows remain stored) | Reproduced during this run |
| Subject groups | 51963 | normalized-subject groups | Original thread_key on eligible messages; verified against stats | Reproduced during this run |
| Top candidates | 50 | group representatives | DuckDB top_threads | Reproduced during this run |
| Checklist qualified | 6 | reviewed representatives | Aligned committed judgments replayed by Stage 6 | Replayed saved judgments |
| Final selection | 5 | selected email references | DuckDB final_five; saved human judgments | Replayed saved judgments |

| metric | value | source | status | evaluation |
| --- | --- | --- | --- | --- |
| precision | 0.769 | Isolated run reports/classifier.md | Reproduced during this run | Original CV on query-selected labels; TF-IDF fitted before folds; not independent held-out performance |
| recall | 0.5 | Isolated run reports/classifier.md | Reproduced during this run | Original CV on query-selected labels; TF-IDF fitted before folds; not independent held-out performance |
| f1 | 0.606 | Isolated run reports/classifier.md | Reproduced during this run | Original CV on query-selected labels; TF-IDF fitted before folds; not independent held-out performance |
| training_labels | 219 | Isolated run reports/classifier.md | Reproduced during this run | Original CV procedure; no independent held-out test |
| folds | 5 | Isolated run reports/classifier.md | Reproduced during this run | Original CV procedure; no independent held-out test |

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

| measurement | count | source |
| --- | --- | --- |
| Saved queue rows found in current scored table | 220 | Saved labels.csv joined to reproduced scored |
| Lexical values matching saved three-decimal precision | 220 | Tolerance 0.00050001 for saved rounding |
| Semantic values matching saved three-decimal precision | 220 | Tolerance 0.00050001 for saved rounding |

All saved lexical and semantic values match at their recorded precision, while classifier metrics differ. The historical environment and fold predictions are unavailable; the cause of that drift has not been established. No parameters were changed to improve or match the values.

The classifier uses at most 20,000 unigram/bigram TF-IDF features and class-balanced logistic regression, max_iter=400. Cross-validation is the original procedure on query-selected labels, not an independently held-out test. Vocabulary/IDF are fitted before folds. The default split has 9 repeated normalized-subject groups crossing folds in this run. The training file has 219 completed labels, 20 positive and 199 negative; the benchmark remains unlabeled. All positive labels are from the lexical sample. 8 training positives fail saved conduct review, so annotation meanings require clarification.

## Execution and verification

| command | tests | passed | failed | errors | skipped | seconds | exit_code | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| .venv-py311/bin/python -m pytest -q tests --junitxml=report_materials/reproduction/test_results.xml | 35 | 35 | 0 | 0 | 0 | 5.04096496000011 | 0 | Reproduced during this run |

| stage | command | seconds | exit_code | input_count | output_count | status | log |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 3.3607461630003854 | 1 | unavailable | unavailable | Failed attempt | report_materials/reproduction/logs/s1.log |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 256.73835017500005 | 0 | 251734 | 242552 | Completed | report_materials/reproduction/logs/s1.log |
| s2 | .venv-py311/bin/python -u -m src.s2_scope | 1.2115107240001635 | 0 | 242552 | 89580 | Completed | report_materials/reproduction/logs/s2.log |
| s3 | .venv-py311/bin/python -u -m src.s3_score | 2596.519030997 | 0 | 89580 | 89580 | Completed | report_materials/reproduction/logs/s3.log |
| s4 | .venv-py311/bin/python -u -m src.s4_lookalike | 6.634861455000646 | 0 | 89580 | 85589 | Completed | report_materials/reproduction/logs/s4.log |
| s5 | .venv-py311/bin/python -u -m src.s5_rank | 1.9727942970002914 | 0 | 85589 | 50 | Completed | report_materials/reproduction/logs/s5.log |
| s6 | .venv-py311/bin/python -u -m src.s6_review | 2.2811383139996906 | 0 | 50 | 5 | Completed | report_materials/reproduction/logs/s6.log |

Module interpreter paths in the table are relative to the repository root; the wrapper resolves an absolute interpreter before using the isolated working directory. Stage times exclude setup, dataset extraction and model download. Exact source/output mappings are in `../tables/stage_artifacts.md`.

## Exact score

The current unchanged YAML gives 0.50*min(max(retained_lexical,0),8)/8 + 0.30*semantic + 0.20*classifier + 0.05*concealment + 0.05*seed + 0.05*year_2000_or_2001. Concealment requires positive retained lexical points. The generated candidate table verifies component sums against all stored top-50 composite scores. This composite is not a calibrated probability of wrongdoing.

## Original evidence and interpretation cautions

| saved_pick | subject | sender | original_date_header | saved_review_rank | current_top50_rank | current_composite_score | saved_primary_scheme |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | NEW DEAL! EXPORT AT SILVERPEAK!!!! | geir.solberg@enron.com | Thu, 15 Mar 2001 09:14:00 -0800 (PST) | 1 | 1 | 0.6054684223059119 | ricochet |
| 2 | Potential need for press release | mary.hain@enron.com | Tue, 1 Feb 2000 01:40:00 -0800 (PST) | 2 | 2 | 0.600898739794765 | schedule_mismatch |
| 3 | Congestion/Enpower to CAPS variance | bill.williams@enron.com | Mon, 13 Aug 2001 11:59:02 -0700 (PDT) | 4 | 4 | 0.5208231418696679 | load_shift |
| 4 | New Fatboy Sheet | geir.solberg@enron.com | Mon, 11 Dec 2000 18:18:00 -0800 (PST) | 5 | 5 | 0.5060661989574888 | fat_boy |
| 5 | Cal PX | christian.yoder@enron.com | Tue, 29 Jun 1999 08:33:00 -0700 (PDT) | 6 | 6 | 0.5002727951798741 | wheel_out |

| saved_pick | message_id | source_json | source_sha256 |
| --- | --- | --- | --- |
| 1 | 5317362.1075840670530.JavaMail.evans@thyme | dataset/078dd3fe972c3e600ecaf16c1f3b441e.json | 1d0433ed446ce02d7aa36c0d5225fafcf428675794a84f87cb9a8c49dda37a5f |
| 2 | 31464451.1075860568931.JavaMail.evans@thyme | dataset/bc6af5ce4da68b29e39f64177cb55b9f.json | 1c3b731376f3709e24c387daa3221462d5d473cbea27dafab16705c0d035ecee |
| 3 | 25935701.1075839999816.JavaMail.evans@thyme | dataset/47509552e6d4973bee6fbac2e4b67f11.json | bc7cba1a8dc2e61f64c3335dc22da4c4433ebff433d5db913d6397a1c50a0f40 |
| 4 | 13427121.1075840728293.JavaMail.evans@thyme | dataset/e496f4ae3085e17861fe959a9583ffb4.json | 137ea47f7f0e19cf6e296a05aa2fa0a432c84350986a11140a735676d21c3ef5 |
| 5 | 11915816.1075859511552.JavaMail.evans@thyme | dataset/e55ad15113ce256dd95295da6ef497df.json | efaacefb19dae209a6b36b09805ec2c325a4bf98558ab2f56e100872aa99aa95 |

These tables identify the selection implied by saved review records. Current ranks/scores are shown separately; they do not turn saved decisions into a new independent review.

- Geir Solberg's `NEW DEAL! EXPORT AT SILVERPEAK!!!!` contains export/return routing through SNOHO and Malin, capacity limits, and a request to conceal a path to avoid competition. Return routing is now verified from the full body; the stated competition motive still needs assessment against the claimed manipulation mechanism.
- Mary Hain's `Potential need for press release` reports a prospective PX accusation and explicitly disputes the PX's legal and factual analysis. It is not an unqualified admission. An attachment is referenced but its contents are not provided as an attachment by this pipeline.
- Bill Williams's `Congestion/Enpower to CAPS variance` describes actual flow, report-only deal entries and a wheel/load-shift variance. A related reply says an old report was used and a rerun balanced; include that context in human interpretation.
- Geir Solberg's `New Fatboy Sheet` is a real spreadsheet-standardization message. Its complete short body does not explicitly describe fictitious load or intentional overstatement. The saved conduct=Y decision needs contextual justification.
- Christian Yoder's `Cal PX` explicitly compares ordinary bargaining with scheduling 3,000 MW at Silver Peak despite 15 MW physical capacity and rationalizes experimentation/deceptive posturing. This operational passage is present in the original body, beyond the earlier CSV preview.

Those are observations about text and provenance, not newly manufactured wrongdoing labels. Full originals remain unchanged in ignored local evidence files. The four unmatched paper descriptions cannot be assumed fabricated; the original subjects/IDs and exact-title search results should be shared with the team.

## Human review and workload

| measurement | value |
| --- | --- |
| Candidate membership identical | True |
| Subject/sender/hit metadata identical | True |
| Exact saved ranks | 34 |
| Changed rejected ranks | 16 |
| All qualified ranks unchanged | True |
| Original selection replay supported | True |

All 50 current candidate IDs and their subject/sender/hit metadata match the saved sheets. 16 rejected-row ranks differ, while all qualifying ranks are unchanged. The original selector uses only qualifying rows, so replaying the unchanged judgments is supported and produces the same final selection. This does not reproduce the entire saved ranking exactly.

| criterion | paired_records | reviewer1_yes | reviewer1_no | disagreements | kappa | status | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scheme | 50 | 31 | 19 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |
| people | 50 | 42 | 8 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |
| time | 50 | 50 | 0 | 0 | unavailable | Derived from committed repository records | Undefined: no variation |
| conduct | 50 | 6 | 44 | 0 | 1.0 | Derived from committed repository records | Identical files do not establish independent review |

Both saved sheets are identical, including notes. Time kappa is undefined because every answer is yes; other per-criterion values appear in the agreement table. Reviewer identity, independence and actual reading procedure still require confirmation. Saved label/review records cover 244 distinct IDs with 25 overlapping IDs. Corpus-to-final reduction is a retention measure; no measured human workload baseline exists.

## Alternatives for Section 6 (proposals, not experiments)

Elasticsearch/Kibana could enhance interactive search and review but adds an index/service and reproducibility configuration. Neo4j could persist relationship exploration; it does not turn communication patterns into evidence of electricity flows. Advanced SNA extends an already implemented ego network through temporal/community/bridge analysis; NetworkX may suffice at this scale. Sentiment is an exploratory feature with weak direct connection to manipulative intent. An LLM could assist criterion-specific triage with source spans and abstention, but would need independent evaluation, fixed model/prompt records and human verification. None of these alternatives has measured results in this repository.

First-priority future repairs are provenance retention, consistent annotation definitions, grouped fold-local preprocessing, full-thread review, versioned reviewer inputs, semantic-cache fingerprints, explicit timezone settings, frozen evaluation items and exclusion audits. They were documented without changing this reproduction's methodology.

## Suggested paper materials

Section 3: architecture, measured funnel, optional network/score breakdown. Appendix A: repository diagram, small schema/configuration table and two or three exact code excerpts. Captions, commands and sources are in `../figures/README.md`; source ranges and hashes are in `../code_snippets/manifest.json`. Environment adjustments and observed timings are reproducibility details, not evidence of a new analytical method.

| excerpt | source | lines | function | commit | image |
| --- | --- | --- | --- | --- | --- |
| 01_normalization_md5 | src/textutil.py | 24-33 | normalize_text / body_hash | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/01_normalization_md5.png |
| 02_email_fields | src/s1_prepare.py | 37-58 | _row | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/02_email_fields.png |
| 03_scope_sql | src/s2_scope.py | 198-219 | main (scope SQL) | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/03_scope_sql.png |
| 04_network_weights_neighbors | src/s2_scope.py | 81-105 | _neighbors | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/04_network_weights_neighbors.png |
| 05_semantic_similarity | src/s3_score.py | 77-92 | _fill_semantic | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/05_semantic_similarity.png |
| 06_tfidf_logistic_cv | src/classify.py | 14-32 | fit_classifier | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/06_tfidf_logistic_cv.png |
| 07_lookalike_rules | src/lookalike.py | 20-32 | lookalike_reason | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/07_lookalike_rules.png |
| 08_composite_score | src/rank.py | 19-36 | lexicon_unit / final_score | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/08_composite_score.png |
| 09_final_selection | src/review_util.py | 76-107 | pick_final | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/09_final_selection.png |
| 10_make_targets | Makefile | 12-38 | stage targets | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/10_make_targets.png |
| 11_scope_parameters | config/scope.yaml | 8-24 | date and threshold settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/11_scope_parameters.png |
| 12_ranking_weights | config/weights.yaml | 4-13 | ranking settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/12_ranking_weights.png |
| 13_review_parameters | config/review.yaml | 11-24 | checklist and selection settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/13_review_parameters.png |


## AI assistance disclosure facts

New supporting scripts and these technical notes were prepared with OpenAI Codex assistance under Snigdha's direction. Original pipeline authorship remains credited to the repository commit. Every figure was rendered programmatically from code/artifacts; no generative image model was used. No human labels or reviewer decisions were invented. Team confirmation is still required for evidentiary interpretations and independent-review claims.
