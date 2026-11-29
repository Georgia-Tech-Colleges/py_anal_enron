import ast
import collections
import csv
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

import duckdb
import yaml

from material_utils import MATERIALS, ROOT, query_rows, write_table

sys.path.insert(0, str(ROOT))
from src.rank import final_score, thread_key
from src.review_util import cohen_kappa, merged_checklist, parse_yes, pick_final, qualifies


OUTPUT = MATERIALS / "reproduction"
PROJECT = OUTPUT / "local/run/project"
SAVED = "Derived from committed repository records"
RUN = "Reproduced during this run"


def read_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def review_results():
    first = read_csv(ROOT / "labels/review_r1.csv")
    second = read_csv(ROOT / "labels/review_r2.csv")
    index1 = {row["message_id"]: row for row in first}
    index2 = {row["message_id"]: row for row in second}
    overlap = sorted(set(index1) & set(index2))
    resolved = {row["message_id"]: row for row in read_csv(ROOT / "labels/review_resolved.csv")}
    agreement = []
    for field in ("scheme", "people", "time", "conduct"):
        left = [parse_yes(index1[key][field]) for key in overlap]
        right = [parse_yes(index2[key][field]) for key in overlap]
        kappa, pairs = cohen_kappa(left, right)
        agreement.append({"criterion": field, "paired_records": pairs,
                          "reviewer1_yes": left.count(True), "reviewer1_no": left.count(False),
                          "disagreements": sum(a != b for a, b in zip(left, right)),
                          "kappa": kappa, "status": SAVED,
                          "note": "Undefined: no variation" if kappa is None else "Identical files do not establish independent review"})
    qualified = [index1[key] for key in overlap if qualifies(merged_checklist(index1[key], index2[key], resolved.get(key)))]
    selection = yaml.safe_load((ROOT / "config/review.yaml").read_text())["selection"]
    chosen, notes = pick_final(qualified, selection["final_count"], selection["max_per_scheme"], selection["min_senders"])
    write_table("reviewer_agreement", agreement)
    write_table("saved_qualified_candidates", [{key: row[key] for key in ("rank", "message_id", "subject", "sender", "hits")} | {"status": SAVED} for row in sorted(qualified, key=lambda row: int(row["rank"]))])
    labels = read_csv(ROOT / "labels/labels.csv")
    distribution = []
    for split in ("lexicon", "semantic", "random"):
        counts = collections.Counter(row["label"] for row in labels if row["split"] == split)
        distribution.append({"sample": split, "positive": counts["1"], "negative": counts["0"], "blank": counts[""], "status": SAVED})
    write_table("training_label_distribution", distribution)
    conflicts = []
    for row in labels:
        review = index1.get(row["message_id"])
        if row["label"] == "1" and review and parse_yes(review["conduct"]) is False:
            conflicts.append({"message_id": row["message_id"], "subject": row["subject"], "saved_rank": review["rank"],
                              "training_label": 1, "review_conduct": "N", "status": SAVED,
                              "interpretation": "Label definitions require team clarification"})
    write_table("training_review_conflicts", conflicts)
    labeled_ids = {row["message_id"] for row in labels if row["label"] in ("0", "1")}
    review_ids = set(index1)
    summary = {"completed_labels": len(labeled_ids), "positive_labels": sum(row["label"] == "1" for row in labels),
               "negative_labels": sum(row["label"] == "0" for row in labels), "review_records_per_file": len(first),
               "review_files_byte_identical": (ROOT / "labels/review_r1.csv").read_bytes() == (ROOT / "labels/review_r2.csv").read_bytes(),
               "qualified_saved_records": len(qualified), "saved_selection_ids": [row["message_id"] for row in chosen],
               "saved_selection_senders": len({row["sender"] for row in chosen}),
               "saved_primary_schemes": len({row["hits"].split(",")[0] for row in chosen}),
               "training_review_conflicts": len(conflicts), "label_review_overlap": len(labeled_ids & review_ids),
               "distinct_labeled_or_reviewed_ids": len(labeled_ids | review_ids), "selection_notes": notes,
               "interpretation": "Saved judgments, not a new independent human review or measured workload."}
    (OUTPUT / "saved_records_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return labels, chosen, summary


def scoring_components(connection):
    weights = yaml.safe_load((ROOT / "config/weights.yaml").read_text())
    seed_addresses = {row[0] for row in connection.execute("SELECT address FROM people WHERE kind='seed'").fetchall()}
    seed_mailboxes = {row[0] for row in connection.execute("SELECT mailbox FROM seed_mailbox").fetchall()}
    rows = query_rows(connection, """
        SELECT t.rank, t.message_id, t.subject, t.sender, t.score, t.thread,
               f.lexicon_kept, f.semantic, f.classifier, f.conceal, f.hits,
               e.mailbox, e.recipients, e.date_utc
        FROM top_threads t JOIN filtered f USING (message_id) JOIN emails e USING (message_id)
        ORDER BY t.rank
    """)
    output = []
    for row in rows:
        participants = set(row["recipients"] or []) | {row["sender"]}
        seed = row["mailbox"] in seed_mailboxes or bool(participants & seed_addresses)
        peak = row["date_utc"].year in (2000, 2001)
        conceal = bool(row["conceal"]) and row["lexicon_kept"] > 0
        contributions = {"weighted_lexical": weights["lexicon"] * min(max(row["lexicon_kept"], 0), weights["lexicon_cap"]) / weights["lexicon_cap"],
                         "weighted_semantic": weights["semantic"] * max(row["semantic"], 0),
                         "weighted_classifier": weights["classifier"] * row["classifier"],
                         "concealment_bonus": weights["conceal"] * conceal,
                         "seed_bonus": weights["seed"] * seed, "crisis_period_bonus": weights["peak"] * peak}
        calculated = final_score(row["lexicon_kept"], row["semantic"], row["classifier"], conceal, seed, peak, weights)
        if not math.isclose(sum(contributions.values()), row["score"], abs_tol=1e-10) or not math.isclose(calculated, row["score"], abs_tol=1e-10):
            raise ValueError(f"Score components do not match rank {row['rank']}")
        output.append({"rank": row["rank"], "message_id": row["message_id"], "subject": row["subject"], "sender": row["sender"],
                       "lexical_raw_kept": row["lexicon_kept"], "semantic": row["semantic"], "classifier_probability": row["classifier"],
                       **contributions, "composite_score": row["score"], "component_sum_error": sum(contributions.values()) - row["score"],
                       "hits": row["hits"], "status": RUN})
    write_table("candidate_score_components", output)
    compact = []
    for row in output[:6]:
        bonus = row["concealment_bonus"] + row["seed_bonus"] + row["crisis_period_bonus"]
        compact.append({"rank": row["rank"], "subject": row["subject"], "lexical_contribution": f"{row['weighted_lexical']:.3f}",
                        "semantic_contribution": f"{row['weighted_semantic']:.3f}", "classifier_contribution": f"{row['weighted_classifier']:.3f}",
                        "bonuses": f"{bonus:.3f}", "composite": f"{row['composite_score']:.3f}"})
    write_table("candidate_scores_compact", compact)
    return output


def database_results(connection, stats, stage_records):
    purposes = {"emails": "Deduplicated email fields and full/authored bodies", "seed_mailbox": "Enabled mailbox roles and expansion flags",
                "seed_address": "Inferred owner addresses", "people": "Seed and admitted neighbor addresses",
                "scope": "Date and participant inclusion", "scored": "Lexical, semantic and classifier features",
                "filtered": "Look-alike flags and retained lexical points", "top_threads": "Top normalized-subject representatives",
                "final_five": "Selected references from replayed aligned review sheets"}
    tables = []
    schema = []
    for (table,) in connection.execute("SHOW TABLES").fetchall():
        tables.append({"table": table, "rows": connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0],
                       "purpose": purposes.get(table, "See original source"), "status": RUN})
        for row in connection.execute(f"PRAGMA table_info('{table}')").fetchall():
            schema.append({"table": table, "field": row[1], "type": row[2], "not_null": row[3], "primary_key": row[5], "status": RUN})
    write_table("database_tables", tables)
    write_table("database_schema", schema)
    stage_rows = []
    for record in stage_records:
        stage_stats = record.get("statistics_after_stage", {})
        inputs = {"s1": stage_stats.get("files_read"), "s2": stage_stats.get("after_dedup"), "s3": stage_stats.get("in_scope"),
                  "s4": stage_stats.get("in_scope"), "s5": stage_stats.get("eligible"), "s6": stage_stats.get("top_threads")}
        outputs = {"s1": stage_stats.get("after_dedup"), "s2": stage_stats.get("in_scope"), "s3": stage_stats.get("in_scope"),
                   "s4": stage_stats.get("eligible"), "s5": stage_stats.get("top_threads"), "s6": stage_stats.get("final_five")}
        stage_rows.append({"stage": record["stage"], "command": record["command"], "seconds": record["seconds"], "exit_code": record["exit_code"],
                           "input_count": inputs[record["stage"]], "output_count": outputs[record["stage"]],
                           "status": "Completed" if record["exit_code"] == 0 else "Failed attempt", "log": record["log"]})
    alignment_path = OUTPUT / "review_alignment.json"
    if alignment_path.exists() and not json.loads(alignment_path.read_text()).get("selection_replay_supported", False):
        stage_rows.append({"stage": "s6", "command": ".venv-py311/bin/python -u -m src.s6_review", "seconds": None,
                           "exit_code": None, "input_count": None, "output_count": None,
                           "status": "Not executed: saved review IDs/ranks mismatch", "log": "report_materials/reproduction/review_alignment.json"})
    write_table("stage_execution", stage_rows)
    artifact_rows = []
    previous_tables = set()
    for record in stage_records:
        if record["exit_code"] != 0:
            continue
        module = record["command"].split("src.")[-1]
        source = (ROOT / "src" / (module + ".py")).read_text()
        reports = re.findall(r'REPORTS / "([^"]+)"', source)
        artifacts = ["data/stats.json", "reports/funnel.md"]
        artifacts += ["reports/" + name for name in reports]
        if "semantic.parquet" in source:
            artifacts += ["data/semantic.parquet", "labels/to_label.csv", "labels/uncertain.csv"]
        if record["stage"] == "s6":
            artifacts += ["labels/review_r1.csv", "labels/review_r2.csv"]
        for name in artifacts:
            if not (PROJECT / name).is_file():
                raise ValueError(f"Missing stage artifact: {name}")
        current_tables = set(record["table_counts"])
        artifact_rows.append({"stage": record["stage"], "source": "src/" + module + ".py",
                              "purpose": ast.get_docstring(ast.parse(source)),
                              "new_tables": ", ".join(sorted(current_tables - previous_tables)),
                              "artifacts_in_isolated_project": "; ".join(artifacts),
                              "note": "Stage 6 retains filled saved reviewer sheets; all outputs are in the ignored copy" if record["stage"] == "s6" else "Statistics/funnel are updated cumulatively; temporary ingestion Parquet is deleted" if record["stage"] == "s1" else "Original source behavior; see configuration_parameters.csv and execution log"})
        previous_tables = current_tables
    write_table("stage_artifacts", artifact_rows)
    lookalikes = query_rows(connection, "SELECT lookalike AS rule, count(*) AS emails FROM filtered WHERE NOT rank_eligible GROUP BY lookalike ORDER BY emails DESC, rule")
    write_table("lookalike_exclusions", [row | {"status": RUN} for row in lookalikes])
    hits = collections.Counter()
    for (value,) in connection.execute("SELECT hits FROM scored WHERE hits <> ''").fetchall():
        hits.update(value.split(","))
    write_table("lexical_family_matches", [{"family": name, "emails": count, "status": RUN} for name, count in hits.most_common()])
    scope = yaml.safe_load((ROOT / "config/scope.yaml").read_text())
    actual_window = connection.execute("SELECT count(*) FROM emails WHERE date_ok AND date_utc >= CAST(? AS TIMESTAMPTZ) AND date_utc < CAST(? AS TIMESTAMPTZ)", [str(scope["window_start"]), str(scope["window_end"])]).fetchone()[0]
    boundaries = connection.execute("SELECT CAST(? AS TIMESTAMPTZ) AT TIME ZONE 'UTC', CAST(? AS TIMESTAMPTZ) AT TIME ZONE 'UTC'", [str(scope["window_start"]), str(scope["window_end"])]).fetchone()
    temporal = {"session_timezone": connection.execute("SELECT current_setting('TimeZone')").fetchone()[0],
                "configured_start_inclusive": str(scope["window_start"]), "configured_end_exclusive": str(scope["window_end"]),
                "actual_start_utc": boundaries[0].isoformat() + "Z", "actual_end_utc": boundaries[1].isoformat() + "Z",
                "note": "Original date-only TIMESTAMPTZ literals use session timezone; no UTC override was added."}
    (OUTPUT / "temporal_scope.json").write_text(json.dumps(temporal, indent=2) + "\n")
    actual_threads = len({thread_key(subject, message_id) for subject, message_id in connection.execute("SELECT e.subject, e.message_id FROM filtered f JOIN emails e USING(message_id) WHERE f.rank_eligible").fetchall()})
    assert actual_window == stats["in_window"]
    assert actual_threads == stats["threads"]
    dataset = json.loads((OUTPUT / "dataset.json").read_text())
    counts = {row["table"]: row["rows"] for row in tables}
    funnel = [
        {"step": "Raw corpus", "count": dataset["json_files"], "unit": "JSON email files", "source": "dataset.json; extracted directory", "status": RUN},
        {"step": "Deduplicated", "count": counts["emails"], "unit": "emails", "source": "DuckDB emails", "status": RUN},
        {"step": "Date window", "count": actual_window, "unit": "emails", "source": "Date predicate on emails; verified against stats", "status": RUN},
        {"step": "Network scope", "count": counts["scope"], "unit": "emails", "source": "DuckDB scope", "status": RUN},
        {"step": "Ranking eligible", "count": connection.execute("SELECT count(*) FROM filtered WHERE rank_eligible").fetchone()[0], "unit": "emails", "source": "filtered.rank_eligible (flagged rows remain stored)", "status": RUN},
        {"step": "Subject groups", "count": actual_threads, "unit": "normalized-subject groups", "source": "Original thread_key on eligible messages; verified against stats", "status": RUN},
        {"step": "Top candidates", "count": counts["top_threads"], "unit": "group representatives", "source": "DuckDB top_threads", "status": RUN},
    ]
    if "final_five" in counts:
        funnel += [{"step": "Checklist qualified", "count": stats["review_qualified"], "unit": "reviewed representatives", "source": "Aligned committed judgments replayed by Stage 6", "status": "Replayed saved judgments"},
                   {"step": "Final selection", "count": counts["final_five"], "unit": "selected email references", "source": "DuckDB final_five; saved human judgments", "status": "Replayed saved judgments"}]
    write_table("pipeline_funnel", funnel)
    return counts, funnel


