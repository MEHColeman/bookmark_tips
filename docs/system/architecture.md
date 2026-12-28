# Architecture

## Context

```mermaid
C4Context
    title Bookmark tooltips — who uses it
    Person(user, "User", "Points at links")
    System(extension, "Bookmark tooltips", "Shows a bookmark's title")
    System_Ext(browser, "Browser", "Firefox or Chromium, which holds the bookmarks")
    System_Ext(page, "Web page", "Holds the links, and is not trusted")
    Rel(user, page, "Points at a link on")
    Rel(extension, browser, "Reads bookmarks from")
    Rel(extension, page, "Draws over")
```

## Containers

```mermaid
C4Container
    title Bookmark tooltips — its parts
    Person(user, "User")
    System_Ext(browser, "Browser bookmarks", "The bookmark tree")
    System_Boundary(extension, "Bookmark tooltips") {
        Container(content, "Content script", "tooltip.js", "Runs in each page and draws the tooltip")
        Container(background, "Background script", "background.js", "Keeps a list of bookmarked addresses")
    }
    Rel(user, content, "Points at a link")
    Rel(content, background, "Asks for the title of an address")
    Rel(background, browser, "Reads, and hears of changes")
```

## The two copies

| Copy | Files | Background script |
|---|---|---|
| Firefox | `manifest.json`, `background.js`, `tooltip.js` | A background page, with `browser.*` calls |
| Chrome | the same names in `chrome/` | A service worker, with `chrome.*` calls |

## Data flow

1. The background script reads the bookmark tree when it starts, and again
   after a bookmark is added, removed, changed or moved.
2. The content script waits 60 ms after the pointer reaches a link.
3. It asks the background script about the address.
4. It draws the answer. It remembers the answer until the page is reloaded.
