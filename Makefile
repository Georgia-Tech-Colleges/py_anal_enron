PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: venv s1 s2 s3 s4 s5 s6 s6-export test score all

.venv/bin/python:
	python3 -m venv .venv
	$(PIP) install --default-timeout=600 --retries 5 -r requirements.txt

venv: .venv/bin/python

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
