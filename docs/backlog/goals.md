# Goals

- **GOAL-1 — A person sees which bookmark a link is.** Pointing at a bookmarked
  link shows the bookmark's title. Done when: it works in Firefox and Chromium.
- **GOAL-2 — A web page learns nothing from it.** A page cannot tell which of
  its links are bookmarked, or read a title. Done when: `just test` finds no
  way for a page to tell.
- **GOAL-3 (terminal) — The extension does what it is for.** Done when: every
  `must` requirement has an acceptance entry, and `just check` passes on the
  default branch.
