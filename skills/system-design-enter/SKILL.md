---
name: system-design-enter
description: Route architecture discussion, review, planning, accepted Codex or Claude Plan handoffs (Implement this plan / Реализовать этот план), resumed execution and GitHub PR correction loops.
metadata:
  version: "0.7.0"
---

# Enter System Design

**Core principle:** choose the requested outcome from evidence, not a mandatory pipeline. Read [shared policies](references/policies.md) and [the operating method](references/methodology.md). Conceptual name: `system-design:enter`; portable ID: `system-design-enter`.

## Route once, then continue

### Plan handoff takes priority over design routing

Recognize the user action by intent, regardless of plan author, UI label, language or missing skill name. A user selecting “Implement this plan”, “Реализовать этот план” or requesting execution of the agreed plan goes directly to [Execute](../system-design-execute/SKILL.md) before edits or commands. Pass the latest accepted plan, spec, scope, constraints, repository rules, existing authorizations and any branch, PR and ledger identity. Do not send the user through planning again. If the host still enforces planning-only mode, defer writes until execution is enabled.

Approval of a design, a quoted command, a plan preview and a request to revise a plan do not start execution. If the intended plan is missing or ambiguous, recover it from the selected artifact or conversation, then ask only for the unresolved choice. After a restart reconcile progress.md against Git and the PR before resuming.

### Which loop applies?

| Intent | Owner and stop condition |
| --- | --- |
| Implement an accepted plan | Execute locally. For each task check interfaces and BASE, reproduce failure, implement, verify, record commits and evidence in the ledger. Stop after local verification unless more was authorized. |
| Push only | Execute may push the agreed topic branch within that explicit scope. No implied PR, reviews or replies. |
| Static architecture assessment | Use Review. No implementation or GitHub publication. |
| Two independent PR reviews without corrections | Load [Verify](../system-design-verify/SKILL.md) once. Return draft reports unless publication was authorized. Never start fixes from findings alone. |
| Implement and iterate on GitHub until clean, or resume that authorized cycle | Execute owns the outer loop below. Reuse existing permission for the same repo and PR. |

### GitHub correction loop

Require explicit scope for topic pushes, PR creation if needed, both reviews, replies and fixes. A Plan button alone grants none of these external actions. Use the existing matching PR. If scope is incomplete, complete authorized work and report the missing action.

1. Execute tests, commits and pushes. Confirm the remote SHA. Verify pins head, target ref, target tip and merge base. Two fresh independent agents (A xhigh, B high) each inspect the entire diff and criteria before comparing notes.
2. CHANGES → publish findings, reproduce, fix, retest, push, answer every original thread with commit and evidence, then run both reviewers again. Recheck previous findings even if their lines moved.
3. STALE → refresh comparison and rerun both reviews. BLOCKED or no progress → save evidence and next action. DRAFT → report only. CLEAN → verify both current reports and required CI, summarize and stop without merging.
4. Route once. Execute calls Verify directly and receives its result. Neither recursively calls Enter. For remaining requests use the design routes below.

1. **Establish the brief.** Read the request, available decisions and repository rules. Identify the requested artifact and scope. Completion: you can state what the user needs answered.
2. **Classify the evidence.** Prompt-first means a business request, possibly no code; code-first means partial implementation; existing project means substantial implementation. Name actual sources/limits. These are contexts, not stages.
3. **Choose the operation.** Explore desired behavior/boundaries ? `system-design-brainstorm`; assess current/proposed architecture ? `system-design-review`; prepare execution instructions ? `system-design-plan`. Service decomposition/distributed consistency adds `system-design-microservices` to review/plan.
4. **Check the plan gate.** Missing established architectural decisions **OR** missing code-grounded understanding requires review. Without code, review requirements/proposed design once and state implementation absence. A plan request authorizes review ? plan. Reuse sufficient current inspection; name new grounds for a refresh.
5. **Hand the brief forward.** State the action briefly, load the chosen skill and carry requirements/decisions/evidence into it. Completion: the operation produces its artifact or reaches a specific material blocker; enter does not restart itself.

Sibling paths are `../<portable-ID>/SKILL.md`. Resolve host IDs through [host tools](references/host-tools.md); use native loading or the installed file path. Use [the reference index](references/reference-index.md) to select conditional subjects rather than load the whole library.

## Boundaries and stop conditions

A review-only request ends with review. A plan request does not force brainstorm when defensible assumptions suffice. Brainstorm followed by requested planning confirms the consolidated design first. Stopping questions does not approve open choices.

If essential evidence/capability is missing, state the limitation and continue unaffected work. Outside brainstorm ask only about a blocking material decision. Red flags: routing all requests through all skills; treating discussion as code inspection; repeating review without changed scope/evidence; invoking an already active specialization. Correct the gate/route rather than restart the conversation.

## Frontend architecture

For frontend scope read [FSD](references/frontend/architecture.md). Classify each client as new, FSD, partial, alternative or unknown from routes and imports. Pass evidence, constraints and gaps to the selected operation. Route compliance checks to review and adoption roadmaps to plan.

## Technical judgment and presentation

Apply the shared agent-owned decision and diagram policies. Use [stack assessment](references/stack-assessment.md) for material architecture/tooling choices and [diagram guidance](references/diagrams.md) when a drawing is requested, substantial work benefits from one, or a prompt-only model has enough facts. Choose technical details yourself; explain product consequences without asking the user to select technologies. Preserve binding constraints, not unexamined suggestions. Keep this operation's scope and nonimplementation limits.
