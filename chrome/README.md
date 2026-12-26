# Bookmark Tooltips (Chrome)

This Chrome extension shows a tooltip with the bookmark's title when you hover over a link that is bookmarked.

Overview
The Chrome variant mirrors the Firefox approach but uses Chrome's MV3 model. It injects a content script into pages, but not into frames inside them, to detect when you hover over a link and requests the background script to resolve the bookmark title if the URL is bookmarked.

What you get
- Tooltip with the bookmark title on bookmarked links
- Efficient lookup via a cached, normalized bookmark set
- Works on every page the browser lets an extension run in, but not inside frames

How it works
- chrome/tooltip.js (content script):
  - Adds one empty host element to the page when it starts. The host never changes. The tooltip sits in a closed shadow root inside it
  - Draws the title on a canvas. The canvas appears for every link you point at, and only its pixels depend on your bookmarks
  - Ignores mouse events that a page's script makes. The browser also sends a real event when a link appears under a resting pointer, and that one counts
  - Hides the title when the page moves the host element to another place
  - Tracks mouse movement to position the tooltip
  - On mouseover of a link, asks the background script to check whether the URL is a bookmark
  - When a match is found, shows the tooltip with the bookmark title
- chrome/background.js:
  - On startup, caches bookmarks and exposes a checkBookmark message to resolve the title
  - Keeps the cache updated on bookmark changes
- chrome/manifest.json:
  - MV3 manifest with content_scripts and a background service_worker. It asks for the `bookmarks` permission only, and names no host permissions

Usage
- Open Chrome, go to chrome://extensions
- Enable Developer mode
- Click "Load unpacked" and select this chrome directory
- Navigate to a web page and hover over a bookmarked link to see the bookmark's title

Files
- chrome/tooltip.js
- chrome/background.js
- chrome/manifest.json

Testing
- `just test` in the project's top folder loads this copy in Chromium and the other copy in Firefox. It needs `just` and `podman`

Notes
- The Chrome code assumes a MV3 environment; the background uses a service worker and may rely on the browser's chrome.bookmarks API.
