# Runbook

How the extension is installed, updated, taken back and removed. `README.md`
has more on each browser.

## Install

**Firefox, until it closes:** open `about:debugging`, choose "This Firefox", then "Load Temporary Add-on…", and pick `manifest.json`.

**Zen, for good:**

1. Run `just package`. It needs `just` and `zip`, and writes the add-on file into `dist/`.
2. In `about:config`, set `xpinstall.signatures.required` to `false`. The browser then accepts any unsigned add-on, so install only those you trust.
3. In `about:addons`, choose "Install Add-on From File…" and pick the file.

**Chrome or Chromium:** open `chrome://extensions`, turn on Developer mode, choose "Load unpacked", and pick the folder `chrome/`.

## Deploy

There is no store listing and no automatic update. A change is in use when the extension is loaded again.

1. Make the change in both copies. Run `just check`.
2. Open a pull request and merge it into `master`.
3. Update your copy with `git pull`.
4. Firefox: press "Reload" in `about:debugging`. Zen: make the package again and install it. Chrome: press the reload button in `chrome://extensions`.
5. Reload the pages that were open.

## Roll back

1. On a new branch, run `git revert <commit>`, or `git revert -m 1 <merge commit>` for a merge. Open the pull request and merge it.
2. Load the extension again, as above.

To go back at once on your own computer, check out the earlier commit and load the extension from it. To stop using it, remove it on the browser's extensions page.

## Back up and restore

GitHub holds the code. The extension stores nothing: it reads the bookmarks from the browser each time it starts. Your bookmarks belong to the browser, and this project does not back them up.

## When something is wrong

- No tooltip on any page: reload the page. Then look for errors on the browser's extensions page.
- No tooltip in one place: links inside frames get none, and browsers keep extensions out of some of their own pages.
- `background.js` does not load in a Flatpak browser: `README.md` gives the command that lets the browser read the folder.
- An old title shows: reload the page. It keeps its first answer.
- The title of another bookmark shows: the two addresses differ only after the question mark. See "What is given up" in `docs/system/business/strategy.md`.
