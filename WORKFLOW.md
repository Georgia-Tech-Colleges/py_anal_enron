# Enron evidence funnel

Find five emails that show Enron manipulating the California electricity market, using the operational definition in `Enron Course.pdf` (Chelapurath, 2026). An email counts only when all four are true:

1. **Scheme** — it names or describes Inc-ing load (Fat Boy), Death Star, Load Shift, Get Shorty, Wheel Out, Ricochet, non-firm export, or a counterflow scheduled to collect a congestion payment.
2. **People** — it is sent among West power traders, schedulers, or the legal and regulatory staff who reviewed those trades.
3. **Time** — dated from 1999-01-01 through 2002-05-06.
4. **Conduct** — it shows planning, doing, measuring the profit from, or hiding a scheme. Ordinary arbitrage does not count.

Code narrows the corpus. People review the term hits (`70` emails in scope), the active-learning sample (`219` labels in `labels/labels.csv`), and the top `50` threads.

## What this dump changes

Measured on `enron_emails/dataset` (251,734 JSON files):

- `messageId` is already unique. Stage 1 dedupes on the body, not the id.
- Mailbox names differ only by case (`Dasovich-J` and `DASOVICH-J`). They are merged.
- A few hundred dates are impossible (1980, 2044). They are flagged and dropped.
- Scheme names are almost absent. `Forney Loop` and `Get Shorty` occur 0 times. The 7 `Death Star` hits are a server name and a cafeteria menu. The one real hit is Geir Solberg's "New Fatboy Sheet" (2000-12-11).
- So the known-item test cannot be "search for Forney Loop." The smoke check is the Fatboy email. A hand-built known-item set, fixed before any weight tuning, replaces the name search. See Validation.

## Layout

```
enron_pipeline/
  README.md                quick start and usage guide
  WORKFLOW.md              this file (detailed pipeline specification)
  Makefile                 venv, stage targets, and test runner
  requirements.txt         pinned Python dependencies
  config/scope.yaml        dates, seeds, thresholds, sender exclusions
  config/lexicon.yaml      stage 3 term families and reject/cue patterns
  config/schemes.yaml      stage 3 contrastive reference passages
  config/lookalike.yaml    stage 4 look-alike filter rules
  config/weights.yaml      stage 5 composite weights
  config/review.yaml       stage 6 checklist and diversity rules
  src/s1_prepare.py        stage 1
  src/s2_scope.py          stage 2
  src/s3_score.py          stage 3
  src/s4_lookalike.py      stage 4
  src/s5_rank.py           stage 5
  src/s6_review.py         stage 6
  tests/                   35 unit and regression tests
  labels/labels.csv        human labels created from to_label.csv
  labels/review_r1.csv     reviewer 1 checklist on the top 50
  labels/review_r2.csv     reviewer 2 checklist on the top 50
  labels/review_resolved.csv adjudicated disagreements
  data/enron.duckdb        built by the scripts, not committed
  data/semantic.parquet    cached sentence-transformer embeddings
  reports/funnel.md        stage-by-stage row counts
  reports/stage2.md        seed/neighbor network and smoke check
  reports/lexicon_counts.md per-family hit counts
  reports/classifier.md    active classifier CV metrics
  reports/top50.md         stage 5 top 50 threads
  reports/stage6.md        inter-rater agreement (Cohen's kappa)
  reports/final5.md        final five evidence emails
```

Each stage reads the DuckDB tables from the stage before it.

## Run

```bash
cd 00_active/enron_pipeline
make test      # unit tests, no corpus
make score     # stages 3, 4, 5. Needs the stage 2 database.
make all       # stages 1 through 6 (s6 merges reviews when labels exist)
make s6-export # write review_r1.csv and review_r2.csv from top_threads
make s6        # export blanks if needed, then merge and pick five
```

Stage 1 reads `../enron_emails/dataset` and takes a few minutes. The first stage 3 run also downloads `all-MiniLM-L6-v2` and embeds the scoped mail. Later stage 3 runs reuse `data/semantic.parquet`. Re-running a stage replaces its tables.

## Stage 1 — Prepare

Checks nothing in the definition yet. Makes later filters countable.

Input: one JSON file per message (`text`, `headers`, `from`, `to`, `cc`, `date`, `messageId`).

Output: table `emails`.

| Column | Meaning |
|---|---|
| message_id | from the file |
| mailbox | `x-origin`, uppercased |
| folder, is_sent | sent folders matched on the last path piece (`Sent`, `Sent Items`, `Saved Sent`) |
| date_utc, date_ok | UTC timestamp; `date_ok` is false outside 1997–2004 |
| sender, recipients | lowercased addresses, to + cc |
| text | full body |
| new_text | body with the quoted reply or forward removed |
| body_hash | md5 of the normalized full body |

Rules, all in `config/scope.yaml`:

- Split `new_text` at `-----Original Message-----`, `----- Forwarded by`, a line of underscores, or `>` quote lines. The quoted part stays in `text`, so a scheme mentioned only inside a forward is not deleted. Later scoring uses `new_text` at full weight and the quoted part at a lower weight.
- Dedupe on `body_hash` only when the normalized body is at least 80 characters. Keep the earliest copy. Shorter bodies stay unique, so identical "thanks" notes are not merged.
- Impossible dates stay in `emails` with `date_ok = false` so the count is auditable. Later stages require `date_ok`.

Check: `reports/funnel.md` row counts, and `make test`.

## Stage 2 — Scope

Checks **time** and **people**.

Output: `seed_mailbox`, `seed_address`, `people`, `scope` (one row per surviving message id, plus why it was kept).

Time: `window_start` inclusive through the day before `window_end`. Dates are UTC.

People:

1. Every enabled mailbox in `config/scope.yaml` is in scope, including mail that only sits in that mailbox.
2. The owner's address is inferred from the Sent folder: count at least 5, and the address must match the mailbox surname. This keeps both `m..forney` and `john.forney`, and drops an assistant who sent mail from someone else's mailbox. `CRANDELL-S` matches `crandall`. A mailbox with no Sent folder (Guzman) falls back to addresses in that mailbox, keeping only `@enron.com` addresses that are at least a fifth as common as the leading one. That drops `dave.guzman@fluor.com` and personal webmail.
3. NetworkX builds the weighted ego graph of the mailboxes flagged `expand: true`. An edge weight is the number of messages in either direction. An address with weight at least `min_messages` (10) to one seed is a neighbor. Newsletter, blast, automated, and ISP false-positive addresses (including `@ricochet\.net`, `nytdirect@`, `refertofriend@`, `arsystem@mailman`, `postmaster@`) are excluded by `exclude_address_regex`.
4. An email survives when its mailbox is a seed mailbox, or its sender or a recipient is a seed or a neighbor.

`expand: false` on Dasovich and Steffes is deliberate. Their mailboxes are in scope, but they are hubs, and expanding from them would pull in most of the company. Trading, scheduling, and Sanders stay `expand: true`.

Check: `reports/stage2.md`. The run exits non-zero if the Fatboy email is not in `scope`.

## Stage 3 — Score

Checks the **scheme** condition. Output: table `scored`, `reports/lexicon_counts.md`, `labels/to_label.csv`, `reports/classifier.md`.

Three scores, on `scope` only.

- **Lexicon** (`config/lexicon.yaml`, `rapidfuzz` on the subject when the regex misses, with a minimum subject-length guard `len(folded) >= len(name) - 2` so short subjects like `"Me"` do not match long scheme names). Sign 1 is a scheme name and weighs the most (e.g., Silverpeak bounce patterns under `ricochet` carry weight 5). A name counts only with a market word, and known false matches are rejected in the same family: `E10K deathstar`, the cafeteria menu, Harley `Fat Boy`, a bare `Inc.`, and press/regulatory noise. Signs 2 to 4 are mechanism, schedule-mismatch, and uneconomic-profit language. A hit in `new_text` or `subject` counts in full. The same hit found only in the quoted part counts at `quote_weight` (0.35).
- **Semantic** (`config/schemes.yaml`). `all-MiniLM-L6-v2` on CPU embeds `new_text` (the full body when the new part is under 40 characters) and the scheme passages. The score is the max cosine to a scheme minus the max cosine to a routine passage, floored at 0. Routine passages are ordinary scheduling, ordinary arbitrage, a daily P&L, and a newsletter. Embeddings are cached in `data/semantic.parquet` by message id and text hash.
- **Classifier.** TF-IDF plus logistic regression. `labels/to_label.csv` is the queue: up to 150 lexicon hits, 100 semantic hits, and 50 random scope emails, with an empty `label` column. Copy it to `labels/labels.csv` and fill `label` with 0 or 1. The next `make s3` trains the model, writes cross-validated precision and recall once both classes are present and there are at least 20 labels (five folds once there are 30), and writes `labels/uncertain.csv` (the 30 scores closest to 0.5) for the next round. If at least 20 of the `split=random` rows are labeled with both classes, those metrics are reported separately. Until `labels.csv` exists, every classifier score is 0. (Current `labels/labels.csv` has 219 labels — 20 positive, 199 negative, smoke email blank — giving 5-fold CV precision `0.692`, recall `0.450`, F1 `0.545`.)

Read 20 random hits per family in `reports/lexicon_counts.md` before trusting a family. That reading is still a human step.

## Stage 4 — Drop look-alikes

Output: table `filtered`. Rows are not deleted.

`config/lookalike.yaml` flags Pete Davis's schedule feed (`pete_davis`), newsletter sender domains (`newsletter_sender`), outage-report subjects (`outage_report`), article markers (`article`: `Reprinted from`, `for immediate release`, etc.), news-clip subjects (`news_clip`: `Enron Mentions`, `New York Times`, `IEP News`, `Energy Issues`, etc.), and CPUC regulatory dockets (`cpuc_docket`). A flagged row stores the rule id and is left out of the ranking.

