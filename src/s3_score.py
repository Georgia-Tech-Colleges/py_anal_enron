"""Stage 3. Lexicon, semantic contrast, and the classifier when labels exist."""

import csv
import hashlib
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.classify import fit_classifier, predict_proba
from src.common import DATA, REPORTS, ROOT, connect, load_yaml, update_stats
from src.lexicon import compile_lexicon, score_email

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

CACHE = DATA / "semantic.parquet"
LABELS = ROOT / "labels" / "labels.csv"
TO_LABEL = ROOT / "labels" / "to_label.csv"


def _embed_text(new_text, full_text):
    text = (new_text or "").strip()
    if len(text) < 40:
        text = (full_text or "").strip()
    return text[:1500]


def _text_hash(text):
    return hashlib.md5(text.encode()).hexdigest()


def _load_cache():
    if not CACHE.exists():
        return {}
    table = pq.read_table(CACHE)
    rows = table.to_pydict()
    return {
        message_id: (digest, score)
        for message_id, digest, score in zip(rows["message_id"], rows["text_hash"], rows["semantic"])
    }


def _save_cache(cache):
    table = pa.table(
        {
            "message_id": list(cache),
            "text_hash": [cache[key][0] for key in cache],
            "semantic": [cache[key][1] for key in cache],
        }
    )
    pq.write_table(table, CACHE)


def _semantic_model(schemes):
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(schemes["model"], device="cpu")
    scheme_vectors = model.encode(
        [item["text"] for item in schemes["schemes"]],
        normalize_embeddings=True,
    )
    routine_vectors = model.encode(
        [item["text"] for item in schemes["routine"]],
        normalize_embeddings=True,
    )
    return model, scheme_vectors, routine_vectors


def _fill_semantic(pending, schemes, cache):
    """pending is a list of (message_id, text, digest). Scores are written into cache."""
    if not pending:
        return
    import numpy as np
    import torch

    torch.set_num_threads(8)
    model, scheme_vectors, routine_vectors = _semantic_model(schemes)
    batch_size = int(schemes.get("batch_size", 64))
    total = len(pending)
    for start in range(0, total, batch_size):
        chunk = pending[start : start + batch_size]
        vectors = model.encode(
            [text for _, text, _ in chunk],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        scheme_sim = np.max(vectors @ scheme_vectors.T, axis=1)
        routine_sim = np.max(vectors @ routine_vectors.T, axis=1)
        scores = np.maximum(0, scheme_sim - routine_sim)
        for (message_id, _, digest), score in zip(chunk, scores):
            cache[message_id] = (digest, float(score))
        done = min(start + batch_size, total)
        if done % 2048 < batch_size or done == total:
            _save_cache(cache)
            print(f"  embedded {done:,} / {total:,}", flush=True)


def _write_scored(con, rows):
    table = pa.table(
        {
            "message_id": [row["message_id"] for row in rows],
            "name": [row["name"] for row in rows],
            "sign2": [row["sign2"] for row in rows],
            "other": [row["other"] for row in rows],
            "hits": [",".join(row["hits"]) for row in rows],
            "fictional": [row["fictional"] for row in rows],
            "conceal": [row["conceal"] for row in rows],
            "semantic": [row["semantic"] for row in rows],
            "classifier": [0.0 for _ in rows],
        }
    )
    con.register("scored_batch", table)
    con.execute("CREATE OR REPLACE TABLE scored AS SELECT * FROM scored_batch")
    con.unregister("scored_batch")


def _export_labels(con):
    """A queue for the human labels. Does not overwrite labels/labels.csv."""
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    picked = []
    seen = set()

    def take(split, query, limit):
        for message_id, date, sender, subject, raw, semantic, preview in con.execute(
            query, [limit]
        ).fetchall():
            if message_id in seen:
                continue
            seen.add(message_id)
            picked.append((split, message_id, date, sender, subject, raw, semantic, preview))

    take(
        "lexicon",
        """
        SELECT s.message_id, CAST(e.date_utc AS VARCHAR), e.sender, e.subject,
               s.name + s.sign2 + s.other AS raw, s.semantic,
               left(coalesce(e.new_text, e.text), 400)
        FROM scored s JOIN emails e USING (message_id)
        WHERE s.name + s.sign2 + s.other > 0
        ORDER BY raw DESC
        LIMIT ?
        """,
        150,
    )
    take(
        "semantic",
        """
        SELECT s.message_id, CAST(e.date_utc AS VARCHAR), e.sender, e.subject,
               s.name + s.sign2 + s.other, s.semantic,
               left(coalesce(e.new_text, e.text), 400)
        FROM scored s JOIN emails e USING (message_id)
        ORDER BY s.semantic DESC
        LIMIT ?
        """,
        250,
    )
    # The semantic query is wider than 100 because some of its top rows were
    # already taken from the lexicon list.
    picked = [row for row in picked if row[0] == "lexicon"] + [
        row for row in picked if row[0] == "semantic"
    ][:100]
    seen = {row[1] for row in picked}
    for message_id, date, sender, subject, raw, semantic, preview in con.execute(
        """
        SELECT s.message_id, CAST(e.date_utc AS VARCHAR), e.sender, e.subject,
               s.name + s.sign2 + s.other, s.semantic,
               left(coalesce(e.new_text, e.text), 400)
        FROM scored s JOIN emails e USING (message_id)
        ORDER BY random()
        LIMIT 400
        """
    ).fetchall():
        if message_id in seen:
            continue
        picked.append(("random", message_id, date, sender, subject, raw, semantic, preview))
        if sum(1 for row in picked if row[0] == "random") >= 50:
            break

    with TO_LABEL.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["message_id", "split", "date", "sender", "subject", "lexicon_raw", "semantic", "label", "preview"]
        )
        for split, message_id, date, sender, subject, raw, semantic, preview in picked:
            preview = (preview or "").replace("\n", " ").replace("\r", " ")
            writer.writerow(
                [message_id, split, date, sender, subject or "", f"{raw:.3f}", f"{semantic:.3f}", "", preview]
            )
    print(f"  wrote {len(picked)} rows to {TO_LABEL.name}")


