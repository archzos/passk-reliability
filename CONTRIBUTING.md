# Contributing to passk-reliability

Thanks for contributing. This project focuses on reliability evaluation, so
changes should prioritize metric correctness and reproducibility.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
```

## Contribution workflow

1. Fork the repo and create a branch from `main`.
2. Keep pull requests scoped and focused.
3. Add or update tests for behavior changes.
4. Run `pytest` locally before opening the PR.
5. Open a PR with a clear reliability-impact note.
