# Starting evidence and architecture decisions

Use this before decomposing tasks. Gather only evidence affecting the requested outcome. Keep facts, user constraints, proposed decisions and open product choices distinguishable.

## Start from the outcome

Give each user-visible behavior and measurable constraint a stable ID. Record actor, preconditions, action, resulting state, forbidden result and evidence of success. Retain exceptions, negative requirements, exclusions and corrections. Example: R3, two users request the same last slot → one confirmation and one conflict, exactly one persisted owner. Do not turn an example into a user requirement. Label assumed limits and explain what changes if wrong.

## Empty repository or prompt-only application

1. Identify intended users, launch environment, first journey, core objects and durable state. Include empty, loading, success, forbidden and failure states where applicable. State that existing code is absent only when established. For an explicit new app in a populated workspace define its root and integration boundary.
2. Compare the simplest viable design with a credible alternative against expected volume, isolation, team ownership, deployment and maintenance cost. Choose one. For example, a single booking owner with one transaction can avoid cross-service coordination. Separate processes need a reason such as independent scaling or failure isolation. Respect explicit stack requirements.
3. Choose runtime, package manager, persistence, test runner, build and target environment. Specify compatible tool requirements, manifest paths, lockfile generation, environment variable names, safe local defaults, ignored secrets, ports and data directories. Distinguish prerequisites from files a task will create. Never invent an installed version or promise a scaffold command creates an unconfirmed file.
4. Draw the proposed tree with file owners. Give an initialization sequence including repository setup if needed, test discovery, initial schema, seed or test data and first startup. Define prerequisites for Execute's Git baseline before Task 1. A new project without a repository needs an authorized local initialization and baseline commit before task-start can resolve HEAD. Keep the accepted plan outside tracked app files unless requested.
5. Deliver a thin working path early, e.g. open schedule → request slot → persist → reload. Expand remaining journeys with their own tasks. Assign config, schema, validation, accessible UI behavior, API integration, logging, failure handling and operating instructions where applicable. A scaffold or single happy path cannot substitute for the rest of the agreed scope.
6. Describe clean-machine install and launch, deterministic sample input, observable result, restart behavior, recovery and shutdown. Include production packaging and rollout only within scope. For an offline app define persistence and upgrade behavior rather than inventing a server.

## Existing code and partial builds

Read repository instructions, manifests, lockfiles, entry points, configuration, schemas and relevant tests as text. Record inspected revision or working-tree limits. Follow each changed journey forward from trigger to side effects and backwards from changed contracts to consumers. Include indirect consumers such as scheduled jobs, generated clients, public exports, event subscribers and old app versions. Find one analogous working feature to ground conventions.

| Evidence to capture | What the plan must decide |
| --- | --- |
| Route, command, handler or component and path#symbol | Trigger, input parsing and validation owner |
| Calls, events, mappings and state transitions | Exact changed edge and unchanged invariants |
| Tables, files, caches and integrations | Write owner, atomic boundary and partial failure behavior |
| Callers and downstream consumers | Compatibility window, update order and fallback |
| Existing tests and fixtures | Preserved regression, missing assertion and owning task |

Show the current path and the changed path separately. Record each affected boundary as current behavior → proposed change → affected consumers → risk → task/check. For example, changing a price from a float to minor units affects serializers, cached payloads and reports even if the write endpoint is unchanged. Trace actual consumers before naming them. Never infer absence from a failed search or claim tests passed from reading them.

For mixed projects identify existing, missing and proposed pieces separately. Reuse verified fixtures and APIs. A stale README is a claim to reconcile with code. Where evidence is inaccessible, explain how it affects a decision and supply a conditional path or ask only for the indispensable missing fact.
