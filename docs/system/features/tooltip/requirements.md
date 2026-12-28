# Tooltip — requirements

## Functional

- **REQ-F-1** (must) — Pointing at a link whose address is bookmarked shows the bookmark's title. This includes links inside inline SVG drawings. Serves: GOAL-1. Verified by: AC-1
- **REQ-F-2** (must) — Addresses are compared without the query string and without a final slash. Serves: GOAL-1. Verified by: unverified
- **REQ-F-3** (should) — The bookmark list is read again after a bookmark is added, removed, changed or moved. A page that already asked about an address keeps the earlier answer until it is reloaded. Serves: GOAL-1. Verified by: unverified

## UI

- **REQ-U-1** (must) — The tooltip appears beside the pointer and follows it. It goes when the pointer leaves the link, or when the page removes the link. Serves: GOAL-1. Verified by: AC-2
- **REQ-U-2** (should) — The title is on one line. A title too long for the window is cut and ends with an ellipsis. Serves: GOAL-1. Verified by: unverified

## Non-functional

- **REQ-N-1** (must) — A page cannot learn which links are bookmarked from its elements, their sizes, its mutation records, paint entries, text search, selection or fonts, or by drawing the tooltip into a canvas. Precise timing of the drawing is not covered. Serves: GOAL-2. Concern: STK-1. Verified by: AC-3
- **REQ-N-2** (must) — Mouse events made by a page's script start no lookup and do not move the tooltip. Serves: GOAL-2. Concern: STK-1. Verified by: AC-3
- **REQ-N-3** (must) — Both manifests ask for the `bookmarks` permission only. Serves: GOAL-2. Concern: STK-1. Verified by: AC-3
