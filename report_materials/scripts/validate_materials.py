import csv
import hashlib
import json
import subprocess
from pathlib import Path

import duckdb
from PIL import Image, ImageChops

from material_utils import MATERIALS, ROOT


def main():
    manifest = json.loads((MATERIALS / "reproduction/run_manifest.json").read_text())
    for name, expected in manifest["source_sha256"].items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Original source/configuration/label changed: {name}")
        if name.startswith(("src/", "config/")) or name in ("labels/labels.csv", "labels/review_r1.csv", "labels/review_r2.csv", "labels/review_resolved.csv"):
            copy = MATERIALS / "reproduction/local/run/project" / name
            if hashlib.sha256(copy.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Protected isolated source or human judgments changed: {name}")
    snippets = json.loads((MATERIALS / "code_snippets/manifest.json").read_text())
    for snippet in snippets:
        source = (ROOT / snippet["source"]).read_text().splitlines(keepends=True)
        expected = "".join(source[snippet["first_line"] - 1:snippet["last_line"]])
        if (ROOT / snippet["text"]).read_text() != expected:
            raise ValueError(f"Nonverbatim source excerpt: {snippet['name']}")
    figures = json.loads((MATERIALS / "figures/manifest.json").read_text())
    for name, figure in figures.items():
        if not (ROOT / figure["script"]).is_file():
            raise ValueError(f"Missing figure script: {name}")
        for filename in figure["files"]:
            if not (ROOT / filename).is_file() or (ROOT / filename).stat().st_size == 0:
                raise ValueError(f"Missing figure artifact: {filename}")
    images = [path for path in MATERIALS.rglob("*.png") if "local" not in path.parts]
    image_checks = []
    for path in images:
        with Image.open(path) as image:
            dpi = image.info.get("dpi", (0, 0))
            if min(dpi) < 299:
                raise ValueError(f"Image below 300-DPI rounding tolerance: {path.name}")
            if min(image.size) < 250:
                raise ValueError(f"Unexpectedly small image: {path.name}")
            if path.parent.name == "code_snippets":
                rgb = image.convert("RGB")
                bounds = ImageChops.difference(rgb, Image.new("RGB", rgb.size, "white")).getbbox()
                if bounds and rgb.width - bounds[2] < 8:
                    raise ValueError(f"Code may be clipped at right edge: {path.name}")
            image_checks.append({"file": str(path.relative_to(ROOT)), "pixels": list(image.size), "dpi": list(dpi)})
    with (MATERIALS / "tables/candidate_score_components.csv").open(newline="") as handle:
        components = list(csv.DictReader(handle))
    if any(abs(float(row["component_sum_error"])) > 1e-10 for row in components):
        raise ValueError("Composite score validation failed")
    network = json.loads((MATERIALS / "reproduction/network.json").read_text())
    if not network["participant_set_and_neighbor_weights_match"]:
        raise ValueError("Network participant reconstruction differs")
    alignment = json.loads((MATERIALS / "reproduction/review_alignment.json").read_text())
    with (MATERIALS / "tables/pipeline_funnel.csv").open(newline="") as handle:
        funnel = list(csv.DictReader(handle))
    if not alignment["selection_replay_supported"] and any(row["step"] in ("Checklist qualified", "Final selection") for row in funnel):
        raise ValueError("Unsupported final transition in reproduced funnel")
    with (MATERIALS / "tables/evidence_provenance.csv").open(newline="") as handle:
        evidence = list(csv.DictReader(handle))
    for row in evidence:
        original = MATERIALS / "reproduction/local/evidence" / ("saved_pick_" + row["saved_pick"]) / Path(row["source_json"]).name
        if hashlib.sha256(original.read_bytes()).hexdigest() != row["source_sha256"]:
            raise ValueError("Original evidence JSON checksum differs")
        payload = json.loads(original.read_bytes())
        body = original.parent / "body.txt"
        if body.read_bytes().decode() != (payload.get("text") or ""):
            raise ValueError("Extracted original body differs from course JSON text")
        for field in ("saved_subject_matches_original", "saved_sender_matches_original", "saved_timestamp_same_instant", "original_header_matches_json_timestamp"):
            if row[field] != "True":
                raise ValueError(f"Evidence metadata does not match: {field}")
    saved = json.loads((MATERIALS / "reproduction/saved_records_summary.json").read_text())
    with duckdb.connect(str(MATERIALS / "reproduction/local/run/project/data/enron.duckdb"), read_only=True) as connection:
        selected = [row[0] for row in connection.execute("SELECT message_id FROM final_five ORDER BY pick").fetchall()]
    if selected != saved["saved_selection_ids"]:
        raise ValueError("Replayed final selection differs from saved records")
    untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, text=True).splitlines()
    for filename in untracked:
        if "/local/" in filename or filename.endswith((".duckdb", ".parquet", ".zip", ".safetensors")) or ".venv" in filename:
            raise ValueError(f"Large/local artifact is not ignored: {filename}")
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    if branch != "snigdha-nov-28-work":
        raise ValueError("Wrong working branch")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    master = subprocess.check_output(["git", "rev-parse", "master"], cwd=ROOT, text=True).strip()
    if master != manifest["source_commit"]:
        raise ValueError("Master changed from the recorded baseline")
    subprocess.run(["git", "merge-base", "--is-ancestor", manifest["source_commit"], head], cwd=ROOT, check=True)
    subprocess.run(["git", "diff", "--exit-code", manifest["source_commit"], head, "--", *manifest["source_sha256"]], cwd=ROOT, check=True)
    status = subprocess.check_output(["git", "status", "--short", "--branch"], cwd=ROOT, text=True)
    changes_path = MATERIALS / "reproduction/changes_summary.json"
    material_files = [name for name in untracked if name != str(changes_path.relative_to(ROOT))]
    changes = {"record_scope": "Working-tree snapshot when supporting validation last ran; not live Git status", "status": status, "head": head, "master": master,
               "report_commits_since_source": int(subprocess.check_output(["git", "rev-list", "--count", manifest["source_commit"] + "..HEAD"], cwd=ROOT, text=True)), "tracked_modifications": subprocess.check_output(["git", "diff", "--name-only"], cwd=ROOT, text=True).splitlines(),
               "new_material_files": len(material_files) + 1, "new_material_bytes_excluding_this_summary": sum((ROOT / name).stat().st_size for name in material_files),
               "original_source_config_labels_tests_unchanged": True,
               "raw_data_database_model_environment_ignored": True}
    changes_path.write_text(json.dumps(changes, indent=2) + "\n")
    result = {"source_and_label_hashes_unchanged": True, "verbatim_excerpts": len(snippets),
              "score_components_verified": len(components), "network_participants_verified": True,
              "review_alignment_exact": alignment["matches"], "selection_replay_supported": alignment["selection_replay_supported"], "unsupported_final_funnel_transition": False,
              "figures": len(figures), "images": image_checks, "large_local_artifacts_ignored": True,
              "branch": branch, "source_commit": manifest["source_commit"], "validated_head": head,
              "head_is_source_commit": head == manifest["source_commit"], "master_unchanged": True,
              "original_evidence_verified": len(evidence), "replayed_selection_matches_saved": True}
    (MATERIALS / "reproduction/validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "images"}, indent=2))


if __name__ == "__main__":
    main()
