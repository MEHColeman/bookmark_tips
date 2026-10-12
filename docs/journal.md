# bookmark_tips — journal

### 2026-07-22 — actions

Standard docs scaffolded by the project-docs sweep: appended Install/Run sections to README.md; added docs/TODO.md, docs/journal.md, AGENTS.md (CLAUDE.md symlinked to it).

### 2026-10-12 — actions

Brought the Firefox copy (repo root) level with the Chrome copy. Both now use a promise-based bookmark cache, a 60 ms hover debounce, per-tab lookup memoisation, and one tooltip move per animation frame. The only differences left are the browser APIs: Firefox uses promise-based `browser.*`, Chrome uses callback `chrome.*`. Removed `tests/smoke.test.ts` and the `just test` recipe; it checked a `package.json` the project does not have.
