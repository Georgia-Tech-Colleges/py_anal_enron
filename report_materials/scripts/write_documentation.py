import json
from pathlib import Path

from material_utils import MATERIALS, ROOT, write_table


OUTPUT = MATERIALS / "reproduction"


def markdown_table(name):
    return (MATERIALS / "tables" / (name + ".md")).read_text()


def main():
    manifest = json.loads((OUTPUT / "run_manifest.json").read_text())
    environment = json.loads((OUTPUT / "environment.json").read_text())
    dataset = json.loads((OUTPUT / "dataset.json").read_text())
    saved = json.loads((OUTPUT / "saved_records_summary.json").read_text())
    alignment = json.loads((OUTPUT / "review_alignment.json").read_text())
    changed_ranks = sum(not row["matches"] for row in alignment["rows"] if row["review_file"] == "review_r1.csv")
    cross_validation = json.loads((OUTPUT / "cross_validation_checks.json").read_text())
    figures = json.loads((MATERIALS / "figures/manifest.json").read_text())
    snippets = json.loads((MATERIALS / "code_snippets/manifest.json").read_text())
    stages = json.loads((OUTPUT / "stages.json").read_text())
    final_completed = any(row["stage"] == "s6" and row["exit_code"] == 0 for row in stages)
    status = "All six computational stages executed; Stage 6 replays saved judgments." if final_completed else "Stages 1–5 executed; Stage 6 selection was not executed because saved review IDs/ranks are mismatched."
    issues = [
        ("Historical reports", "Partly resolved", "Fresh execution artifacts now exist; uncommitted historical reports are still unavailable."),
        ("Classifier metrics", "Documented values not reproduced", "Current precision/recall/F1 are in documented_vs_reproduced.csv. All saved lexical and semantic feature values match at recorded three-decimal precision; missing historical environment/fold predictions prevent identifying the cause of classifier drift."),
        ("Paper email descriptions", "Confirmed discrepancy", "Original course JSONs locate all five saved selections. Four paper subject descriptions do not match those saved records; exact-title search is recorded separately. Absence does not prove fabrication."),
        ("Identical reviewer files", "Confirmed; independence unverified", f"Byte-identical: {saved['review_files_byte_identical']}. Separate independent human activity requires team confirmation."),
        ("Time kappa", "Confirmed", "All saved time answers are Y; kappa is undefined, not 1.000."),
        ("Training versus conduct", "Confirmed", f"{saved['training_review_conflicts']} training-positive records have conduct=N in saved final review."),
        ("Positive label meaning", "Unresolved", "The repository does not establish whether label 1 means topic relevance or all four wrongdoing criteria."),
        ("TF-IDF leakage", "Confirmed; unchanged", "fit_transform occurs before cross_val_predict in src/classify.py:14-21."),
        ("Related messages across folds", "Confirmed in current split", f"{cross_validation['subject_groups_crossing_folds']} repeated normalized subjects cross default CV folds; see the generated table. Grouping by subject itself remains approximate."),
        ("Empty training text", "Confirmed; unchanged", f"{cross_validation['empty_authored_training_texts']} labeled inputs are empty. Classifier COALESCE does not fall back from an empty authored string to the full body."),
        ("Sender diversity", "Confirmed; unchanged", "min_senders adds a warning after greedy selection; it does not constrain candidate choice."),
        ("Thread reconstruction", "Confirmed; unchanged", "Normalized subjects are group keys; In-Reply-To/References are not used."),
        ("Workload reduction", "Unsupported labor claim", f"Saved completed labels and review records cover {saved['distinct_labeled_or_reviewed_ids']} distinct IDs. Neither wall-clock human time nor a manual-review baseline was recorded."),
        ("Ranking weight optimization", "Unresolved", "Weights are fixed YAML values; no optimization history or evaluation is present."),
        ("Semantic cache", "Confirmed; unchanged", "Cache stores scalar margins indexed by message/text hashes, without model/reference fingerprints. This reproduction started without the score cache and records model revision separately."),
        ("Review alignment", "Selection replay supported" if alignment['selection_replay_supported'] else "Mismatched; final stage gated", f"Candidate membership matches: {alignment['membership_matches']}; metadata matches: {alignment['metadata_matches']}; changed ranks: {changed_ranks}; qualified ranks unchanged: {alignment['qualified_ranks_match']}. Original Stage 6 does not validate alignment."),
        ("Unseeded sampling", "Confirmed; unchanged", "Stage 3 uses ORDER BY random() for new blank labeling queues."),
        ("Original-email provenance", "Enhanced in support materials", "Original pipeline still omits raw paths. Supporting tables join saved/current IDs to original JSON filenames and SHA-256 values; complete bodies remain ignored."),
        ("Timezone", "Recorded; behavior unchanged", "DuckDB used America/Chicago. Date-only TIMESTAMPTZ boundaries depend on session timezone; the original code does not explicitly set UTC."),
    ]
    write_table("reproduction_discrepancies", [{"issue": issue, "status": state, "finding": finding} for issue, state, finding in issues])
    (OUTPUT / "issues.md").write_text("# Reproduction issues and remaining interpretation\n\n" + markdown_table("reproduction_discrepancies") + "\nNo methodological changes were made to the original implementation.\n")
    figure_lines = ["# Generated figures and suggested factual captions", "", "All figures are produced by executable code. PNGs use 300 DPI; PDF and SVG are vector exports.", ""]
    for name, figure in sorted(figures.items()):
        figure_lines += [f"## {name}", "", figure["caption"], "", f"Command: `{figure['command']}`", "",
                         "Files: " + ", ".join(f"`{path}`" for path in figure["files"]), "",
                         "Sources: " + "; ".join(f"`{source}`" for source in figure["sources"]), ""]
    figure_lines += ["## Suggested placement", "", "Section 3: pipeline architecture and quantitative funnel; add the network or score breakdown if space permits. Appendix A: repository diagram and two or three short source excerpts. Saved-label distribution and single-run timings are optional supporting figures. The entire image catalog need not appear in the paper.", ""]
    (MATERIALS / "figures/README.md").write_text("\n".join(figure_lines))
    snippet_rows = [{"excerpt": row["name"], "source": row["source"], "lines": f"{row['first_line']}-{row['last_line']}", "function": row["function"], "commit": row["commit"], "image": row["image"]} for row in snippets]
    write_table("code_excerpt_catalog", snippet_rows)
    (MATERIALS / "code_snippets/README.md").write_text("# Exact source excerpt catalog\n\nThese are contiguous, unmodified source ranges. Line numbers and source commit are printed on each PNG; hashes and plaintext filenames are in manifest.json. No lines inside a selected range are omitted.\n\n" + markdown_table("code_excerpt_catalog") + "\nRegenerate: `.venv-py311/bin/python report_materials/scripts/render_code.py`.\n")
    errors = f"""# Errors and environment adjustments

- The original `torch==2.15.0+cpu` requirement has no matching Intel macOS wheel. The actual pip failure is preserved in `logs/original_torch_requirement.log`. Python 3.11.14 and Torch 2.2.2 were installed in `.venv-py311`, without changing original requirements.
- The initial installed PyArrow 26 required NumPy 2 at import time, conflicting with the Intel Torch environment's NumPy 1.26.4. Stage 1 failed before ingestion. PyArrow was pinned to 15.0.2 in the separate compatibility requirements, then Stage 1 was retried. Both attempts remain in `stages.json` and `logs/s1.log`.
- Initial pytest discovery collected duplicate archived tests from the isolated run directory and produced six collection errors. Archived tests were moved into `.original_tests` and the original `tests/` directory was selected explicitly. A supporting `report_materials/conftest.py` excludes only the new local archive from default discovery, including its large dataset link. Original test code and assertions were unchanged. Initial collection logs/XML are retained separately.
- The first static render emitted a font-cache warning in the restricted environment. Rendering completed; fonts were available and images were inspected. Matplotlib's project-local cache is under ignored `data/`.
- The source pipeline, configuration values, committed labels, and saved review decisions were not edited. The new review-alignment gate is in supporting code only.
- The initial full-rank alignment gate stopped Stage 6 before execution. Examination showed identical membership and metadata, with changed ranks only among rejected rows and unchanged ranks for all six qualifying rows. The supporting check was refined to verify this selection-invariance condition; original reviewer files and selection code were not changed. One supporting-runner import-path error was corrected before the original Stage 6 ran successfully.

The historical dependency versions were not recorded in the original repository. This run documents a compatible environment and does not claim to recreate that historical environment exactly. No parameter was changed to match documented results.
"""
    (OUTPUT / "errors_and_adjustments.md").write_text(errors)
    questions = f"""# Questions for Abraham and the team

1. Who completed each reviewer CSV, when, and independently of whom? Why are all notes and answers identical?
2. What does training label 1 mean: scheme relevance, suspicion, or satisfaction of all four evidence criteria? How should the {saved['training_review_conflicts']} positive/conduct-negative examples be interpreted?
3. Where did the paper's four unmatched email descriptions originate: descriptive titles, an earlier run, another corpus, or placeholders? Please provide original IDs rather than assuming an explanation.
4. What additional context supports conduct=Y for the Fatboy template and the report-variance email? Were complete threads, the balancing-report reply, and Hain's legal denial considered?
5. Does the Silverpeak export/return path establish the claimed price-cap mechanism, or does more market context need to be cited? Its secrecy language explicitly mentions avoiding competition.
6. How were ranking weights selected, and where are optimization or ablation results? Which known items were frozen before tuning?
7. Were additional uncertainty-labeling rounds, 20-per-term audits, or exclusion samples actually completed? Where are their records?
8. Which historical Python, dependency, model revision, cache and timezone settings produced the workflow snapshot? Fresh versions are recorded here but do not identify that old environment.
9. How many original messages and full threads did reviewers actually read, and how much time did review take? The corpus-retention percentage does not measure this work.
10. Will the team confirm the existing judgments and update displayed ranks in any published top-50 table? The current computational replay has identical membership and qualifying ranks, but {changed_ranks} rejected-row ranks differ.

The source code and saved records answer implementation questions; they cannot establish undocumented human activities or intentions.
"""
    (OUTPUT / "questions_for_team.md").write_text(questions)
    summary = f"""# Reproduction record

Status: **{status}**

- Source commit: `{manifest['source_commit']}`.
- Working branch: `{manifest['branch']}`. During the recorded reproduction run, no commits or pushes were made; master was preserved. Later publication of report materials is recorded in branch history.
- `origin/master` was fetched with temporary `snig678` authentication and had no new commits since the earlier audit. Default `spalamari08` authentication and global Git settings were unchanged.
- Dataset: course archive `{dataset['archive']}`, {dataset['archive_bytes']:,} bytes, {dataset['json_files']:,} JSON files, {dataset['unique_message_ids']:,} unique message IDs. All files passed structure checks.
- Archive SHA-256: `{dataset['archive_sha256']}`.
- Course source, supplied by the user/team: {dataset['course_url']}; download URL: {dataset['download_url']}. No Canvas access was attempted.
- Extraction: exact archive members written to `{dataset['dataset_directory']}`. One canonical extraction is linked into the isolated run; no duplicate corpus was created.
- Platform: macOS {environment['macos_version']}, {environment['architecture']}, {environment['hardware']['machdep.cpu.brand_string']}, {int(environment['hardware']['hw.memsize']) // 2**30} GiB RAM; Python {environment['python']}.
- Original modules ran from `{manifest['run_project']}`. Original committed labels were copied, then original queue/report writes occurred only in the ignored copy.
- Model revision and file hashes: `model.json`. Environment versions: `environment.json` and `environment-freeze.txt`.

## Tests

{markdown_table('test_results')}
## Stage execution

{markdown_table('stage_execution')}
Times are observed subprocess wall times, not repeated benchmark estimates. Failed attempts are retained. Environment installation, extraction, and model download are not counted as pipeline stages.

The command column displays the interpreter relative to the repository root. The wrapper resolves it to an absolute executable and runs each module with working directory `report_materials/reproduction/local/run/project`, `HF_HOME` pointing to the repository's `data/model_cache`, and `HF_HUB_OFFLINE=1`. The corresponding commands to launch from the repository root are `.venv-py311/bin/python report_materials/scripts/run_stage.py s1` through `s6`; the wrapper preserves completed runs and refuses a second successful-stage invocation.

{markdown_table('stage_artifacts')}

## Documented versus reproduced

{markdown_table('documented_vs_reproduced')}
Comparison targets are extracted from the old workflow documentation. Actual values come from the new run or explicitly labeled saved annotation records; they were not hardcoded into plots.

{markdown_table('saved_feature_comparison_summary')}
All saved lexical and semantic values match at their recorded precision. This does not explain the differing classifier metrics: historical dependency versions and fold predictions are unavailable, so an exact cause cannot be established. No parameters were tuned to obtain agreement.

## Review provenance

Saved sheets have {saved['review_records_per_file']} records each, are byte-identical, and contain {saved['qualified_saved_records']} all-yes candidates. Their implied selection spans {saved['saved_selection_senders']} sender addresses and {saved['saved_primary_schemes']} primary lexical categories. Those statements describe saved judgments, not independent human reviews.

All candidate IDs match: **{alignment['membership_matches']}**. Exact rank list matches: **{alignment['matches']}**. All qualifying ranks match: **{alignment['qualified_ranks_match']}**. Selection replay is supported: **{alignment['selection_replay_supported']}**. {changed_ranks} rejected-row ranks changed; the original selector considers only qualifying rows, so these changes do not alter its result. Full comparison: `review_alignment.json` and `../tables/review_alignment.csv`.

{markdown_table('reviewer_agreement')}
## Evidence provenance

All five messages implied by the saved records were found in the actual course JSON archive. `../tables/evidence_provenance.csv` records original paths, IDs, headers, recipients, source hashes and current top-50 scores where available. Complete, unchanged JSON messages and bodies, plus related normalized-subject messages, are under ignored `local/evidence/`.

The original messages substantiate their actual subjects and senders; this does not independently validate the saved scheme/conduct decisions. Exact subject checks for the paper's five descriptions are in `../tables/paper_email_subject_checks.csv`.

## Regeneration

From the repository root, use the commands in `../README.md`. Each figure's own command, data sources and factual caption appear in `../figures/README.md`. Code-image commands and source line ranges appear in `../code_snippets/README.md`.

## Remaining work

{'Confirm human-review independence and evidence interpretations with the team; reproducing saved decisions does not resolve those questions.' if final_completed else 'Have the team review the current candidate export and resolve ranking/ID mismatches before final selection. Original saved sheets were not rewritten to simulate agreement.'}

Read `issues.md`, `errors_and_adjustments.md`, and `transfer_summary.md` for methodological qualifications. Large/private local artifacts are ignored; review all proposed small report files before approving a commit or push.
"""
    (OUTPUT / "summary.md").write_text(summary)
    transfer = f"""# Transferable technical facts for report organization

This is a technical evidence record, not final report prose. Source commit `{manifest['source_commit']}`; branch `{manifest['branch']}`. {status}

Dataset source identified by the team: {dataset['course_url']}; downloadable course archive {dataset['download_url']}. The pre-existing local archive contains {dataset['json_files']:,} JSON files, is {dataset['archive_bytes']:,} bytes, and has SHA-256 `{dataset['archive_sha256']}`. It was extracted unchanged to `{dataset['dataset_directory']}`; Canvas and the hosted Elasticsearch service were not accessed.

Reproduction environment: Python {environment['python']}, macOS {environment['macos_version']}, {environment['architecture']}, {environment['hardware']['machdep.cpu.brand_string']}, {int(environment['hardware']['hw.memsize']) // 2**30} GiB RAM. Key versions: DuckDB {environment['packages']['duckdb']}, PyArrow {environment['packages']['pyarrow']}, NumPy {environment['packages']['numpy']}, Torch {environment['packages']['torch']}, Sentence Transformers {environment['packages']['sentence-transformers']}, Transformers {environment['packages']['transformers']}, scikit-learn {environment['packages']['scikit-learn']}. Intel compatibility pins are separate from the unchanged original requirements; the historical environment is unknown.

## Implemented architecture

Python orchestrates a local DuckDB database. PyArrow handles temporary Parquet and Arrow transfer. Stage 2 uses NetworkX; Stage 3 uses regex/RapidFuzz, all-MiniLM-L6-v2, and TF-IDF/logistic regression. YAML controls scope, lexicons, reference descriptions, exclusion rules, ranking weights and review selection. There is no Elasticsearch, Neo4j, sentiment classifier or LLM classifier in the implementation.

1. `s1_prepare.py` reads flat JSON files. It normalizes mailbox/address fields, separates authored text heuristically, parses dates, and hashes normalized full bodies. Bodies shorter than 80 normalized characters remain distinct by ID. The earliest dated body copy wins. Temporary Parquet batches are loaded into `emails` and then removed.
2. `s2_scope.py` infers owner addresses from Sent folders or a participant fallback; it uses a ten-message undirected edge threshold to expansion seeds. Mailboxes with expansion disabled still qualify directly. Scope accepts messages held in enabled mailboxes or involving any seed/admitted neighbor, within the configured period. The graph uses all plausible dates, not only the investigation window.
3. `s3_score.py` calculates lexical points, semantic contrast, and classifier probabilities for all scoped messages. TF-IDF/logistic regression is here, not in Stage 5. Lexical quote weight is 0.35 and fuzzy threshold is 92. MiniLM inputs are authored text, falling back to the full body below 40 characters, then truncated to 1,500 characters. Normalized vector dot products give maximum scheme similarity minus maximum routine similarity, floored at zero. The cache stores scalar margins, not embedding vectors.
4. `s4_lookalike.py` flags sender/subject/authored-body look-alikes. Flagged records remain in `filtered` but are not rank-eligible. Sign 2 lexical points require a fictional cue; zeroing those points alone does not exclude a message.
5. `s5_rank.py` combines retained lexical points, semantic margins, classifier probabilities and three bonuses. Re/Fw/Fwd prefixes are stripped and subjects normalized. Each group keeps its maximum-scoring message; the first 50 group representatives become `top_threads`.
6. `s6_review.py` exports/retains review sheets, merges four Boolean criteria, reports per-criterion kappa and greedily selects up to five. Primary scheme is the first lexical hit. A two-per-scheme cap is enforced; minimum-three-senders is only a warning. The original merge trusts CSV metadata without current ranking validation. The new reproduction wrapper checks alignment before invoking it.

## Counts and evaluation

{markdown_table('pipeline_funnel')}
{markdown_table('classifier_evaluation')}
{markdown_table('documented_vs_reproduced')}
{markdown_table('saved_feature_comparison_summary')}
All saved lexical and semantic values match at their recorded precision, while classifier metrics differ. The historical environment and fold predictions are unavailable; the cause of that drift has not been established. No parameters were changed to improve or match the values.

The classifier uses at most 20,000 unigram/bigram TF-IDF features and class-balanced logistic regression, max_iter=400. Cross-validation is the original procedure on query-selected labels, not an independently held-out test. Vocabulary/IDF are fitted before folds. The default split has {cross_validation['subject_groups_crossing_folds']} repeated normalized-subject groups crossing folds in this run. The training file has {saved['completed_labels']} completed labels, {saved['positive_labels']} positive and {saved['negative_labels']} negative; the benchmark remains unlabeled. All positive labels are from the lexical sample. {saved['training_review_conflicts']} training positives fail saved conduct review, so annotation meanings require clarification.

## Execution and verification

{markdown_table('test_results')}
{markdown_table('stage_execution')}
Module interpreter paths in the table are relative to the repository root; the wrapper resolves an absolute interpreter before using the isolated working directory. Stage times exclude setup, dataset extraction and model download. Exact source/output mappings are in `../tables/stage_artifacts.md`.

## Exact score

The current unchanged YAML gives 0.50*min(max(retained_lexical,0),8)/8 + 0.30*semantic + 0.20*classifier + 0.05*concealment + 0.05*seed + 0.05*year_2000_or_2001. Concealment requires positive retained lexical points. The generated candidate table verifies component sums against all stored top-50 composite scores. This composite is not a calibrated probability of wrongdoing.

## Original evidence and interpretation cautions

{markdown_table('evidence_metadata')}
{markdown_table('evidence_lookup')}
These tables identify the selection implied by saved review records. Current ranks/scores are shown separately; they do not turn saved decisions into a new independent review.

- Geir Solberg's `NEW DEAL! EXPORT AT SILVERPEAK!!!!` contains export/return routing through SNOHO and Malin, capacity limits, and a request to conceal a path to avoid competition. Return routing is now verified from the full body; the stated competition motive still needs assessment against the claimed manipulation mechanism.
- Mary Hain's `Potential need for press release` reports a prospective PX accusation and explicitly disputes the PX's legal and factual analysis. It is not an unqualified admission. An attachment is referenced but its contents are not provided as an attachment by this pipeline.
- Bill Williams's `Congestion/Enpower to CAPS variance` describes actual flow, report-only deal entries and a wheel/load-shift variance. A related reply says an old report was used and a rerun balanced; include that context in human interpretation.
- Geir Solberg's `New Fatboy Sheet` is a real spreadsheet-standardization message. Its complete short body does not explicitly describe fictitious load or intentional overstatement. The saved conduct=Y decision needs contextual justification.
- Christian Yoder's `Cal PX` explicitly compares ordinary bargaining with scheduling 3,000 MW at Silver Peak despite 15 MW physical capacity and rationalizes experimentation/deceptive posturing. This operational passage is present in the original body, beyond the earlier CSV preview.

Those are observations about text and provenance, not newly manufactured wrongdoing labels. Full originals remain unchanged in ignored local evidence files. The four unmatched paper descriptions cannot be assumed fabricated; the original subjects/IDs and exact-title search results should be shared with the team.

## Human review and workload

{markdown_table('review_alignment_summary')}
All {saved['review_records_per_file']} current candidate IDs and their subject/sender/hit metadata match the saved sheets. {changed_ranks} rejected-row ranks differ, while all qualifying ranks are unchanged. The original selector uses only qualifying rows, so replaying the unchanged judgments is supported and produces the same final selection. This does not reproduce the entire saved ranking exactly.

{markdown_table('reviewer_agreement')}
Both saved sheets are identical, including notes. Time kappa is undefined because every answer is yes; other per-criterion values appear in the agreement table. Reviewer identity, independence and actual reading procedure still require confirmation. Saved label/review records cover {saved['distinct_labeled_or_reviewed_ids']} distinct IDs with {saved['label_review_overlap']} overlapping IDs. Corpus-to-final reduction is a retention measure; no measured human workload baseline exists.

## Alternatives for Section 6 (proposals, not experiments)

Elasticsearch/Kibana could enhance interactive search and review but adds an index/service and reproducibility configuration. Neo4j could persist relationship exploration; it does not turn communication patterns into evidence of electricity flows. Advanced SNA extends an already implemented ego network through temporal/community/bridge analysis; NetworkX may suffice at this scale. Sentiment is an exploratory feature with weak direct connection to manipulative intent. An LLM could assist criterion-specific triage with source spans and abstention, but would need independent evaluation, fixed model/prompt records and human verification. None of these alternatives has measured results in this repository.

First-priority future repairs are provenance retention, consistent annotation definitions, grouped fold-local preprocessing, full-thread review, versioned reviewer inputs, semantic-cache fingerprints, explicit timezone settings, frozen evaluation items and exclusion audits. They were documented without changing this reproduction's methodology.

## Suggested paper materials

Section 3: architecture, measured funnel, optional network/score breakdown. Appendix A: repository diagram, small schema/configuration table and two or three exact code excerpts. Captions, commands and sources are in `../figures/README.md`; source ranges and hashes are in `../code_snippets/manifest.json`. Environment adjustments and observed timings are reproducibility details, not evidence of a new analytical method.

{markdown_table('code_excerpt_catalog')}

## AI assistance disclosure facts

New supporting scripts and these technical notes were prepared with OpenAI Codex assistance under Snigdha's direction. Original pipeline authorship remains credited to the repository commit. Every figure was rendered programmatically from code/artifacts; no generative image model was used. No human labels or reviewer decisions were invented. Team confirmation is still required for evidentiary interpretations and independent-review claims.
"""
    (OUTPUT / "transfer_summary.md").write_text(transfer)
    print("Generated technical summaries, figure captions, source catalog, and issue table.")


if __name__ == "__main__":
    main()
