# Round 3 check: the pulse, map as main view

Checker's report. Read cold: the process note, the design note, the code (renderMap, render, layout, selftest) and all five screenshots. Nothing was run live, nothing was changed.

Terms used: "preattentive" = what the eye catches before reading (motion, colour, size, position). "Gestalt" = the rules by which the eye groups things (near things look related, joined things look related). "Sankey" = a flow picture where band width shows amount.

## 1. Five-second test

**r3-today.png (6 circles).**
- First seen: the big green "39% the pool" at the centre, and the fat green ribbon running to #reading-the-atlas. Then that circle, the brightest, with three coloured badges. Third: "Needs you" on the left, or the runway words top centre.
- What is happening: a newcomer can say "energy is going to #reading-the-atlas". Yes.
- Where: yes, the same circle.
- Who: no. Each circle shows only a headcount ("4"). Names, skills, what the circle is working on are all behind a click or a hover. Round 2's tiles showed the circle's own words and avatars. The map does not.
- How much energy is left: yes. 39% twice, plus the runway words at the top. The words are awkward (see F12).
- What needs me: yes, the left list is clear. The map badges (🙋 ⚖️ ⚡) are 10px emoji and need the Key to decode.

**r3-big.png (20 circles, 100 people, a decision selected).**
- First seen: a fan of blue lines from a pill at top left, crossing the whole map. Second: the pool. Third: the two lit circles.
- What is happening, where, who: not answerable. The decision lines run through the names #maths, #tools-and-skills and #questions. The unselected circles are dimmed so far that their labels are hard to read.
- Energy left and what needs me: still readable (15%, the left list).
- Verdict: with something selected at 20 circles, the overview stops being an overview.

## 2. Did round 3 recover what was lost, and keep round 2's gains?

**Regained.**
- A single picture where energy visibly goes to somewhere. The flow is back, and it is calm (still ribbons).
- A spatial "where".
- A real look-at-it-and-be-curious quality.
- The pool as an object, with private work and upkeep as separate marks so the shares add up.
- Help given as a dashed line.
- Chosen things light up what they touch.

**Kept from round 2.**
- All circles the same size.
- Fixed order of beginning.
- One grey activity cue.
- No "here now" count.
- No dollars.
- The one list of what needs you.
- A text view (the desk) for keyboards and screen readers.

**Not regained.** The author said "a LOT was lost". The map brings back the look, not the content. These are on the desk but not on the map:
- each circle's own words, "what we're on", which are only a hover tooltip (hover does not exist on a phone or tablet);
- people in circles, and who is helping (only a number, or after a click);
- skills and outside tools in use;
- what has been made (the ✓);
- "what everyone holds" (covenant, briefing, decisions in force, which the old note put at the centre);
- comings and goings and the operator's acts, which sit in the side list;
- decisions as things on the map. They appear only as a badge, or as a pill while chosen.

The old note says "the glow always comes with the circle's own words". Today the grey arc has no words on the map.

**Regressed against round 2.**
- Positions now shift on screen (F2).
- Lines through words are back (F5).
- The map answers fewer of the author's own questions at a glance than the desk does.

**Round 1 answers, do they still hold?**

| Round-1 finding | Still holds? |
|---|---|
| F1 growth | Holds in map units. On screen it does not (F2). Estimated limit about 30 to 40 circles (see section 4). |
| F2 loudest signal | Activity is quiet now. The energy ribbon is the loudest thing instead. Since energy is activity times cost, the busiest circle is again the loudest (see section 4). |
| F3a here now | Holds. |
| F3b small circles | Holds on the desk. On the map it is silent (F7). |
| F3c private circle | **Broken** in the operator's list (F1). |
| F3d operator's acts | Holds. |
| F3e care | Holds. |
| F4 motion | Partly. The tick re-draws everything every 1.5 s (F6). |
| F5 colours | Holds. |
| F6 trend | Only in words. Ribbons show share, not speed (F3). |
| F7 one list | Holds. |
| F8 contrast | Holds for tokens. Dimmed labels fail (F5). |
| F10 lines across words | **Returns** (F5, F9). |
| F13 legend | Key hidden behind a button, and a footnote that sits below the fold at 1600x950. |

## 3. Findings, most severe first

**F1. A private circle is named in the operator's list.** Severity 4 by the note's own rule ("a design that breaks one of these fails").
- Where: r3-today.png, left column, "read the private circle lantern; its members were told". Code: `S.ops` in baseToday.
- What is wrong: decision 2 says a private circle you are not in appears only as "private work", with no name. The operator list names it.
- Why the automatic check missed it: selftest looks for `# lantern` (with a hash and space). The text says "circle lantern", so the check passes while the promise is broken.
- Standard: 12.

