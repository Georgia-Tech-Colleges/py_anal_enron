# Recorded runtime accounting

These values come only from saved execution records. No experimental stage, unit test, download or figure renderer was rerun to calculate them.

## Successful computational pipeline

| Stage | Seconds | Minutes |
| --- | ---: | ---: |
| S1 | 256.738 | 4.2790 |
| S2 | 1.212 | 0.0202 |
| S3 | 2596.519 | 43.2753 |
| S4 | 6.635 | 0.1106 |
| S5 | 1.973 | 0.0329 |
| S6 | 2.281 | 0.0380 |
| Successful stages combined | 2865.358 | 47.7560 |

Stage 3 accounts for **90.6176%** of the six-stage combined runtime. The sum counts recorded subprocess wall times, not CPU time or the complete reproduction process. It excludes dataset preparation, dependency installation, model preparation, human review, intervening inspection and report-material generation.

Stage 6's 2.281 seconds cover replaying saved reviewer decisions: retaining filled sheets, merging checklists, calculating agreement, selecting records and writing outputs. Original human review time and the preceding supporting alignment checks are not included or timed.

## Recorded timestamp intervals

- Successful Stage 1 start: `2026-11-28T18:29:34.062677-06:00`.
- Stage 6 finish: `2026-11-28T19:20:06.640046-06:00`.
- Their elapsed span is **3032.577 seconds (50.5430 minutes)**, including gaps between invocations.
- Starting instead at the first failed Stage 1 attempt gives **3215.913 seconds (53.5985 minutes)**.
- Neither span is the total reproduction process: earlier dataset/environment/model preparation and later report generation fall outside it. No full-process start/end record exists.

## Other recorded and unavailable timings

| activity | seconds | minutes | scope |
| --- | --- | --- | --- |
| Six successful stage invocations | 2865.3576859620007 | 47.75596143270001 | Measured subprocess durations; excludes setup and gaps |
| Successful Stage 1 start to Stage 6 finish | 3032.577369 | 50.54295615 | Derived timestamp span; includes intervening gaps |
| First failed Stage 1 start to Stage 6 finish | 3215.912572 | 53.59854286666667 | Derived timestamp span; includes failed attempt and intervening gaps |
| Complete reproduction process | unavailable | unavailable | No complete start/end record |
| Dataset download | unavailable | unavailable | Not performed during reproduction; historical download duration unknown |
| Dataset extraction and validation | unavailable | unavailable | Completed, but no elapsed-time record |
| Environment setup | unavailable | unavailable | Install logs contain no total elapsed-time record |
| Complete model preparation | unavailable | unavailable | Fetch-only progress display recorded separately; loading/hashing not timed |
| Successful unit tests | 5.04096496000011 | 0.0840160826666685 | Wrapper elapsed time for the 35-test invocation |
| Failed Stage 1 invocation | 3.3607461630003854 | 0.05601243605000642 | Only failed computational-stage duration recorded |
| Initial failed test collection | 24.96707494500015 | 0.4161179157500025 | Collection errors; not a successful test run |
| Other failures and troubleshooting | unavailable | unavailable | No complete elapsed-time records |
| Figure and supporting-material generation | unavailable | unavailable | Successful generation/regeneration recorded without durations |


The model log's completed file-fetch progress bar displays **`00:04`** for fetching 11 files. This is a whole-second display for that operation, not a precise total for model preparation, loading or hashing.

The successful test wrapper recorded **5.041 seconds**; pytest's XML suite reports **3.865 seconds** for its narrower timing scope. The collection-only diagnostic separately reports **0.81 seconds** and did not execute the tests.

The failed Stage 1 invocation recorded **3.361 seconds**. Initial failed test collection recorded **24.967 seconds**. These do not measure all troubleshooting: the original Torch compatibility failure, alignment gate and supporting-runner error lack elapsed-time records. No complete total for failed work can be established.

Sources: `stages.json`, `tests.json`, `tests_initial_collection.json`, `test_results.xml`, `logs/model_download.log`, and `logs/default_test_collection.log`. Dataset/environment scripts and manifests confirm that their complete durations were not recorded. File modification times and download throughput were not used as timing estimates.

Regenerate this accounting only: `.venv-py311/bin/python report_materials/scripts/summarize_runtime.py`.
