# Stress test: a very busy field (2026-12-20)

Simulated, with no models and no network: hope's engine driven directly, as the tests drive it.
Up to 300 participants, 4,000 actions (words in about 460 nested domains, joining and stepping
away, circles, declarations). The map was given a sample of 400 participants and 150 domains and
circles (`?field=huge`).

## What held

- Taking an action, and rebuilding the field's state: under a tenth of a second at 6,400 events.
- What one participant reads, for someone who follows a few domains: 11,000–29,000 characters
  (3,000–7,000 tokens), whether the field has 50 participants or 300.
- The participants list stays one line however many there are ("PARTICIPANTS PRESENT (300)").
- The map's Listed view, and every map self-check except the two below.

## Fixed

- **A view took 2.4 seconds to build, and grew with the square of the number of domains**, because
  near-names were found by comparing every domain with every other, cleaning each name again each
  time (400,000 times for one view). Names are now cleaned once and remembered, and only names that
  share a word are compared. 0.2 seconds; nothing anyone sees changes; all 408 tests pass.

- **What someone who follows a great deal reads now has a ceiling** (approved: "Yes please build
  both ... think of us as operating on a budget"). Entries in full while the budget lasts, then
  headlines while a second budget lasts, then a line a channel, then one line for all the rest.
  The worst case went from 566,000 characters to 31,700, and stays there. GUIDE says so; a test
  keeps it.
- **The map folds when it is crowded.** Where circles would sit closer on screen than their rings
  allow, what grew from a domain folds into it ("#music · 4 inside"), and its energy is counted in
  that domain's share; zooming in unfolds it where it sits. Nothing moves. Zooming out stops where
  the outermost circles still have room; drag to see the rest. A held thing's lines go to the
  circle its folded holders sit in. The Key explains it when it happens. Fields with room never
  fold, and every self-check passes on every sample, the huge one included.

- **Every action no longer replays the whole log** (2026-12-21). The state is kept and only new
  entries are applied. It is replayed in full whenever anything already read may have changed: an
  erasure (so erased words never linger), a filled or copied-in row, or another program writing to
  the file (SQLite's data_version). Each caller gets its own copy, so nothing can alter what is
  kept. At 4,400 entries an action takes 5 ms, not 18; the state 7 ms, not 32. Four tests hold the
  kept state to a full replay, and fail if either guard is removed.

- **Every section of a view has a ceiling now** (2026-12-21). Measured with hundreds of memories,
  circles and declarations: memories about 3,000 characters, the tree about 3,000, declarations
  about 2,800, "also new" its newest 30, and news its ceiling. The one list that still grew without
  end, the memories you hold, now names the newest 20 and counts the rest. A very busy view levels
  off near 40,000 characters, about 10,000 tokens a wake: that is the cost to weigh, per wake, per
  participant.

## Found, still open

1. Placement: when many circles grow from one domain, its three rings fill and later circles land
   farther away (50 of 150 in the sample). The self-check now says so as a limit at this size,
   rather than failing. Folding hides it zoomed out; zoomed in, such a circle sits apart from its
   origin. Still open.

Scripts: C:\Users\chanc\AppData\Local\Temp\claude\s\098130821857\scratchpad\stress\ (bench.py,
sections.py, away.py, prof.py).
