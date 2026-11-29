import hashlib
import json
import subprocess
import sys

from material_utils import MATERIALS, ROOT


def main():
    paths = sorted(path for folder in ("figures", "code_snippets")
                   for path in (MATERIALS / folder).iterdir()
                   if path.suffix in (".png", ".pdf", ".svg"))
    before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    for script in ("static_figures.py", "result_figures.py", "render_code.py"):
        result = subprocess.run([sys.executable, str(MATERIALS / "scripts" / script)], cwd=ROOT,
                                capture_output=True, text=True)
        if result.returncode:
            print(result.stdout + result.stderr)
            raise SystemExit(result.returncode)
        print(script + ": completed", flush=True)
    after = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    changed = [name for name in before if before[name] != after[name]]
    record = {"files_checked": len(paths), "all_rendered_files_byte_identical": not changed,
              "changed_files": changed, "sha256": after, "pipeline_rerun": False}
    (MATERIALS / "reproduction/figure_regeneration.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({key: value for key, value in record.items() if key != "sha256"}, indent=2))
    if changed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
