# Choose a worked plan

Read the closest case only. Borrow its depth, not its fictional facts. The stack, paths, scripts and product decisions belong to that example. Adapt to the actual language, requirements and codebase. For mixed work read a second case only for the missing boundary.

| Starting situation | Example | What to carry into the plan |
| --- | --- | --- |
| New application with a coherent transaction boundary | [Booking monolith](examples/monolith.md) | Bootstrap, persistence, UI and end-to-end delivery |
| Independent deployments | [Order and reservation services](examples/microservices.md) | Contract ownership, outbox/inbox, duplicates, crash recovery |
| Existing web application | [Authentication and permissions](examples/authentication.md) | Sessions, denied operations and scope of access |
| Asynchronous processing | [Background worker](examples/worker.md) | Job claims, retries, recovery and shutdown |
| Client-only project | [Offline notebook](examples/offline-app.md) | FSD ownership, local durability and offline launch |
| Existing clients and changing storage | [Price migration](examples/migration.md) | Version coexistence, backfill and rollback |
| One isolated rule | [Repeat intent excerpt](planning-example.md) | Concrete assertions and exact signatures for one task |

Use the [common format](plan-template.md) for the final document. Never load all examples just to choose a stack.