def provenance(connection, chosen, components):
    index = {}
    for line in (OUTPUT / "local/source_index.jsonl").open():
        row = json.loads(line)
        index[row["message_id"]] = row
    dataset_setting = yaml.safe_load((ROOT / "config/scope.yaml").read_text())["dataset"]
    dataset = (ROOT / dataset_setting).resolve()
    component_index = {row["message_id"]: row for row in components}
    selected_subjects = {thread_key(row["subject"], row["message_id"]) for row in chosen}
    related = []
    for subject, message_id in connection.execute("SELECT subject, message_id FROM emails").fetchall():
        if thread_key(subject, message_id) in selected_subjects:
            related.append(message_id)
    directory = OUTPUT / "local/evidence"
    directory.mkdir(parents=True, exist_ok=True)
    evidence = []
    for pick, review in enumerate(chosen, 1):
        source = dataset / index[review["message_id"]]["path"]
        raw = source.read_bytes()
        payload = json.loads(raw)
        target = directory / f"saved_pick_{pick}"
        target.mkdir(exist_ok=True)
        (target / source.name).write_bytes(raw)
        (target / "body.txt").write_text(payload.get("text") or "")
        score = component_index.get(review["message_id"], {})
        recipients = [item.get("address", "") for item in payload.get("to") or []]
        cc = [item.get("address", "") for item in payload.get("cc") or []]
        bcc = [item.get("address", "") for item in payload.get("bcc") or []]
        original_sender = (payload.get("from") or [{}])[0].get("address", "")
        header_date = (payload.get("headers") or {}).get("date")
        utc_date = datetime.fromisoformat(payload["date"].replace("Z", "+00:00"))
        saved_date = datetime.fromisoformat(review["date"])
        assert payload.get("messageId") == review["message_id"]
        evidence.append({"saved_pick": pick, "message_id": review["message_id"], "source_json": "dataset/" + source.name,
                         "source_sha256": hashlib.sha256(raw).hexdigest(), "subject": payload.get("subject"), "sender": original_sender,
                         "to": "; ".join(recipients), "cc": "; ".join(cc), "bcc": "; ".join(bcc), "original_date_header": header_date,
                         "json_utc_timestamp": payload.get("date"), "saved_review_rank": int(review["rank"]),
                         "current_top50_rank": score.get("rank"), "current_composite_score": score.get("composite_score"),
                         "saved_primary_scheme": review["hits"].split(",")[0], "saved_checks": "/".join(review[field] for field in ("scheme", "people", "time", "conduct")),
                         "saved_subject_matches_original": review["subject"] == payload.get("subject"),
                         "saved_sender_matches_original": review["sender"] == original_sender,
                         "saved_timestamp_same_instant": saved_date == utc_date,
                         "original_header_matches_json_timestamp": parsedate_to_datetime(header_date) == utc_date,
                         "status": "Original course JSON located; selection derived from saved judgments",
                         "complete_body": f"report_materials/reproduction/local/evidence/saved_pick_{pick}/body.txt (ignored)"})
    related_rows = []
    related_directory = directory / "related"
    related_directory.mkdir(exist_ok=True)
    for message_id in related:
        source = dataset / index[message_id]["path"]
        payload = json.loads(source.read_bytes())
        (related_directory / source.name).write_bytes(source.read_bytes())
        related_rows.append({"message_id": message_id, "source": "dataset/" + source.name, "subject": payload.get("subject"), "date": payload.get("date")})
    (directory / "related_messages.json").write_text(json.dumps(related_rows, indent=2) + "\n")
    write_table("evidence_provenance", evidence)
    write_table("evidence_lookup", [{key: row[key] for key in ("saved_pick", "message_id", "source_json", "source_sha256")} for row in evidence])
    write_table("evidence_metadata", [{key: row[key] for key in ("saved_pick", "subject", "sender", "original_date_header", "saved_review_rank", "current_top50_rank", "current_composite_score", "saved_primary_scheme")} for row in evidence])
    paper_subjects = ["New Fatboy Sheet", "Out-of-State Transmission Routing", "Path 15 Counterflow Scheduling", "Zonal Load Allocation Shift", "Non-Firm Export Bookings"]
    matches = []
    for title in paper_subjects:
        found = [row for row in index.values() if (row["subject"] or "").strip().casefold() == title.casefold()]
        matches.append({"paper_subject": title, "exact_subject_matches_in_raw_corpus": len(found),
                        "message_ids": "; ".join(row["message_id"] for row in found), "status": RUN,
                        "interpretation": "Exact subject search only; absence does not establish fabrication"})
    write_table("paper_email_subject_checks", matches)


