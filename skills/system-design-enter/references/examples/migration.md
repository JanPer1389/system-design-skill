# Product Price Migration Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Move USD prices from decimal dollars to integer cents and introduce a versioned API while continuing to serve requests.

**Architecture:** Expand PostgreSQL first. Keep decimal writes authoritative while old binaries run, backfill online, then switch readers and writers separately. Retire the legacy column only after the rollback window.

**Tech Stack:** PostgreSQL 15, Python 3.12, psycopg 3, FastAPI, pytest, existing rolling deployments.

**Spec:** [Embedded design](#design-and-assumptions). Fictional repository and workload. Commands describe future execution.

## Global Constraints

- Preserve every value from 0.00 through 9999999999.99 USD. Use Decimal or integers throughout.
- Keep v1 wire responses stable until every registered client migrates. Use the same authentication, authorization and audit path for both versions.
- No table rewrite or maintenance outage. Use a 500 ms lock timeout for DDL, retry later on contention and never terminate application sessions.
- Run pytest on disposable PostgreSQL only. Apply each SQL file separately using the normal release pipeline. Never auto-apply later phases.

## Review Focus

- One cent and maximum price round-trip exactly.
- A legacy write during backfill wins over stale work.
- Locked rows skipped by a batch are eventually reconciled.
- Booleans and fractional cents are rejected before persistence.
- Mixed application versions see the same committed price during rollback.

---

## Design and assumptions

Assume products(id bigint PRIMARY KEY, price numeric(12,2) NOT NULL CHECK (price >= 0)) with finite values, ten million rows and no price default. Inventory confirms explicit column lists, a single product service, no price-dependent views and no external writers. Existing GET and PUT /v1/products/{id}/price return 200 with {"price":"12.30"}. PUT takes the same shape. Missing products return 404. Last committed update wins. Existing tests/conftest.py provides db, a second connection factory connect(), an authenticated client and apply_sql(path) on isolated databases. Seed product 7 with 12.30 before each test. Assume Bash, psql, requirements-dev.txt and live flags in app/settings.py.

| Phase | Files and ownership | Gate |
| --- | --- | --- |
| Expand | db/101_expand.sql mirrors old writes | All existing binaries still pass |
| Fill | jobs/fill_prices.py and db/102_validate.sql establish parity | Zero missing or divergent rows |
| Expose | app/prices.py and app/routes.py serve v1 and v2 | Read and API canaries pass |
| Switch | db/103_bridge.sql and app/prices.py support both writers | All writers use cents |
| Contract | app/routes.py, app/prices.py and db/104_contract.sql retire legacy dependencies | Client and binary rollback windows closed |

Run `python -m pip install -r requirements-dev.txt && python -m pytest -q` for the baseline. Require green tests. In staging use `psql "$STAGING_DSN" -X -v ON_ERROR_STOP=1 -f db/101_expand.sql` for the first migration and substitute each subsequent filename only at its gate. Each SQL file owns its transactions. Rehearse on a production-sized copy under concurrent v1 traffic. Stop rollout on any unexpected response mismatch or migration-related 5xx.

## Final release and recovery

Require client-owner signoff, 30 consecutive days of zero legitimate v1 calls and a verified restore rehearsal. Deploy the cents-only service first. Drain old workers, jobs and pooled connections. Check query logs for legacy access over a complete seven-day reporting cycle. Before 104, rollback to the dual-compatible build remains possible.

Apply 104 separately. On lock timeout inspect completed phases and retry after contention clears. After the column drops, keep serving with the last tested cents-only build. To restore legacy compatibility, first add a nullable decimal column, install a cents-authoritative mirror, backfill from cents in locked batches and verify parity. Restore the bidirectional bridge and original constraints before admitting any legacy writer. Never restore an old snapshot over newer committed prices.

## Task 1: Mirror decimal writes

**Files:** Create db/101_expand.sql and tests/test_expand.py.

**Interfaces:** Consume products.price. Produce nullable price_minor bigint and a BEFORE INSERT OR UPDATE row trigger products_price_bridge calling sync_product_price() RETURNS trigger.

- [ ] Write test_expand applying 101 after seeding. Insert product 8 through legacy SQL and update product 7. Read price_minor directly.

```python
# test_legacy_boundaries
assert db.execute("SELECT price_minor FROM products WHERE id IN (7,8) ORDER BY id").fetchall() == [(1,), (999999999999,)]
```

- [ ] Run `python -m pytest -q tests/test_expand.py`. Expect missing migration.
- [ ] In 101 use BEGIN, SET LOCAL lock_timeout = '500ms', add the nullable column without a default and install the trigger assigning NEW.price_minor from (NEW.price * 100)::bigint on every write. Add named CHECK products_price_parity requiring price_minor IS NOT NULL AND price_minor = price * 100 AND price_minor BETWEEN 0 AND 999999999999 as NOT VALID. Commit together.
- [ ] Repeat the test and existing v1 suite with `python -m pytest -q`. Expect green. Apply 101 in staging, verify existing untouched rows may still be NULL and new writes always match.
- [ ] Commit with `git add db/101_expand.sql tests/test_expand.py && git commit -m "Mirror legacy prices to cents on write"`.

**Release gate:** Apply 101 before starting any job. On lock timeout the transaction rolls back. If the trigger causes errors before any new readers exist, remove the parity check and trigger together under the same lock budget. Repeat full reconciliation after repair.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Backfill without overwriting concurrent updates

**Files:** Create jobs/fill_prices.py, db/102_validate.sql and tests/test_fill.py.

**Interfaces:** Consume 101. Export fill_batch(conn: Connection, after: int | None, limit: int = 500) -> list[int] returning committed ids in ascending order. CLI reads DATABASE_URL.

- [ ] Write test_skip_and_revisit with two connections. Lock 7 on the first, leaving another legacy row 8 unlocked. Run a batch on the second. Change 7 to 9.99 before committing the first. Repeat with a locked row 9 released unchanged.

```python
assert fill_batch(worker, None) == [8]
# after concurrent update and release of unchanged row
assert fill_batch(worker, None) == [9]
assert worker.execute("SELECT price_minor FROM products WHERE id=7").fetchone() == (999,)
assert fill_batch(worker, None) == []
```

- [ ] Run `python -m pytest -q tests/test_fill.py`. Expect missing job.
- [ ] Implement a single transaction per batch on an autocommit connection. Select null rows above the optional cursor in primary key order LIMIT 500 FOR UPDATE SKIP LOCKED in a CTE. UPDATE from those keys using the current row price and a second null guard. Sort returned ids. Sleep 50 ms between commits. Resume from the largest returned id, restarting from the beginning on empty batches until a full count confirms zero nulls.
- [ ] In 102 validate products_price_parity in its own transaction with the lock budget. Keep validation separate from later exclusive locks.
- [ ] Repeat tests. Run `DATABASE_URL="$STAGING_DSN" python -m jobs.fill_prices`, interrupt after two commits and restart. Expect completion. Run the following query before applying 102 and again after validation. Both counts must be zero.

```sql
SELECT count(*) FROM products
WHERE price_minor IS DISTINCT FROM price * 100;
```

- [ ] Commit with `git add jobs/fill_prices.py db/102_validate.sql tests/test_fill.py && git commit -m "Backfill cents with restartable locked batches"`.

**Release gate:** Pause the worker if replica lag exceeds 5 seconds or write p95 exceeds 120% of its preceding 30-minute baseline for five minutes. Resume after ten healthy minutes. Keep completed batches. Require validated parity on the primary and replay on read replicas before enabling cents reads.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_fill.py`. Expected: exit 0 and all named scenarios above pass.

## Task 3: Serve both price contracts

**Files:** Modify app/settings.py, app/prices.py and app/routes.py. Create tests/test_price_versions.py.

**Interfaces:** Consume validated 102. Expose to_minor(value: Decimal) -> int, from_minor(value: int) -> Decimal, read_price(product_id: int) -> Decimal and write_price(product_id: int, value: Decimal) -> Decimal. Add READ_MINOR and ENABLE_V2 flags defaulting false.

- [ ] Write test_versions parameterized over READ_MINOR with ENABLE_V2 true. Set v1 and v2 to their respective paths for product 7. Include the invalid values below and assert unchanged data.

```python
assert client.get(v2).json() == {"amount_minor": 1230, "currency": "USD"}
for bad in (True, 1.2, "1", -1, 1000000000000):
    assert client.put(v2, json={"amount_minor": bad, "currency": "USD"}).status_code == 422
assert client.get(v1).json() == {"price": "12.30"}
assert client.put(v2, json={"amount_minor": 1, "currency": "USD"}).status_code == 200
assert client.get(v1).json() == {"price": "0.01"}
```

- [ ] Run `python -m pytest -q tests/test_price_versions.py`. Expect missing route or flag.
- [ ] Implement exact Decimal scaling in app/prices.py. Use fixed SQL variants for reads, preserving decimal writes. Reuse existing access checks and missing-row handling. Register GET and PUT /v2/products/{id}/price in app/routes.py behind ENABLE_V2. Require a strict bounded integer and literal USD, forbid extra keys and return the same object shape. Disabled routes return 404.
- [ ] Run `python -m pytest -q`. Expect both flag variants and unchanged v1 tests green.
- [ ] Commit with `git add app/settings.py app/prices.py app/routes.py tests/test_price_versions.py && git commit -m "Serve integer USD prices alongside v1"`.

**Release gate:** Deploy to the full fleet with flags off. Enable READ_MINOR for 5%, 25% and 100% of instances with 30 healthy minutes per step. Check parity and Task 2 latency limits. Enable v2 fleet-wide before migrating clients. Revert READ_MINOR independently if needed. Keep v2 available once clients depend on it.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q`. Expected: exit 0 and all named scenarios above pass.

## Task 4: Switch writers with a reversible bridge

**Files:** Create db/103_bridge.sql and tests/test_price_bridge.py. Modify app/settings.py and app/prices.py.

**Interfaces:** Replace sync_product_price() in place. Add WRITE_MINOR default false. Keep Task 3 function signatures.

- [ ] Write test_mixed_writers applying 101–103 in order with backfill before validation. Use separate committed transactions for a cents-only update, a legacy update and a cents-only insert. Exercise the application with WRITE_MINOR both ways.

```python
# after setting cents to 205
assert legacy.execute("SELECT price FROM products WHERE id=7").fetchone() == (Decimal("2.05"),)
# after legacy rollback writes 3.40
assert current.execute("SELECT price_minor FROM products WHERE id=7").fetchone() == (340,)
# after inserting product 9 with 50 cents
assert legacy.execute("SELECT price FROM products WHERE id=9").fetchone() == (Decimal("0.50"),)
```

- [ ] Run `python -m pytest -q tests/test_price_bridge.py`. Expect missing 103.
- [ ] In 103 replace the trigger function inside a bounded transaction. For INSERT derive the missing field. For UPDATE compare each field with OLD using IS DISTINCT FROM and derive its counterpart only when exactly one changed. Divide by 100.00 for decimal dollars. Let parity reject inconsistent dual inputs.
- [ ] Implement WRITE_MINOR in app/prices.py for inserts and updates, returning the saved value via RETURNING. Keep existing transaction and audit boundaries.
- [ ] Repeat the bridge suite and full pytest suite. Rehearse toggling WRITE_MINOR back to false after a cents write. Require zero parity violations.
- [ ] Commit with `git add db/103_bridge.sql app/settings.py app/prices.py tests/test_price_bridge.py && git commit -m "Allow old and new writers during rollout"`.

**Release gate:** Apply 103 before deploying the new writer. Use Task 3 canary stages for WRITE_MINOR. If errors rise, return to decimal writes with 103 still installed. Keep both representations for at least 30 days.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_price_bridge.py`. Expected: exit 0 and all named scenarios above pass.

## Task 5: Retire the old contract and column

**Files:** Modify app/routes.py, app/settings.py, app/prices.py and tests/test_price_versions.py. Create db/104_contract.sql and tests/test_price_contract.py. Retain historical SQL tests against their own migration snapshots.

**Interfaces:** Consume 103 with both minor flags enabled. Produce mandatory price_minor bigint with independent range check. Only v2 remains public.

- [ ] Write test_contract against both pre-104 and post-104 schemas. Move previous application flag tests into the archived release test suite or replace them with permanent v2 boundary assertions. Preserve the mixed SQL writer tests against 103.

```python
assert client.get("/v1/products/7/price").status_code == 404
assert client.put("/v2/products/7/price", json={"amount_minor": 0, "currency": "USD"}).status_code == 200
assert client.get("/v2/products/7/price").json() == {"amount_minor": 0, "currency": "USD"}
```

- [ ] Run `python -m pytest -q tests/test_price_contract.py`. Expect v1 still reachable on 103.
- [ ] Remove v1 routes, flags and legacy SQL from the running service. Keep the v2 validation, audit path and exact conversions.
- [ ] In 104 add independent NOT VALID checks for non-null and range, then validate in a separate transaction. In a final short transaction set NOT NULL using the validated check, drop the bridge trigger and function, parity constraint and price column without CASCADE. Apply the lock timeout in each transaction. Make earlier phases retryable by checking named constraints in pg_constraint for products.
- [ ] Run `python -m pytest -q` and replay staging traffic through both schemas. Expect unchanged v2 results and no undefined-column errors.
- [ ] Commit with `git add app/routes.py app/settings.py app/prices.py tests/test_price_versions.py tests/test_price_contract.py db/104_contract.sql && git commit -m "Retire decimal storage after v1 sunset"`.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_price_contract.py`. Expected: exit 0 and all named scenarios above pass.
