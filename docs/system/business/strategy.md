# Goals and strategy

The goals are in `docs/backlog/goals.md`, and each names its driver. This page says how the project means to reach them. [fact: docs/backlog/goals.md]

## Which goals come first

GOAL-2 comes before GOAL-1. When a feature would let a page learn about the bookmarks, the feature is left out. [judgement]

## How

- **STRAT-1** — Keep one list of bookmarked addresses in the background script, so that a lookup is quick. Serves: GOAL-1. [fact: docs/system/features/tooltip/design.md DES-3]
- **STRAT-2** — Do the same work for every link, and let only the pixels of a drawing differ. Serves: GOAL-2. [fact: docs/system/features/tooltip/design.md DES-1]
- **STRAT-3** — Test in real browsers with a real pointer, and let the test page try to read the title. Serves: GOAL-2, GOAL-3. [fact: README.md, "Development and testing"]
- **STRAT-4** — Keep the two copies the same apart from the browser calls. Serves: GOAL-3. [fact: docs/seed.md, "Conventions"]

## What is given up

- Addresses are compared without the part after the question mark. On a site that uses that part to name the page, a link can show the title of a different bookmark. [fact: background.js]
- A page that has asked about an address keeps the first answer until it is reloaded. [fact: docs/system/features/tooltip/requirements.md REQ-F-3]
- A page can tell that the extension is installed. [fact: README.md, "What a page can see"]

## Known gaps

- A page could perhaps learn something from precise timing of the drawing. No test covers it. [fact: README.md, "What a page can see"]
- The licence is not settled. The README says "MIT License (or your chosen license)", and there is no licence file. [fact: README.md, "License"]
- No test covers how addresses are compared, a changed bookmark, or a title that is too long. [fact: docs/system/features/tooltip/requirements.md]
