# Ticket 012: Publish operation descriptors from the existing contracts

- **ID**: ticket-012
- **Owner**: agent:claude
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-02

## Goal and scope

Publish one deterministic descriptor for each operation from the existing CONTRACTS mapping (issue dockuri/urirun-contract#6, PLF-46118). The Coding Agent wrote the change after the owner's consent in ticket-010, but the smoke test also needs the new module in its list, and that file was outside the approved scope. The owner approved the takeover and the wider scope.

## Acceptance criteria

- [x] AC-01: The export writes one descriptor for each operation with canonical URI, schemas, effects, label and digest, built only from existing contracts
- [x] AC-02: The same contract gives the same digest and a changed schema changes it, and the JSON export equals the Python API
- [x] AC-03: References resolve, unknown arguments and two routes with one canonical URI are refused
- [x] AC-04: A descriptor contains no authority to execute and the existing exports do not change

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
