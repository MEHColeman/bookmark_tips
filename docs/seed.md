# bookmark_tips — seed

A browser extension that shows a bookmark's title when you point at a
bookmarked link. There is a Firefox copy and a Chrome copy.

**Stack:** JavaScript, because a browser extension runs it. No package manager
and no build step. The browser test is written in Python.

## Directory map

| Path | Holds |
|---|---|
| `manifest.json`, `background.js`, `tooltip.js` | The Firefox copy |
| `chrome/` | The Chrome copy and its README |
| `test/` | The browser test, its web page and its container file |
| `features/` | Cucumber features: links in the documents |
| `containers/dev/` | The development image |
| `containers/check/` | The image the check runs in |
| `docs/system/` | How the extension is now |
| `docs/backlog/goals.md` | What the project is for |
| `docs/record/journal/` | What happened, one file for each entry |

## Entry points

| Area | Start at |
|---|---|
| Looking up bookmarks | `background.js`, `chrome/background.js` |
| Drawing the tooltip and following the pointer | `tooltip.js`, `chrome/tooltip.js` |
| Testing | `test/browser_test.py` |

## Commands

| Command | Does |
|---|---|
| `just check` | Runs `just test` and `just features`. |
| `just test` | Loads the extension in Chromium and Firefox and moves a real pointer. |
| `just features` | Runs Cucumber on `features/`. |
| `just package` | Makes the Firefox add-on file in `dist/`. |

## Where each document lives

- `README.md` — what it is, how to install and run it.
- `docs/system/README.md` — the index of the system documents.
- `docs/system/business/` — why it exists, for whom, its scope and strategy.
- `docs/system/runbook.md` — install, update, take back and remove.
- `docs/record/test-results.md` — the test that covers each acceptance entry.
- `CHANGELOG.md` — what changed for the user, by month.
- Tasks are GitHub issues of this repository.

## Conventions

- The two `tooltip.js` files stay the same, apart from the first comment and
  `checkBookmarks`. The two `background.js` files differ only in the browser
  calls they use. Change both copies together.
- The page must not learn which links are bookmarked. See `AGENTS.md`.

## Identifiers

| Prefix | Defined in | Covers |
|---|---|---|
| `GOAL` | `docs/backlog/goals.md` | goals |
| `REQ-F`, `REQ-U`, `REQ-N` | the `requirements.md` of a feature | functional, UI and non-functional requirements |
| `UC`, `UC-S` | the `stories.md` of a feature | use cases and user stories |
| `DES` | the `design.md` of a feature | design decisions |
| `AC` | the `acceptance.md` of a feature | acceptance entries |
| `CTX` | `docs/system/context.md` | constraints |
| `DRV` | `docs/system/business/environment.md` | drivers, the reasons for the goals |
| `STK` | `docs/system/business/stakeholders.md` | stakeholders |
| `SCOPE` | `docs/system/business/scope.md` | what is in scope and what is out |
| `STRAT` | `docs/system/business/strategy.md` | how each goal is reached |

## Current state

Open work is in the GitHub issues. What happened is in the journal.
