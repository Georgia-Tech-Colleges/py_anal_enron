# Reproduction issues and remaining interpretation

| issue | status | finding |
| --- | --- | --- |
| Historical reports | Partly resolved | Fresh execution artifacts now exist; uncommitted historical reports are still unavailable. |
| Classifier metrics | Documented values not reproduced | Current precision/recall/F1 are in documented_vs_reproduced.csv. All saved lexical and semantic feature values match at recorded three-decimal precision; missing historical environment/fold predictions prevent identifying the cause of classifier drift. |
| Paper email descriptions | Confirmed discrepancy | Original course JSONs locate all five saved selections. Four paper subject descriptions do not match those saved records; exact-title search is recorded separately. Absence does not prove fabrication. |
| Identical reviewer files | Confirmed; independence unverified | Byte-identical: True. Separate independent human activity requires team confirmation. |
| Time kappa | Confirmed | All saved time answers are Y; kappa is undefined, not 1.000. |
| Training versus conduct | Confirmed | 8 training-positive records have conduct=N in saved final review. |
| Positive label meaning | Unresolved | The repository does not establish whether label 1 means topic relevance or all four wrongdoing criteria. |
| TF-IDF leakage | Confirmed; unchanged | fit_transform occurs before cross_val_predict in src/classify.py:14-21. |
| Related messages across folds | Confirmed in current split | 9 repeated normalized subjects cross default CV folds; see the generated table. Grouping by subject itself remains approximate. |
| Empty training text | Confirmed; unchanged | 9 labeled inputs are empty. Classifier COALESCE does not fall back from an empty authored string to the full body. |
| Sender diversity | Confirmed; unchanged | min_senders adds a warning after greedy selection; it does not constrain candidate choice. |
| Thread reconstruction | Confirmed; unchanged | Normalized subjects are group keys; In-Reply-To/References are not used. |
| Workload reduction | Unsupported labor claim | Saved completed labels and review records cover 244 distinct IDs. Neither wall-clock human time nor a manual-review baseline was recorded. |
| Ranking weight optimization | Unresolved | Weights are fixed YAML values; no optimization history or evaluation is present. |
| Semantic cache | Confirmed; unchanged | Cache stores scalar margins indexed by message/text hashes, without model/reference fingerprints. This reproduction started without the score cache and records model revision separately. |
| Review alignment | Selection replay supported | Candidate membership matches: True; metadata matches: True; changed ranks: 16; qualified ranks unchanged: True. Original Stage 6 does not validate alignment. |
| Unseeded sampling | Confirmed; unchanged | Stage 3 uses ORDER BY random() for new blank labeling queues. |
| Original-email provenance | Enhanced in support materials | Original pipeline still omits raw paths. Supporting tables join saved/current IDs to original JSON filenames and SHA-256 values; complete bodies remain ignored. |
| Timezone | Recorded; behavior unchanged | DuckDB used America/Chicago. Date-only TIMESTAMPTZ boundaries depend on session timezone; the original code does not explicitly set UTC. |

No methodological changes were made to the original implementation.