def configuration_table():
    keys = {"scope.yaml": ["dataset", "plausible_start", "plausible_end", "window_start", "window_end", "dedup_min_chars", "min_messages", "min_owner_count"],
            "lexicon.yaml": ["quote_weight", "fuzzy_threshold"], "schemes.yaml": ["model", "batch_size"],
            "weights.yaml": ["lexicon", "semantic", "classifier", "conceal", "seed", "peak", "lexicon_cap", "top_threads"],
            "review.yaml": ["checklist", "selection", "export"]}
    rows = []
    for filename, names in keys.items():
        config = yaml.safe_load((ROOT / "config" / filename).read_text())
        for name in names:
            value = config[name]
            rows.append({"file": "config/" + filename, "parameter": name, "value": json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value),
                         "status": "Verified configuration used unchanged"})
    lookalike = yaml.safe_load((ROOT / "config/lookalike.yaml").read_text())
    rows.append({"file": "config/lookalike.yaml", "parameter": "rules", "value": ", ".join(rule["id"] for rule in lookalike["rules"]), "status": "Verified configuration used unchanged"})
    write_table("configuration_parameters", rows)


def cross_validation_groups(connection, labels):
    import numpy as np
    from sklearn.model_selection import check_cv

    label_ids = [row["message_id"] for row in labels if row["label"] in ("0", "1")]
    fetched = connection.execute("SELECT message_id, subject, coalesce(new_text, text, '') FROM emails WHERE message_id IN (SELECT unnest(?))", [label_ids]).fetchall()
    emails = {row[0]: (row[1], row[2]) for row in fetched}
    training = [row for row in labels if row["label"] in ("0", "1") and row["message_id"] in emails]
    targets = np.array([int(row["label"]) for row in training])
    folds = 5 if len(training) >= 30 else 2
    assignments = {}
    for fold, (train, test) in enumerate(check_cv(folds, targets, classifier=True).split(np.zeros(len(training)), targets), 1):
        for index in test:
            assignments[training[index]["message_id"]] = fold
    groups = collections.defaultdict(list)
    for row in training:
        groups[thread_key(emails[row["message_id"]][0], row["message_id"])].append(row["message_id"])
    crossing = []
    for subject, ids in sorted(groups.items()):
        distinct = sorted({assignments[message_id] for message_id in ids})
        if len(ids) > 1 and len(distinct) > 1:
            crossing.append({"normalized_subject": subject, "labeled_messages": len(ids), "validation_folds": ";".join(map(str, distinct)),
                             "message_ids": ";".join(ids), "status": "Derived from reproduced data and original default CV splitting; no retraining"})
    write_table("cv_related_subjects_across_folds", crossing)
    summary = {"matched_training_ids": len(training), "folds": folds, "subject_groups_crossing_folds": len(crossing),
               "empty_authored_training_texts": sum(not emails[row["message_id"]][1].strip() for row in training),
               "feature_leakage": "Original fit_classifier fits TF-IDF vocabulary/IDF before cross_val_predict", "new_classifier_experiment": False}
    (OUTPUT / "cross_validation_checks.json").write_text(json.dumps(summary, indent=2) + "\n")


