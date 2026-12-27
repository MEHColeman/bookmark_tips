# Context

## The problem

A link on a page does not say whether you have bookmarked it, or under what
name. The extension shows the bookmark's title when you point at the link.

## Who it is for

A person who keeps bookmarks in Firefox or a Chromium browser.

## Constraints

- **CTX-1** — A web page must not learn which links are bookmarked.
- **CTX-2** — The extension asks for the `bookmarks` permission only.
- **CTX-3** — Plain JavaScript, with no package manager and no build step.
- **CTX-4** — Links inside frames get no tooltip.
