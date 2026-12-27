# Tooltip — design

## Decisions

- **DES-1 — The title is drawn on a canvas in a closed shadow root.** The host element never changes, and the canvas appears for every link. Rejected: text in an element, which a page finds by text search and paint timing. Serves: REQ-N-1.
- **DES-2 — Nothing is drawn while the host is out of its place.** A page could move the host into a canvas of its own and read the pixels. Rejected: drawing wherever the page puts the host. Serves: REQ-N-1.
- **DES-3 — The background script keeps one map of bookmarked addresses.** A lookup does not read the bookmark tree again. A change to the bookmarks rebuilds the whole map. Serves: REQ-F-1, REQ-F-3.

## Superseded decisions

None.
