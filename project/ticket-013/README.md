# Ticket 013: Export operation descriptors and refuse broken references

- **ID**: ticket-013
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-02

## Goal and scope

Finish the operation descriptors of issue #6. The owner approved this work on 2027-01-02.
The export command did not write them, and two checks were incomplete.

## Acceptance criteria

- [x] AC-01: The export command writes operations.json and the three existing files keep their bytes.
- [x] AC-02: A reference to an operation that is not published stops the export before any file is written.
- [x] AC-03: Unknown arguments are refused in nested objects, lists and alternatives, and a free-form obj still accepts any key.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
