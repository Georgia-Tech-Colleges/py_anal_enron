import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "report_materials/reproduction"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, default=Path.home() / "Downloads/inta6450-emails.zip")
    args = parser.parse_args()
    setting = re.search(r"^dataset:\s*(.+)$", (ROOT / "config/scope.yaml").read_text(), re.M).group(1)
    dataset = (ROOT / setting).resolve()
    with args.archive.open("rb") as handle:
        archive_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    dataset.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(args.archive) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        for entry in entries:
            path = Path(entry.filename)
            if path.parts[0] != "dataset" or ".." in path.parts or path.is_absolute():
                raise ValueError(f"Unexpected archive path: {entry.filename}")
            target = dataset.joinpath(*path.parts[1:])
            if target.exists():
                if target.stat().st_size != entry.file_size:
                    raise ValueError(f"Existing file differs in size: {target.name}")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, target.open("xb") as destination:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    destination.write(chunk)
            extracted += 1
        uncompressed_bytes = sum(entry.file_size for entry in entries)
    local = OUTPUT / "local"
    local.mkdir(parents=True, exist_ok=True)
    fields = set()
    message_ids = set()
    invalid = []
    files = sorted(dataset.glob("*.json"))
    with (local / "source_index.jsonl").open("w") as index:
        for path in files:
            try:
                payload = json.loads(path.read_text(errors="replace"))
                if not isinstance(payload, dict) or not isinstance(payload.get("headers", {}), dict):
                    raise ValueError("Expected a JSON object and dictionary headers")
                for key in ("from", "to", "cc"):
                    if payload.get(key) is not None and not isinstance(payload[key], list):
                        raise ValueError(f"Expected list: {key}")
                if payload.get("text") is not None and not isinstance(payload["text"], str):
                    raise ValueError("Expected string body")
                fields.update(payload)
                message_id = payload.get("messageId") or path.stem
                message_ids.add(message_id)
                index.write(json.dumps({"message_id": message_id, "path": str(path.relative_to(dataset)),
                                        "subject": payload.get("subject"), "date": payload.get("date")}) + "\n")
            except (ValueError, TypeError) as error:
                invalid.append({"path": path.name, "error": str(error)})
    summary = {
        "source": "Georgia Tech INTA 6450 course Data Access page",
        "course_url": "https://gatech.instructure.com/courses/542454/pages/data-access",
        "download_url": "https://s3.amazonaws.com/inta.gatech/inta6450-emails.zip",
        "archive": args.archive.name,
        "archive_bytes": args.archive.stat().st_size,
        "archive_sha256": archive_hash,
        "archive_files": len(entries),
        "uncompressed_bytes": uncompressed_bytes,
        "dataset_directory": setting,
        "archive_structure": "dataset/<32-character filename>.json",
        "json_files": len(files),
        "unique_message_ids": len(message_ids),
        "files_extracted_this_invocation": extracted,
        "json_fields": sorted(fields),
        "incompatible_files": invalid,
        "procedure": "ZipFile reads original members into the configured directory; existing files are not overwritten. JSON contents are not modified.",
    }
    (OUTPUT / "dataset.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
