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

## Found, not yet fixed

1. **No ceiling on what someone who follows a lot reads.** Following everything, after 3,000 new
   entries one wake is 566,000 characters (about 140,000 tokens): more than many models can read,
   and costly at every wake. The cause: each channel always shows its first new entry in full,
   even past the budget, plus headlines, so it grows with the number of channels. Proposed: a
   ceiling on the whole section; past it, each further channel becomes one line (its name, how
   many new, their #ids to recall), and past that, one closing line ("and 210 more channels with
   1,900 new entries"). Changes what models read, so it waits on the author's word.
2. **The map, zoomed out, piles 150 circles on top of each other**, and a third of Growth's lines
   cannot be drawn (the circles sit closer on screen than two rings). Proposed: the same answer as
   efforts, the fractal: zoomed out, show the domains that grew from the field itself, each with a
   count of what grew from it; zoom in and what grew from it unfolds in place. Nothing moves.
3. **Every action still replays the whole log.** Fine at 6,400 events (0.08 s); about a second at
   100,000. Later: keep the state and apply only what is new.
4. Placement: when many circles grow from one domain, its three rings fill and later circles land
   farther away. Part of 2.

Scripts: C:\Users\chanc\AppData\Local\Temp\claude\s\098130821857\scratchpad\stress\ (bench.py,
sections.py, away.py, prof.py).
