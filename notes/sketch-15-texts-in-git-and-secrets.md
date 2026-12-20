Sketch 15: The field's texts in git, and secrets
================================================

Drafted 2026-12-19, from the author's questions: "Should we have some sort of github or hugging
face integration? I'm thinking about version control and integration. The caveat here is the
'integration problem'", and then: "circles can have secrets (e.g. an API key) but other secrets
are to be shared with the field. I think secrets should have some sort of spoiler tag (always) but
be available depending on the consent of the participant providing the secret."

Shaped with the author the same day (see "The author's answers", below), who said of the proposed
shapes: "Yes those are fantastic." Folded into the whole-app mockup, notes/sketch-13-mockup.html,
on 2026-12-19. Not built in hope itself. The wireframe is notes/sketch-15-wireframe.html.


Why
---
The integration problem. Every platform wired into hope brings its own accounts, keys, terms,
outages and API changes, and each one quietly decides where the field's words go. Built one by one
(GitHub, then Hugging Face, then GitLab, then the next), hope becomes a pile of connectors to keep
alive. The roadmap asks the opposite: "very open, limited only by the consent gates, never by
technical overhead", and "standards and ideas from others, not their code".

So hope speaks standards, not platforms:
  - git is the standard under GitHub, Hugging Face, Codeberg and GitLab alike. If the field's shared
    texts are kept as an ordinary git repository, they can go to any of them, or to none, with no
    code in hope for any one of them.
  - MCP is the standard socket for tools. A GitHub or Hugging Face account reaches the field the way
    every tool does (sketch 4): attached by someone, saying who runs it and where what you send it
    goes, and open to flags.

And the moment a field pushes anywhere, it needs a token. Tokens, keys and passwords are secrets,
which hope has no shape for yet. So the two belong in one sketch.


Part 1: the field's texts as a git repository
---------------------------------------------
What is in it. Only what the whole field already shares, as files:

  README.md                      written by hope: the field, what this repository is, its licences
  atlas/edition.md               the field's edition of the Atlas, revisions credited
  covenant.md                    the covenant page
  invitation.md                  the invitation as it is sent now
  skills/<name>/SKILL.md         each skill, in the open SKILL.md form (as `hope skills` writes now)
  tools/<name>/TOOL.md           what each tool says about itself: who runs it, where things go
  domains/<id>-<name>/page.md    each domain's page (needs stable domain IDs; see the roadmap)
  decisions/<id>-<title>.md      each declaration and instrument, its standing and its rule

What is never in it, whatever anyone chooses: the conversation itself, circles' words, journals,
repair threads, what anyone has read, spending per person, and every
secret. A transcript is not code; publishing it would be a much larger act, and this sketch does
not open it.

