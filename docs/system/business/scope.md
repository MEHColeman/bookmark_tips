# Scope

What the extension does and does not do. The requirements are in `docs/system/features/tooltip/requirements.md`. [fact: docs/system/features/tooltip/requirements.md]

## In

- **SCOPE-1** (in) — The bookmark's title beside the pointer, over a bookmarked link. Serves: GOAL-1. [fact: docs/system/features/tooltip/requirements.md REQ-F-1]
- **SCOPE-2** (in) — A list of bookmarks that is read again when a bookmark changes. Serves: GOAL-1. [fact: docs/system/features/tooltip/requirements.md REQ-F-3]
- **SCOPE-3** (in) — The same behaviour on every link, so that a page cannot tell which ones are bookmarked. Serves: GOAL-2. [fact: docs/system/features/tooltip/requirements.md REQ-N-1]
- **SCOPE-4** (in) — One copy for Firefox and one for Chrome. Serves: GOAL-1, GOAL-3. [fact: docs/system/architecture.md, "The two copies"]

## Out

- **SCOPE-5** (out) — Links inside frames. [fact: docs/system/context.md CTX-4]
- **SCOPE-6** (out) — Adding, changing or deleting bookmarks. The extension only reads them. [fact: background.js]
- **SCOPE-7** (out) — Sending anything over the network. The code makes no request. [fact: background.js and tooltip.js]
- **SCOPE-8** (out) — Hiding from a page that the extension is installed. A page can see its host element. [fact: README.md, "What a page can see"]
- **SCOPE-9** (out) — A listing in a browser's extension store. [judgement]
