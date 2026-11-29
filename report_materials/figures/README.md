# Generated figures and suggested factual captions

All figures are produced by executable code. PNGs use 300 DPI; PDF and SVG are vector exports.

## figure01_pipeline_architecture

Implemented six-stage workflow. Blue boxes show automated processing and green boxes show human inputs. The dashed labeling loop is optional; its presence does not establish completed additional labeling rounds.

Command: `.venv-py311/bin/python report_materials/scripts/static_figures.py`

Files: `report_materials/figures/figure01_pipeline_architecture.png`, `report_materials/figures/figure01_pipeline_architecture.pdf`, `report_materials/figures/figure01_pipeline_architecture.svg`

Sources: `src/s1_prepare.py`; `src/s2_scope.py`; `src/s3_score.py`; `src/s4_lookalike.py`; `src/s5_rank.py`; `src/s6_review.py`; `Makefile`; `config/review.yaml`

## figure02_pipeline_funnel

Counts queried from the reproduced database and dataset manifest. Blue rows count email records and purple rows count normalized-subject representatives. Stage 4 flags rows rather than deleting them. Saved judgments are replayed for the last two rows. All candidate IDs and qualifying ranks match; changed ranks among rejected rows do not affect selection. Corpus reduction is not measured human workload reduction.

Command: `.venv-py311/bin/python report_materials/scripts/result_figures.py`

Files: `report_materials/figures/figure02_pipeline_funnel.png`, `report_materials/figures/figure02_pipeline_funnel.pdf`, `report_materials/figures/figure02_pipeline_funnel.svg`

Sources: `report_materials/tables/pipeline_funnel.csv`; `report_materials/reproduction/dataset.json`; `report_materials/reproduction/review_alignment.json`

## figure03_communication_network

Stage 2 communication ego graph reconstructed from date-plausible emails. Its 1,802 nodes and 2,890 undirected edges yield an exactly matching admitted participant set and neighbor weights. Displayed: 25 addresses and 90 edges, selected by the rule in network.json. Colors show configured seed roles; circles allow expansion, squares do not, and triangles are admitted neighbors. Widths encode message counts and sizes encode displayed weighted degree logarithmically. Communication is not a wrongdoing label.

Command: `.venv-py311/bin/python report_materials/scripts/result_figures.py`

Files: `report_materials/figures/figure03_communication_network.png`, `report_materials/figures/figure03_communication_network.pdf`, `report_materials/figures/figure03_communication_network.svg`

Sources: `Isolated DuckDB emails, seed_address, seed_mailbox, people`; `config/scope.yaml`; `src/s2_scope.py:60-105`; `report_materials/reproduction/network.json`

## figure04_candidate_score_components

Weighted contributions for the six highest-ranked reproduced candidates. Lexical points are clipped at eight and normalized before weighting; concealment counts only with positive retained lexical points. All 50 candidate component sums were checked against stored composite scores. Scores are ranking values, not calibrated probabilities of wrongdoing.

Command: `.venv-py311/bin/python report_materials/scripts/result_figures.py`

Files: `report_materials/figures/figure04_candidate_score_components.png`, `report_materials/figures/figure04_candidate_score_components.pdf`, `report_materials/figures/figure04_candidate_score_components.svg`

Sources: `report_materials/tables/candidate_score_components.csv`; `config/weights.yaml`; `src/rank.py:19-36`; `src/s5_rank.py:42-50`

## figure05_repository_architecture

Repository structure obtained from git ls-files, with ignored default output/cache paths identified through git check-ignore. This run's database and reports live in the ignored report_materials/reproduction/local copy. New report_materials files are supporting reproduction code, separate from the original pipeline.

Command: `.venv-py311/bin/python report_materials/scripts/static_figures.py`

Files: `report_materials/figures/figure05_repository_architecture.png`, `report_materials/figures/figure05_repository_architecture.pdf`, `report_materials/figures/figure05_repository_architecture.svg`

Sources: `git ls-files`; `git check-ignore`; `.gitignore`

## figure06_saved_training_labels

Distribution in the committed training CSV by sampling source. These are saved annotations, not newly generated labels or independent ground truth. The blank row is the Fatboy benchmark; all positive labels occur in the lexical sample.

Command: `.venv-py311/bin/python report_materials/scripts/result_figures.py`

Files: `report_materials/figures/figure06_saved_training_labels.png`, `report_materials/figures/figure06_saved_training_labels.pdf`, `report_materials/figures/figure06_saved_training_labels.svg`

Sources: `labels/labels.csv`; `report_materials/tables/training_label_distribution.csv`

## figure07_execution_times

One observed successful invocation per executed stage on the recorded Intel Mac environment. Model download and environment setup are excluded; Stage 3 begins without a semantic score cache. Failed attempts remain in the execution table. These are observations, not a controlled hardware benchmark.

Command: `.venv-py311/bin/python report_materials/scripts/result_figures.py`

Files: `report_materials/figures/figure07_execution_times.png`, `report_materials/figures/figure07_execution_times.pdf`, `report_materials/figures/figure07_execution_times.svg`

Sources: `report_materials/reproduction/stages.json`; `report_materials/reproduction/environment.json`

## Suggested placement

Section 3: pipeline architecture and quantitative funnel; add the network or score breakdown if space permits. Appendix A: repository diagram and two or three short source excerpts. Saved-label distribution and single-run timings are optional supporting figures. The entire image catalog need not appear in the paper.
