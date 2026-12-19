# Room booking Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Let a visitor select a published room slot, book it and see confirmation or recover from a competing booking.

**Architecture:** One Fastify process serves a React build and two modules sharing PostgreSQL. Schedule owns published slots. Bookings calls Schedule through a local interface in the same transaction and owns exclusive claims. A single release can change both modules together.

**Tech Stack:** PostgreSQL 16, pg 8, Fastify 5, React 19, TypeScript 5, Vite 6, Playwright, node:test.

**Spec:** The fictional acceptance contract below is the complete design for this example. All paths are relative to a fresh repository. Commands are proposed Bash steps for implementation and have not been run.

## Global Constraints

- Start in an empty directory with Git, Node 22.14+, npm and Docker Compose v2. Use ES modules and commit lockfiles.
- Bind published ports to loopback. Use disposable development credentials only. This single-user demonstration has no public authentication boundary.
- Run database tests serially with separate connections for competing transactions. Refuse test cleanup unless the database name ends in `_test`.
- Book one fixed slot at a time. Published slots are immutable and non-overlapping per room. Only future slots may be booked.
- Store timestamps as timestamptz and display UTC explicitly. No accounts, cancellations or payments in this scope.
- Use Feature-Sliced Design (FSD). Dependencies descend from app to pages, features, entities and shared. Import other slices through their index.ts. No peers import one another.
- Backend modules expose index.js. SQL belongs to the module owning the table. One database enforces the foreign key and uniqueness.

## Review Focus

- Slots starting exactly now disappear and cannot be booked (Tasks 1–2).
- Simultaneous visitors cannot both win (Task 2).
- A lost success response permits retry with the same key (Tasks 2–3).
- A stale selection triggers an announcement and refresh (Task 4).
- A failed list fetch offers retry without claiming that no slots exist (Task 4).

---

## Acceptance contract and file map

```mermaid
flowchart LR
  Visitor --> React
  React -->|GET /api/slots| Routes
  React -->|POST /api/bookings| Routes
  subgraph Fastify
    Routes --> Bookings
    Bookings -->|findSlot| Schedule
    Routes --> Schedule
  end
  Schedule --> DB[(PostgreSQL)]
  Bookings --> DB
```

`server/app.js` composes HTTP handlers. `server/main.js` starts the process. `server/schedule/` and `server/bookings/` each own a schema and public API. `db/` owns migration order and development data. `src/app/` mounts the page, `src/pages/booking/` coordinates loading and selection, `src/features/book-slot/` manages submission, `src/entities/slot/` models a slot, `src/shared/api/` handles HTTP. `e2e/` verifies the compiled application.

GET /api/slots returns 200 with `{"slots":[{"id":1,"room":"Oak","startsAt":"2035-04-02T09:00:00.000Z"}]}` sorted by start then ID. POST /api/bookings accepts a UUID `Idempotency-Key` and `{"slotId":1}`. Return 201 with `{bookingId:string,slotId:number}` including exact replay. Return JSON `{code:string}` with 422 INVALID_INPUT, 404 UNKNOWN_SLOT, 409 SLOT_UNAVAILABLE or 409 KEY_REUSED. Unexpected errors return 500 INTERNAL without SQL details.

## Task 1: Publish the future schedule

**Files** Create `package.json`, `package-lock.json`, `.gitignore`, `compose.yaml`, `db/{migrate.js,seed.js}`, `server/{app.js,main.js}`, `server/schedule/{schema.sql,index.js}` and `test/{database.js,schedule.test.js}`.

**Interfaces** Export `build(pool): FastifyInstance`, `listFuture(client): Promise<Slot[]>` and `findSlot(client,id): Promise<{slot:Slot,future:boolean}|null>`. Slot uses the GET fields above. Accept a pg PoolClient in both schedule functions.

- [ ] Bootstrap from the empty directory.

```bash
git init
npm init -y
npm pkg set type=module scripts.start="node server/main.js" scripts.migrate="node db/migrate.js" scripts.seed="node db/seed.js" scripts.test="node --test --test-concurrency=1 test/*.test.js"
npm install fastify@5 pg@8
printf 'node_modules/\ndist/\n.env\ntest-results/\nplaywright-report/\n' > .gitignore
export DATABASE_URL=postgres://rooms:local@127.0.0.1:55433/rooms_test
```

