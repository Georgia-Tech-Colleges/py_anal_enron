s1: .venv/bin/python
	$(PY) -m src.s1_prepare

s2: .venv/bin/python
	$(PY) -m src.s2_scope

s3: .venv/bin/python
	$(PY) -m src.s3_score

s4: .venv/bin/python
	$(PY) -m src.s4_lookalike

s5: .venv/bin/python
	$(PY) -m src.s5_rank

s6-export: .venv/bin/python
	$(PY) -m src.s6_review export

s6: .venv/bin/python
	$(PY) -m src.s6_review

test: .venv/bin/python
	$(PY) -m pytest -q

score: s3 s4 s5

all: s1 s2 score s6