def label_queue_alignment(connection, labels):
    current = read_csv(PROJECT / "labels/to_label.csv")
    in_corpus = {row[0] for row in connection.execute("SELECT message_id FROM emails").fetchall()}
    in_scope = {row[0] for row in connection.execute("SELECT message_id FROM scope").fetchall()}
    rows = []
    for split in ("lexicon", "semantic", "random"):
        saved_ids = {row["message_id"] for row in labels if row["split"] == split}
        current_ids = {row["message_id"] for row in current if row["split"] == split}
        completed = {row["message_id"] for row in labels if row["split"] == split and row["label"] in ("0", "1")}
        rows.append({"sample": split, "saved_rows": len(saved_ids), "current_queue_rows": len(current_ids),
                     "shared_queue_ids": len(saved_ids & current_ids), "completed_saved_labels": len(completed),
                     "completed_ids_in_current_corpus": len(completed & in_corpus), "completed_ids_in_current_scope": len(completed & in_scope),
                     "note": "Queue differences do not create new labels. Random selection is unseeded; old labels remain attached to their original IDs."})
    if any(row["label"] for row in current):
        raise ValueError("New labeling queue unexpectedly contains decisions")
    write_table("training_queue_alignment", rows)


def saved_feature_comparison(connection, labels):
    ids = [row["message_id"] for row in labels]
    scored = connection.execute("SELECT message_id, name + sign2 + other, semantic FROM scored WHERE message_id IN (SELECT unnest(?))", [ids]).fetchall()
    current = {row[0]: (row[1], row[2]) for row in scored}
    rows = []
    for row in labels:
        values = current.get(row["message_id"])
        if values is None:
            continue
        old_lexical = float(row["lexicon_raw"])
        old_semantic = float(row["semantic"])
        rows.append({"message_id": row["message_id"], "saved_lexical": old_lexical, "current_lexical": values[0],
                     "saved_semantic": old_semantic, "current_semantic": values[1],
                     "lexical_matches_saved_precision": abs(old_lexical - values[0]) <= 0.00050001,
                     "semantic_matches_saved_precision": abs(old_semantic - values[1]) <= 0.00050001})
    with (OUTPUT / "local/saved_feature_comparison.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = [
        {"measurement": "Saved queue rows found in current scored table", "count": len(rows), "source": "Saved labels.csv joined to reproduced scored"},
        {"measurement": "Lexical values matching saved three-decimal precision", "count": sum(row["lexical_matches_saved_precision"] for row in rows), "source": "Tolerance 0.00050001 for saved rounding"},
        {"measurement": "Semantic values matching saved three-decimal precision", "count": sum(row["semantic_matches_saved_precision"] for row in rows), "source": "Tolerance 0.00050001 for saved rounding"},
    ]
    write_table("saved_feature_comparison_summary", summary)


