# Application implementation plan format

Write for the engineer opening a fresh session. Use the sections below in order, merging short related sections. Omit irrelevant detail, never a required behavior. Replace all illustrative values with the actual decisions. Keep task IDs, paths and contract names stable across documents. Use the user's language for prose and literal English Task headings for the script.

## Opening and scope

**Goal:** Name the user, the action and the visible result.
**Spec:** Link the accepted source and amendments or restate prompt-only requirements with their IDs. Identify proposal status and blocked decisions.
**Architecture:** Summarize the chosen structure and why it fits.
**Tech Stack:** Name runtimes, dependencies and tooling, marking existing versus proposed.

State non-goals, external prerequisites and assumptions with consequences. Include one realistic input and expected outcome for each journey. For substantial plans provide a use-case map, a dependency diagram and a sequence for a critical failure. Follow [diagram guidance](diagrams.md).

## Current state and impact

Use the appropriate branch of [investigation](plan-investigation.md). Include observed paths, symbols, baseline limitations, callers, persistence, effects and tests for changes. For a blank project state the initial conditions and show only the proposed design. For partial builds mark what stays, changes and must be created.

## Target architecture and decisions

For each consequential choice record constraint → alternatives → choice → cost → condition for revisiting. Explain one successful request and one failure across the boundaries. Identify runtime units, dependency directions and trust boundaries. For each applicable area give decisions that an implementer can use:

- Domain: owners, value objects, state transitions, invariants and rejected actions.
- Storage: keys, types, nullability, constraints, indexes tied to queries, transaction ownership, concurrent writes and existing data.
- API or events: producer, consumers, method/path or topic, payload and response examples, status/error mapping, authentication, compatibility, duplicate delivery and timeout behavior.
- UI: routes, accessibility, loading, empty, success, conflict and retry states. For FSD give slice ownership, public imports, client/server state and when local code merits extraction.
- Security: actor × resource × action, enforcement point, denied result, input limits, secret handling and sensitive log exclusions.
- Operations: configuration, runtime dependencies, health signals, failure visibility, data recovery and rollout responsibilities.

## Global Constraints

List exact shared values, units, identifiers, naming, time semantics, error types, business limits and binding compatibility decisions once. Index reusable interfaces by ID. Give concrete input/output types plus one example. A consuming task must restate the signature it relies on because task-start extracts only that task.

## File map and dependency graph

Group actual Create, Modify, Remove and Test paths by responsibility. Include manifests, lockfiles, fixtures and environment examples where applicable. Mark generated files and their source. Define dependencies by what is consumed, not task numbering alone. For example: T1 exports SlotId → T2 persists SlotId and T3 renders SlotId → T4 connects both. Serialize shared-file edits. State which work can proceed separately. Prefer an early working vertical slice over a long sequence of empty layers.

## Coverage and acceptance

Write one row per requirement as decisions are made. Map negative requirements too. A multi-step journey has a named integration owner.

| Requirement and origin | Decision / contract | Task IDs | Acceptance check and expected result |
| --- | --- | --- | --- |
| R3: last slot has one owner | C2: unique active reservation | 2, 4 | simultaneous requests with distinct IDs yield one success, one conflict and one row |

## Review Focus

Name the difficult cases, affected boundary, test owner and expected outcome. Distinguish risks covered by planned tests from residual uncertainty. This is context for later execution, never a request to review the plan.

## Delivery, migration and handoff

Give reproducible clean-start instructions with working directories, configuration, data setup, launch, sample interaction, restart and shutdown. Specify regression scope and what counts as release readiness. Where applicable give expand/backfill/switch/contract order, coexistence, failure signals, rollback owner and point of no return. Assign the work to tasks below. Keep global material outside task blocks so the final brief does not inherit unrelated instructions.

State assumptions, unresolved blockers and that commands are future work. Include the conditional Execute handoff from the skill. Do not promise a GitHub loop or authorize a push.

## Task format

Repeat the following structure for each independently observable result. Use unique consecutive IDs. Every checkbox is one action. No “repeat similarly” for later tasks. Use real paths and assertions, not the labels below. Split a task when its outcomes can ship separately, require different rollback strategies or have unrelated tests. Keep edits together when splitting would leave an unusable contract.

```markdown
## Task 1: Observable outcome

**Goal and requirements:** User-visible result and requirement IDs.
**Depends on:** Task IDs, exact prerequisites and affected shared files.
**Current behavior:** Existing path and symbol, or new responsibility.
**Files:** Create, Modify, Test and any owned fixture paths.
**Interfaces:** Consumes producer/signature. Produces signature, data shape, units, errors and consumers.
**Constraints:** Invariant, relevant architecture rule, failure and rollback behavior.

- [ ] Write the named test with exact fixture, input and concrete assertions.
- [ ] Run the focused command from its working directory. Expected: specific missing behavior, not broken setup.
- [ ] Implement the named change in its owning file. Give the algorithm or decision that is not obvious from the signature.
- [ ] Run the same check. Expected: specific success and observable state.
- [ ] Run the named regression check. Expected: preserved behavior.
- [ ] Commit only named paths with a meaningful message if authorized.

**Done:** Observable outcome and negative case.
**Final command:** One runnable command with working directory and Expected: outcome for task-done.
```

For multiple behaviors repeat the smallest RED → GREEN cycle. Include the exact test expression where prose could be ambiguous. For non-code work or a user TDD override give a meaningful alternative check. Use one known runner command for the final check, not a shell pipeline whose last stage could mask failure.
