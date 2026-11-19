# Enron Evidence Pipeline

Six-stage DuckDB + NLP pipeline that narrows 251,734 Enron emails down to five qualified evidence emails showing California electricity market manipulation (1999-01-01 to 2002-05-06), per `Enron Course.pdf`.

See [WORKFLOW.md](WORKFLOW.md) for the full design and stage-by-stage specification.

## Prerequisites

- Python 3 (virtual environment managed via `Makefile`)
- Raw email JSON corpus at `../enron_emails/dataset` (configured in `config/scope.yaml`)

## Quick Start

Run all commands from `enron_pipeline/`:

```bash
cd enron_pipeline

# 1. Create .venv and install dependencies (first time only)
make venv

# 2. Verify unit & regression tests (35 tests, no corpus required)
make test

# 3. Run the full 6-stage pipeline
make all
```

## Common Commands

| Command | Purpose |
|---|---|
| `make test` | Run all 35 pytest unit/regression tests |
| `make s1` | Parse raw JSON files, clean reply bodies, and deduplicate into `emails` |
| `make s2` | Filter by date window and West Power seed/neighbor network into `scope` |
| `make score` | Re-run Stages 3–5 (`s3`, `s4`, `s5`) using cached embeddings in `data/semantic.parquet` |
| `make s6-export` | Export blank reviewer sheets (`labels/review_r1.csv`, `labels/review_r2.csv`) from `top_threads` |
| `make s6` | Merge reviewer sheets, compute Cohen's kappa, and select the final 5 emails |
| `make all` | Run the complete pipeline (`s1` → `s2` → `score` → `s6`) |

## Which Command to Run After Edits

- **Edited `config/scope.yaml` dates or `dedup_min_chars`**: run `make all`
- **Edited `config/scope.yaml` mailboxes, `min_messages`, or `exclude_address_regex`**: run `make s2 && make score`
- **Edited `config/lexicon.yaml`, `config/schemes.yaml`, `config/lookalike.yaml`, `config/weights.yaml`, or `labels/labels.csv`**: run `make score`
- **Edited `labels/review_r1.csv`, `labels/review_r2.csv`, `labels/review_resolved.csv`, or `config/review.yaml`**: run `make s6`

## Key Outputs

- `reports/funnel.md` — Email counts across every stage
- `reports/top50.md` — Top 50 candidate threads for human review
- `reports/stage6.md` — Dual-reviewer overlap and Cohen's kappa
- `reports/final5.md` — Final 5 selected evidence emails (also stored in `final_five` in `data/enron.duckdb`)

