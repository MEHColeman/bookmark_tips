# bookmark_tips — agent instructions

Read `docs/seed.md` first. It says where each file and document is.

A browser extension (MV3) that shows a bookmark's title as a tooltip when
hovering over a bookmarked link. Firefox version at the repo root
(`manifest.json`, `background.js` bookmark cache, `tooltip.js` content
script); a Chrome-oriented copy lives in `chrome/`.

Conventions: plain JavaScript, no package manager, no build step. The two
`tooltip.js` files are the same except for the first comment and
`checkBookmarks`, which uses each browser's own API. Change both together.

Testing: `just test` builds `test/Containerfile` with podman, loads the
extension in Chromium and Firefox, and moves a real pointer over links. To test
by hand, load the add-on via `about:debugging` (Firefox).

Permissions: both manifests ask for `bookmarks` only. The `matches` entry of
`content_scripts` is what loads `tooltip.js` into pages.

The page must not learn which links are bookmarked. `tooltip.js` therefore puts
one host element in the page that never changes, with a closed shadow root. The
canvas inside it appears and moves the same way for every link, and only its
pixels differ. Never put a title in text, and never change an element, a size
or a position by a lookup's result. Nothing is drawn while the host is out of its
place, because a page could draw it into a canvas of its own and read the pixels.

Before a change merges, `just check` passes. Tasks are GitHub issues.

Standard docs: `README.md` (what/install/run), `docs/system/` (how it is now),
`docs/record/journal/` (journal).
