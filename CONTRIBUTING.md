# Contributing

Describe the research decision your change affects and provide a small reproducible case. Include a successful candidate and a candidate that should fail when changing promotion logic. Maintain earlier records and identify any schema migration. Run `python tools/check.py` and `python -m unittest discover -s tests -v` from the repository root. On Windows use `py -3` in place of `python`.

Keep CI offline apart from toolchain setup and checkout. Model trials are opt-in. Document their budgets, provider versions, custody, controls and negative outcomes. Use synthetic or appropriately licensed public data. Remove private paths and account data from sample output.
