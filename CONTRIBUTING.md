# Contributing to pyasynckit

Thank you for your interest in contributing. The project is small, the
bar for code review is high, and the conventions are documented below.

## Ground rules

- Runtime code depends **only** on the Python standard library. No new
  runtime dependencies, no optional extras that affect the import surface.
  Development-only tools belong in the `[dev]` extras group.
- Public APIs are validated eagerly in `__init__`. Raise `ValueError` for
  invalid values and `TypeError` for invalid types. Match the existing
  error messages.
- Never swallow `asyncio.CancelledError`. Cancellation must propagate.
- Tests must keep coverage at 100% (line + branch). New behaviour without
  tests will be rejected.

## Development setup

```bash
git clone https://github.com/Goldhobbang/pyasynckit.git
cd pyasynckit
python -m pip install -e ".[dev]"
```

## Running the tests

```bash
python -m pytest --cov
```

The coverage gate fails the run if any line or branch is uncovered.

## Pull request checklist

1. Branch from `main`. Keep the diff focused.
2. Add type hints and a user-facing docstring to every public symbol.
3. Add tests covering success, failure, cancellation, and boundary cases.
4. Update the relevant page under `docs/` if you added or changed a
   public API.
5. Run `python -m pytest --cov` locally. Coverage must stay at 100%.
6. Reference an issue in the PR description if one exists.

## Reporting bugs

Open an issue using the **Bug report** template. Include the Python
version, the exact code that reproduces the failure, and the full
traceback.

## Requesting features

Open an issue using the **Feature request** template. Explain the
problem before the solution. The project favours small, composable
primitives over large frameworks.