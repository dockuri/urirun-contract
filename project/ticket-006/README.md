# Ticket 006: Track VERSION in goal.yaml versioning.files

- **ID**: ticket-006
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-08

## Goal and scope

Track `VERSION` in `goal.yaml` under `versioning.files` alongside `pyproject.toml:version` to resolve `PYTHON-GOAL-002`.

## Acceptance criteria

- [x] AC-01: `goal.yaml` tracks `VERSION` and `wellman.python_pack_checker.check_python_pack` returns 0 findings.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