def _apply_labels(con):
    if not LABELS.exists():
        print("  no labels/labels.csv, classifier score stays 0")
        _write_classifier_report(None, 0)
        return
    labeled = []
    with LABELS.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("label") in ("0", "1") and row.get("message_id"):
                labeled.append((row["message_id"], int(row["label"]), row.get("split") or ""))
    if len(labeled) < 2 or len({item[1] for item in labeled}) < 2:
        print("  labels.csv needs both classes, classifier score stays 0")
        _write_classifier_report(None, len(labeled))
        return
    ids = [item[0] for item in labeled]
    labels = [item[1] for item in labeled]
    con.execute("DROP TABLE IF EXISTS label_ids")
    con.execute("CREATE TEMP TABLE label_ids (message_id VARCHAR)")
    con.executemany("INSERT INTO label_ids VALUES (?)", [(message_id,) for message_id in ids])
    fetched = dict(
        con.execute(
            """
            SELECT message_id, coalesce(new_text, text, '')
            FROM emails
            WHERE message_id IN (SELECT message_id FROM label_ids)
            """
        ).fetchall()
    )
    train_ids = [message_id for message_id in ids if message_id in fetched]
    train_texts = [fetched[message_id] for message_id in train_ids]
    train_labels = [label for message_id, label in zip(ids, labels) if message_id in fetched]
    random_rows = [
        (fetched[message_id], label)
        for message_id, label, split in labeled
        if split == "random" and message_id in fetched
    ]
    vectorizer, model, metrics = fit_classifier(train_texts, train_labels)
    if len(random_rows) >= 20 and len({label for _, label in random_rows}) == 2:
        _, _, random_metrics = fit_classifier(
            [text for text, _ in random_rows],
            [label for _, label in random_rows],
        )
    else:
        random_metrics = None
    _score_all(con, vectorizer, model)
    _write_uncertain(con, labeled)
    _write_classifier_report(metrics, len(train_ids), random_metrics)
    if metrics:
        print(
            f"  classifier CV precision {metrics['precision']:.2f} "
            f"recall {metrics['recall']:.2f} on {metrics['n']} labels"
        )


def _score_all(con, vectorizer, model):
    import pyarrow as pa

    cursor = con.execute("SELECT message_id, coalesce(new_text, text, '') FROM emails WHERE message_id IN (SELECT message_id FROM scored)")
    probs = []
    ids = []
    while True:
        chunk = cursor.fetchmany(2000)
        if not chunk:
            break
        chunk_ids = [row[0] for row in chunk]
        chunk_probs = predict_proba(vectorizer, model, [row[1] for row in chunk])
        ids.extend(chunk_ids)
        probs.extend(float(value) for value in chunk_probs)
    table = pa.table({"message_id": ids, "prob": probs})
    con.register("classifier_probs", table)
    con.execute(
        """
        UPDATE scored SET classifier = classifier_probs.prob
        FROM classifier_probs
        WHERE scored.message_id = classifier_probs.message_id
        """
    )
    con.unregister("classifier_probs")


