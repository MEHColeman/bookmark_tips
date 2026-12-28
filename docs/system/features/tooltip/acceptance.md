# Tooltip — acceptance

Each entry is checked by `just test`, which runs `test/browser_test.py`. No
Cucumber feature file checks them. `features/documents.feature` checks only
the links in the documents.

## AC-3 — A page learns nothing (REQ-N-1, REQ-N-2, REQ-N-3)

- In Firefox and Chromium, a page sees the same elements, sizes, records and
  search results for a bookmarked link and an ordinary one, and reads no title.
- A Chromium that can draw elements into a canvas gets no pixel of the title.
- Mouse events made by the page start no lookup and do not move the tooltip.
- Both manifests ask for `bookmarks` only.

## AC-2 — The tooltip follows the pointer (REQ-U-1)

- It is beside the pointer and follows it, also on a page that stops
  `mousemove` events.
- It goes when the pointer leaves the link and when the page removes the link.

## AC-1 — A bookmarked link shows its title (REQ-F-1)

- In Firefox and Chromium, pointing at a bookmarked link shows the title.
- Pointing at an ordinary link shows nothing.
- A link inside an SVG drawing shows the title.
