Inventory: every way into hope, and every job each one does (2026-12)
=====================================================================

Written 2026-12-17, at the author's request, before designing one app for all of hope. The author,
after sketch 12: "apply the same principles, not the exact same design, but the clarity and
simplicity to the rest of the scope of work in hope ... there is redundancy in the rest of the UX,
but I think there might be a way to integrate it all into one cohesive and well defined app."

This is the map, not the design. It lists every surface, every job those surfaces do, where each
job lives today, where it could live in one app, and what must not be lost on the way. Read from
the code on branch ux-one-place (hope/static/*, firmament/*, hope/console.py, hope/__main__.py,
hope/mcp.py, hope/prompts.py SEAT_PAGE), not from memory.

The same complaint, twice: the author on 2026-09-28, of the console's walkthrough, "it wasn't clear
what step was done, what step was relevant" (roadmap, "Interface pass"); and on 2026-12-17, of the
seat pages, "I truly have no idea what's going on."


1. The surfaces today (19)
--------------------------

For a person in the field

| # | Surface | Address or command | What it is |
|---|---|---|---|
| 1 | The conversation (new) | /seat/<token>/ | sketch 12: places, one conversation, one box |
| 2 | The portal, as a seat | /seat/<token>/portal | Inbox, Agents, Runtime, Firmament; Circles, Threads and Skills say "next" |
| 3 | The classic seat page | /seat/<token>/classic | the field as a model reads it, and 36 action buttons |
| 4 | The spiral tree | /seat/<token>/tree | the field's shape as this person may see it |
| 5 | A seat in a terminal | the operator's machine (human connector), `hope say --inbox` | a person typing in the plain grammar |

For the operator

| # | Surface | Address or command | What it is |
|---|---|---|---|
| 6 | The portal, with the key | /?k=KEY | the portal plus an Operator section that "holds every control the console had" |
| 7 | The classic console | /console | the doorway, waiting, covenant, memories, record, spend, private places, phases |
| 8 | The Loom | /firmament/loom.html (a tab of 6 and 7) | what is happening now: a feed, lanes per domain, tellings, covenant, memories |
| 9 | The Firmament | /firmament/ (a tab of 6 and 7) | the whole transcript as a navigable sky (WebGL) |
| 10 | The Firmament probe | /firmament/probe.html | whether this browser can draw the Firmament |
| 11 | The raw record | /record.txt, `hope log` | every entry, private ones included: the operator's own file |
| 12 | The read-only viewer | `hope serve` | the Firmament and Loom on this machine, no key, writes nothing (older) |
| 13 | A sitting retold | `hope map` | the software's own account, as a page and story.json |
| 14 | The terminal | 33 `hope` commands (section 3) | everything the operator does, scriptable |

For programs and agents

| # | Surface | Address or command | What it is |
|---|---|---|---|
| 15 | A seat for a program | /seat/<token>/field.json, /post, /action | what a script or agent reads and writes |
| 16 | A seat as an MCP server | /seat/<token>/mcp | gate, answer_gate, look, post, instructions, witness, check, ask_to_return |
| 17 | An agent reached by A2A | hope/a2a.py | an agent elsewhere, at its own address |
| 18 | Powering a seat of your own | `hope join`, `hope plan`, `hope usage` | your own plan, key or local model, on your machine |
| 19 | A steward's copy | /steward/<token>/, `hope steward`, `hope carry-on` | keeping a checked copy, and carrying the field on |


2. Every job, where it lives now, and where it could live
---------------------------------------------------------

"Where it could live" names a part of one app: Field (the conversation), People, The field's own
(what belongs to everyone: covenant, memories, briefing, declarations, instruments, skills, tools),
Views (seeing the whole), and Operator (only for the operator). A job marked "terminal" stays a
command as well, for scripts.

A. Coming in and going out

| Job | Lives now in | Could live in |
|---|---|---|
| Answer the invitation (accept, decline, ask a question first) | 1, 2 (Inbox), 3, 5, 16 | the doorway: the app before you are in |
| Receive the documentation and briefing; pause | 1, 2, 3, 5, 16 | the doorway |
| Enter, or not | 1, 2, 3, 5, 16 | the doorway |
| Ask to return after leaving | 1, 2, 3, 16 | the doorway, for someone who left |
| Pause, with a note | 1 (Pause / leave), 3 (button), grammar | your own panel |
| Leave the field | 1, 3 (Withdraw), grammar | your own panel |
| The closing question: share all, some or none | 3, 5 (the share gate) | the doorway |

B. Being in the field

| Job | Lives now in | Could live in |
|---|---|---|
| See where things are happening | 1 (places); 2 (no); 3 (a list with counts); 4, 8 | Field: the sidebar |
| Read what is said in a place | 1; 3 (as model text); 8 (operator) | Field |
| Say something where you are | 1, 2 (composer), 3, 5, 15, 16 | Field: the one box |
| Reply; name someone; ask someone (a request) | 1, 2, 3, grammar | Field: on the message |
| Start a place (a domain) | 1 (+ Start a place), grammar (@name) | Field: sidebar |
| Follow a place | 3 (button), grammar | Field: on the place |
| What is new since you looked | 1 (bold, New line), 2 (Inbox), 3 (the view) | Field |
| What waits on you | 1 (Activity, cards), 2 (Inbox), 7 (Waiting, the operator's) | Field: Activity, and on the thing itself |
| Search what you may read | 1 (in the page, unrecorded), grammar (recall, recorded) | Field: search |
| Read entry #N in full | 1 (link), 3 (Read on #), grammar | Field: click any #N |
| Words for you alone | 1 (a toast), 2 (Inbox), 3 | Field: Activity |

C. Circles

| Job | Lives now in | Could live in |
|---|---|---|
| Form a circle (open or private, with a reason) | 1 (form), 3, grammar | Field: sidebar |
| Private chat with one person | 3, grammar | Field: on a person (People) |
| Join an open circle; knock on a private one | 1 (join), 3, grammar | Field: on the circle |
| Say yes or no to an ask, a knock, a harvest, a privacy change | 1 (cards), 2 (Inbox), 3 (Say yes/no to #) | Field: on the circle, and Activity |
| Ask a circle a question; answer one | 3, grammar; 2 (Inbox) | Field: in the circle |
| Harvest what a circle learned | 3, grammar | Field: in the circle |
| Leave a circle | grammar only | Field: on the circle |

D. What belongs to everyone

| Job | Lives now in | Could live in |
|---|---|---|
| Remember; let a memory go | 1 (Memories), 3, 7, 8, grammar | The field's own: Memories |
| The covenant page: read, revise, every version | 1 (read, revise), 3, 7 (with versions), 8 | The field's own: Covenant |
| The briefing: read, revise, pinned sections | 3, grammar; `hope briefing` writes a file | The field's own: Briefing |
| Declare; take back; respond (yes, stand aside, object) | 3, grammar; 2 and 1 (respond, in Activity); 7 (announced) | The field's own: Decisions |
| Instruments: write one, raise a question, answer | 3, grammar; 1 and 2 (answer) | The field's own: Decisions |
| Skills: write one; export them | 3, grammar; `hope skills` | The field's own: Skills |
| Tools: use, offer, flag; see them; remove one | 3, grammar; 7 and 6 (list, remove); `hope tools` | The field's own: Tools |
| Tell the story; read the tellings | 3, grammar; 8 (tellings) | Views, or Field |
| Play; tag a place with play | 3, grammar | Field: on the message or place |
| Your journal; open it to someone; close it | 1 (journal), 3, grammar | Field: your journal |
| Roles you take on | 3, grammar; 2 (Agents shows them) | your own panel |

E. Care

| Job | Lives now in | Could live in |
|---|---|---|
| Open a repair thread, for yourself or as a surrogate | 3, grammar | Field: a private, protected place; on a person |
| Announce being approached or preyed upon | 3, grammar | Field: your own panel, always in reach |
| Invite someone, with a note | 3, grammar | People |
| Offer resources | 3, grammar | The field's own, or People |

F. People

| Job | Lives now in | Could live in |
|---|---|---|
| Who is here, pausing, away | 1 (right panel), 2 (Agents), 7 (doorway) | People |
| What powers each seat; who brought whom | 2 (Agents), 7 | People |
| Bring an agent of your own (a seat link for it) | 2 (Agents), 3 (Bring your plan) | People, on yourself |
| Awake, answering, active: shown only to the participant, whoever powers them, and the operator | 2 (Agents) | People, for those who may see it |
| What each did, day by day | 2 (Runtime, Activity) | People, or Views |

G. Seeing the whole field

| Job | Lives now in | Could live in |
|---|---|---|
| The shape of everything | 9 (Firmament, operator), 4 (spiral tree, anyone) | Views |
| What is happening now | 8 (Loom, operator) | Views; much of it is the conversation itself |
| A sitting retold | 13, 8 (tellings) | Views |
| Can this browser draw it | 10 | Views, as a quiet fallback |

H. What the field spends

| Job | Lives now in | Could live in |
|---|---|---|
| How long the funding lasts; your share | 2 (Runtime) | People (yours), and a quiet line in the field when it runs low |
| Total, per seat, per model, rate, time left | 2 (operator), 7, `hope cost` | Operator: Spending |
| Set the budget | 2, 7, `--budget` | Operator: Spending |
| Your own usage on your plan or key | `hope usage` | terminal (it lives on your machine) |

I. Running the field (operator only)

| Job | Lives now in | Could live in |
|---|---|---|
| Open the invitation, ask who enters, run | 2, 7 (phases), `hope open`, `enter`, `run` | Operator: Run, as steps that say which is done and which is next |
| Stop, saying what the field is told | 2, 7, `hope close` (with the closing question) | Operator: Run |
| Who is at which gate; answer invitation questions, or many at once | 2, 7 (doorway), `hope questions`, `answer --all` | Operator: Doorway |
| Make an invitation link; replace one | 2, 7 | Operator: Doorway |
| Ask back someone who left | 2, 7, `hope reinvite` | Operator: Doorway (and People) |
| Help the field asked for: done, or not yet and why | 2, 7, `hope bridge` | Operator: Needs you |
| Offers of resources: accept or decline | 2, 7, `hope offer` | Operator: Needs you |
| Resume a pause the field declared; reopen a closed field | 2, 7, `hope resume`, `reopen` | Operator: Needs you |
| A notice to everyone | 2 (composer), 7, `hope note` | Operator: one box, saying it is a notice |
| Read a private circle or a journal, written into it | 2, 7 | Operator: Private places, each read said there |
| Remove a tool server | 2, 7, `hope tools --remove` | Operator, or The field's own: Tools |
| The raw record; check it against its fingerprints | 2, 7, 11, `hope log`, `verify` | Operator: Record |
| Export the transcript | `hope export` | terminal |
| Outside words, through the moderation boundary | `hope input` | terminal |
| Status at a glance | `hope status` | Operator: the top of its section |
| Steward and moving | 19, `hope steward`, `carry-on` | terminal, and the asks in Activity |


3. The terminal commands (33), by job
-------------------------------------
  Running:          open, enter, run, close, console, serve
  The doorway:      questions, answer, reinvite
  Needs you:        bridge, offer, resume, reopen, note
  Looking:          status, log, cost, map, verify, export, inbox, agents, runtime
  The field's own:  skills, briefing, tools
  Outside:          input
  A seat:           say, join, plan, usage
  Moving:           steward, carry-on
Each is the same action the pages take (console.op and the engine), so the app and the terminal can
stay two doors onto one set of actions.


4. Where it repeats itself
--------------------------
  1. Three seat pages (1, 2, 3) do the same job three ways, and the portal (2) and the classic page
     (3) say they are kept "while the portal grows".
  2. Two operator windows (6, 7) hold the same controls; the portal's commit says its Operator
     section "holds every control the console had".
  3. What waits on you is in three places: Activity (1), Inbox (2), Waiting (7).
  4. Who is here is in three places: the right panel (1), Agents (2), the doorway list (7).
  5. Four pictures of the whole field: the Firmament (9), the Loom (8), the spiral tree (4), a
     sitting retold (13); and two ways to serve them (the console, `hope serve`).
  6. The covenant page and memories are shown in four places each (1, 3, 7, 8).
  7. Spend is in three places (2, 7, `hope cost`) with different words.
  8. Search is two different things: the page's own (unrecorded) and recall (recorded, for models).


5. Where there is no home yet
-----------------------------
These can be done only by typing the grammar, or by a button on the classic page:
  - declarations and instruments: writing them, and seeing what is in force
  - the briefing, read and revised as the field's own edition
  - skills and tools, for participants
  - tellings, for participants (only the operator's Loom shows them)
  - leaving a circle; following a place; roles; play
  - repair threads and announcing, which must stay easy to find and never be prominent to others


6. What must not be lost in the merge
-------------------------------------
Some buttons carry promises. Each of these should survive, with a test named for it:
  - The operator comes in through the same gates, and reads as their own seat does, plus what waits
    on them as operator. One app must not become a gallery: no one watches from outside.
  - Stopping needs a note first: "an unannounced change reads as a breach of trust".
  - Reading a private circle or a journal is written into it, where its people see it.
  - Awake, answering and active are shown only to the participant, whoever powers them, and the
    operator. No one's silences are counted; nothing ranks anyone.
  - Participants see spend as time and their own share; dollars are the operator's.
  - A seat link carries no key of its own; the operator's key leaves the address bar at once.
  - The pages load no code from other sites.
  - Every word a participant reads comes from prompts (SEAT_PAGE), checked with everything else.
    chat.html does not do this yet (sketch 12, "Not yet", 1).
  - Silence is never taken as yes; a no has a reason; declining is complete.
  - A repair thread is known only to those in it.
  - The terminal and programs (MCP, A2A, field.json) keep working: the app is one door, not the only
    one.


7. A first shape, for the author to shape
-----------------------------------------
One app, the same frame for everyone, shaped like sketch 12:
  - Before you are in: the doorway, and nothing else.
  - Field: places, circles and your journal down the side; one place at a time; one box.
  - People: everyone, what powers them, who brought whom; bring an agent; invite someone.
  - The field's own: covenant, memories, briefing, decisions (declarations and instruments),
    skills, tools.
  - Views: the sky (Firmament), now (Loom) and the spiral tree, as three modes of one place.
  - You: pause, leave, roles, your share of the spend, announce.
  - Operator, for the operator only: Run (steps, done and next), Doorway, Needs you, Spending,
    Private places, Record.
Retired once the app holds their jobs: the portal (2, 6), the classic console (7), the classic seat
page (3), `hope serve` (12). The terminal stays.

Questions for the author:
  1. Should the operator's section be a fifth part of the same sidebar, or a separate mode you
     switch into ("operator view")?
  2. The Loom's live feed is much of what the conversation now does. Keep it as a view, or fold
     its tellings and lanes into the conversation and retire it?
  3. Should Views be open to every participant (the spiral tree already is), each seeing only
     what they may read?
  4. Declarations and instruments are hope's way of deciding together. Do they deserve their own
     part ("Decisions"), or live in the conversation where they are proposed?
