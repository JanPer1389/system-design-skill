# Offline Notes Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Create, edit and delete plain text notes with offline reload after one successful online installation.

**Architecture:** The React page composes an editor and the note entity. IndexedDB owns committed records. A service worker caches only the application shell.

**Tech Stack:** Node 22.14, npm, Vite 6, React 19, strict TypeScript 5, idb 8, Vitest 3, Playwright.

**Spec:** [Embedded design](#design-and-assumptions). This fictional example starts in an empty Git repository. Commands below are future implementation steps.

## Global Constraints

- Use one browser profile on a stable HTTPS origin or localhost, with one active editing tab. Clearing site data removes notes.
- Keep note content on device. No telemetry, remote fonts, external scripts or sync.
- Follow Feature-Sliced Design (FSD). Imports cross slices through index.ts and point down from app to pages to features to entities. Skip unused layers.
- Use explicit Save. Accept 1–10,000 UTF-16 code units with at least one non-whitespace character. Preserve surrounding whitespace.

## Review Focus

- Equal timestamps give stable ordering after reload.
- A transaction abort leaves the previous note intact.
- Quota exhaustion preserves unsaved text for retry.
- Switching away from a dirty draft requires confirmation.
- A cold offline navigation restores the shell and saved notes.

---

## Design and assumptions

A user opens /, selects New or a saved note, edits a labeled textarea and saves. The list shows the first nonblank line of each note as text. Delete requires confirmation. Installation completes when the worker is active and the document is controlled. Before that point, offline startup is unavailable. Browser storage eviction remains possible.

| Owner | Responsibility | Depends on |
| --- | --- | --- |
| src/entities/note | Validation, ordering and atomic local writes | Browser storage |
| src/features/edit-note | Draft state and save feedback | Note public API |
| src/pages/notes | Selection, navigation and deletion | Editor and note |
| src/app | Mount and offline lifecycle | Notes page |

## Release and rollback

Publish hashed assets first, HTML next and sw.js last at the same origin. Keep previous assets available. Smoke test a fresh profile online and offline before widening rollout. On failure republish the last passing bundle and worker, reconnect and close all tabs to activate it. For a first release, pause distribution and ship a corrected worker. Never delete IndexedDB during rollback. Verify a previously saved note survives recovery.

## Task 1: Persist notes atomically

**Files:** Create package.json, package-lock.json, tsconfig.json, .gitignore, src/entities/note/{index.ts,model.ts,repository.ts,repository.test.ts}.

**Interfaces:** Consume IDBFactory via global indexedDB. Export Note = { id: string, body: string, updatedAt: number }, valid(body: string): boolean and openNotes(name: string): Promise<Notes>. Notes exposes list(): Promise<Note[]>, save(note: Note): Promise<void>, remove(id: string): Promise<void> and close(): void.

- [ ] Run `npm init -y`, `npm install idb@8` and `npm install -D typescript@5 vitest@3 fake-indexeddb@6 @types/node@22`. Ignore node_modules, dist, test-results and playwright-report.
- [ ] Set strict, noEmit, target ES2022, module ESNext, moduleResolution Bundler and jsx react-jsx in tsconfig.json. Include src and tests.
- [ ] Write repository.test.ts using fake-indexeddb/auto and a unique database per test. Seed a and b at timestamp 42. For the abort case spy on IDBObjectStore.prototype.put, call the original and abort its transaction before returning the request. Restore the spy after the rejection.

```ts
// stable ties after reopen
expect((await reopened.list()).map(n => n.id)).toEqual(['a', 'b'])
// aborted overwrite
await expect(db.save({...a, body: 'lost'})).rejects.toBeDefined()
expect((await db.list())[0]).toEqual(a)
// deletion and limits
await db.remove('a')
expect(await db.list()).toEqual([b])
expect([' ', 'x'.repeat(10000), 'x'.repeat(10001)].map(valid)).toEqual([false,true,false])
```

- [ ] Run `npx vitest run src/entities/note`. Expect a missing public API.
- [ ] Define Note and valid in model.ts. In repository.ts use openDB version 1 with store notes keyed by id. Reject invalid bodies before opening a write transaction. Await transaction completion for writes. Sort by descending updatedAt then ascending binary id. Export contracts through index.ts.
- [ ] Repeat the test command and run `npx tsc`. Expect green tests and zero diagnostics.
- [ ] Commit with `git add .gitignore package*.json tsconfig.json src/entities/note && git commit -m "Persist validated notes in IndexedDB"`.

**Final command** (repository root, with the task prerequisites active): `npx vitest run src/entities/note`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Protect unsaved drafts

**Files:** Modify package.json and package-lock.json. Create src/features/edit-note/{index.ts,Editor.tsx,Editor.test.tsx}.

**Interfaces:** Consume Note, valid and Notes.save from Task 1. Export Editor(props: { initial: Note | null, save: Notes['save'], onDirty: (dirty: boolean) => void, onSaved: (note: Note) => void }): React.ReactElement.

- [ ] Run `npm install react@19 react-dom@19` and `npm install -D @types/react@19 @types/react-dom@19 jsdom@26 @testing-library/react@16 @testing-library/user-event@14`.
- [ ] In a jsdom Vitest test type draft into Body. Mock save to reject once with QuotaExceededError and then resolve. Assert after each Save click.

```ts
// quota retry
expect((await screen.findByRole('alert')).textContent).toBe('Save failed. Retry.')
expect((screen.getByLabelText('Body') as HTMLTextAreaElement).value).toBe('draft')
expect(onSaved).not.toHaveBeenCalled()
await user.click(screen.getByText('Save'))
await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
expect(onDirty).toHaveBeenLastCalledWith(false)
```

- [ ] Run `npx vitest run src/features/edit-note`. Expect missing Editor.
- [ ] Implement Editor.tsx and re-export in index.ts. Compare the draft to its saved baseline on change. Disable Save while invalid or pending. Lock the field while pending. Reuse the initial id or generate crypto.randomUUID() once per new draft. Set updatedAt with Date.now(). Clear dirty state only on success. Show the tested alert on failure.
- [ ] Repeat the feature test and `npx tsc`. Expect both to pass.
- [ ] Commit with `git add package*.json src/features/edit-note && git commit -m "Keep drafts editable after failed saves"`.

**Final command** (repository root, with the task prerequisites active): `npx vitest run src/features/edit-note`. Expected: exit 0 and all named scenarios above pass.

## Task 3: Compose the notebook

**Files:** Create index.html, src/app/main.tsx, src/pages/notes/{index.ts,NotesPage.tsx,NotesPage.test.tsx}. Modify package.json and package-lock.json.

**Interfaces:** Consume openNotes('local-notes') and Editor. Export NotesPage({ db }: { db: Notes }): React.ReactElement through the page index.

- [ ] Install `npm install -D vite@6`. In jsdom render the page with a fake repository containing Alpha. Type draft in New. Mock window.confirm to cancel switching to Alpha, then accept switching and deletion.

```ts
// canceled selection
expect((screen.getByLabelText('Body') as HTMLTextAreaElement).value).toBe('draft')
// accepted selection then confirmed Delete
expect(db.remove).toHaveBeenCalledWith('a')
await waitFor(() => expect(screen.queryByText('Alpha')).toBeNull())
```

- [ ] Run `npx vitest run src/pages/notes`. Expect missing NotesPage.
- [ ] Implement the page with New initially selected. Guard selection changes with dirty confirmation. Remount Editor on accepted changes using a revision key. Wrap save and remove to disable navigation during writes. Refresh list after success and retain selection on failed deletion. Show read or delete errors with role alert.
- [ ] Mount with createRoot in main.tsx from the module script in index.html. Show “Storage unavailable” if opening fails.
- [ ] Repeat the page test and run `npx vite build`. Expect green tests and dist/index.html.
- [ ] Commit with `git add package*.json index.html src/app src/pages && git commit -m "Compose local notebook and protect dirty selection"`.

**Final command** (repository root, with the task prerequisites active): `npx vitest run src/pages/notes`. Expected: exit 0 and all named scenarios above pass.

## Task 4: Verify offline startup in Chromium

**Files:** Create vite.config.ts, playwright.config.ts, tests/offline.spec.ts. Modify src/app/main.tsx, package.json and package-lock.json.

**Interfaces:** Consume the production build at /. Expose a visible “Offline ready” status once navigator.serviceWorker.controller exists.

- [ ] Run `npm install -D @playwright/test vite-plugin-pwa@0.21` and `npx playwright install chromium`. Configure Playwright webServer to run `npx vite preview --port 4173 --strictPort` with baseURL and readiness URL http://localhost:4173. Limit Vitest discovery to src via the verification command.
- [ ] Write a test visiting / and waiting for readiness. Save Pine, wait for its list button, close the page and disable networking in the same context.

```ts
// cold offline navigation
await context.setOffline(true)
const cold = await context.newPage()
await cold.goto('/')
await cold.getByRole('button', {name:'Pine'}).click()
await expect(cold.getByLabel('Body')).toHaveValue('Pine')
```

- [ ] Run `npx vite build && npx playwright test tests/offline.spec.ts`. Expect readiness timeout.
- [ ] Configure VitePWA generateSW with clientsClaim, precache html/js/css, navigateFallback /index.html and no runtime caching. Register once using plugin injection. Observe controllerchange and check current controller at mount. Keep updates waiting until existing tabs close.
- [ ] Run `npm ci && npx tsc && npx vitest run src && npx vite build && npx playwright test`. Expect all suites green. Inspect dist/sw.js for shell entries and verify no note content in network requests.
- [ ] Commit with `git add package*.json vite.config.ts playwright.config.ts tests/offline.spec.ts src/app/main.tsx && git commit -m "Precache notebook shell and test offline restart"`.

**Final command** (repository root, with the task prerequisites active): `npx playwright test tests/offline.spec.ts`. Expected: exit 0 and all named scenarios above pass.
