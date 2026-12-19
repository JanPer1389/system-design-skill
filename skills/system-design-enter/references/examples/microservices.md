# Order reservation Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Accept one item per order and report whether inventory could reserve it after either service recovers.

**Architecture:** Orders owns the public API and status. Inventory owns stock. Each service runs its own HTTP listener and polling relay in one independently built image with a private PostgreSQL database. Direct HTTP delivery keeps the demonstration to two peers with one recipient per event.

**Tech Stack:** Fastify 5, pg 8, PostgreSQL 16, node:test, Docker Compose.

**Spec:** The fictional acceptance contract below is the complete design for this example. All paths are relative to a fresh repository. Commands are proposed Bash steps for implementation and have not been run.

## Global Constraints

- Start in an empty directory with Git, Node 22.14+, npm and Docker Compose v2. Use ES modules and commit lockfiles.
- Bind published ports to loopback. Use disposable development credentials only. This single-user demonstration has no public authentication boundary.
- Run database tests serially with separate connections for competing transactions. Refuse test cleanup unless the database name ends in `_test`.
- Use READ COMMITTED. No shared tables, cross-service transactions or network calls inside a transaction.
- Keep inbox records and business keys for the lifetime of this demo. A timeout leaves the order pending.
- One order requests one unit. A rejection is final even if inventory later changes.

## Review Focus

- Concurrent identical client retries produce one order and one request (Task 2).
- Reusing a client key for another SKU returns 409 (Task 2).
- Two orders compete for the last unit and only one wins (Task 3).
- Losing an acknowledgement cannot repeat a deduction (Task 4).
- A contradictory late decision cannot reverse a terminal state (Task 4).

---

## Acceptance contract and file map

```mermaid
flowchart LR
  Client -->|POST and GET| Orders
  Orders --> OrdersDB[(Orders DB)]
  Orders -->|Reserve.v1| Inventory
  Inventory --> InventoryDB[(Inventory DB)]
  Inventory -->|Decision.v1| Orders
```

`orders/` and `inventory/` each own `schema.sql` for durable state, `app.js` for routes, `main.js` for process lifecycle and `relay.js` for dispatch. `compose.yaml` joins the processes. `test/` owns cross-service tests. No runtime imports cross service directories.

Both peers accept `POST /internal/events` on the private Compose network. Send JSON with UUID `eventId` and `orderId`, case-sensitive `sku` matching `^[A-Z0-9-]{1,32}$` and `type` equal to `Reserve.v1` at Inventory or `Decision.v1` at Orders. Only decisions include `status` equal to `RESERVED` or `REJECTED`. Reject unknown versions or invalid fields with 422. Reply 204 only after commit, including exact replays. Return 409 for conflicting identities. Use a dedicated public listener on Orders so private routes are unreachable through the host port.

## Task 1: Start independently deployable peers

**Files** Create `compose.yaml` and, in each service directory, `package.json`, `package-lock.json`, `.dockerignore`, `Dockerfile`, `main.js`, `app.js`, `schema.sql` and `test/ready.test.js`. Create root `.gitignore`.

**Interfaces** Consume `DATABASE_URL` and `PEER_URL`. Export `build(pool): FastifyInstance` from each app for the private listener on 8081. Orders also exports `publicApp(pool): FastifyInstance` on 8080.

- [ ] Initialize the project dependencies from the root.

```bash
git init
printf 'node_modules/\n.env\n' > .gitignore
for d in orders inventory; do
  mkdir -p "$d/test"
  (cd "$d" && npm init -y && npm pkg set type=module && npm install fastify@5 pg@8)
done
```

- [ ] In each readiness test use Fastify injection with a fake pool whose query rejects. Assert `assert.equal((await app.inject('/ready')).statusCode,503)` and expect 200 when `SELECT 1` resolves.
- [ ] Run `node --test */test/ready.test.js` and confirm missing app modules.
- [ ] Implement readiness on each listener. In both schemas create `inbox(event_id uuid primary key, payload jsonb not null)` and `outbox(event_id uuid primary key, payload jsonb not null, attempts int default 0, due_at timestamptz default now(), lease_until timestamptz, token uuid, sent_at timestamptz, blocked boolean default false)`. Make migrations repeatable with `CREATE TABLE IF NOT EXISTS`. Apply on startup before listening. Close listeners then pool on SIGTERM.
- [ ] Build each directory separately with `node:22-bookworm-slim`, `WORKDIR /app`, copy manifests, `npm ci --omit=dev`, copy sources excluding node_modules and tests, run `node main.js`. Define `orders-db` and `inventory-db` using `postgres:16` with distinct volumes, users and passwords matching service names and database names `orders_test` and `inventory_test`. Publish DB ports 55431 and 55432 to host for tests. Gate app startup on its own `pg_isready` health check. Set peer URLs to `http://inventory:8081` and `http://orders:8081`. Publish only Orders HTTP 8080.
- [ ] Repeat tests and run `docker compose up -d --build --wait` then `curl -f http://localhost:8080/ready`. Expect passing tests and 200. Stop apps with `docker compose stop orders inventory` for Tasks 2–4. Keep databases up.
- [ ] Commit with `git add . && git commit -m "Boot isolated order and inventory services"`.