- [ ] Define Compose `db` with `postgres:16`, POSTGRES_USER rooms, POSTGRES_PASSWORD local, POSTGRES_DB rooms_test, port `127.0.0.1:55433:5432`, named data volume and `pg_isready -U rooms -d rooms_test` health check. Run `docker compose up -d --wait` and expect healthy.
- [ ] In test/database.js create a pool from DATABASE_URL, enforce the test suffix before truncation and close after suite. In schedule.test.js insert three slots at `now()` and ± one hour within a single transaction. On that client assert `assert.deepEqual((await listFuture(client)).map(s=>s.id),[3])` and `assert.equal((await findSlot(client,2)).future,false)` for ID 2 starting now. Roll back the fixture.
- [ ] Run `npm test` and verify missing schedule module.
- [ ] Create `schedule.slots(id integer primary key, room text not null, starts_at timestamptz not null, unique(room,starts_at))`. Use repeatable schema and table creation. Migration runner reads schema.sql relative to import.meta.url and applies it transactionally before closing the pool. Seed IDs 1 and 2 for Oak at next UTC midnight plus 9 and 10 hours with conflict ignored. Use a fresh test fixture for each run. Clear the fixture in the suite teardown so manual seeding always starts empty.
- [ ] Implement schedule functions using `starts_at > now()` and ISO serialization. Wire GET through build with checked-out client released in finally. Start on 127.0.0.1 port 3000 and close pool on shutdown.
- [ ] Run `npm run migrate && npm run migrate && npm test`. Expect both migrations succeed and only ID 3 listed. Add a Fastify injection test for GET sorting two equal starts by ID in different rooms.
- [ ] Commit after `npm test` passes with `git add . && git commit -m "Expose future room slots in UTC"`.

**Final command** (repository root, with the task prerequisites active): `npm test`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Enforce one booking per slot

**Files** Create `server/bookings/{schema.sql,index.js}` and `test/bookings.test.js`. Modify `db/migrate.js`, `server/app.js` and `test/database.js`.

**Interfaces** Consume Schedule's public functions. Export `book(pool,key,slotId): Promise<{bookingId:string,slotId:number}>` and `available(client,slots): Promise<Slot[]>`. Use the acceptance contract for HTTP errors.

- [ ] Seed two future slots and one expired slot before each test. Submit two different UUIDs concurrently for ID 1 via Fastify injection and assert `assert.deepEqual(replies.map(r=>r.statusCode).sort(),[201,409])`. Assert GET includes only ID 2. Repeat with identical keys and assert both 201 bodies match and only one row exists.
- [ ] Test successful replay after expiry by injecting a Schedule test double returning future false after the first call through `build(pool,schedule=realSchedule)`. Pass this dependency to `book(pool,key,slotId,schedule=realSchedule)`. Expect replay 201, changed slot with the same key KEY_REUSED, fresh key on expired slot SLOT_UNAVAILABLE, unknown ID UNKNOWN_SLOT and string ID INVALID_INPUT.
- [ ] Run `npm test` and expect POST 404 instead of 201.
- [ ] Apply bookings schema after schedule. Create `bookings.claims(id uuid primary key, intent uuid unique not null, slot_id integer unique not null references schedule.slots(id))`. Truncate claims and slots together in tests. Filter occupied IDs via a parameterized `slot_id = ANY($1::int[])` query inside available. Compose it after listFuture in GET.
- [ ] Validate UUID and positive 32-bit integer without coercion. In a READ COMMITTED transaction look up intent before checking time. On a miss call findSlot, reject missing or expired slots, then insert with random UUID and `ON CONFLICT DO NOTHING RETURNING id`. If no row returned, read intent again in a separate statement. Matching slot replays success, different slot raises KEY_REUSED and absent intent raises SLOT_UNAVAILABLE. Commit before responding, roll back errors and release the client.
- [ ] Run `npm run migrate && npm test`. Confirm all statuses and row counts. Run `npm run seed && npm start` and check `curl -f http://127.0.0.1:3000/api/slots` in another terminal. Stop the process before browser tests.
- [ ] Commit with `git add server db test && git commit -m "Enforce atomic booking and intent replay"`.

**Final command** (repository root, with the task prerequisites active): `npm test`. Expected: exit 0 and all named scenarios above pass.

## Task 3: Build the FSD booking interaction

**Files** Create `tsconfig.json`, `src/shared/api/index.ts`, `src/entities/slot/index.ts`, `src/features/book-slot/{index.ts,BookSlot.tsx,BookSlot.test.tsx}`. Modify npm manifests.

**Interfaces** Export `request<T>(path:string,init?:RequestInit):Promise<T>` and `ApiError` with string code in shared. Export `Slot` and `listSlots():Promise<Slot[]>` in entities. Export `BookSlot({slot,onBooked,onUnavailable})` with Slot input, `onBooked(id:string):void` and `onUnavailable():void`.

