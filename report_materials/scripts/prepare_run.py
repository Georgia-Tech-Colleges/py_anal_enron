import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "report_materials/reproduction"
PROJECT = OUTPUT / "local/run/project"


def main():
    if PROJECT.exists():
        raise SystemExit("Run copy already exists; refusing to overwrite its labels or results.")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", commit], cwd=ROOT, text=True).splitlines()
    source_hashes = {}
    for name in paths:
        if name.startswith(("src/", "config/", "labels/", "tests/")) or name in ("Makefile", "requirements.txt", "WORKFLOW.md", "README.md"):
            content = subprocess.check_output(["git", "show", f"{commit}:{name}"], cwd=ROOT)
            destination = PROJECT / (".original_tests/" + name[6:] if name.startswith("tests/") else name)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
            source_hashes[name] = hashlib.sha256(content).hexdigest()
    (PROJECT.parent / "enron_emails").symlink_to((ROOT.parent / "enron_emails").resolve(), target_is_directory=True)
    manifest = {
        "source_commit": commit,
        "previous_audit_commit": "65a9666da0a6ce9c1ade30234337b93ca7f19b40",
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "run_project": str(PROJECT.relative_to(ROOT)),
        "dataset_link": "../enron_emails -> configured sibling dataset (no duplicate extraction)",
        "source_sha256": source_hashes,
        "human_judgments": "Replay of committed labels only; no new human review or labels.",
        "stage6_policy": "Check all current top-50 IDs and subject/sender/hit metadata, plus all qualifying ranks. Report rejected-row rank differences; unchanged qualifying ranks make original selection invariant. Replay saved judgments only.",
    }
    (OUTPUT / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared isolated source and label copy at {PROJECT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