def comparison_table(stats, labels_summary, counts):
    workflow = (ROOT / "WORKFLOW.md").read_text()
    snapshot = workflow.split("## Latest Run Snapshot", 1)[1]
    patterns = {"Raw emails": r"`([\d,]+)` raw", "Deduplicated emails": r"`([\d,]+)` deduped", "Date-bounded emails": r"`([\d,]+)` in date window",
                "Network-scoped emails": r"`([\d,]+)` in scope", "Look-alike exclusions": r"`([\d,]+)` look-alikes flagged",
                "Ranking-eligible emails": r"`([\d,]+)` eligible", "Normalized-subject groups": r"`([\d,]+)` threads",
                "Top candidates": r"top `([\d,]+)`", "Final selected emails": r"\*\*`([\d,]+)` final evidence",
                "Completed labels": r"has ([\d,]+) labels", "Positive labels": r"— ([\d,]+) positive", "Negative labels": r"positive, ([\d,]+) negative",
                "Classifier precision": r"CV precision `([\d.]+)`", "Classifier recall": r"recall `([\d.]+)`", "Classifier F1": r"F1 `([\d.]+)`"}
    actual = {"Raw emails": stats["files_read"], "Deduplicated emails": counts["emails"], "Date-bounded emails": stats["in_window"],
              "Network-scoped emails": counts["scope"], "Look-alike exclusions": stats["lookalikes"], "Ranking-eligible emails": stats["eligible"],
              "Normalized-subject groups": stats["threads"], "Top candidates": counts["top_threads"], "Final selected emails": counts.get("final_five"),
              "Completed labels": labels_summary["completed_labels"], "Positive labels": labels_summary["positive_labels"], "Negative labels": labels_summary["negative_labels"]}
    classifier_path = PROJECT / "reports/classifier.md"
    report = classifier_path.read_text() if classifier_path.exists() else ""
    metrics = []
    for display, key in [("Classifier precision", "precision"), ("Classifier recall", "recall"), ("Classifier F1", "f1")]:
        match = re.search(r"- " + key + r" ([\d.]+)", report)
        actual[display] = float(match.group(1)) if match else None
        metrics.append({"metric": key, "value": actual[display], "source": "Isolated run reports/classifier.md", "status": RUN,
                        "evaluation": "Original CV on query-selected labels; TF-IDF fitted before folds; not independent held-out performance"})
    cv_match = re.search(r"Cross-validation on (\d+) labels, (\d+) folds", report)
    if cv_match:
        for metric, value in zip(("training_labels", "folds"), cv_match.groups()):
            metrics.append({"metric": metric, "value": int(value), "source": "Isolated run reports/classifier.md", "status": RUN,
                            "evaluation": "Original CV procedure; no independent held-out test"})
    write_table("classifier_evaluation", metrics)
    rows = []
    for name, pattern in patterns.items():
        text = workflow if "labels" in name.lower() or name.startswith("Classifier") else snapshot
        match = re.search(pattern, text)
        documented = None
        if match:
            number = match.group(1).replace(",", "")
            documented = float(number) if "." in number else int(number)
        measured = actual.get(name)
        if measured is None:
            outcome = "Unavailable: review alignment prevents final-selection reproduction"
        elif documented is None:
            outcome = "Documentation value not parsed"
        else:
            outcome = "Matches" if math.isclose(documented, measured, abs_tol=0.0005) else "Differs; environment/version or original nondeterminism requires investigation"
        value_status = SAVED if "labels" in name.lower() else RUN
        if measured is None:
            value_status = "Unavailable"
        elif name == "Final selected emails":
            value_status = "Replayed aligned saved judgments"
        rows.append({"measurement": name, "documented": documented, "actual": measured, "comparison": outcome,
                     "actual_status": value_status, "documented_source": "WORKFLOW.md:127,170"})
    write_table("documented_vs_reproduced", rows)


