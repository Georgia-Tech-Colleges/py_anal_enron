| stage | command | seconds | exit_code | input_count | output_count | status | log |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 3.3607461630003854 | 1 | unavailable | unavailable | Failed attempt | report_materials/reproduction/logs/s1.log |
| s1 | .venv-py311/bin/python -u -m src.s1_prepare | 256.73835017500005 | 0 | 251734 | 242552 | Completed | report_materials/reproduction/logs/s1.log |
| s2 | .venv-py311/bin/python -u -m src.s2_scope | 1.2115107240001635 | 0 | 242552 | 89580 | Completed | report_materials/reproduction/logs/s2.log |
| s3 | .venv-py311/bin/python -u -m src.s3_score | 2596.519030997 | 0 | 89580 | 89580 | Completed | report_materials/reproduction/logs/s3.log |
| s4 | .venv-py311/bin/python -u -m src.s4_lookalike | 6.634861455000646 | 0 | 89580 | 85589 | Completed | report_materials/reproduction/logs/s4.log |
| s5 | .venv-py311/bin/python -u -m src.s5_rank | 1.9727942970002914 | 0 | 85589 | 50 | Completed | report_materials/reproduction/logs/s5.log |
| s6 | .venv-py311/bin/python -u -m src.s6_review | 2.2811383139996906 | 0 | 50 | 5 | Completed | report_materials/reproduction/logs/s6.log |
