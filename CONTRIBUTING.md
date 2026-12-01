# Contributing

Thanks for your interest! Issues and pull requests are welcome.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
make setup      # runtime + dev dependencies
make help       # list all tasks
```

## Before opening a PR

```bash
make format     # ruff --fix + black
make lint       # ruff, black --check, mypy (strict on app/)
make test       # pytest
```

CI runs the same commands, so if they pass locally they pass in CI.

## Conventions

- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/) — `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `ci:`, `chore:`.
- **Docstrings:** Google style; comments explain *why*, not *what*.
- **Hot paths stay vectorized:** no `DataFrame.apply(axis=1)` in parsers or analytics.
- **User-facing text** is bilingual (ES/EN): add both strings.

## Adding a bank

Most banks need no code — just a new entry in `app/services/bank_config.py`.
See [docs/BANKS.md](docs/BANKS.md). A new file *format* needs a parser in
`app/services/parser/bank/` registered in `factory.py`, plus a test.

## Privacy

Never commit real bank statements. Use synthetic data like `data/expenses_sample.csv`.