Sign 2 points are kept only when the message also matches a fictional-element cue in `config/lexicon.yaml` (`no intention`, `won't flow`, `cancel before real time`, and the other patterns listed there). Sign 1, 3, and 4 points stay.

## Stage 5 — Rank

Output: table `top_threads` and `reports/top50.md`.

`config/weights.yaml` sets the composite weights tuned with the active classifier (`labels/labels.csv`): lexicon `0.50`, semantic `0.30`, classifier `0.20`, plus `0.05` each for concealment language (`conceal`), a seed mailbox or seed address (`seed`), and a date in 2000 or 2001 (`peak`). Lexicon raw points are divided by `lexicon_cap` (8) and capped at 1. The concealment bonus applies only when the lexicon score kept after stage 4 is above zero. Weights are never fit on the Fatboy smoke email.

Threads are grouped by subject after stripping leading `Re:`, `Fw:`, and `Fwd:`. This corpus rarely has usable reply headers, so the subject is the thread key. An empty subject stays its own thread. The thread's score is its highest-scoring message. The report keeps 50 threads and records the rank of the Fatboy smoke email even when that rank is outside the 50.

## Stage 6 — Read

Checks all four parts of the **operational definition** on the top 50 threads. Output: `reports/stage6.md`, `reports/final5.md`, table `final_five` (when a set exists).

1. **Export** — `make s6` writes `labels/review_r1.csv` and `labels/review_r2.csv` from `top_threads` when those files are missing or still blank. Columns `scheme`, `people`, `time`, and `conduct` are for Y or N. A filled file is not overwritten unless `config/review.yaml` sets `export.overwrite_filled: true`.
2. **Independent review** — Each reviewer fills their own file without seeing the other. `notes` is free text.
3. **Disagreement** — If the two files disagree on any checklist column, that thread is not qualified until both reviewers agree. Record the agreed Y/N in `labels/review_resolved.csv` for that `message_id`.
4. **Kappa** — After overlap is known, the script reports Cohen's kappa per checklist column in `reports/stage6.md`.
5. **Pick five** — Among threads where all four columns are yes (after resolution), keep pipeline rank order and greedily select up to five rows. A thread's primary scheme is the first id in `hits`. Skip a candidate when its scheme already appears twice. Warn when fewer than five qualify or when fewer than three distinct senders were chosen. Planning versus profit is still a human judgment inside the checklist; the script does not score it.

Human judgment stays in the CSV files. The code only merges, measures agreement, and applies the structural rules from `config/review.yaml` (`final_count`, `max_per_scheme`, `min_senders`).

## Validation

1. **Smoke check (now).** The Fatboy message id must be in `scope` on every run.
2. **Known-item test (before tuning).** Hand-pick 5–10 emails that meet the definition, by targeted search (Fatboy sheet, Forney's mail about counterflow or real-time schedules, Scholtes's `ferc` and `belden` folders). Freeze the list. Do not use it to set weights. Report how many land in the top 50.
3. **Term precision.** 20 random hits per lexicon term.
4. **Drop sample.** 100 random emails removed at stage 4, plus the high-lexicon emails that stage 2 excluded. Belden has no mailbox, so the people filter is where his mail is most likely to be lost.
5. **Ablation.** Rerank with each score removed and record how the known items move.
6. **Regression.** `make test` runs 35 unit tests covering false matches (`E10K deathstar`, `Inc.`, Harley `Fat Boy`), `@ricochet.net` ISP exclusion, short-subject fuzzy-match guard, `cpuc_docket` filtering, owner inference, ranking, and Stage 6 diversity/kappa checks.

## Latest Run Snapshot (`reports/funnel.md` & `reports/final5.md`)

- **Funnel**: `251,734` raw -> `242,552` deduped -> `240,617` in date window -> `89,580` in scope (`70` lexicon hits) -> `85,589` eligible (`3,991` look-alikes flagged, `27` Sign-2 zeroed) -> `51,963` threads -> top `50` -> `6` accepted (`kappa = 1.000`, `0` disagreements) -> **`5` final evidence emails** (`ricochet`, `schedule_mismatch`, `load_shift`, `fat_boy`, `wheel_out` across 4 distinct senders; Fatboy smoke email at rank `#5`).

## Tables

| Table | Written by | Contents |
|---|---|---|
| emails | stage 1 | one row per surviving message |
| seed_mailbox, seed_address | stage 2 | config plus inferred owners |
| people | stage 2 | seed and neighbor addresses |
| scope | stage 2 | message ids that pass time and people |
| scored | stage 3 | lexicon parts, semantic score, classifier score |
| filtered | stage 4 | lexicon after the fictional-cue rule, look-alike id, eligible flag |
| top_threads | stage 5 | the 50 highest-scoring threads |
| final_five | stage 6 | up to five picked evidence emails |
