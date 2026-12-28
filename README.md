# Bookmark Tooltip for Firefox

This Firefox extension displays a tooltip showing the bookmark's title when you hover over a link that has been bookmarked.

Overview
The extension injects a content script that detects when you hover over links in a page. Links inside frames get no tooltip. If the link's URL is found among the user's bookmarks (as cached by the background script), a tooltip is shown near the cursor containing the bookmark title. The background script maintains a normalized cache of bookmarks to enable fast lookup.

What you get
- Tooltip with the bookmark title on bookmarked links
- Efficient lookup via a cached, normalized bookmark set
- Works on every page the browser lets an extension run in, but not inside frames

How it works
- tooltip.js (content script):
  - Adds one empty host element to the page when it starts. The host never changes. The tooltip sits in a closed shadow root inside it
  - Draws the title on a canvas. The canvas appears for every link you point at, and only its pixels depend on your bookmarks
  - Ignores mouse events that a page's script makes. The browser also sends a real event when a link appears under a resting pointer, and that one counts
  - Hides the title when the page moves the host element to another place
  - Tracks mouse movement to position the tooltip
  - On mouseover of a link, asks the background script to check whether the URL is a bookmark
  - When a match is found, shows the tooltip with the bookmark title
- background.js:
  - On startup, fetches the bookmarks tree and caches a list of bookmarked URLs with normalized forms
  - Listens for checkBookmark messages from the content script and returns the corresponding bookmark title if found
  - Keeps the cache updated on bookmark changes
- manifest.json:
  - MV3 manifest. It asks for the `bookmarks` permission only, and names no host permissions
  - Configures tooltip.js as a content script for all URLs
  - Configures background.js as the extension's background script

Usage
- Load the extension in Firefox via about:debugging and point it to this directory
- Navigate to a web page
- Hover over a bookmarked link to see the bookmark's title appear as a tooltip

File overview
- tooltip.js: Creates and manages the tooltip UI, normalizes URLs, and communicates with the background script
- background.js: Caches bookmarks, handles checkBookmark messages, and returns titles
- manifest.json: Extension manifest (MV3)
- test/: The browser test and its container
- containers/check/: The image `just check` runs in
- features/: Cucumber features. They check the links in the documents
- docs/: Goals, system documents and journal. Start at `docs/seed.md`
- containers/dev/: The development image a coding_agents worker runs in. It has podman for `just test` and zip for `just package`
- README.md: This file

What a page can see
- A page can see that the extension is there, because the host element is in the page
- A page can see that a link is hovered, and the extension reacts the same way for every link
- `just test` checks that a page cannot read a title through its elements, a text search, a selection, the fonts it serves, or a canvas it draws the tooltip into. It also checks that sizes and paint timing are the same for every link
- Those are the ways the test covers. Precise timing of the drawing is not tested
- A long title is cut to fit on one line

**Stack:** JavaScript, because a browser extension runs it. The browser test is written in Python.

Development and testing
- `just check` runs `just test` and then `just features`. `just features` needs a current `cucumber` on your path. Without one it needs `podman` and an image named `localhost/dev-bookmark_tips:current` or `localhost/dev-default:current`
- To run `just check` with only `podman`, build the check image and run it there: `podman build -t bookmark-tips-check -f containers/check/Containerfile .`, then `podman run --rm --network none --security-opt label=disable -v "$PWD:/src" -w /src bookmark-tips-check just check`
- The check service that tests each pushed commit builds the image in `containers/check/`
- `just test` runs the browser test. It needs `just` and `podman`, and installs nothing else on your machine. It loads the extension in Chromium and Firefox and moves a real pointer over links. One more Chromium runs with the trial feature that lets a page draw elements into a canvas
- Use about:debugging to load temporary add-ons and test the extension on pages you visit
- `just package` zips the Firefox add-on into `dist/bookmark_tips.xpi`. Loading that one file avoids the flatpak problem below
- To install it permanently in Zen (which does not enforce signing), set `xpinstall.signatures.required` to `false` in `about:config`, then use "Install Add-on From File…" in `about:addons` and pick the `.xpi`
- Flatpak browsers (such as Zen) can read only the file you pick, so `background.js` fails to load. Give the browser read access to this folder first: `flatpak override --user --filesystem=$PWD:ro app.zen_browser.zen`, then restart it
- To reset bookmarks cache during testing, reload the extension or trigger a cache refresh if a test hook is provided

License
- MIT License (or your chosen license)

Changelog
- v1.0 - Initial release

## Install

No build step. Load as a temporary add-on in Firefox: open `about:debugging` → "This Firefox" → "Load Temporary Add-on…" → select `manifest.json` in this directory. A Chrome-oriented copy of the extension files lives in `chrome/`.

## Run

The extension runs automatically once loaded: browse to a page and hover over a link you have bookmarked — the bookmark title appears as a tooltip.
