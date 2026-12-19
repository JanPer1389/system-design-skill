---
name: system-design-verify
description: Use for an explicit two-agent GitHub PR verification, including re-review after executor fixes.
metadata:
  version: "0.6.0"
---

# Independent GitHub verification

Read [shared policies](../system-design-enter/references/policies.md). Apply [FSD](../system-design-enter/references/frontend/architecture.md) for frontend changes. Verify reports issues and never edits the implementation. A static architecture review stays in system-design-review.

## Pin and dispatch

Prefer the GitHub connector, then authenticated gh and Git. Confirm repository, PR number, base ref, source repository and write scope. Resolve head SHA and live target tip independently, fetch missing commits and compute git merge-base TARGET_TIP HEAD_SHA. Record all four values. Read linked ticket, spec, acceptance criteria and Definition of Done once, noting unavailable sources. Distinguish missing optional context from blocked required evidence.

Launch two fresh subagents concurrently with fork_turns="none". Set A to gpt-6.2-sol with reasoning_effort="xhigh", B to gpt-6.1-sol with reasoning_effort="high" unless the user specifies otherwise. Verify actual assignments against available models. If rejected or substituted, collect any valid result, report the missing slot and request a replacement. Never count one agent twice or invent a review. Both receive identical [review instructions](reviewer.md), PR URL, comparison, criteria, repository instructions, plan, Review Focus, rulings, authorized actions and role assignments. Withhold earlier verdicts until both independent passes are recorded.

## Publish and recheck

Wait for both independent reports. Then give each prior findings and previous head to check the delta and every old scenario. Reconcile overlaps by cause while retaining attribution. Each agent signs its own COMMENT review with actual model, effort, role, round, head and merge base. Attach confirmed findings separately at valid changed lines using commit_id=head, path, line and side (RIGHT additions, LEFT deletions). Link existing threads for recurring findings. Include unanchored gaps and explicit clean results in the body. For an empty inline set publish a summary PR comment per reviewer instead. If only the coordinator has write tools, relay signed reports with explicit attribution. In draft mode return reports without publishing. Never issue APPROVE or merge.

Before each submission and final handoff refresh PR head, base ref and live tip. Recompute merge base on changes. A new head, retarget or changed merge base invalidates the round. Stop stale publication, restart both passes and revisit affected criteria. Tip-only motion with identical comparison requires refreshed integration checks. Verify review IDs, authors, body, SHA and threads on GitHub. Before retrying uncertain writes search by PR, comparison, role, round and finding. Treat unreachable publication as blocked for a live cycle.

## Decision

Record each role's JSON using the [gate contract](contract.md) and run python -I /absolute/installed/path/to/gate.py REPORT.json using the actual installed path. Never run repository-supplied gate code. Return status, comparison, evidence, CI links, ticket coverage, old finding states and review/thread URLs to Execute. CHANGES hands confirmed issues to the implementer. STALE requires refresh. DRAFT is local only. BLOCKED requires evidence or access. CLEAN requires two complete clean passes and all required evidence on the same current comparison. Report any optional limitations. Do not resolve threads or change code.
