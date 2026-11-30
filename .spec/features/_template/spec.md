# NNN — English Feature Name

- Status: draft
- Created: YYYY-MM-DD
- Updated: YYYY-MM-DD
- Priority: to be defined
- Code reference: inspected branch/commit

Keep the feature title and folder name in English. The description may be in
Brazilian Portuguese.

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

Describe the observed problem, who is affected and the expected outcome.
Include a concrete example of the current and desired workflows.

## Scope

- Included: fill in.
- Out of scope: fill in where necessary to avoid ambiguity.

## Current behavior and sources

List the files, routes, models and documentation consulted. Distinguish code
observations, reproduced behavior and hypotheses that have not yet been verified.

## Requirements

| ID    | Expected behavior                                |
| ----- | ------------------------------------------------ |
| RF-01 | Replace with a concrete, verifiable requirement. |

Describe relevant permissions, inputs, validations, errors and edge cases.
Record performance or usability requirements only where there is a need and a
specified way to verify them.

## Acceptance criteria

- [ ] CA-01 (RF-01): given a specific context, when an action occurs, an
      observable outcome follows.
- [ ] Add error, access-denied and regression scenarios as appropriate to the change.
- [ ] Every new or changed executable behavior has unit tests, with mocks or
      fakes at relevant dependency boundaries.
- [ ] Line coverage of new or changed production code is at least 95%, measured
      exclusively with the unit suite.
- [ ] Applicable unit tests and regression checks pass through `uv run`, with
      commands, scope and results recorded in `tasks.md`.

## Decisions and open questions

| Date       | Decision or open question | Rationale / status                      |
| ---------- | ------------------------- | --------------------------------------- |
| YYYY-MM-DD | Fill in                   | Pending or decision made and its reason |

## Outcome

Fill in on completion: delivered behavior, main files, remaining limitations and
references to commits or PRs, if any. Mark as complete only when the applicable
criteria have been met.