**Final command** (repository root, with the task prerequisites active): `node --test orders/test/ready.test.js inventory/test/ready.test.js`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Accept and replay an order atomically

**Files** Modify `orders/{schema.sql,app.js}`. Create `orders/create.js` and `orders/test/create.test.js`.

**Interfaces** Use Task 1 publicApp. Export `create(pool,key,sku): Promise<{orderId:string,status:string}>`. Client `POST /orders` requires UUID `Idempotency-Key` and JSON `{"sku":"A"}`. Return 202 with original `{orderId,status:"PENDING"}` on creation and replay. `GET /orders/:orderId` returns 200 with current status or 404.

- [ ] In each service's database test setup connect to its host port using Task 1 credentials, apply its schema and truncate its own tables before each case. In Orders call create twice concurrently with one random UUID and A. Assert `assert.equal(a.orderId,b.orderId)` and `assert.equal((await pool.query('SELECT * FROM outbox')).rowCount,1)`. Inject the same key with B and expect 409. Inject empty SKU and expect 422.
- [ ] Run `node --test orders/test/create.test.js` and expect missing create module.
- [ ] Add `orders(id uuid primary key, client_key uuid unique not null, sku text not null, status text not null check(status in ('PENDING','RESERVED','REJECTED')))`. Use one checked-out client per transaction. Insert with `ON CONFLICT(client_key) DO NOTHING RETURNING id`. Only the winner inserts Reserve.v1 with fresh UUIDs from `crypto.randomUUID()`. Losers read the committed row in a second statement and compare SKU. Roll back on error and release in finally.
- [ ] Wire the two routes and repeat the test command. Verify a forced outbox insert failure via a test-only throwing trigger also leaves zero orders. Remove the trigger in finally.
- [ ] Commit with `git add orders && git commit -m "Record pending orders and reservation requests together"`.

**Final command** (repository root, with the task prerequisites active): `node --test orders/test/create.test.js`. Expected: exit 0 and all named scenarios above pass.

## Task 3: Decide availability exactly once per order

**Files** Modify `inventory/{schema.sql,app.js}`. Create `inventory/reserve.js` and `inventory/test/reserve.test.js`.

**Interfaces** Export `reserve(pool,event): Promise<void>` handling Reserve.v1. Its only outbound message is Decision.v1 from the acceptance contract.

- [ ] Seed A with one unit. Inject two requests with distinct order IDs concurrently. Query decisions and assert `assert.deepEqual(statuses.sort(),['REJECTED','RESERVED'])`. Replay the winner with both original and fresh event IDs. Expect 204 twice, stock zero and two outbound rows total. Reuse the original event ID with changed SKU and expect 409.
- [ ] Run `node --test inventory/test/reserve.test.js` and expect missing route.
- [ ] Add `stock(sku text primary key, available integer not null check(available>=0))` and `reservations(order_id uuid primary key, sku text not null, status text not null)`. Within one transaction insert inbox first, comparing stored JSONB on conflict. Claim order ID by inserting a provisional REJECTED reservation with conflict ignored. On duplicate verify SKU and finish without emitting again.
- [ ] For a new claim execute `UPDATE stock SET available=available-1 WHERE sku=$1 AND available>0 RETURNING sku`. Promote to RESERVED only on one row. Insert the decision into outbox including unknown SKU as REJECTED. Commit before replying. Roll back all writes on conflict or failure.
- [ ] Repeat the test command and confirm both competing requests commit, with one deduction.
- [ ] Commit with `git add inventory && git commit -m "Serialize stock claims and persist final decisions"`.

