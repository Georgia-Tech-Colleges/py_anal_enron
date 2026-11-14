"""Stage 4. Flag look-alikes and drop sign-2 points that lack a fictional cue."""

import pyarrow as pa

from src.common import connect, load_yaml, update_stats
from src.lexicon import kept_raw
from src.lookalike import compile_rules, lookalike_reason


def main():
    rules = compile_rules(load_yaml("lookalike.yaml"))
    con = connect()
    cursor = con.execute(
        """
        SELECT s.message_id, s.name, s.sign2, s.other, s.fictional, s.hits,
               s.conceal, s.semantic, s.classifier,
               e.sender, e.subject, e.new_text
        FROM scored s JOIN emails e USING (message_id)
        """
    )
    ids = []
    kept = []
    reasons = []
    eligible = []
    flagged = 0
    sign2_zeroed = 0
    while True:
        chunk = cursor.fetchmany(2000)
        if not chunk:
            break
        for row in chunk:
            (
                message_id, name, sign2, other, fictional, hits,
                conceal, semantic, classifier, sender, subject, body,
            ) = row
            parts = {"name": name, "sign2": sign2, "other": other}
            raw = kept_raw(parts, fictional)
            if sign2 and not fictional:
                sign2_zeroed += 1
            reason = lookalike_reason(sender, subject, body, rules)
            ids.append(message_id)
            kept.append(raw)
            reasons.append(reason)
            eligible.append(reason is None)
            if reason:
                flagged += 1

    table = pa.table(
        {
            "message_id": ids,
            "lexicon_kept": kept,
            "lookalike": reasons,
            "rank_eligible": eligible,
        }
    )
    con.register("filter_batch", table)
    con.execute(
        """
        CREATE OR REPLACE TABLE filtered AS
        SELECT s.message_id, s.name, s.sign2, s.other, s.hits, s.fictional,
               s.conceal, s.semantic, s.classifier,
               f.lexicon_kept, f.lookalike, f.rank_eligible
        FROM scored s JOIN filter_batch f USING (message_id)
        """
    )
    con.unregister("filter_batch")
    eligible_count = con.execute("SELECT count(*) FROM filtered WHERE rank_eligible").fetchone()[0]
    con.close()
    update_stats(lookalikes=flagged, eligible=eligible_count, sign2_zeroed=sign2_zeroed)
    print(
        f"stage 4 done: {flagged:,} look-alikes, {sign2_zeroed:,} sign-2 scores zeroed, "
        f"{eligible_count:,} still eligible"
    )


if __name__ == "__main__":
    main()
