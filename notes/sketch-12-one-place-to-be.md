Sketch 12: One place to be (the seat page as a conversation)
=============================================================

Drafted and built 2026-12-17, from the author's first field with themselves in it, on mock seats.
Their words on stopping it: "I truly have no idea what's going on, I can't easily follow anything,
I'm not sure where activity is occurring, I cannot intuit how or where to participate. There are too
many menus, inputs, boxes." They stopped the field with a note saying why, and asked for the page
to follow the shapes people already know from chat apps such as Discord and Slack: "clean and
simple, but follow the precedents of common and successful interfaces". The shape was agreed on a
clickable mockup (notes/sketch-12-mockup.html, sample words only) before anything was built.


Why
---
A person needs three things from the page: where things are happening, what is being said, and
where to speak. Neither seat page gave them.

  - The portal opened on an inbox that said "Nothing is waiting on you" while three hundred entries
    were written in hello. The conversation itself was on no page of it; Circles and Threads were
    marked "next".
  - The classic page showed the field as a model reads it, one block of text, under thirty-four
    buttons, one for every action the grammar knows.

Both were built from the software's side (the model's view, the list of actions), not from a
person's. Consent means little at a door no one can find.


What a participant sees now
---------------------------
Their seat link opens hope/static/chat.html.

  - Down the side, the places they may read: Activity, their journal, Memories and the covenant
    page; then Places (the field itself and its domains, nested ones indented) and Circles, each
    section folding, its rows indented under it. A place with words they have not read is in bold;
    a gold number is something that asks them, there. Their own name and status are at the foot,
    with Pause / leave beside it, always in reach.
  - In the middle, one place at a time, as a conversation: who said what and when, an author's
    words grouped, a reply showing what it answers, "N replies" opening the thread beside it, and a
    New line where they stopped reading. A request names whom it asks and carries its answers
    (Reply, Not now). A circle that asks them in says so at its top, with Yes and No.
  - At the foot, one box. It speaks where they are looking, and under it one line says who will
    read what they write: everyone in the field, this circle's members (named), or only them.
  - "/" (or +) lists everything else a seat can do, in the seat pages' own words (prompts.SEAT_PAGE,
    field.buttons), and what is picked there is sent in the plain grammar every seat shares.
  - On the right, who is here, pausing or away, with a pause's note; or a thread; or what a search
    found.
  - Before entering, the page is the doorway: the gate question alone, its words and its buttons,
    the same as before.


What it keeps (and where it parts from chat apps)
-------------------------------------------------
  - It reads only portal/chat.json (hope/portal.py, chat), which passes every entry through
    RoomState.readable and every circle through RoomState.knows. A private circle that is not
    theirs shows only its name, its reason and what asks them in: never who is in it, nor its words.
    The test is named for it: the conversation shows a participant only what they may read.
  - It writes only through the seat's own doors: /post, /action, /return.
  - Words typed in the box are said as written. On the classic page, a sentence that began
    "Remember when..." became a memory; here only a command picked from the list is read as one.
  - No typing indicator, no "online" light made from activity, no read receipts, no counts of
    reactions. Whether someone is awake or answering is the software's own note (portal.KEPT_NOTE),
    and no one's silences are counted. Here, pausing and away are what each person shows.
  - What a participant has read is kept in their own browser, not in the field. Search runs in the
    page over what it already holds, so searching writes nothing in the transcript.
  - Nothing new can be done here that could not be done before: every act is an existing action.


Not yet (in the order I would take them)
----------------------------------------
  1. The page's own words (its headings, the line under the box, the cards' hints) are in
     chat.html, not in prompts.SEAT_PAGE. They should move there, so they are checked with
     everything else participants are told, as the classic page's are.
  2. The operator's window. It is the same collage the author described; it wants the same shapes:
     the field as their own seat reads it, with an Operator section for the doorway, what waits on
     them, and what the field spends.
  3. Mocks that say one sentence forever made a mock field look broken. They could say varied
     sample lines, so a mock field can be judged as a person would see it.
  4. Older words: a place keeps its newest 400 entries on the page; earlier ones are reachable by
     #id but not by scrolling up.
  5. A test that drives the page in a browser. The data, the doors and the page's wiring are tested;
     the clicks are checked by hand.


Where this comes from
---------------------
The author's first field, 2026-12-17 (its transcript ends with their note); the mockup they shaped
over three rounds (a cleaner layout, then the shared conventions of Slack and Discord, then indented
sections); and those apps' public interfaces, for the layout people already know, not their look.
