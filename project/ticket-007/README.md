# Ticket 007: Application workstream owns urirun_contract and ci

- **ID**: ticket-007
- **Owner**: agent:claude-code (`SESSION_EXECUTION_AUTHORIZATION`)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-27

## Goal and scope

The package `urirun_contract/` and its checks in `ci/` belonged to no workstream, so
`new-ticket.sh` refused every ticket for them (`GOV-WORK-START-001`). This blocked issue #6.
On 2026-12-27 the owner asked to solve such blocks through the existing process.

## Acceptance criteria

- [x] AC-01: The `application` workstream owns `urirun_contract/**` and `ci/**`. No path moves from another workstream.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
