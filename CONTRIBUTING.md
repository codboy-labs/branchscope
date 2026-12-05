# Contributing

Thanks for helping improve BranchScope.

## Set up

Use Python 3.11 or newer:

~~~bash
python -m venv .venv
python -m pip install -e ".[dev]"
~~~

## Before opening a pull request

- Keep runtime dependencies in the standard library unless a dependency clearly improves the core experience.
- Add or update tests for behavior changes.
- Keep analysis static: never import or execute the repository being scanned.
- Run ruff check . and pytest locally.
- Update README.md or CHANGELOG.md when user-facing behavior changes.

## Pull requests

Describe the problem, the behavior change, and how you checked it. Small focused pull requests are easier to review.
