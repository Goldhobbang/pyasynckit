# Changelog

All notable changes to pyasynckit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/).

## [0.1.1] - Unreleased

### Added

- Sphinx documentation under `docs/` with autodoc-driven API reference
  and a usage guide for `Retry`.
- `CONTRIBUTING.md`, issue templates, and a pull request template.
- License header on existing source files.
- CI matrix covering Python 3.8 through 3.12.

### Changed

- `cd.yml` release workflow: the test job now gates the publish step.
- `README.md` adds a comparison table against existing libraries.

## [0.1.0] - 2026-07-18

### Added

- `Retry` policy with constant, linear, and exponential backoff, optional
  full or proportional jitter, configurable exception filtering, and
  injectable `sleep` / `random_fn` for deterministic tests.
- Async context manager support for `Retry`.