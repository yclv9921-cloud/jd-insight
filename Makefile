.PHONY: check select prepare annotation extract regex evaluate analyze

check:
	python run.py check

select:
	python src/select_china_ai_jobs.py --total 300 --seed 42

prepare:
	python run.py prepare

annotation:
	python run.py annotation --n 60

extract:
	python run.py extract

regex:
	python run.py regex

evaluate:
	python run.py evaluate

analyze:
	python run.py analyze
