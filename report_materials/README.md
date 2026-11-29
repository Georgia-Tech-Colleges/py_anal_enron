# Enron reproduction and report materials

Supporting materials for Snigdha's Section 3, Section 6, and Appendix A work. Original pipeline source, configurations, training labels, reviewer files, and requirements remain unchanged. Nothing in this directory is a final academic report.

| Directory | Contents |
| --- | --- |
| `figures/` | Programmatically rendered PNG (300 DPI), PDF, and SVG figures; generated caption/source manifest. |
| `code_snippets/` | Exact original source excerpts, syntax-highlighted PNGs, line numbers, commit and content hashes. |
| `tables/` | CSV and Markdown tables generated from execution artifacts, database queries, or explicitly identified saved records. |
| `scripts/` | Readable Python programs for preparation, execution, extraction, validation, and rendering. |
| `reproduction/` | Dataset/environment manifests, dependency lock snapshot, tests, timings, logs, and technical summaries. |
| `reproduction/local/` | **Ignored:** isolated pipeline copy, database, generated email previews, source index, and complete original evidence messages. |

Start with `reproduction/summary.md`, `reproduction/transfer_summary.md`, and `reproduction/issues.md` after generation. See `figures/README.md` for factual captions and `code_snippets/README.md` for original code locations.

`reproduction/runtime_summary.md` distinguishes successful stage runtimes, timestamp spans, tests, failures, and unavailable setup/report-generation timings. Regenerate that accounting from existing logs with `.venv-py311/bin/python report_materials/scripts/summarize_runtime.py`; this command does not rerun experiments.

Published logs/test XML redact personal home paths and machine names. `reproduction/publication_sanitization.json` records those changes; unsanitized backups remain in the ignored local directory.

## Environment

The original Torch requirement does not provide an Intel macOS wheel. The separate compatibility requirements use Python 3.11 and supported Intel builds. This is an environment adjustment, not an exact reconstruction of Abraham's undocumented historical environment. `environment-freeze.txt` records the actual resolved versions; the setup script prefers that lock snapshot on subsequent invocations.

```bash
python3.11 -m venv .venv-py311
.venv-py311/bin/python report_materials/scripts/setup_environment.py
.venv-py311/bin/python report_materials/scripts/download_model.py
.venv-py311/bin/python report_materials/scripts/run_tests.py
```

## Dataset and isolated execution

Place the original course archive at `~/Downloads/inta6450-emails.zip`. The preparation script extracts it to the sibling directory configured by `config/scope.yaml`; that destination may require filesystem permission. Do not substitute another Enron release.

```bash
.venv-py311/bin/python report_materials/scripts/prepare_dataset.py
.venv-py311/bin/python report_materials/scripts/prepare_run.py
.venv-py311/bin/python report_materials/scripts/run_stage.py s1
.venv-py311/bin/python report_materials/scripts/run_stage.py s2
.venv-py311/bin/python report_materials/scripts/run_stage.py s3
.venv-py311/bin/python report_materials/scripts/run_stage.py s4
.venv-py311/bin/python report_materials/scripts/run_stage.py s5
.venv-py311/bin/python report_materials/scripts/run_stage.py s6
```

`prepare_run.py` creates a fresh isolated copy once and refuses to overwrite an existing run. `run_stage.py` logs exact original module invocations and refuses to repeat a successful stage. Before Stage 6 it checks all candidate IDs, subject/sender/hit metadata, and qualifying ranks. This run has 16 changed ranks among rejected records, but identical membership and unchanged ranks for every qualifying record, so the original selection is invariant. Both old and new ranks are reported; no reviewer files or decisions are adjusted. Replaying saved judgments is not a new human review.

## Regenerate report materials from the preserved run

```bash
.venv-py311/bin/python report_materials/scripts/collect_results.py
.venv-py311/bin/python report_materials/scripts/static_figures.py
.venv-py311/bin/python report_materials/scripts/result_figures.py
.venv-py311/bin/python report_materials/scripts/render_code.py
.venv-py311/bin/python report_materials/scripts/write_documentation.py
.venv-py311/bin/python report_materials/scripts/validate_materials.py
```

The first command requires completed Stages 1–5 and a review alignment check. Static diagrams and code images do not require the dataset. Regenerating figures/tables does not rerun the pipeline or fabricate missing final-selection results.

Optional repeatability check: `.venv-py311/bin/python report_materials/scripts/verify_regeneration.py` reruns the renderers and compares SHA-256 checksums of all PNG/PDF/SVG outputs, saving `reproduction/figure_regeneration.json`.

## Provenance and AI assistance

Original implementation: the source commit recorded in `reproduction/run_manifest.json`, authored by Abraham Kim. New reproduction scripts and technical documentation were prepared with OpenAI Codex coding assistance under Snigdha's direction. Figures use Matplotlib/NetworkX; code images use Pygments/Pillow. No generative image model was used. Existing human labels are replayed or analyzed as saved records; no new evidence labels or independent-review claims were manufactured.

Raw emails, the source index, model cache, database, virtual environment, and copied pipeline reports are ignored. Review generated materials before any commit or push.