**F2. The map moves on screen even though the places do not.** Severity 3.
- Where: renderMap, lines 446-448: `s` (zoom) and `tx`, `ty` (centring) are recomputed from the bounding box and from the map's width on every render.
- What is wrong: adding a circle, opening or closing the side panel, or resizing all change the zoom, so every circle slides. The selftest only proves that the map coordinates are the same, which is true but not what the eye sees.
- Evidence: compare r3-today.png with r3-1280.png and r3-burst.png. The same six circles sit at different distances apart once a panel opens. Every click on a circle opens the panel, so every click reflows the map.
- This undoes the stated point of the spiral (keeping a mental map).
- Standards: 7, 8 (consistency), 11.

**F3. Ribbons show each circle's share, not how fast energy is going.** Severity 3.
- Where: `wid = 34 * e / total` (line 458).
- What is wrong: widths are normalised by total spend. Compare r3-today (595k tokens an hour) with r3-burst (2,943k tokens an hour, five times faster). The busiest circle's ribbon looks about the same width. Pace and runway, the thing that decides how long energy lasts, live only in a text line and a tiny unlabelled sparkline.
- Why it matters: the pool ring and ribbons together look steady while the field is draining.
- Standards: 2 (project), 1, 6.

**F4. The map answers "who, and on what" less well than the desk.** Severity 3. See the "Not regained" list in section 2. Evidence: every circle in r3-today and r3-big shows a number and a percentage only, and the quiet ones show a number alone. Own words are in `<title>` only, so hover-only and invisible to touch. Standards: 1, 2 (comprehend), 3 (details on demand should be one click, not absent).