def main():
    labels, chosen, saved = review_results()
    configuration_table()
    stage_records = json.loads((OUTPUT / "stages.json").read_text())
    stats = json.loads((PROJECT / "data/stats.json").read_text())
    with duckdb.connect(str(PROJECT / "data/enron.duckdb"), read_only=True) as connection:
        counts, funnel = database_results(connection, stats, stage_records)
        components = scoring_components(connection)
        provenance(connection, chosen, components)
        cross_validation_groups(connection, labels)
        label_queue_alignment(connection, labels)
        saved_feature_comparison(connection, labels)
    comparison_table(stats, saved, counts)
    tests = json.loads((OUTPUT / "tests.json").read_text())
    write_table("test_results", [tests | {"status": RUN}])
    alignment_path = OUTPUT / "review_alignment.json"
    if alignment_path.exists():
        alignment = json.loads(alignment_path.read_text())
        write_table("review_alignment", alignment["rows"])
        first_sheet = [row for row in alignment["rows"] if row["review_file"] == "review_r1.csv"]
        write_table("review_alignment_summary", [
            {"measurement": "Candidate membership identical", "value": alignment["membership_matches"]},
            {"measurement": "Subject/sender/hit metadata identical", "value": alignment["metadata_matches"]},
            {"measurement": "Exact saved ranks", "value": sum(row["matches"] for row in first_sheet)},
            {"measurement": "Changed rejected ranks", "value": sum(not row["matches"] for row in first_sheet)},
            {"measurement": "All qualified ranks unchanged", "value": alignment["qualified_ranks_match"]},
            {"measurement": "Original selection replay supported", "value": alignment["selection_replay_supported"]},
        ])
    storage = [{"artifact": "Original ZIP archive", "bytes": json.loads((OUTPUT / "dataset.json").read_text())["archive_bytes"], "measurement": "File size"},
               {"artifact": "Raw JSON contents", "bytes": json.loads((OUTPUT / "dataset.json").read_text())["uncompressed_bytes"], "measurement": "Sum of archive member sizes"}]
    for filename in ("data/enron.duckdb", "data/semantic.parquet"):
        path = PROJECT / filename
        if path.exists():
            storage.append({"artifact": filename, "bytes": path.stat().st_size, "measurement": "File size after pipeline execution"})
    write_table("artifact_storage", storage)
    print(json.dumps({"funnel": funnel, "score_components_verified": len(components), "original_messages_located": len(chosen), "tables": len(list((MATERIALS / "tables").glob("*.csv")))}, indent=2))


if __name__ == "__main__":
    main()
