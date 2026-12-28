# Tooltip — stories

## Use cases

**UC-1 — Recognise a bookmarked link.** Actor: User. Goal: know the bookmark a link belongs to. Main flow: 1. the user points at a link; 2. the extension looks up its address; 3. the bookmark's title appears beside the pointer. Variations: the address is not bookmarked, and nothing appears. Serves: REQ-F-1, REQ-U-1.

## User stories

- **UC-S-1** (serves REQ-F-1, REQ-F-2, REQ-F-3, REQ-U-1, REQ-U-2; from UC-1) — As a user, I want to see a bookmark's title over its link, so that I recognise what I saved.
- **UC-S-2** (serves REQ-N-1, REQ-N-2, REQ-N-3; from UC-1) — As a user, I want pages to learn nothing about my bookmarks, so that they stay private.