- [ ] Install client dependencies and configure strict TypeScript with ES2022, DOM, module ESNext, bundler resolution, react-jsx, noEmit and include src.

```bash
npm install react@19 react-dom@19
npm install -D typescript@5 @types/react@19 @types/react-dom@19 vite@6 vitest@3 jsdom@26 @testing-library/react @testing-library/user-event
npm pkg set scripts.ui="vitest run src --environment jsdom" scripts.build="tsc && vite build"
```

- [ ] Mock fetch to reject once then return 201. Click Book and Retry using user-event. Assert `expect(keys[1]).toBe(keys[0])`, `expect(keys[0]).toBeTruthy()` and `expect(onBooked).toHaveBeenCalledTimes(1)`. Hold the first promise open to verify the button is disabled. Reset mocks and clean up DOM after each test.
- [ ] Run `npm run ui` and verify missing BookSlot.
- [ ] Implement request with JSON decoding and ApiError on non-2xx. Entity listSlots unwraps slots. BookSlot creates one `crypto.randomUUID()` per mounted selection. Send JSON with Content-Type and Idempotency-Key. Disable while pending. Retry network and 5xx failures with the same key. On SLOT_UNAVAILABLE call onUnavailable. Surface other codes as an alert without automatic retry.
- [ ] Run `npm run ui && npx tsc`. Expect passing retry and pending assertions and no type errors.
- [ ] Commit with `git add package*.json tsconfig.json src && git commit -m "Preserve booking identity through retry"`.

**Final command** (repository root, with the task prerequisites active): `npm run ui`. Expected: exit 0 and all named scenarios above pass.

## Task 4: Serve and verify the complete booking flow

**Files** Create `index.html`, `src/app/main.tsx`, `src/pages/booking/{index.ts,BookingPage.tsx}`, `playwright.config.ts`, `e2e/booking.spec.ts` and `README.md`. Modify `server/main.js` and npm manifests.

**Interfaces** Export `BookingPage(): JSX.Element` using the JSX type imported from React. Mount at `#root`. Serve dist from the same origin as Task 2 routes.

- [ ] Run `npm install @fastify/static@8 && npm install -D @playwright/test && npx playwright install chromium`. Configure Playwright with baseURL `http://127.0.0.1:3000`, one worker and webServer command `npm start` waiting for /api/slots. Before each case guard DATABASE_URL, truncate both tables and run the seed script.
- [ ] Open two pages before booking. Select Oak 09:00 UTC in both. Submit on page one and assert `await expect(first.getByRole('status')).toContainText('Booking confirmed')`. Submit on page two and assert `await expect(second.getByRole('alert')).toHaveText('Slot taken. Choose another time.')`. Expect only 10:00 UTC available after refresh and after reload.
- [ ] Abort the first GET in another case using a one-shot page.route. Verify `await expect(page.getByText('No slots available')).toHaveCount(0)`, click Retry and expect two choices.
- [ ] Run `npm run seed && npx playwright test` and expect missing page controls.
- [ ] Register @fastify/static in main.js with absolute dist root before listening. Point index.html at /src/app/main.tsx. Import React in each TSX file for the classic JSX transform. In BookingPage render loading, list failure with Retry, successful empty state or radio choices with room, ISO date and HH:mm UTC. Mount BookSlot keyed by selected ID. Keep it mounted during retry. Clear selection and refresh after either callback. Keep confirmation with booking ID in role=status or conflict in role=alert through refresh. Import only slice public APIs across boundaries.
- [ ] Run `npm test && npm run ui && npm run build && npx playwright test`. Expect two browser cases green and no TypeScript errors. Confirm built JS loads from the Fastify origin.
- [ ] Document clean startup with Task 1 DATABASE_URL, `npm ci && docker compose up -d --wait && npm run migrate && npm run seed && npm run build && npm start`. Visit `http://127.0.0.1:3000/` and book each remaining slot. Verify empty state on reload.
- [ ] Document rollback. Stop writes and retain the volume. Restore server and dist together from the previous booking-aware release. A schedule-only release would expose occupied slots, so keep traffic disabled on first-release rollback. Use `docker compose down` to stop locally without deleting persisted claims.
- [ ] Commit with `git add . && git commit -m "Serve the booking page and verify competing visitors"`.

**Final command** (repository root, with the task prerequisites active): `npx playwright test`. Expected: exit 0 and all named scenarios above pass.
