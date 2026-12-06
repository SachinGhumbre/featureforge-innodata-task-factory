.PHONY: setup test generate validate mutate report

setup:
	python -m pip install -r requirements.txt
	python -m pip install -e .

test:
	pytest tests/ -v

generate:
	featureforge run

validate:
	featureforge validate

mutate:
	featureforge mutate

report:
	featureforge report
