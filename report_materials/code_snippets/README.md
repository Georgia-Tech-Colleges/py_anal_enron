# Exact source excerpt catalog

These are contiguous, unmodified source ranges. Line numbers and source commit are printed on each PNG; hashes and plaintext filenames are in manifest.json. No lines inside a selected range are omitted.

| excerpt | source | lines | function | commit | image |
| --- | --- | --- | --- | --- | --- |
| 01_normalization_md5 | src/textutil.py | 24-33 | normalize_text / body_hash | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/01_normalization_md5.png |
| 02_email_fields | src/s1_prepare.py | 37-58 | _row | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/02_email_fields.png |
| 03_scope_sql | src/s2_scope.py | 198-219 | main (scope SQL) | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/03_scope_sql.png |
| 04_network_weights_neighbors | src/s2_scope.py | 81-105 | _neighbors | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/04_network_weights_neighbors.png |
| 05_semantic_similarity | src/s3_score.py | 77-92 | _fill_semantic | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/05_semantic_similarity.png |
| 06_tfidf_logistic_cv | src/classify.py | 14-32 | fit_classifier | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/06_tfidf_logistic_cv.png |
| 07_lookalike_rules | src/lookalike.py | 20-32 | lookalike_reason | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/07_lookalike_rules.png |
| 08_composite_score | src/rank.py | 19-36 | lexicon_unit / final_score | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/08_composite_score.png |
| 09_final_selection | src/review_util.py | 76-107 | pick_final | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/09_final_selection.png |
| 10_make_targets | Makefile | 12-38 | stage targets | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/10_make_targets.png |
| 11_scope_parameters | config/scope.yaml | 8-24 | date and threshold settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/11_scope_parameters.png |
| 12_ranking_weights | config/weights.yaml | 4-13 | ranking settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/12_ranking_weights.png |
| 13_review_parameters | config/review.yaml | 11-24 | checklist and selection settings | 65a9666da0a6ce9c1ade30234337b93ca7f19b40 | report_materials/code_snippets/13_review_parameters.png |

Regenerate: `.venv-py311/bin/python report_materials/scripts/render_code.py`.
