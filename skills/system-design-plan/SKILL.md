---
name: system-design-plan
description: Use when planning a complete application from scratch, extending an existing system, migrating a contract or preparing detailed implementation tasks for an engineer or Execute.
metadata:
  version: "0.7.0"
---

# Write a system implementation plan

**Core principle:** transfer decisions an engineer cannot infer: exact responsibilities, interfaces, values and checks. A plan is neither a vague task list nor the full application written in advance.

Read [shared policies](../system-design-enter/references/policies.md), [operating method](../system-design-enter/references/methodology.md) and **[planning method](../system-design-enter/references/planning-method.md)**. Use the [plan template](../system-design-enter/references/plan-template.md) and select the closest [worked example](../system-design-enter/references/plan-examples.md). Conceptual name: `system-design:plan`; portable ID: `system-design-plan`.

## Select the starting point

Read the latest user requirements, including corrections. Identify new build, partial build or existing change per subsystem. Apply the [investigation guide](../system-design-enter/references/plan-investigation.md). For a blank project own the technical decisions from bootstrap to a working application. For existing code follow actual calls through all affected boundaries before proposing edits. Unknown access is not an empty repository.

The review gate concerns source evidence before writing. Do not launch plan reviewers, a plan validator, Verify or a correction loop. Build the requirements-to-task mapping as you write. Give the final task as much specificity as the first.

## Planning sequence

1. **Establish sources and the review gate.** Missing architectural decisions **OR** missing code-grounded understanding requires `../system-design-review/SKILL.md`. Discussion alone is insufficient. Without code review requirements/design once, state implementation absence and continue. Reuse current sufficient evidence; do not loop. Brainstorm requires consolidated-design confirmation before this handoff.
2. **Establish the system map and target.** Map goals, actors, domains, ownership, workflows and external dependencies. Independently test the supplied architecture against requirements; distinguish binding constraints from suggestions/current code. Apply stack assessment, compare the smallest sufficient alternatives and choose a justified target, including structural improvements where needed. Explain cost and behavior changes in user terms. Add diagrams under the shared triggers. Then **map scope and file responsibilities.** Inspect stack, conventions and exact symbols as text. Group changes by responsibility and coherent deliverables; preserve justified architecture. State each file's ownership before task decomposition. Completion: file structure has reasons and public boundaries.
3. **Define global constraints and contracts.** Link design/review; specify goal/status, architecture, stack, binding values, assumptions, types, errors, state owners and dependencies. Establish transaction/repeat/concurrency semantics. Add review-focus failure/input classes with owning tasks/checks.
4. **Size independently verifiable tasks.** Each includes result/requirement, exact Create/Modify/Test paths, interfaces consumed/produced, named dependencies and checkbox steps with checkable outcomes. Assign each helper/fixture/type to existing code or a task. Identify independent tasks and shared-file conflicts without dispatching agents or performing Git operations.
5. **Write behavior steps in TDD order.** Write concrete test assertions ? run the exact command and confirm expected failure ? implement the minimum specified interface/algorithm ? focused/regression checks ? useful refactoring and recheck. State working directory and expected observation. Record an explicit user override; documentation gets meaningful validation rather than fake failing tests.
6. **Carry evolution through tasks.** Address migration, compatibility, coexistence and recovery where applicable. Put concurrency, duplicate delivery and timeout checks in the task owning the invariant, not generic advice.
7. **Deliver the application path.** Tie the tasks together with startup instructions, a realistic end-to-end journey, a failure path and observable acceptance results. Identify what remains unavailable or requires operator action. For each requirement include the exact task and check or state the blocking decision.

## Detail and completion

Use [domain discovery](../system-design-enter/references/domain-discovery.md) for unclear responsibilities; [relationships](../system-design-enter/references/context-relationships.md) and [mechanisms/frameworks](../system-design-enter/references/relationship-mechanisms.md) for contracts crossing owners; [pattern selection](../system-design-enter/references/pattern-selection.md) for choices. Activate `../system-design-microservices/SKILL.md` for service concerns, reusing it if active.

Show test assertions, exact signatures and essential algorithm excerpts; leave routine bodies to the executor. Red flags: undefined types, invented line numbers, vague testing instructions, commands without expected results or a program transcript disguised as a plan.

Present the substantive plan in the host plan view when available, otherwise in chat: system map, target architecture/stack and rationale, exact tasks/interfaces/checks, acceptance criteria, assumptions, risks and unknowns. A link or short summary alone is not the handoff. Save a matching copy under the shared plan path when permitted; report unsaved status if writing fails. Follow the shared output-limit and user-preference rules. Commands are **unexecuted handoff instructions**. Do not run them, start implementation, change application files/dependencies/infrastructure or ask a redundant execution-method question. Outside brainstorm ask only about a blocking material decision.

## Frontend architecture

For frontend scope read [FSD](../system-design-enter/references/frontend/architecture.md) and [assessment](../system-design-enter/references/frontend/assessment.md). Apply the migration handoff to each affected route. List exact paths, public exports, state and API owners, allowed imports, ordered caller moves, regression checks and rollback. Include a small first slice.

## Technical judgment and presentation

Apply the shared agent-owned decision and diagram policies. Use [stack assessment](../system-design-enter/references/stack-assessment.md) for material architecture/tooling choices and [diagram guidance](../system-design-enter/references/diagrams.md) when a drawing is requested, substantial work benefits from one, or a prompt-only model has enough facts. Choose technical details yourself; explain product consequences without asking the user to select technologies. Preserve binding constraints, not unexamined suggestions. Keep this operation's scope and nonimplementation limits.

## Execution handoff

For executable handoffs use unique literal headings ## Task 1: Title, ## Task 2: Title even in translated plans. Include Spec, Global Constraints, Interfaces, Review Focus, Expected: observations, scoped commit steps and one final test command per task. Only an explicit implementation request activates system-design-execute.

End executable plans with a conditional handoff: “When the user requests implementation, load system-design-execute before edits. Use system-design-verify after each push only for an authorized GitHub correction loop.” This note does not itself authorize execution.