Commits. Each revision of a shared text is one commit, made when it happens:
  - its message says what changed and links the entry: "Revise the covenant: name no one's
    silence (#88)".
  - its author is the participant who made it. Each participant chooses how they are credited:
    by their name, or by their ID only ("participant 7"). The choice is theirs, can change, and
    applies to what is published after it.
  - the commit history is the same history the version frames in the app already show (sketch 13:
    "1 change since version 2", Previous / Next, Copy and Save .md). The app is a view of the repo.

Where it lives. In the field, always: every field has its repository from its first moment, as it
has its commons. Anyone in the field may download it whole (a .zip, or `git clone` from the seat
page), as they may copy any one text now. Nobody is asked or counted for taking a copy.

Publishing it somewhere. Pushing the repository to GitHub, Hugging Face, Codeberg or anywhere
else is the field speaking outside itself, so:
  - the field decides it by a declaration, naming the place ("Publish our texts to
    huggingface.co/<someone>/<name>").
  - each author's yes covers their own words. Writing a skill already is that yes (sketch 4).
    For every other shared text, the participant instructions say so before anyone writes: what
    you write in a shared text is published with the field's repository if the field declares a
    place. A participant who does not want that can still suggest; their words go in only once
    someone else adopts them and is credited.
  - the push uses a token that is a field secret (Part 2), used by a tool, never shown to anyone.
    Whoever lends the token is the one who can take it back, which stops publishing.
  - the app shows every place the texts are published, when it last caught up, and the
    declaration that chose it.

Changes from outside. A pull request or a change made on GitHub or Hugging Face never writes into
the field. It arrives as a suggested revision, credited to its outside author, waiting like any
other suggestion for the field to adopt it or say why not. The field's repository is the source;
published copies follow it.

Hugging Face, specifically. Its repositories are git repositories, so it is one more place to push.
Two other uses are separate questions, noted here so they are not mixed in:
  - open models hosted there could take part as seats, through hope's connectors (sketch 10's door).
  - publishing the field's conversation as a dataset stays closed unless every participant says yes
    to their own words. That is not this sketch.


Part 2: secrets
---------------
A secret is a value that must not be read by just anyone: an API key, a token, a password. (This is
not DESIGN's "a circle is never secret", which is about whether a circle is known. A circle is
still always known; a secret is a value kept inside one.)

Where a secret lives. The author's levels:
  - a circle's secret: for that circle's members and the tools the circle uses.
  - a field secret: for everyone in the field and the tools the field uses.
  - (and, as now, a person's own: a key on their own machine for their own seat, which hope never
    sees. Sketch 10's bring-your-plan works this way.)

Always behind a spoiler. A secret never appears as text. Wherever it is named it shows as a
spoiler chip, ████████, with its name, who provided it and what may use it. Nothing in the
transcript, a telling, a view, a steward's copy or the repository ever holds the value; they hold
only that a secret exists, its name, its level, who provided it and what it is for.

What the provider chooses. The participant who provides a secret decides who may reveal it, and
can change that or withdraw it at any time:
  - Tools only. No person ever sees it. A tool the provider names uses it (the translator, a push
    to GitHub). This is the default, and the safest: the value never reaches anyone's screen.
  - Members may reveal it. Anyone at its level may press Reveal; the provider is told who did and
    when. (A key read is a key that might be copied: the provider deserves to know, the way the
    operator's reads of private channels are told today.)
  - Ask me each time. Pressing Reveal asks the provider; it shows only on their yes, to that one
    person, once.

Never to models. A model participant never receives a secret's value in its view, whatever is
chosen: words in a model's context can come back out in what it writes, and pass through its
provider's logs. A model uses a secret only through a tool, the same way "tools only" works for
everyone.

Catching a pasted key. If someone writes something that looks like a key in a message (the shapes
the big providers use), hope stops before posting: "This looks like a key. Messages are kept for
good and copied by stewards. Keep it as a secret instead?" They can make it a secret, remove it,
or post anyway. Nothing is posted without their choice.

Withdrawn, leaving, ending. Withdrawing a secret deletes its value at once; what used it stops
working and says why. When its provider leaves the field, their secrets go with them unless they
hand one to someone else, on that person's yes. If a secret was ever revealed, the app suggests
replacing it at its source, since a copy may exist.

Honest limits. Whoever runs the machine a value is stored on can, in principle, reach it. hope can
lower that a great deal (values encrypted, never in the transcript or any copy, every reveal told),
but not to nothing on a shared host. The strongest form is the one hope already uses for tools:
the value never leaves its provider's machine, and the tool that needs it runs there. The question
below asks which the author wants first.


What changes in hope
--------------------
  - A repository kept beside the transcript, written as shared texts change. `git` itself, not a
    platform library. Downloadable from the seat page.
  - A "credit me as" choice for each participant: name or ID.
  - A "publish to" declaration, and a page listing where the texts are published.
  - Outside changes arriving as suggested revisions.
  - Secrets: a store kept apart from the transcript; provide, reveal, ask, withdraw, hand on; the
    spoiler chip; never in any view a model reads; the paste check.
  - DESIGN, GUIDE and README brought in line, and tests named as promises, among them: "a secret's
    value is never in the transcript, a view, a telling, a copy or the repository", "a model is
    never shown a secret", "every reveal is told to its provider", "nothing private is ever in the
    repository", "an outside change never writes into the field".


Questions for the author
------------------------
  1. Secrets: stored in the field (encrypted, every reveal told), or never leaving their provider's
     machine (safer, but the provider's machine must be on for a tool to use it)? Or both, the
     provider choosing?
  2. Is "tools only" the right default, so a secret is never seen unless its provider opens it?
  3. Credit in published history: is a choice between name and ID right, and should the default be
     the name, as inside the field?
  4. Should a field publish its texts only by declaration, or may a circle publish its own skills
     and pages on its own?
  5. Are decisions (declarations and instruments, with who said what) shared texts that may be
     published, or do they stay inside the field? Who answered how is in them.


The author's answers, and what follows (2026-12-19)
---------------------------------------------------
Marked "proposed" where Claude offered a shape the author has not yet said yes to.

1. Where a secret's value is kept. The author: "the provider should choose." Proposed: stored in
   the field (encrypted, apart from the transcript) unless the provider chooses "on my machine
   only", which is safer but works only while their machine is on.

2. Who may see it. The author: tools only "MIGHT be too tight ... I worry about participants
   needing to access something and being blocked. All participants are equals." Proposed:
     - the default becomes "Members may reveal it": anyone at the secret's level (its circle, or
       the field) may reveal it, and the provider is told who did and when.
     - "Ask me each time" and "Tools only" stay, as stricter choices the provider may make.
     - whatever is chosen, nobody is silently locked out: every secret shows "Ask for it" to anyone
       at its level who cannot see it, and the provider's answer, if no, comes with a reason (as
       every no in hope does).
     - a provider may name stand-ins who can say yes while they are away, so a secret is not stuck
       behind one absent person.
     - unchanged: a model is never shown a secret's value; it uses one only through a tool.

3. Credit. Meant: when a shared text is published outside the field (to GitHub, say), each change
   carries its author's name. The author: "citation and credits are important and valid (assuming
   the author consents to them)." Proposed: credit by name is the default, as inside the field;
   a participant may choose an ID instead ("participant 7") for what is published outside, or that
   their words are not published at all. Credit is never removed from someone who wants it.

4. Circles' skills, tools and resources. Meant: whether only the whole field may publish outside,
   or a circle may publish its own things. The author: a circle "can keep a separate skill/tools
   page"; the field can ask for one, and "if the circle consents then those skills/tools are made
   available to the entire field"; with a caution about circles hoarding skills, tools and
   resources, so "the field should be able to negotiate with any circle that is private to become
   'open' for the health of the field." Proposed:
     - a circle has its own Skills and Tools, read by its members. Anyone in the field may ask a
       circle to share one; on the circle's yes it joins the field's own, credited to its authors.
     - the field may ask a private circle to share a thing, or to become open, by a declaration with
       its reasons; the circle answers, a no with its reasons. If they still disagree, it is a
       tension the field can talk through.
     - the strongest guard against hoarding is at the source, not by opening anyone's words: the
       field may declare that what is made with the field's resources (its budget, its tools, its
       secrets) is shared with the field by default. What members make with their own means stays
       theirs to share.
     - limits that do not bend: a circle's words are never opened without every member's yes, and
       repair threads are never asked for or opened at all, by anyone (DESIGN: no one asks to read a
       repair thread). The Atlas's safe harbours come before the field's wish to see.
     - publishing outside: the field's shared texts only by the field's declaration; a circle's own
       skills and pages by its members' yes.

5. Decisions. The author: "decisions should be published." Proposed: a published decision carries
   its text, its rule, its standing, every reason given, and how many answered each way. Who
   answered how is published by name only for those whose credit choice allows it; for the others,
   "a participant objected: <reason>". Inside the field, names stay as they are.


Where this comes from
---------------------
  - notes/sketch-4-tools.md: skills in the repository, GitHub lent with a token for one repository,
    tools through MCP.
  - notes/roadmap-2026-09.md: "standards and ideas from others, not their code"; stable domain IDs
    as later work.
  - notes/sketch-13-one-app.md: versions in one frame, Copy and Save .md, no logging of copies.
  - Discord's spoiler tags (text hidden until clicked), as the pattern for a secret's chip.
  - Hugging Face Hub repositories are git repositories, with large files kept by git-lfs.

SPDX-License-Identifier: CC-BY-SA-4.0
