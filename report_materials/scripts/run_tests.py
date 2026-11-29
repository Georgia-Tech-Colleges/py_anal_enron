import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "report_materials/reproduction"


def main():
    command = [sys.executable, "-m", "pytest", "-q", "tests", "--junitxml=report_materials/reproduction/test_results.xml"]
    start = time.perf_counter()
    with (OUTPUT / "logs/tests.log").open("w") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    suite = ET.parse(OUTPUT / "test_results.xml").getroot().find("testsuite")
    tests = int(suite.attrib["tests"])
    failed = int(suite.attrib["failures"])
    errors = int(suite.attrib["errors"])
    skipped = int(suite.attrib["skipped"])
    summary = {"command": ".venv-py311/bin/python -m pytest -q tests --junitxml=report_materials/reproduction/test_results.xml",
               "tests": tests, "passed": tests - failed - errors - skipped,
               "failed": failed, "errors": errors, "skipped": skipped,
               "seconds": time.perf_counter() - start, "exit_code": result.returncode}
    (OUTPUT / "tests.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print((OUTPUT / "logs/tests.log").read_text())
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