**Final command** (repository root, with the task prerequisites active): `node --test inventory/test/reserve.test.js`. Expected: exit 0 and all named scenarios above pass.

## Task 4: Deliver both directions across crashes

**Files** Create `orders/decision.js`, `orders/test/decision.test.js` and in each service `relay.js` and `test/relay.test.js`. Modify both `main.js` files and `orders/app.js`.

**Interfaces** Export `applyDecision(pool,event): Promise<void>` and in each relay `tick(pool,peerUrl,send=fetch): Promise<boolean>` returning false when idle.

- [ ] Inject a RESERVED decision twice then a new REJECTED decision for that order. Assert `assert.deepEqual(codes,[204,204,409])` and GET still returns RESERVED. Test relay with a sender recording the event ID then throwing a timeout. Make due_at past, retry with 204 and assert `assert.deepEqual(ids,[eventId,eventId])`. Simulate a worker dying by expiring its lease and assert an old token cannot mark the new claim sent.
- [ ] Run `node --test --test-concurrency=1 orders/test/*.test.js inventory/test/*.test.js` and confirm the new tests fail.
- [ ] At Orders use Task 3 inbox semantics and lock the order `FOR UPDATE`. Reject missing order, SKU mismatch or conflicting terminal state with 409. Update only PENDING. Commit matching terminal replays unchanged.
- [ ] In each relay claim one unsent, unblocked, due row whose lease is absent or expired using `FOR UPDATE SKIP LOCKED` ordered by due_at and event_id. Set fresh token and 15-second lease, increment attempts and commit. POST outside the transaction with a 3-second timeout. Guard every completion by event_id and token.
- [ ] On 204 set sent_at. On 409 or 422 block and log event ID for investigation. Otherwise clear lease and retry after `min(60,2 ** min(attempts,6))` seconds. Run tick every 250 ms after the previous call settles. Log errors and continue. Stop polling before shutdown.
- [ ] Repeat serial suite. Expect green including both relay copies. Verify a 422 leaves blocked true and a subsequent tick idle.
- [ ] Commit with `git add orders inventory && git commit -m "Retry leased events and guard terminal orders"`.

**Final command** (repository root, with the task prerequisites active): `node --test --test-concurrency=1 orders/test/*.test.js inventory/test/*.test.js`. Expected: exit 0 and all named scenarios above pass.

## Task 5: Prove recovery with separate deployments

**Files** Create `test/recovery.test.mjs` and `README.md`. Modify `compose.yaml` to add app readiness health checks using Node fetch on private /ready.

**Interfaces** Use Task 2 public HTTP API and Compose service names. Use Node `execFileSync` with argument arrays for Compose operations.

- [ ] Write a test that starts with Inventory stopped, submits two distinct keys for SKU LAST, checks `assert.equal(initial.status,'PENDING')` for each, then starts Inventory and polls GET every 250 ms for at most 30 seconds. Assert sorted statuses equal `['REJECTED','RESERVED']`. Restart Inventory in finally even on failure.
- [ ] Run `docker compose start orders && node --test test/recovery.test.mjs`. Expect failure because the old images lack the routes.
- [ ] Add health checks and document this disposable fixture setup. Use a fresh Compose project for each run to isolate volumes. Stop the earlier project first.

```bash
docker compose down
export COMPOSE_PROJECT_NAME=reservation$(date +%s)
docker compose up -d --build --wait
docker compose exec -T inventory-db psql -U inventory -d inventory_test -c "INSERT INTO stock VALUES ('LAST',1)"
docker compose stop inventory
node --test test/recovery.test.mjs
```

- [ ] Verify the test passes and `docker compose exec -T inventory-db psql -U inventory -d inventory_test -c "SELECT available FROM stock WHERE sku='LAST'"` returns zero. Rebuild Orders alone with `docker compose up -d --no-deps --build orders` and verify the same GET results using IDs printed by the test.
- [ ] Document rollback. Stop new submissions, preserve both volumes and inspect oldest unsent event and blocked rows per database. Restore the previous v1-compatible image for the affected peer alone. After fixing a blocked payload incompatibility clear blocked and reset due_at for the reviewed event ID only. Preserve the event ID. For first installation stop with `docker compose down`. Never erase the inbox to force replay.
- [ ] Commit with `git add compose.yaml test README.md && git commit -m "Exercise outage recovery and independent restart"`.

**Final command** (repository root, with the task prerequisites active): `node --test test/recovery.test.mjs`. Expected: exit 0 and all named scenarios above pass.
