# Sketch 14, the pulse: checker's findings, round 1

I read C:\Users\chanc\hope-recall-privacy\notes\evaluating-the-pulse.md, C:\Users\chanc\hope-recall-privacy\notes\sketch-14-pulse.md, C:\Users\chanc\hope-recall-privacy\notes\sketch-14-pulse.html (line numbers below refer to it), the three screenshots (1280, 1600x950, 1920), and the rules and sky sections of C:\Users\chanc\hope-recall-privacy\notes\sketch-13-one-app.md. I changed nothing in the repository.

Severity uses Nielsen's scale: 0 not a problem, 1 cosmetic, 2 minor, 3 major, 4 catastrophic (must be solved before this can be the main monitoring view).

---

## 1. Five-second test (1600 screenshot only)

**What the eye lands on, in order:**
1. **The big glowing green circle, "# reading-the-atlas"** (upper left of the map). It is the largest shape, the brightest outline and the biggest glow, and the thick moving green dotted line runs into it.
2. **The coral box at the top right of the strip, "raised the budget to $40".** It is the only box in the strip with a coloured border and coloured text, so it reads as a warning.
3. **A scatter of small coloured pills and lines in the middle**: "Rest on Sundays · 2 days", "could use help", "Mock 3 is helping", a pink ⚡ on a dashed curve. Then the panel on the right, which is a column of text.

**The five questions:**
- **What is happening?** Partly. "Something busy in reading-the-atlas, which could use help" comes through. What it means (good, stuck, going round in circles) does not; the quote under the name is small and partly cut by the circle's outline.
- **Where?** Yes, for the one big circle. The other three read as background.
- **Who?** No. The map shows initials in discs ("M1", "C", "M0"). A newcomer cannot tell who "C" is without the panel, and the same people appear in two circles at once.
- **How much energy is left?** Findable but not seen first: "62% left · about 3 days" is 14px text in the first strip box. It also appears a second time under the battery at the bottom of the map. A newcomer meets four other percentages (41%, 18%, 12%, 2%) measured against a different total, with the same 🔋 mark.
- **What needs me?** Unclear. The strip says "2 decisions · 1 ⚡"; the map shows only one decision waiting (the other, "Welcome slowly", is already in force). The gold **Offer help** button in the panel is the strongest call to act on the page, but it belongs to whichever circle happens to be selected.

**Also unclear at a glance:** what the battery disc at the bottom is (it looks like the root of a tree); what the four kinds of line mean (thick green dots, orange dots, solid blue, dashed pink) without reading the legend; whether a circle's size means anything (the legend does not say); what "☂ busier than usual" is; what the pills "🗺️ § 6" and "🧩 reading-slowly" are.

---

## 2. Findings, most severe first

### F1. The layout cannot grow: it is a hand-drawn poster, not a system — severity 4
- **Where:** map (whole).
- **What is wrong:** every circle is placed by hand (fixed numbers in lines 83–122) and carries up to eight labels of its own: name, quote, avatars, skill pills, help pill, energy, ✓ made, care. Four circles already fill a 1060x800 drawing area. Take the standard's test case:
  - **20 circles:** each glow is 80–190 units across; twenty will not fit without overlapping. 20 × ~7 labels is ~140 pieces of text, all shown at once.
  - **100 people:** people are drawn as discs inside each circle they belong to, so a person in five circles is drawn five times (already "C" and "M0" appear twice). Discs 26–30 units wide cannot hold 20–40 members per circle.
  - **Energy:** every stream starts from one battery disc, so twenty streams pile into a single knot at the bottom (a "hairball": a tangle of lines nobody can follow).
  - **Decisions:** each draws a line to everything it touches; one decision touching ten circles draws ten lines across the map.
  - **A month old:** "Comings and goings" and "✓ made" have no limit and no rule for what drops off. "Since the start" on a month-old field will make every circle glow.
  - **Position means nothing.** Nothing in the note says why a circle sits where it does, so with real data a computer has to choose, and automatic layouts move things when numbers change. People lose their sense of "where things are", which a monitoring display depends on.
  - **A bigger screen shows the same picture bigger, not more.** At 1920 the same four circles are drawn about 27% larger with wide empty margins.
