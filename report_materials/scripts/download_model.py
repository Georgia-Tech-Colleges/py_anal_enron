import hashlib
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
os.environ["HF_HOME"] = str(ROOT / "data/model_cache")


def main():
    from huggingface_hub import snapshot_download
    from sentence_transformers import SentenceTransformer

    record = ROOT / "report_materials/reproduction/model.json"
    revision = json.loads(record.read_text())["revision"] if record.exists() else "main"
    snapshot = Path(snapshot_download("sentence-transformers/all-MiniLM-L6-v2", revision=revision,
                                      allow_patterns=["*.json", "*.txt", "*.safetensors"]))
    reference = snapshot.parent.parent / "refs/main"
    reference.parent.mkdir(exist_ok=True)
    reference.write_text(snapshot.name)
    model = SentenceTransformer(str(snapshot), device="cpu")
    files = {}
    for path in sorted(snapshot.rglob("*")):
        if path.is_file():
            with path.open("rb") as handle:
                files[str(path.relative_to(snapshot))] = hashlib.file_digest(handle, "sha256").hexdigest()
    summary = {"model": "sentence-transformers/all-MiniLM-L6-v2", "revision": snapshot.name,
               "embedding_dimensions": model.get_sentence_embedding_dimension(), "max_sequence_length": model.max_seq_length,
               "device": str(model.device), "file_sha256": files,
               "cache": "data/model_cache", "pipeline_loading": "Original model name resolved from this cache, with HF_HUB_OFFLINE=1. Subsequent preparation pins the recorded revision and its project-local main cache reference."}
    record.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