**F5. A chosen decision draws a fan of lines across labels, and dims the rest to low contrast.** Severity 3.
- Where: r3-big.png with "Rest on Sundays" selected, and the hub pill placed at the top-left corner.
- What is wrong: seven lines cross #maths, #tools-and-skills, #questions and #stillness, and the pill itself overlaps the #maths label. Dimmed circles and labels (#art, #tools-and-skills, #budget) are very faint, and the selftest never tests dimmed contrast.
- Ribbons also pass through labels with nothing selected (r3-1920.png: the ribbon to #budget grazes #stillness).
- Standards: 5, 7, 10 (contrast), round-1 F10.

**F6. The page redraws everything every 1.5 seconds.** Severity 3 (from code; please verify live).
- Where: `setInterval(tick, 1500)` calls `render()`, which rebuilds the needs list, the time-window buttons, the view buttons and the whole map SVG with innerHTML.
- Likely effects: keyboard focus on those controls is lost on each tick. A hover tooltip on a circle vanishes. A screen reader may re-read the list. The Pause button stops this, but it is not the default.
- It also contradicts the claim that nothing moves.
- Standards: 8, 9, 10.

**F7. The privacy rule for small circles is silent on the map.** Severity 2.
- Where: r3-today.png, #translations (2 people): a ring with no arc.
- What is wrong: the desk says "not shown: fewer than three in it". On the map there is only a tooltip. An empty ring reads as "zero activity", which is a false statement about those two people.
- Standards: 12, 8 (visibility of status).

**F8. "has not said" is printed once per person.** Severity 2 to 3.
- Where: the panel in r3-big.png: ten lines of "Chance · has not said", "Ezra C · has not said" and so on.
- What is wrong: the note says someone who has not said should look neutral, never absent, and that no silence is counted. A column of ten of the same phrase reads as a roll of the silent.
- Standard: 12, 9.

**F9. Fixed marks collide with ribbons and with the pill.** Severity 2.
- Where: "upkeep 4%" sits on the thick ribbon in r3-today.png; "upkeep 8%" sits in a bundle of ribbons in r3-1920.png.
- In r3-burst.png the help pill overlaps the "92%" under #reading-the-atlas and is clipped at the right edge ("a second helper, and…").
- Standards: 5, 7, round-1 F10.

**F10. At laptop size the overview does not fit.** Severity 3.
- Where: r3-1280.png. The controls wrap to three rows; the map starts at y=290 and is cut off (a circle at the bottom edge). With the panel open it is only about 570px wide.
- Standards: 3 (overview first), 4 (Few: one screen).

**F11. A headcount is the most central mark in every circle.** Severity 2.
- Where: every circle. A number is drawn at the middle of 14 of the 20 circles in r3-big.png, including all the quiet ones, so a hundred people appear as a few dozen digits.
- What is wrong: membership is public by decision 4, but the first thing the eye reads in a circle is how many people are in it. This is a milder form of what round 1 flagged (counting people).
- Standards: 12, 5.

**F12. Smaller issues.** Severity 1 to 2.
- Runway words contradict themselves: r3-today.png says "about 3 days at this pace, the busiest it has been" and then "about 2½ days if every hour were as busy as the busiest". Code line 345 uses a 90% test, so the two lines can differ while claiming equality.
- The grey arc is scaled to the busiest circle, not to anything stated, so in a burst all other arcs go flat.
- The pool sparkline has no axes or labels.
- The 10px emoji badges need the Key.
- The footnote legend is below the fold at 1600x950.

## 4. The case against this map (the pulling lens)

I would argue this map should not be the main view, and that it recreates round 1's problems in a new shape.

1. **Its geography means nothing.** The only thing position tells you is when a circle began. Everything else the eye does with space (near means related, centre means important, far means peripheral) is false here. In r3-big.png the three sibling circles #atlas-10-15, #atlas-16-22 and #atlas-23-33 sit at the right, the lower left and the top, far apart, while unrelated circles are neighbours. Proximity is the strongest Gestalt cue and it is being used for a nuisance variable.
2. **Oldest at the centre reads as rank.** The founding circles sit closest to the pool, with the shortest, thickest ribbons. The Atlas §9 worry about ranks and status that "can instill fear" applies even if no one meant it. A radial hub-and-spoke picture also says the pool is the boss and the circles are its dependents.
3. **It is the desk's share bar, bent.** A pool-to-circles Sankey drawn radially is a stacked bar with its labels dodging each other. The straight bar in round 2 had no collisions, no hairball, and sorted by size. At 6 circles the map is mostly empty space (r3-today.png). At 100 circles, my estimate is a ribbon hairball with labels 40 to 50px apart and 100px wide; I computed this from the layout constants, not from a run.
4. **"Nothing moves when circles are added" is true only in the map's own coordinates.** See F2. The whole picture re-zooms on every click.
5. **Energy replaced activity as the loudest signal.** Energy is activity times cost, so the busiest circle still dominates. The note itself says activity is not impact. This is round 1's F2 with a different colour.
6. **Two maps of the same circles.** Sketch 13's sky already places circles; the pulse places them again by age. A person has to learn two geographies for one field.
7. **Split content.** The picture lives on the map, the content lives on the desk. Participants who need to judge what is actually happening must switch views to answer most of the five-second questions.

**Alternatives worth a sketch.**
- A transit-map layout, where the lines are the decisions and threads that connect circles, so position and line carry relationships; in Beck's Underground map the stations stay put and the lines carry the meaning.
- A stable grid that is the "map": each tile the same size, ribbons as the bars inside tiles.
- Overlaying pulse marks on the sky's existing places instead of a second layout.
- The desk as the base view with a small energy flow strip above it.

I am not saying the map is wrong to exist. I am saying it should have to earn the main place, and today the desk answers more of the job.

## 5. The three changes that matter most, as principles

1. **Fix every promise first, then check by a test that can fail.** Names of private things, and silence counted per person, break hope's promises; the automatic checks missed them because they tested exact strings. A check should look for what it forbids in every place it could appear.
2. **Show what moves the answer, not just a share of it.** The map must show speed (pace, runway, rate of spend) with the same weight as the share. A share that stays the same while the total quintuples tells the reader the wrong story.
3. **Let meaning, not age, decide position, and keep the whole picture still.** Either make place carry something readers can use (related circles near each other, relationships as lines) or stop drawing a map and use a list. Whichever is chosen, a click or a panel opening must never move anything on screen.

## 6. What I could not judge from stills and code

- Motion: whether "Show flow moving" feels calm or busy; whether a fresh need moves once and stops; whether the 1.5 s tick is noticeable.
- Hover: whether tooltips appear, last, or vanish when the map redraws (F6).
- Keyboard: whether focus is really lost each tick; tab order across the map; Enter and Escape feel.
- How big the screen jump is when a circle is clicked and the panel opens (F2): I judged it from three still frames.
- Whether the lines and pills still collide at sizes I have no picture of (1024 and below).
- Touch use and screen reader reading.
- The Key panel, the Pause button, reduced motion, and the Desk view with 20 circles (no desk screenshot was supplied).
- Colour-blind reading of the badges.
- Whether a person new to hope would read the map correctly with no explanation: someone must try, not I.
