import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "report_materials/reproduction"


def main():
    logs = OUTPUT / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    original = [sys.executable, "-m", "pip", "install", "--dry-run", "--retries", "0", "--timeout", "30",
                "--cache-dir", "data/pip_cache", "--extra-index-url", "https://download.pytorch.org/whl/cpu", "torch==2.15.0+cpu"]
    with (logs / "original_torch_requirement.log").open("w") as log:
        check = subprocess.run(original, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    print(f"Original Torch requirement check exit code: {check.returncode}", flush=True)
    command = [sys.executable, "-m", "pip", "install", "--cache-dir", "data/pip_cache", "--timeout", "120",
               "-r", "report_materials/reproduction/requirements-macos-intel.txt",
               "-r", "report_materials/reproduction/requirements-visualization.txt"]
    if (OUTPUT / "environment-freeze.txt").exists():
        command = [sys.executable, "-m", "pip", "install", "--cache-dir", "data/pip_cache", "--timeout", "120",
                   "-r", "report_materials/reproduction/environment-freeze.txt"]
    with (logs / "environment_install.log").open("a") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print((logs / "environment_install.log").read_text()[-8000:])
        raise SystemExit(result.returncode)
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    (OUTPUT / "environment-freeze.txt").write_text(freeze)
    hardware = {}
    for key in ("hw.memsize", "hw.physicalcpu", "hw.logicalcpu", "machdep.cpu.brand_string"):
        result = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True)
        hardware[key] = result.stdout.strip() if result.returncode == 0 else "unavailable"
    packages = {item.metadata["Name"]: item.version for item in importlib.metadata.distributions()}
    summary = {
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "operating_system": platform.system(),
        "macos_version": platform.mac_ver()[0],
        "architecture": platform.machine(),
        "hardware": hardware,
        "packages": dict(sorted(packages.items())),
        "original_torch_requirement_exit_code": check.returncode,
        "adjustment": "Separate Intel macOS requirements: Torch 2.2.2, NumPy 1.26.4, PyArrow 15.0.2, Sentence Transformers 3.4.1, Transformers 4.48.3. Original requirements and pipeline logic unchanged. Initial PyArrow 26 import failed because it requires NumPy 2.",
        "original_torch_requirement_command": " ".join(original).replace(str(ROOT), "."),
        "install_command": " ".join(command).replace(str(ROOT), "."),
    }
    (OUTPUT / "environment.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
