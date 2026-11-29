import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

from material_utils import MATERIALS, write_table


OUTPUT = MATERIALS / "reproduction"


def main():
    records = json.loads((OUTPUT / "stages.json").read_text())
    successful = [row for row in records if row["exit_code"] == 0]
    if [row["stage"] for row in successful] != [f"s{number}" for number in range(1, 7)]:
        raise ValueError("Expected one successful record for each of the six stages")
    total = sum(row["seconds"] for row in successful)
    stage3 = next(row["seconds"] for row in successful if row["stage"] == "s3")
    rows = [{"stage": row["stage"].upper(), "seconds": row["seconds"],
             "minutes": row["seconds"] / 60, "source": "reproduction/stages.json"}
            for row in successful]
    rows.append({"stage": "Successful stages combined", "seconds": total,
                 "minutes": total / 60, "source": "Sum of six recorded successful durations"})
    write_table("successful_stage_runtimes", rows)

    start = datetime.fromisoformat(successful[0]["started_utc"])
    finish = datetime.fromisoformat(successful[-1]["finished_utc"])
    first_attempt = min(datetime.fromisoformat(row["started_utc"]) for row in records)
    successful_span = (finish - start).total_seconds()
    attempt_span = (finish - first_attempt).total_seconds()
    tests = json.loads((OUTPUT / "tests.json").read_text())
    failed_collection = json.loads((OUTPUT / "tests_initial_collection.json").read_text())
    suite = ET.parse(OUTPUT / "test_results.xml").getroot().find("testsuite")
    fetch_log = (OUTPUT / "logs/model_download.log").read_text()
    fetch_times = re.findall(r"Fetching \d+ files:\s*100%[^\n\r]*\[(\d+:\d+)<", fetch_log)
    collection_log = (OUTPUT / "logs/default_test_collection.log").read_text()
    collection = re.search(r"\d+ tests collected in ([\d.]+)s", collection_log)
    failed_pipeline = [{"stage": row["stage"], "seconds": row["seconds"],
                        "minutes": row["seconds"] / 60, "source": row["log"]}
                       for row in records if row["exit_code"] != 0]
    failed_seconds = sum(row["seconds"] for row in failed_pipeline)
    summary = {
        "basis": "Calculated from existing saved logs and metadata; no pipeline, tests, downloads or renderers rerun",
        "successful_stages": rows[:-1],
        "successful_total_seconds": total,
        "successful_total_minutes": total / 60,
        "stage3_percentage_of_successful_runtime": 100 * stage3 / total,
        "successful_stage1_to_stage6_elapsed_seconds": successful_span,
        "successful_stage1_to_stage6_elapsed_minutes": successful_span / 60,
        "successful_interval_start_utc": start.isoformat(),
        "successful_interval_finish_utc": finish.isoformat(),
        "successful_interval_start_america_chicago": start.astimezone(ZoneInfo("America/Chicago")).isoformat(),
        "successful_interval_finish_america_chicago": finish.astimezone(ZoneInfo("America/Chicago")).isoformat(),
        "first_failed_stage1_attempt_to_stage6_elapsed_seconds": attempt_span,
        "first_failed_stage1_attempt_to_stage6_elapsed_minutes": attempt_span / 60,
        "elapsed_interval_scope": "Timestamp differences include gaps, inspection and adjustments between stage invocations; neither interval measures the full reproduction process",
        "complete_reproduction_seconds": None,
        "dataset_download": {"performed_during_reproduction": False, "historical_duration_seconds": None,
                             "note": "Pre-existing local course archive was used"},
        "dataset_extraction_seconds": None,
        "environment_setup_seconds": None,
        "model_file_fetch_progress_display": fetch_times[-1] if fetch_times else None,
        "model_fetch_timing_scope": "Whole-second progress-bar display for fetching 11 files only; complete download/model loading/checksum preparation duration was not recorded",
        "complete_model_preparation_seconds": None,
        "successful_unit_test_wrapper_seconds": tests["seconds"],
        "successful_pytest_xml_suite_seconds": float(suite.attrib["time"]),
        "collect_only_display_seconds": float(collection.group(1)) if collection else None,
        "failed_pipeline_attempts": failed_pipeline,
        "recorded_failed_pipeline_seconds": failed_seconds,
        "failed_test_collection_wrapper_seconds": failed_collection["seconds"],
        "other_failed_attempt_seconds": None,
        "figure_and_support_material_generation_seconds": None,
        "stage6_scope": "Saved reviewer-sheet retention, checklist merging, agreement calculation, selection and report/database writing; excludes original human review and preceding supporting alignment checks",
        "unavailable_timing_policy": "No estimates from filesystem timestamps, download throughput, progress percentages or conversation elapsed time",
    }
    (OUTPUT / "runtime_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    accounting = [
        ("Six successful stage invocations", total, "Measured subprocess durations; excludes setup and gaps"),
        ("Successful Stage 1 start to Stage 6 finish", successful_span, "Derived timestamp span; includes intervening gaps"),
        ("First failed Stage 1 start to Stage 6 finish", attempt_span, "Derived timestamp span; includes failed attempt and intervening gaps"),
        ("Complete reproduction process", None, "No complete start/end record"),
        ("Dataset download", None, "Not performed during reproduction; historical download duration unknown"),
        ("Dataset extraction and validation", None, "Completed, but no elapsed-time record"),
        ("Environment setup", None, "Install logs contain no total elapsed-time record"),
        ("Complete model preparation", None, "Fetch-only progress display recorded separately; loading/hashing not timed"),
        ("Successful unit tests", tests["seconds"], "Wrapper elapsed time for the 35-test invocation"),
        ("Failed Stage 1 invocation", failed_seconds, "Only failed computational-stage duration recorded"),
        ("Initial failed test collection", failed_collection["seconds"], "Collection errors; not a successful test run"),
        ("Other failures and troubleshooting", None, "No complete elapsed-time records"),
        ("Figure and supporting-material generation", None, "Successful generation/regeneration recorded without durations"),
    ]
    write_table("runtime_accounting", [{"activity": activity, "seconds": seconds,
                "minutes": seconds / 60 if seconds is not None else None, "scope": scope}
                for activity, seconds, scope in accounting])
    stage_lines = ["| Stage | Seconds | Minutes |", "| --- | ---: | ---: |"]
    for row in rows:
        stage_lines.append(f"| {row['stage']} | {row['seconds']:.3f} | {row['minutes']:.4f} |")
    text = f"""# Recorded runtime accounting

These values come only from saved execution records. No experimental stage, unit test, download or figure renderer was rerun to calculate them.

## Successful computational pipeline

{chr(10).join(stage_lines)}

Stage 3 accounts for **{100 * stage3 / total:.4f}%** of the six-stage combined runtime. The sum counts recorded subprocess wall times, not CPU time or the complete reproduction process. It excludes dataset preparation, dependency installation, model preparation, human review, intervening inspection and report-material generation.

Stage 6's {successful[-1]['seconds']:.3f} seconds cover replaying saved reviewer decisions: retaining filled sheets, merging checklists, calculating agreement, selecting records and writing outputs. Original human review time and the preceding supporting alignment checks are not included or timed.

## Recorded timestamp intervals

- Successful Stage 1 start: `{summary['successful_interval_start_america_chicago']}`.
- Stage 6 finish: `{summary['successful_interval_finish_america_chicago']}`.
- Their elapsed span is **{successful_span:.3f} seconds ({successful_span / 60:.4f} minutes)**, including gaps between invocations.
- Starting instead at the first failed Stage 1 attempt gives **{attempt_span:.3f} seconds ({attempt_span / 60:.4f} minutes)**.
- Neither span is the total reproduction process: earlier dataset/environment/model preparation and later report generation fall outside it. No full-process start/end record exists.

## Other recorded and unavailable timings

{(MATERIALS / 'tables/runtime_accounting.md').read_text()}

The model log's completed file-fetch progress bar displays **`{summary['model_file_fetch_progress_display']}`** for fetching 11 files. This is a whole-second display for that operation, not a precise total for model preparation, loading or hashing.

The successful test wrapper recorded **{tests['seconds']:.3f} seconds**; pytest's XML suite reports **{summary['successful_pytest_xml_suite_seconds']:.3f} seconds** for its narrower timing scope. The collection-only diagnostic separately reports **{summary['collect_only_display_seconds']} seconds** and did not execute the tests.

The failed Stage 1 invocation recorded **{failed_seconds:.3f} seconds**. Initial failed test collection recorded **{failed_collection['seconds']:.3f} seconds**. These do not measure all troubleshooting: the original Torch compatibility failure, alignment gate and supporting-runner error lack elapsed-time records. No complete total for failed work can be established.

Sources: `stages.json`, `tests.json`, `tests_initial_collection.json`, `test_results.xml`, `logs/model_download.log`, and `logs/default_test_collection.log`. Dataset/environment scripts and manifests confirm that their complete durations were not recorded. File modification times and download throughput were not used as timing estimates.

Regenerate this accounting only: `.venv-py311/bin/python report_materials/scripts/summarize_runtime.py`.
"""
    (OUTPUT / "runtime_summary.md").write_text(text)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