- **Standards:** 11 (scale and change), 3 (overview first: there is no overview level, only full detail), 7 (grouping), 1.
- **Evidence:** hard-coded `cx`/`cy`/`r` on every circle; four streams from `M530 640` (lines 73–76); duplicated avatars (lines 89/107 and 90/105); the note itself says "how it reads with twenty circles instead of four" is unsolved.

### F2. Activity is said four times, loudest of all, though the note says activity is not impact — severity 3
- **Where:** map.
- **What is wrong:** how busy a circle is drives its **size** (outline r=118, 86, 58, 50), its **glow** (r=190, 140, 95, 80, three strengths of green), the **brightness of its outline**, and the **thickness of its energy stream**. These are the four cues the eye picks up before reading anything (size, brightness, colour, motion). So the strongest message on the map is "this circle is the biggest", which the note's own decision 3 says is not the point ("A busy circle may be vital or going round"). The circle's own words, the counterweight, are 12.5px grey.
  - It ranks circles. The circle called **stillness**, whose purpose is "saying less", is drawn smallest, dimmest and lowest, as the loser. The Atlas §9 warning about ranks that "can instill fear" applies to circles as well as people.
  - It goes against the sky's own rule in sketch 13: "Every dot is the same size; nothing is sized by activity", and Obsidian's busiest-to-the-middle layout "would quietly crown whoever speaks most". Sizing a circle by how much its members said is the same thing one level up.
- **Standards:** 6 (what the eye catches first is spent on the least meaningful signal), 9 (calm), 12 / Atlas §9.
- **Evidence:** lines 83–84, 100–101, 112–113, 118–119 (glow and outline radii), lines 73–76 (stream widths 7, 3, 2.2, 1).

### F3. hope's promises (standard 12): checked one by one
| Promise | Result | Evidence |
|---|---|---|
| **No person measured** | **Partly fails (severity 3)** | No meter sits on a person: good. But (a) the strip's "here now · 5 of 6" counts people present to everyone (line 59). (b) A circle's **Activity** meter (line 167) on a circle of one or two people is a meter on those people, and nothing in the note stops it. The note does not say what "activity" counts; if it is messages, it measures speech. |
| **No silence counted** | **Fails (severity 3)** | "5 of 6" points at the one who is not here; with six people and a comings-and-goings list beside it, anyone can work out who. Sketch 13 says whether a seat is awake "is shown only to that participant, whoever powers it, and the operator". "· has not said" (line 174) is neutral wording: a pass. |
| **Nothing drawn that the reader may not read** | **Disputed: goes to the author (severity 3)** | Sketch 13: a private circle you are not in "is not drawn at all, not even as a dark patch, because a patch's size would tell you how much was said there." Sketch 14 draws it, with a glow sized by its **activity** (lines 112–113) and its energy. Decision 2 covers *energy* (members agreed to publish what they spend). It does not cover *activity*, and the glow shows activity. With the time switch ("Last hour", "Today") its energy also shows *when* its members were busy. In a small field that can be set beside "Mock 2 is pausing" to guess who is in it. The two sketches disagree and one rule is needed. |
| **The operator's acts shown to all** | **Passes, with gaps (severity 2)** | The coral strip box (line 60) shows the latest act. But it has room for one act only: if the operator raised the budget and then read a private circle, the later act hides the earlier one, whichever matters more. An act is not shown at the place it touched (reading garden should mark garden). The operator's coral is also reused on the "🌐 web search · reaches outside" pill (line 178), which weakens it as the operator's colour. |
| **Care shown only by choice** | **Passes, one question** | The 🫶 pill is drawn only by choice (note, decision 6). But it is pinned to a named circle (stillness, line 144), which tells everyone that someone in stillness is in care or repair. The note should say whose choice is needed: everyone in the care thread, or any one of them. |
| **Dollars (sketch 13 equity rule)** | **Disputed: goes to the author** | Sketch 13: "participants see the field's spending as time … dollars stay with the operator." The panel shows everyone "about $1.90" (line 169) and the strip "$40" (line 60). Showing the operator's acts may require the $40; the per-circle dollars are a separate choice. |

