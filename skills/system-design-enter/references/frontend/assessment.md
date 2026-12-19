# Static assessment and migration

1. Identify the intended convention from design records and representative routes. Mark coverage per frontend, including inaccessible packages and unresolved dynamic imports. Separate current and proposed maps.
2. Follow one user action from route to UI, state owner, API mapper and transport. Resolve aliases, re-exports and type imports. Record source path and line, resolved target, consumer and layer. Trace the complete return path before claiming a cycle.
3. Report layer direction, peer isolation, public API, cycles, state ownership and decomposition separately. Mark each compliant within sample, violation, justified difference, unknown or inapplicable. Count unique evidenced edges only. Distinguish conformance from severity. Tie severity to impact and confidence.
4. Example: entities/booking/model/save.ts imports features/confirm. This couples all booking consumers to confirmation. Expose a booking update operation and let confirm call it. Check the reverse edge disappeared and both callers retain error handling. A page-local form alone warrants no finding.

## Planning handoff

For greenfield start with app, the first page and necessary shared primitives. For partial adoption migrate one route at a time. For an alternative compare cost and benefit of retaining it versus a pilot. Keep its conventions when migration lacks payoff. For an established FSD project fix confirmed violations within scope.

Example pilot: inventory callers of components/Confirm.tsx and capture submit, rejection and retry expectations. Introduce pages/booking/ui/Confirm.tsx behind the existing route contract. If checkout also needs the action, move shared orchestration into features/confirm-booking/model and expose it through features/confirm-booking/index.ts. Keep page-specific text local. Switch callers individually, verify alias resolution, route rendering and single submission, then remove the old adapter after the last consumer moves. Roll back via the adapter if behavior diverges. Specify repository-specific checks for the implementer. Do not run them during review.
