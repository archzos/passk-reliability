.PHONY: install test dry-run run dashboard ci-gate

install:
	pip install -e '.[dev]'

test:
	python3.12 -m pytest

dry-run:
	python3.12 -m passk_reliability.cli run --config config/reliability_config.json --dry-run

run:
	python3.12 -m passk_reliability.cli run \
		--config config/reliability_config.json \
		--agent generic:./examples/run_custom_agent.py \
		--k 8 \
		--task-suite ./examples/generic_task_suite.yaml \
		--output-db report/results.duckdb

dashboard:
	python3.12 -m passk_reliability.cli dashboard --db report/results.duckdb --serve

ci-gate:
	python3.12 -m passk_reliability.cli ci-gate \
		--db report/results.duckdb \
		--min-passk-rate 0.70 \
		--max-flakiness-index 0.15