def _write_uncertain(con, labeled):
    known = {message_id for message_id, _, _ in labeled}
    rows = con.execute(
        """
        SELECT s.message_id, CAST(e.date_utc AS VARCHAR), e.sender, e.subject, s.classifier,
               left(coalesce(e.new_text, e.text), 400)
        FROM scored s JOIN emails e USING (message_id)
        ORDER BY abs(s.classifier - 0.5), s.message_id
        LIMIT 80
        """
    ).fetchall()
    path = LABELS.parent / "uncertain.csv"
    written = 0
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["message_id", "date", "sender", "subject", "classifier", "label", "preview"])
        for message_id, date, sender, subject, prob, preview in rows:
            if message_id in known:
                continue
            preview = (preview or "").replace("\n", " ")
            writer.writerow([message_id, date, sender, subject or "", f"{prob:.3f}", "", preview])
            written += 1
            if written >= 30:
                break
    print(f"  wrote {written} uncertain rows for the next labeling round")


def _write_classifier_report(metrics, n_labels, random_metrics=None):
    REPORTS.mkdir(parents=True, exist_ok=True)
    lines = ["# Classifier", ""]
    if not metrics:
        lines.append(f"Trained labels: {n_labels}. Both classes and at least 20 labels are required.")
        lines.append("")
        lines.append("Until then every classifier score is 0, and the ranking uses lexicon and semantic only.")
    else:
        lines.append(f"Cross-validation on {metrics['n']} labels, {metrics['folds']} folds.")
        lines.append("")
        lines.append(f"- precision {metrics['precision']:.3f}")
        lines.append(f"- recall {metrics['recall']:.3f}")
        lines.append(f"- f1 {metrics['f1']:.3f}")
        lines.append("")
        if random_metrics:
            lines.append(
                f"Random-split check: precision {random_metrics['precision']:.3f}, "
                f"recall {random_metrics['recall']:.3f} on {random_metrics['n']} labels."
            )
        else:
            lines.append(
                "The random split does not have 20 labels of both classes yet, so this report uses all labels."
            )
    (REPORTS / "classifier.md").write_text("\n".join(lines) + "\n")


def _write_hit_counts(rows):
    counts = {}
    for row in rows:
        for hit in row["hits"]:
            counts[hit] = counts.get(hit, 0) + 1
    lines = ["# Lexicon hits", "", "Emails in scope with each family, before stage 4.", ""]
    lines.append("| Family | Emails |")
    lines.append("|---|---:|")
    for family, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| {family} | {count:,} |")
    if not counts:
        lines.append("| — | 0 |")
    (REPORTS / "lexicon_counts.md").write_text("\n".join(lines) + "\n")


def main():
    lexicon = compile_lexicon(load_yaml("lexicon.yaml"))
    schemes = load_yaml("schemes.yaml")
    con = connect()
    cache = _load_cache()
    rows = []
    pending = []
    hit_counts_source = []
    cursor = con.execute(
        """
        SELECT e.message_id, e.subject, e.new_text, e.text
        FROM scope s JOIN emails e USING (message_id)
        """
    )
    scanned = 0
    while True:
        chunk = cursor.fetchmany(2000)
        if not chunk:
            break
        for message_id, subject, new_text, full_text in chunk:
            parts = score_email(new_text, full_text, subject, lexicon)
            text = _embed_text(new_text, full_text)
            digest = _text_hash(text)
            cached = cache.get(message_id)
            if not text:
                semantic = 0.0
            elif cached and cached[0] == digest:
                semantic = cached[1]
            else:
                semantic = None
                pending.append((message_id, text, digest))
            rows.append(
                {
                    "message_id": message_id,
                    "name": parts["name"],
                    "sign2": parts["sign2"],
                    "other": parts["other"],
                    "hits": parts["hits"],
                    "fictional": parts["fictional"],
                    "conceal": parts["conceal"],
                    "semantic": semantic,
                }
            )
            hit_counts_source.append(parts)
        scanned += len(chunk)
        print(f"  lexicon {scanned:,}", flush=True)

    print(f"  embedding {len(pending):,} messages not in the cache", flush=True)
    _fill_semantic(pending, schemes, cache)
    for row in rows:
        if row["semantic"] is None:
            row["semantic"] = cache[row["message_id"]][1]

    _write_scored(con, rows)
    _write_hit_counts(hit_counts_source)
    lexicon_hits = sum(1 for row in rows if row["name"] or row["sign2"] or row["other"])
    _export_labels(con)
    _apply_labels(con)
    con.close()
    update_stats(lexicon_hits=lexicon_hits)
    print(f"stage 3 done: {lexicon_hits:,} emails with a lexicon hit, {len(rows):,} scored")


if __name__ == "__main__":
    main()
