import json
import sys

import duckdb

from material_utils import MATERIALS, ROOT

sys.path.insert(0, str(ROOT))
from src.s6_review import _export_reviewer


def main():
    alignment = json.loads((MATERIALS / "reproduction/review_alignment.json").read_text())
    if alignment["selection_replay_supported"]:
        print("Membership, metadata and qualified ranks support replay; no additional sheets needed for computational replay.")
        return
    directory = MATERIALS / "reproduction/local/fresh_review"
    directory.mkdir(parents=True, exist_ok=True)
    database = MATERIALS / "reproduction/local/run/project/data/enron.duckdb"
    with duckdb.connect(str(database), read_only=True) as connection:
        for filename in ("review_r1.csv", "review_r2.csv"):
            _export_reviewer(connection, directory / filename, False)
    summary = {"source": "Current reproduced top_threads and original src.s6_review._export_reviewer",
               "location": str(directory.relative_to(ROOT)), "decisions": "Blank; no human answers manufactured",
               "original_saved_sheets": "Unchanged; new templates are separate ignored local files"}
    (MATERIALS / "reproduction/fresh_review_export.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
