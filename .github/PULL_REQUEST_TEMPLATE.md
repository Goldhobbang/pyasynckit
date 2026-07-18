name: Pull request
description: Open a pull request against pyasynckit.
body:
  - type: markdown
    attributes:
      value: Thanks for your contribution. Please make sure the checklist
        below is accurate before requesting review.
  - type: input
    id: target
    attributes:
      label: Target branch
      description: Usually `main`.
    validations:
      required: true
  - type: textarea
    id: summary
    attributes:
      label: Summary
      description: One or two sentences on what this change does.
    validations:
      required: true
  - type: textarea
    id: motivation
    attributes:
      label: Motivation and context
      description: Link the issue, describe the use case, and explain any
        design decisions that are not obvious from the diff.
    validations:
      required: true
  - type: checkboxes
    id: checklist
    attributes:
      label: Checklist
      options:
        - label: I added tests for new behaviour and they pass locally.
          required: true
        - label: Coverage stayed at 100% (`python -m pytest --cov`).
          required: true
        - label: Public symbols have type hints and docstrings.
          required: true
        - label: I updated the relevant page under `docs/`.
          required: false
        - label: No new runtime dependencies were added.
          required: true
  - type: textarea
    id: testing
    attributes:
      label: Testing notes
      description: Anything reviewers should know to reproduce or verify
        the change.