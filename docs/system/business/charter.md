# Charter

## Purpose

This browser extension shows a bookmark's title when you point at a link that you have bookmarked. It works in Firefox and in Chromium browsers. [fact: README.md]

## The problem

- A link on a page does not say whether you have bookmarked it, or under what name. [fact: docs/system/context.md]
- An extension that adds the answer to the page could also tell the page what you have bookmarked. [fact: AGENTS.md]

## Who it is for

- A person who keeps bookmarks in Firefox or a Chromium browser. [fact: docs/system/context.md]
- It is of most use to a person with many bookmarks and titles of their own. [judgement]

## Motivation

- A person who sees that a link is already saved does not open or save it a second time. [judgement]

## Constraints

- A web page must not learn which links are bookmarked. [fact: docs/system/context.md CTX-1]
- The extension asks for permission to read bookmarks, and for no other permission. [fact: docs/system/context.md CTX-2]
- It is plain JavaScript, with no package manager and no build step. [fact: docs/system/context.md CTX-3]
- Firefox and Chrome need different calls, so there are two copies. A change is made to both. [fact: docs/seed.md, "Conventions"]

## How success is measured

- Pointing at a bookmarked link shows its title in Firefox and in Chromium. [fact: docs/backlog/goals.md GOAL-1]
- The browser test finds no way for a page to tell which links are bookmarked. [fact: docs/backlog/goals.md GOAL-2]
