# Design rules

Rules and reasons for anyone who changes the pages. Values live in `assets/site.css`; do not copy them here.

## Intent
- A visitor asks "who is already rebuilding it?" and gets the answer in one search. Everything else is quieter.
- Black, simple, calm, as if Apple or Google had made it. When in doubt, remove something.
- Facts first. A project is described, never recommended.

## Color
- Dark is the default; light is a choice of the visitor. Both must pass the same checks.
- Blue means "you can act here" or "this is the data" (chart bars). It is never decoration.
- Filled blue is for the main action of a row or a page, such as the latest release. Second actions are gray with blue text.
- The other colors only tell apart a project's facts: system, license, update, stars, downloads. The text beside them stays gray and says it all, so no meaning depends on color.
- Answers to a software's criteria have a mark: green check, yellow half circle, red cross. The word stays, and the shapes differ, so color is never needed to read them.
- The heads of the table have their own background and bold text, so that they stand out from the rows, also while scrolling.
- In the table, a fact's icon is in the column head, once. In the cells, only an update of the last 30 days gets the green clock.
- Stars and downloads have a blue bar in the table, from zero to the largest count shown, so a filter redraws them. The number stays, and zero has no bar. The home table has none: a few huge counts would leave the other bars empty.
- "+120 in 7 days" stands under a total, in gray: a fact, not a verdict, so no green and no arrow. The home column "Last 7 days" counts downloads.
- An alternative carries the framed word "Alternative" next to its name, everywhere it appears; a rebuild carries nothing. Never call an alternative a copy, a clone or a rebuild.
- An unofficial client is an alternative, with a gray note that it still needs the original service.
- In the feature table, "Not stated" is gray and has no mark: silence is not a "No". Projects that were not read have no column; they are named under the table as not read.
- Sorted by name, a derived project stays under the one it is based on. Sorted by anything else, each project has its own place.
- A gray icon means that the fact is missing. The clock is also gray when the last update is over 30 days old, because green would suggest activity.
- A language wears the color GitHub gives it (`COLORS` in `scripts/build.py`); rare languages get a gray dot.
- Glass is only for what floats over content: header, filter panel, compare bar. Text on it uses the main ink, since links lose contrast there.

## Type and spacing
- System fonts: nothing to download, and the page looks native on each device.
- Hierarchy comes from size, weight and gray, not from capitals, boxes or extra labels.
- Space separates groups; thin lines separate rows of one list. Do not put a card inside a card.
- Text uses the width it has. Reserve room beside it only for what is really there, or facts wrap for nothing.

## Components
- Home: search, three charts whose bars are filters, one table. Filters, sort and search live in the address, so that a view can be shared.
- Home order: most downloads first, unknown counts last, then most projects. The arrow shows it; the order is not a verdict. The HTML and `site.js` must start from the same order.
- Search reads names, makers, categories, keywords and descriptions, and ignores accents. The words of the descriptions are in `search.json`, loaded when a search starts, to keep the home page light. Names come first whatever the sort, because people usually type a name.
- Software page: one table shown as a list, a table or a comparison. A derived project sits under the one it is based on.
- On a page with both kinds, "All, Rebuilds, Alternatives" stands beside the title, not in the filter panel, where the owner did not see it.
- On a phone, a row of the table has two lines: the name and its note across the whole width, then the facts, which slide under heads that stay. The feature table does the same with the feature above the answers. A column of names left room for one fact only (owner, 2026-12-23).
- Feature table: under the projects, one row per feature and one column per project that was read. It starts with the 12 features that most projects state; "Show all" adds the others, by group. It shows the projects picked, else those that the filters leave.
- An answer of the feature table opens the project's own words and their source in a native popover, so it works by mouse, touch and keyboard, also without JavaScript.
- "Partial" and "No" appear in the feature table only after a second reading (`second_check`); otherwise the answer is "Not stated", also in `data.json` and `index.md`.
- One project on a page: no filter, sort or comparison, only its facts.
- `.fact` draws a fact and its icon, in the list and on one-project pages. Reuse it instead of drawing a new kind.
- Every fact is in the HTML. JavaScript sorts and filters; hide a control that does nothing without it.

## Wording
- Plain, short sentences in sentence case. Name things as visitors do: "Source code", "Last update".
- Say what is unknown ("Not stated", "No license found") instead of leaving a gap or guessing.
- Never "best", "top" or "recommended", and no order presented as quality.
- "Open-source" only when a project of the page has a known license; otherwise "Alternative to".
- Above the feature table, one sentence says that the answers are the projects' own claims, read by an AI model and not verified. No score and no count of "Yes" per project.
- Say once per page that entries were sorted automatically. Mark single entries only when a page mixes both kinds.

## Rejected
- Anything that looks generated: gradients, glows, emojis, capitals as decoration, facts joined by middle dots, monospace labels, invented numbers.
- Logos of Apple, Google, Microsoft or any listed software. GitHub's mark stays in the header (owner's choice, 2026-12-22).
- The brick-wall icon; the assembled "R" replaced it. An all-gray line of facts; the owner asked for color and icons.
- Web fonts, frameworks, trackers and any request to another site.

## Check before finishing
- Widths from 320 to 2560 px in both themes: nothing overflows, nothing wraps while there is room.
- Text contrast of at least 4.5:1, measured on real pixels for glass while the page scrolls.
- Touch targets of 44 px, keyboard order, visible focus, reduced motion, and the page without JavaScript.
- Titles, descriptions, JSON-LD and data files unchanged unless that was the task. Weigh the home page: it grows with the catalogue.
- Look at the screenshots yourself, with a long name, a missing fact and an empty result.
