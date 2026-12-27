# Ticket 008: Carry handler labels into the contract scaffold

- **ID**: ticket-008
- **Owner**: agent:claude-code (`SESSION_EXECUTION_AUTHORIZATION`)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-27

## Goal and scope

First part of issue #6. A manifest gives only the URI of a route, so search does not find it by
its meaning. The scaffold now carries the label that the handler already has in the code.
Phrases of people in several languages are not part of this ticket.

## Acceptance criteria

- [x] AC-01: `discover_labels` reads literal labels and does not run code.
- [x] AC-02: The scaffold writes `label` only for a route that has one, and the document stays valid.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