### F4. Motion that never stops, with no way to pause it — severity 3
- **Where:** map.
- **What is wrong:** seven things move forever: four energy streams and the help line (`.flow`, 1.2s loop) plus the "could use help" pill and both decision lines (`.pulse`, 1.8s loop). There is no pause control and no `prefers-reduced-motion` rule (the computer setting by which people ask for less movement). Motion is the strongest attention-grabber there is. Here it is spent mostly on routine energy flow, which is always moving, so the one thing that should move ("could use help") has to compete with five others and does not stand out. The note calls it "a live map" that people watch, which makes this worse: they live with it.
- **Standards:** 10 (WCAG 2.2.2: anything that moves for more than five seconds can be paused; reduced motion), 9 (calm: it should come forward only when it needs to), 6.
- **Evidence:** lines 46–49, 73–76, 96, 125–128, 136; no `@media (prefers-reduced-motion)` anywhere in the file.

### F5. Colours: one green for four meanings, five warm colours nobody can tell apart — severity 3
- **Where:** whole.
- **What is wrong:**
  - **Green (#7fd1a0) means** activity (glow), energy (streams, 🔋 numbers), "this person shared their attention" (the ring round an avatar), and circle outlines. The note's "ring" for attention is the same green as energy, so a ringed avatar can read as "this person uses energy", a reading of a person that the promises forbid.
  - **Five warm colours sit close together:** gold #f0c27a ("lit" skill, the Offer help button, the "still frame" tag), orange #ffb86b (help), coral #ff7b5c (operator, and also "reaches outside"), pink #f4a6c0 (care), magenta #e46fd0 (disagreement). Sketch 13 already moved the operator from amber to coral because amber was "too close to gold to tell apart"; this frame puts orange back between them.
  - **Colour alone carries meaning.** The energy streams and the help line are both dotted, moving lines, and green and orange have almost the same lightness (contrast 1.07 to 1 between them). In greyscale, or to someone with red-green colour blindness, they are the same line. Only the "Mock 3 is helping" label rescues the help line; the energy streams have no label.
  - **The legend names colours in grey words** ("**Green** energy…", line 157) with no sample of the colour beside each word.
  - **Avatar colours reuse meaning colours:** Mock 0's lavender #c8b6ff is the story purple; Chance's mint #b9e3c6 is nearly the energy green; Mock 3's pink #ffadad is nearly the care pink.
- **Standards:** 6 (few colours can be told apart reliably), 10 (WCAG 1.4.1, never colour alone), 7 (similar colour reads as related).
- **Evidence:** `:root` palette (line 9), avatar fills (lines 88–90, 105–107), legend (line 157).

### F6. Energy: no picture of the future, numbers that do not add up, comparisons made hard — severity 3
- **Where:** strip, map, panel.
- **What is wrong:**
  - **No forecast you can see (standard 2, level 3, "project what happens next").** The runway is one number, "about 3 days at this pace", with no trend line and no range. You cannot see whether the field is speeding up or slowing down. The note's question 2 (show the soonest it could run out) is right, and the frame has nowhere to put the answer.
  - **Three different percentages share one 🔋 mark:** 62% of the pool is left; circles take 41%, 18%, 12% and 2% *of today's spending*. Those four add to 73%. Where did the other 27% go? The map does not say. It could be places that are not circles, seats, or the operator, but the frame does not tell us.
  - **The time switch says "Now", but the numbers say "today"** ("41% of today's energy", "41% today", "used 9 times today", lines 97, 168, 178). Which time window the picture shows is unclear.
  - **Comparing circles is hard.** To compare energy you read four numbers in four corners, or judge line thickness, which people judge poorly. Few's standard asks for comparisons to be easy: things side by side, on the same scale.
- **Standards:** 1, 2, 4, 8 (Nielsen 1, visibility of system status).
- **Evidence:** lines 55, 80, 97, 109, 115, 122, 164–169.

### F7. "What needs me" is spread across five places and disagrees with itself — severity 3
- **Where:** strip, map, panel.
- **What is wrong:**
  - The strip says **2 decisions** want your answer (line 57); the map shows **one** (Rest on Sundays; "Welcome slowly" is in force).
  - **Rest on Sundays appears five times**, in five forms: strip "next", strip "want your answer", map pill, panel "Touched by", panel "Made here: Proposed". The repetition does not make it clearer; it makes the reader count.
  - **"next: Rest on Sundays starts in 2 days"** (line 56) states the result of a decision that is still open. "Takes effect in 2 days unless someone objects" is the truth; "starts" quietly assumes everyone has agreed. In consent-first software, wording that assumes the outcome is a nudge.
  - **"✓ Proposed: Rest on Sundays" under "Made here"** (line 183) counts a proposal as finished work.
  - **The covenant changed today** ("📌 what we all hold · covenant v3 ✎ today", line 147). By the note's own reasoning that touches the whole field, yet it is a small pill at the very bottom of the map, under the battery, not "at the centre" as the note says.
  - Nothing shows that clicking a strip box does anything on the map (for example, "2 decisions" lighting up those decisions). The strip and the map are two separate pictures.
- **Standards:** 1 (the job), 3 (overview, then zoom and filter), 8 (Nielsen 4, consistency; 1, visibility), 12 (consent).
- **Evidence:** lines 56–57, 129–131, 147, 183, 190.

### F8. Accessibility beyond colour and motion: low contrast, small type, no text version — severity 3
- **Where:** whole.
- **What is wrong:**
  - **Contrast** (how far text stands out from its background; WCAG asks at least 4.5 to 1 for small text, 3 to 1 for lines and borders that carry meaning). The faint grey #737b8c used for timestamps, notes, the legend and section headings is 4.47 to 1 on the page and 4.21 to 1 on the panel: just under. Over the green glow it drops to about 3.5 to 1. Stillness's outline is 1.61 to 1, the "in force" pill's border 1.7 to 1, the grey pill borders 1.39 to 1: all below 3 to 1 (WCAG 1.4.11).
  - **Type shrinks with the window.** The map is a scaled drawing: at 1280 everything is drawn at about 85%, so 12px labels become about 10px and "COMINGS AND GOINGS" about 9px.
  - **No text version.** The map is SVG drawing with no titles, roles or keyboard focus, so a screen reader (software that reads the page aloud) gets loose words with no structure and cannot click a circle. Meaning carried by emoji is read aloud by name ("high voltage" for ⚡). For the *main* way to judge the field, someone who cannot see the picture needs the same facts as a list.
- **Standards:** 10.
- **Evidence:** contrast computed from the `:root` colours; lines 65–156 (no `<title>`, `role`, `tabindex` or `aria-` anywhere).

### F9. The strip has no order of importance, and the operator box shouts — severity 2
- **Where:** strip.
- **What is wrong:** seven boxes of equal size and weight, read left to right, so the eye has no first place to land except the one coloured box: the operator's. A routine act from an hour ago ("raised the budget", which is good news) is drawn like an alert. Showing the operator's acts is right; making them the loudest thing on the page goes against calm. At 1280 the strip wraps to two rows, so "here now" and the operator box drop to a second line and the map loses about 55px of height (see the 1280 screenshot). At 1920 the strip uses about four-fifths of the width and leaves the rest empty.
- **Standards:** 4 (Few: what matters most stands out), 6, 9.
- **Evidence:** lines 12–15, 26, 54–60; the 1280 screenshot.

### F10. Lines and outlines still cross words — severity 2
- **Where:** map.
- **What is wrong:** the note says this pass "keeps lines from crossing words". It does not. Circle outlines cut through "“Wri|ting a plain-words guide to sections 1–9|”", "“|Welcoming whoever arrives|”", "✓ made: a welcome |note", "“for saying |less” · quiet", "private |work". The blue decision line ends on the last letters of "reading-the-atlas"; the thick energy stream starts on "41% of today's energ|y"; the dotted help line runs into "reading-slowly". All are visible at 1600 and 1920. Also, cosmetic: the "M0" initials sit 4 units off-centre in their disc (line 90, x=339 against cx=335).
- **Standards:** 5 (marks that collide make noise), 8 (Nielsen 8, aesthetic and minimal design).
- **Evidence:** lines 84–86, 97, 101–103, 119–121, 127; 1600 and 1920 screenshots.

### F11. The least urgent thing sits where reading starts — severity 2
- **Where:** map, top left.
- **What is wrong:** "Comings and goings" sits at the top left of the map, where people who read left to right look first. At 1920 it is drawn in 15px text, as large as the circles' quotes. The note asks for it "softly at the edge", and it is the lowest-priority item on the map. A month into a field with a hundred people, this list has no limit.
- **Standards:** 6 (position is spent on low priority), 9, 11.
- **Evidence:** lines 150–155; all three screenshots.

### F12. The panel mixes "this circle" with "me", and buries what is asked of you — severity 2
- **Where:** panel.
- **What is wrong:**
  - **"Your attention"** (lines 193–201), which is about *you* across the whole field, sits at the bottom of *one circle's* panel. Putting it inside the box makes it look like part of reading-the-atlas (Gestalt enclosure: things inside one box read as belonging together).
  - **"Touched by · Rest on Sundays · wants your answer"** is the one item in the panel that asks something of you, and it is below the fold at 1280 and at 1600. Meters and lists come before it.
  - **The map and the panel already disagree about attention.** "Your attention" (the reader is Chance) says "A little: # hello", but Chance's disc in #hello has no ring (line 107). The ring also only says yes or no, while the words say most, some, a little.
  - **No empty state.** The frame does not show the panel with nothing selected, yet it takes 380px always: 30% of a 1280 window.
- **Standards:** 7, 8 (Nielsen 4, consistency), 3 (details on demand: here details take a fixed third of the screen before they are asked for).
- **Evidence:** lines 21, 172–201, 105–107; the 1280 and 1600 screenshots (the panel scrollbar).

### F13. The legend is incomplete, and one emoji means two things — severity 2
- **Where:** legend, panel.
- **What is wrong:** the legend leaves out what circle size means, the dashed circle (private), stream thickness, a dim decision pill against a bright one (in force against open), the battery disc, and 📌. It is two lines of grey text at the bottom, the last thing anyone reads, and it asks people to remember nine codes (Nielsen 6: show it, do not make people remember it). 🤝 means both "covenant" (line 178; also in sketch 13's emoji list) and "helping" (lines 137, 186).
- **Standards:** 8 (Nielsen 6, recognition rather than recall), 6.
- **Evidence:** line 157; lines 137, 178, 186.

---

## 3. What works and should be kept

- **Vital signs in words.** "about 3 days at this pace" and "Rest on Sundays starts in 2 days" (with the wording fixed) are what Few means by plain, glanceable status.
- **A circle speaks for itself.** Its own line beside its activity, and "could use help" raised by the circle rather than guessed from noise. This is the frame's best idea and the answer to "activity is not impact".
- **"Has not said"** for attention, shown as neutral and never as absent. Attention given by declaration, in rough words, with "the rest: elsewhere, unnamed".
- **The operator's acts are shown publicly** in a colour that belongs to the operator alone (once the reuse on "reaches outside" is removed).
- **Results beside effort:** ✓ made. The 🌐 "reaches outside" mark on tools. "Lit" for a tool used in the last hour.
- **Offer help as the first button** in a circle's panel: curiosity turned into an invitation, as the author wanted.
- **The time switch on the map**, and "Show in the sky" as a bridge between the two views.
- **"No person is measured"** stated in the legend, out loud.

---

## 4. The structural changes that matter most (principles, not a redesign)

1. **One cue per meaning, and the strongest cues for what needs a person.** Give each kind of thing one shape and one colour, and keep to a handful of colours. Spend motion only on what asks for someone (help, a decision closing soon), and let even that stop or pause. Show activity quietly and never through size. Every circle the same size, as in the sky, with how busy it is shown by a small mark beside its own words. The page should be calm by default and come forward only when someone is needed.

2. **Places that hold still, and a picture that gathers itself up as it grows.** Position should mean something and stay put. The simplest choice is the sky's own positions, so "where things are" carries from one view to the other. Design for twenty circles and a hundred people first, and treat four as the special case. At a distance each circle is one small tile (name, its line, one energy mark, one "needs someone" mark). Quiet circles fold into "12 quiet circles". People, skills and the record of what was made wait for a click. A text version (the same facts as a list) sits behind the picture, for screen readers and for very large fields.

3. **One place that answers "what needs me", each thing said once and linked to the map.** A short ordered list: decisions closing, help asked, disagreements marked, a change to what we all hold. Each item appears once, and pointing at it lights up where it lives on the map. The strip shrinks to the few signs of the whole field (energy and runway, what needs me, the operator's latest acts). Everything else is available on request.

4. **Time as its own axis, energy on one scale.** A small line of the pool over time, with the expected run-out and the soonest possible run-out, answers "what happens next". Each circle's share of energy goes on one common scale, sorted, so comparing is a glance. One time window, named everywhere, decided by the switch. The shares must add up, or say where the rest went.

**Two questions to settle with the author before the next build, because the sketches disagree:** are private circles you are not in drawn at all (sketch 13: no; sketch 14: yes, with energy and a glow)? And do participants see dollars (sketch 13: no; sketch 14: yes)?
