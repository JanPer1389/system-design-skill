# Durable Python Worker Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Process queued account credits across retries, process crashes and rolling restarts without double crediting.

**Architecture:** PostgreSQL stores jobs and leases. A synchronous worker claims one job per transaction, commits the business effect separately and conditionally acknowledges the claim. A unique receipt guards repeated execution.

**Tech Stack:** Python 3.12, psycopg 3, PostgreSQL 16, pytest 8, Linux.

**Spec:** [Project assumptions and contract](#project-assumptions-and-contract) in this example.

## Global Constraints

- Use existing dependencies and UTC timestamptz. Run tests only against disposable PostgreSQL.
- Delivery is at least once within a five-claim budget. Keep receipts for the lifetime of the corresponding business operation.
- Never hold a claim transaction during processing. Log job ID, attempt, outcome and exception class only.

## Review Focus

- Two workers racing for one job must produce one owner.
- A stale owner cannot acknowledge a replacement claim.
- A crash after credit but before acknowledgement must leave one credit.
- A crash on the last claim must leave a visible terminal record after lease expiry.
- SIGTERM during processing must prevent the next poll after the current job finishes.

## Project assumptions and contract

The installed `billing` package exposes `billing.db.connect() -> psycopg.Connection` with autocommit enabled and tuple rows. Existing `accounts(id uuid primary key, balance_cents bigint not null)` accepts positive credits. A trusted producer supplies a stable UUID per operation, reuses the same payload on retry and inserts `(id, account_id, cents)` with `ON CONFLICT (id) DO NOTHING` in its own transaction. Producer integration is outside this example. No external side effects.

Create `sql/012_jobs.sql` for jobs and `sql/013_receipts.sql` for receipts, `billing/queue.py` for transitions, `billing/credit.py` for business effects and `billing/worker.py` for process lifecycle. Existing `tests/conftest.py` supplies `db` (committed, cleaned between tests) and `account_id` (zero balance). Add `tests/test_queue.py`, `tests/test_credit.py` and `tests/test_worker.py`. Run from repository root with `DATABASE_URL` pointing to the disposable database used by both psql and connect. Run `python -m pytest -q` for a green baseline. Tasks depend on the preceding tasks.

---

## Release and rollback

- [ ] Apply 012 then 013 before starting one supervised worker with a 30-second shutdown grace period and restart on failure. Enable producers last. Check `SELECT state, count(*) FROM jobs GROUP BY state` and alert on dead rows or oldest due ready job waiting over five minutes.
- [ ] On regression pause producers, send SIGTERM and restore the prior compatible worker or leave processing paused. Retain both tables. Reconcile dead jobs against receipts before manual retry. A dead row with a receipt already applied its credit. Never generate a replacement job ID for a retry.

## Task 1: Claim due work exclusively

**Interfaces:** Produce frozen `Job(id: UUID, account_id: UUID, cents: int, attempt: int, token: UUID)` and `claim(db: Connection) -> Job | None` in `billing/queue.py`.

- [ ] In `tests/test_queue.py` define `enqueue(db, account_id, cents=25) -> UUID` to insert a fresh UUID and return it. Write `test_locked_row` with a second connection and `test_future` asserting no claim for a row due tomorrow.

```python
key = enqueue(db, account_id)
with connect() as other, db.transaction():
    db.execute("SELECT id FROM jobs WHERE id=%s FOR UPDATE", (key,))
    other.execute("SET statement_timeout = '1s'")
    assert claim(other) is None
job = claim(db)
assert (job.id, job.attempt) == (key, 1)
assert claim(db) is None
```

- [ ] Run `python -m pytest -q tests/test_queue.py`. Expect missing queue module.
- [ ] In `sql/012_jobs.sql` create `jobs` with UUID primary key `id`, required `account_id` referencing accounts, positive bigint `cents`, text `state` default `ready` constrained to ready/running/done/dead, integer `attempt` default 0 constrained to 0..5 and `due_at timestamptz` default now(). All preceding fields are non-null. Add nullable `token uuid`, `lease_until timestamptz` and `last_error text`. Require both lease fields populated only in running state and both null otherwise. Index ready rows on `(due_at,id)` and running rows on `(lease_until,id)`.
- [ ] Apply once with `psql "$DATABASE_URL" -1 -v ON_ERROR_STOP=1 -f sql/012_jobs.sql`. Expect successful table and index creation.
- [ ] Implement claim in an explicit transaction. Select one ready row due by database now with attempt below five ordered by due_at,id using `LIMIT 1 FOR UPDATE SKIP LOCKED`. Return None when empty. Update to running, increment attempt, assign uuid4 token and lease until database now plus 60 seconds. Build Job from RETURNING.
- [ ] Run `python -m pytest -q tests/test_queue.py`. Expect both tests green.
- [ ] Run `git add sql/012_jobs.sql billing/queue.py tests/test_queue.py` then `git commit -m "Claim due credits with row locks"`.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_queue.py`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Recover leases and bound retries

**Interfaces:** Extend queue with `finish(db: Connection, job: Job, error: str | None = None, *, permanent: bool = False) -> bool` and `recover(db: Connection) -> int` returning the number transitioned.

- [ ] Add `test_stale_token` and `test_last_crash` in `tests/test_queue.py`. Simulate expiry by setting lease_until to database now minus one second. Seed attempt 4 before claiming in the last-crash case.

```python
first = claim(db)
db.execute("UPDATE jobs SET lease_until=now()-interval '1 second'")
assert recover(db) == 1
second = claim(db)
assert second.attempt == 2 and second.token != first.token
assert not finish(db, first)
assert finish(db, second)
# In test_last_crash after expiry and recovery
assert db.execute("SELECT state, last_error FROM jobs").fetchone() == ("dead", "LeaseExpired")
assert claim(db) is None
```

- [ ] Add `test_failure_schedule` parametrized over attempts 1..5. In a transaction compare due_at minus now() to 5, 10, 20, 40 seconds for attempts 1..4. Assert dead on attempt 5 and on permanent failure at attempt 1.
- [ ] Run `python -m pytest -q tests/test_queue.py`. Expect missing finish and recover.
- [ ] Implement finish with one UPDATE matching id, running state, token and unexpired lease. Return rowcount == 1. Clear lease fields, store error class or null. Success becomes done, permanent or exhausted failure becomes dead, otherwise ready with delay `5 * 2 ** (attempt - 1)` seconds.
- [ ] Implement recover as one UPDATE over a locked batch of at most 100 expired running rows ordered by lease_until,id with SKIP LOCKED. Clear lease fields, record LeaseExpired, set due_at to now and mark ready below five attempts or dead otherwise.
- [ ] Repeat `python -m pytest -q tests/test_queue.py`. Expect green.
- [ ] Run `git add billing/queue.py tests/test_queue.py` then `git commit -m "Fence stale claims and bound retries"`.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_queue.py`. Expected: exit 0 and all named scenarios above pass.

## Task 3: Make credit replay safe

**Interfaces:** Consume Job. Produce `billing.credit.apply_credit(db: Connection, job: Job) -> None` and `InvalidCredit(ValueError)`.

- [ ] In `tests/test_credit.py` add `test_replay` for a claimed 25-cent job. Simulate losing the acknowledgement after commit.

```python
apply_credit(db, job)
db.execute("UPDATE jobs SET lease_until=now()-interval '1 second'")
recover(db)
retry = claim(db)
apply_credit(db, retry)
assert finish(db, retry)
assert db.execute("SELECT balance_cents FROM accounts WHERE id=%s", (account_id,)).fetchone() == (25,)
assert db.execute("SELECT count(*) FROM credit_receipts").fetchone() == (1,)
```

- [ ] Add `test_rollback` calling apply_credit inside `db.transaction()` then raising RuntimeError before outer commit. Catch with pytest.raises and assert zero receipts and unchanged balance.
- [ ] Run `python -m pytest -q tests/test_credit.py`. Expect missing credit module.
- [ ] Create `sql/013_receipts.sql` containing `CREATE TABLE credit_receipts (job_id uuid PRIMARY KEY REFERENCES jobs(id), applied_at timestamptz NOT NULL DEFAULT now())`. Apply with `psql "$DATABASE_URL" -1 -v ON_ERROR_STOP=1 -f sql/013_receipts.sql`.
- [ ] In `billing/credit.py` reject nonpositive cents with InvalidCredit. In one transaction insert receipt `ON CONFLICT DO NOTHING RETURNING job_id`. If inserted, increment balance atomically by cents for the account. Raise InvalidCredit on missing account so the receipt rolls back. Return normally on duplicate.
- [ ] Run `python -m pytest -q tests/test_credit.py tests/test_queue.py`. Expect green.
- [ ] Run `git add sql/013_receipts.sql billing/credit.py tests/test_credit.py` then `git commit -m "Commit credit and receipt atomically"`.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q tests/test_credit.py tests/test_queue.py`. Expected: exit 0 and all named scenarios above pass.

## Task 4: Drain one in-flight job on shutdown

**Interfaces:** Consume queue and credit APIs. Produce `billing.worker.run(db: Connection, stop: threading.Event) -> None` and `python -m billing.worker`.

- [ ] In `tests/test_worker.py` add `test_drain`. Insert two ready jobs and replace the worker's apply_credit binding with a callback that calls the real handler then signals the process. Run main in the pytest main thread with signal handlers restored in finally. Use a test timeout via the CI runner.

```python
def terminate_after_credit(conn, job):
    apply_credit(conn, job)
    signal.raise_signal(signal.SIGTERM)

monkeypatch.setattr(worker, "apply_credit", terminate_after_credit)
worker.main()
assert db.execute("SELECT state FROM jobs ORDER BY state").fetchall() == [("done",), ("ready",)]
```

- [ ] Add `test_handler_failure` using callbacks that set stop then raise InvalidCredit or TimeoutError. Assert dead or ready respectively, with the exception class in last_error. Add `test_idle_stop` with a preset event and assert claim is never called.
- [ ] Run `python -m pytest -q tests/test_worker.py`. Expect missing worker.
- [ ] Implement run. While stop is clear, recover, recheck stop, claim and wait with `stop.wait(1)` on empty. Finish any acquired job. Catch exceptions only around apply_credit, classify InvalidCredit as permanent and other Exception instances as retryable. Log lost ownership on false finish. Let queue or connection failures exit nonzero for supervisor restart.
- [ ] Implement `main() -> None` with Event, SIGTERM and SIGINT handlers calling stop.set(), connection context and guarded module entry. Set session statement_timeout to 10 seconds and lock_timeout to 3 seconds. Restore handlers on exit.
- [ ] Run `python -m pytest -q`. Expect green. In disposable staging kill a worker after claim before credit, restart after 61 seconds and verify done with attempt 2 and one receipt.
- [ ] Run `git add billing/worker.py tests/test_worker.py` then `git commit -m "Drain credit worker on termination"`.

**Final command** (repository root, with the task prerequisites active): `python -m pytest -q`. Expected: exit 0 and all named scenarios above pass.
