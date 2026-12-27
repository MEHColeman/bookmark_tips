# Business environment

The drivers are why the goals exist. Each goal in `docs/backlog/goals.md` names one. [fact: docs/backlog/goals.md]

## Motivations

- **DRV-1** — A person cannot see from a link that they have already bookmarked it. [fact: docs/system/context.md]
- **DRV-2** — Bookmarks are private, and a page that the user visits is not trusted. [fact: docs/system/architecture.md]
- **DRV-3** — An extension runs on every page its user opens, so a fault in it is met everywhere. [judgement]

## Factors outside the project

- **DRV-4** — Browsers change what a page can read. One trial feature of Chromium lets a page draw elements into a canvas and read the pixels, and the extension had to be protected from it. [fact: README.md, "Development and testing", and docs/system/features/tooltip/design.md DES-2]
- **DRV-5** — Firefox and Chrome give extensions different calls and a different kind of background script. [fact: docs/system/architecture.md, "The two copies"]
- **DRV-6** — A browser can refuse to keep an extension that nobody has signed. Firefox then keeps this one only until it closes. [judgement]

## Rules that bind it

- No title is ever put on the page as text. [fact: docs/system/features/tooltip/design.md DES-1]
- Both manifests ask for the `bookmarks` permission only. [fact: docs/system/features/tooltip/requirements.md REQ-N-3]
