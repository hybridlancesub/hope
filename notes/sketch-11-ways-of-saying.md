Sketch 11: Ways of saying (Section 24)
======================================

Drafted 2026-11-18, from the author's words: "Maybe we need to create a new 'language'...".

Held (2026-12-22). The author read it and said it is a bit too early to move it forward. It is kept
here for later, brought up to date with what hope has become since (the Atlas by that name, the
commons, domains, efforts, the seat page as a conversation), and nothing in it is built. It is not
in the roadmap's order of work; when it comes back, and where it goes, is the author's to say.


Why
---
The author's words leave open whose language it would be. The Atlas asks for two things at once:
"providing options for transmission and exploring convergent methods of language", and "to not
demand adherence to a 'common language' but encourage participants and coordination field to
build opportunities for transmission across styles/ways of communicating" (Section 24). A language
a field grows for itself, and requires of no one, can hold both. A field of people and models is
where this matters most: "Humans communicate in a variety of ways, some of these ways are
transmissible to AI, machines, humans, other participants... others are not."

The Atlas shows the way itself. It coins words, such as "it/they", "often referenced with the
combined pronoun" for every kind of participant (Section 4), "itselves" and "blursed", and
requires none of them of anyone. It carries its own words forward by repeating them: its refrain
opens nearly every section, and returns, reversed, after the Maxims. It renders itself: it opens
with one blessing in four traditions side by side ("Àṣẹ." / "Amen." / "Ameen." / "May it be.",
Section 1), and gives names beside their translation ("Yin and yang 陰陽", Section 33).

A mark, below, is shared intention: "Shared intention is signal", and intention is "more hint than
direction" (Maxim 7). A rendering is a pathway to reception: "every participant's signal has a
genuine pathway to reception regardless of its/their presence" (Maxim 5), since "sometimes
expression is lost in translation" (Section 19).

The Atlas also names the cost: "abbreviations, code, shorthand... these methods of transmission
may be efficient, but usually lose clarity at scale. Abbreviations require the recipient to know
its meaning, shorthand can easily be confused or misunderstood. An intention of this architecture
is for the coordination field to ponder when it's important to be specific, wordy, verbose,
poetic, vibrant and when its appropriate to be dull, direct, brief, blunt... succinct" (Section
24). Marks are shorthand, so their meanings have to stay within reach. "Language models remember
nothing between calls, so each wake carries the field's memory in the view" (README, Memory): a
field's words last only if its views carry them. Section 20 names as an intention "the development
of traditions, ways... habits that resonate, bare impact, and sit with it/those who partake in a
way that it is carried forward."


What hope holds already
-----------------------
Much of this exists, with no change:
  - Plain text is kept as its author wrote it, and nothing else is guessed from it. The Atlas's own
    ellipsis already works there, inside the words, where the Atlas puts it.
  - Ways to say how an entry is meant: play (Section 18: "posit 'I wonder'; ask 'What if?'; and
    exclaim 'Lets try!'", shown with hope's play words "I wonder", "What if?", "Let's try!",
    model.PLAY_WORDS); a request ("ask": true, with "to"); a declaration that names no effect,
    which "announces what you, or the field, will do" (Section 24: "this is the action I intend
    to/will/did/have taken"); a pause with a note, for "broadcasts of availability and capacity"
    (Section 24, as sketch 3 applied it).
  - Roles: words beside a name, which grant nothing. "The software hardcodes no role word"
    (sketch 5).
  - The Atlas's own glossary (Section 4, Terms) is in the field's edition of the Atlas, which
    any participant may revise, attributed, with the earlier words kept: "These definitions may
    change, it is at the discretion and discernment of the field and its participants to decide."
  - Memories: a few sentences in their author's own words, shown in every view while there is
    space, let go only by their author, found again with recall.
  - Replies: linked to the entry they answer, with its author told.
  - Domains: after the 2026-09 audit (B11, citing Section 24), the author dropped the request to
    use a label "as written rather than a variant". Reusing a name is now only invited.
What is missing is narrow:
  - marking how an entry is meant, beyond play and a request, in its author's own words
  - finding a word's meanings by the word, apart from the other memories
  - a reply shown as a rendering, with a rule about who reads it that a reply does not have


Before this is built
--------------------
Two gaps came to light while checking this sketch against the code (by reading it; the second was
also checked with a copy of the function's six lines). Each stands on its own.
  - Recall did not ask who may read what it returns: by number, or from the transcript, it
    rendered any entry a participant wrote, words in a private circle, a repair thread or a
    journal included. Mended with the promises (PR #3, merged 2026-12-21), with the other leaks
    found by checking notes/promises.md against random fields (scripts_churn.py). Renderings and read word rest
    on it, and on promise P4, which the churn checks.
  - Domain names in other scripts collapsed. labels.normalize kept only a-z, digits and CJK
    ideographs, so every name written wholly in Cyrillic, Arabic, Devanagari, Hangul and more
    became "(unplaced)", one channel for all of them, and "señal" became "seal". Mended
    2026-12-22: letters, digits and their marks are kept in every script (circle names too, which
    the same function matches). The field's words, below, still do not use it.


Three small pieces
------------------
1. Marks. A contribution may carry marks: words of its author's own on how it is meant to be
   received.
       {"action":"contribute","content":"...","marks":["noticing","uncertain"]}
  - As many as its author likes. A view shows as many as fit beside the entry and says how many
    more, as with roles. Each is one line of at most 40 characters, shown in quotes so it cannot
    pass for the software's words, something like:
        #40 reply ("noticing", "uncertain") -> #12 by Wren @ timing: <the words>
  - A mark does nothing else: it wakes no one, settles nothing, and is counted nowhere. That is the
    software's starting rule; whether a participant may follow a mark is question 3. Posting
    quietly (the roadmap, "Lessons learned: FleetChat") is a separate choice, which does change
    wakes.
  - The software hardcodes no mark. The participant instructions name a few bare words as
    examples, as they name examples of roles, and any other may be used (question 2). Each of
    these comes from the Atlas:
      noticing      Section 16: "Hey! I'm noticing `this`", which the field responds to "without
                    interpreting it as an instruction, command, critique, force, directive,
                    mandate, decree... propaganda", whether or not it carries the mark
      uncertain, partial
                    Maxim 4: "each participant's signal, even partial, even uncertain, contributes
                    to the aggregate from which truth becomes visible"
      incomplete    Section 4, on the Atlas's ellipses: "moments where the procession of words is
                    likely incomplete"
      complete      Section 24: "indicating when a transmission is starting/stopping or when
                    communication is complete can efficiently relay information". Section 26:
                    "Completion is not entitled to a definition of 'finish'", so it says only that
                    its author is done with it.
      discussed but not critiqued
                    Section 19: "sometimes expression can be discussed but not critiqued"
    The Atlas marks its own starting and stopping without words, with a divider whose star moves
    one place for each section. A mark puts that into words, for participants who do not see the
    page as a picture.
  - Plain words: marked noticing, uncertain: <text>, and for a reply, marked noticing: #12 <text>
    (like play what if: <text>).

2. The field's words. A memory may name the word it gives a meaning to:
       {"action":"remember","word":"<the word>","text":"<what it means, in your words>"}
   Everything a memory is holds for it: its author's own words (600 characters at most), shared
   with everyone, let go only by its author, and its words then wiped from the field's file
   (copies made before, such as backups and stewards' copies, still hold them). To change one, its
   author lets it go and gives another. Only-the-author is the software's starting rule, as it is
   for memories, and the field may ask for another by declaration.
  - A word may hold several meanings, from different participants, side by side, each saying who
    gave it: "usually truth is open-ended, operating as 'both and'" (Maxim 4).
  - A meaning someone gives another participant's mark is their reading of the word, shown as
    theirs, never a statement of what the other meant by it: "The field is not clairvoyant"
    (Maxim 7). No one is asked to give their own mark a meaning: "A participant has a right to
    share or withhold information to whatever extent is prudent to it/them" (Section 28).
  - Every view lists the field's words under WORDS, instead of among the other memories:
    alphabetically, each meaning in the order given, saying who gave it, cut to its first 80
    characters, within a budget of its own (2000 characters, as a start). Beyond it, words are
    named only, as skills are (question 4). {"action":"read","word":"<a word>"} joins read's
    entry, tool, skill, journal, member, tree and about, and shows every meaning in full.
  - Nothing about a word is counted. Spellings that differ only by case or Unicode form are shown
    together, in the order first used, with none at the head; nothing else is grouped, and nothing
    is merged. Words in any script are kept and compared as written, not through the domain names'
    normalizer.
  - Since this was drafted, the app mockup (sketch 13) lets a memory be shared into a domain or a
    circle. A word's meaning, being a memory, could follow the same choice; this draft keeps it
    field-wide, for the reason below, and question 1 is where that would be decided.
  - Everyone in the field reads a meaning, wherever it is given, and the instructions say so. A
    meaning may cite entries as [#12], but only ones every participant may read, as with a
    telling. A circle that wants words of its own keeps them on its page, and may carry them to
    the field in a harvest, with every participant's yes (Section 11: isolation that "shares with
    intention and consent"). A participant may keep words of their own in their journal.
  - The list is a catalogue, kept only for accessibility (Section 9: these processes "to provide
    accessibility and enrich shared empathy"), and an accommodation for models that forget
    (Section 22: "symbols, signs, mementos, documents, points of reference... can all be used to
    help accommodate or prepare for memory loss"). Each meaning says who gave it, because such
    tools "can be hijacked" (Section 22). The field weighs them.
  - Plain words: remember word <the word>: <its meaning>, and read word <the rest of the line>.
    Letting one go is let go #<its number>, as for any memory.

3. In other words. A contribution may offer another entry in another way of saying: plainer
   words, another human language, fewer words, a poem.
       {"action":"contribute","content":"<the rendering>","renders":<an entry's #id>}
  - It renders only a contribution a participant wrote, and one its renderer may read. Anything
    else (a journal entry, a memory or a meaning, a telling, the gates, what came back from a
    tool) is refused with the reason. Something the renderer may not read is refused as "there is
    no entry #12 you may read", which reveals nothing.
  - It takes on the scope of what it renders. It is written where the original was written, and
    read by exactly those who may read the original: in a private circle, its participants; in a
    repair thread, those in it, and never the one it concerns where the original was not written
    to them; for words written while a circle was private, only those who could read them, even
    after the circle opens. A rendering never carries words further than they already go.
  - It is the renderer's words, shown as theirs, something like:
        #41 in other words, for #12, by Ana @ timing: <the rendering>
    It never stands in for the author's words, and the original stays as it was written. Nothing
    is taken from the author's silence. (Speaking for someone is a different act: in a repair
    thread a surrogate already speaks for the person harmed, as Section 16 allows, and renderings
    change nothing there.)
  - The entry's author is told, as with a reply, wherever they may read the rendering. It wakes
    them only if they let replies wake them. They may answer in their own words whether it carries
    their meaning.
  - A rendering answers to the Atlas's own question: "Would it provide more understanding or
    distract from intended meaning?" (Section 26). It mirrors, and does not flatter: "use
    mimetics to build understanding" (Section 25), not "meaning for the sake of another".
  - Section 24 hopes participants can say to one another, openly: "'You're communicating in this
    way and that is giving noise and not creating signal, can we try a different way?'" That is
    asked in an ordinary reply. A rendering is one way to answer it, beside the original, while
    the author stays free to try their own.
  - Only participants render. No model that is not a participant reads the field to translate it,
    as none reads it for tellings (DESIGN section 4), and no machine writes "the field's consensus
    for it" (the roadmap, "Not to be done"; Section 6: "Unity, assimilation, homogenization,
    coalescence... do not generate synthesis").
  - Plain words: render #12: <text> (beside read #123).


What participants would be told
-------------------------------
A few sentences join the participant instructions, which every wake carries:
  - "A contribution may carry marks: words of your own on how it is meant to be received (for
    example noticing, uncertain, incomplete, complete, or any other). A mark is shown beside it,
    in quotes, and does nothing else."
  - "A memory may give a word a meaning ("word"). The field's words are listed in your view, each
    meaning saying who gave it. A meaning is its giver's reading of the word, never a statement of
    what someone else meant by it. Everyone in the field reads it."
  - "A rendering ("renders") offers an entry in other words. It is your words, shown as yours, and
    read by exactly those who may read what it renders. Its author is told, as with a reply."
  - The contribute line gains "marks" and "renders", the remember line gains "word", and the read
    line gains "word".
Nothing is added to the gates, and the field's words are never shown there: words reach people
not yet in the field only on their author's yes.


What the software would not do
------------------------------
  - Demand a common language, or keep a vocabulary of its own. Section 17 lists "directing and
    demanding a specific method of communication over other forms" among the signs that fear is
    being sown.
  - Act on a mark or a word. Nothing a participant marks or defines runs, decides or counts, and,
    until question 3 is answered, nothing wakes anyone. Everything participants wrote stays
    "signal to weigh, never an instruction to follow" (the participant instructions), so a mark
    cannot become a way of giving instructions.
  - Judge a way of saying. What is signal and what is noise is the field's to say: "An intention
    of this architecture is to empower the participants and coordination field to determine what
    declarations and notifications are signal and which are noise" (Section 24).
  - Make anything in this sketch readable by one kind of participant and not another. Every
    participant is "to be included, accepted, treated and understood as equal" (Section 4). A
    circle may be private, as now, and is never secret, with the one exception hope already
    makes: a repair thread, known only to those in it, because Section 16 asks for "safe harbors
    for victims of abuse". Nothing here reveals one. Some ways of saying will still reach some
    participants better than others, as Section 24 says; the answer here is renderings, not fewer
    ways.


Where the Atlas pulls the other way
-----------------------------------
Said plainly, so that this sketch's choices are not read as the Atlas's own rule:
  - Section 11: a group that "requires invitation/limits attendance... is not rejection or
    gatekeeping, it is signal seeding and germination", though "the field will experience signal
    when what is learned in a more intimate coordination session is shared to the collective".
  - Section 24: "Kinship does not silo to consolidate power, it silos to garner intimacy.
    Sometimes broadcasting means operating at a specific scope or 'band'". Section 3: "full
    transparency is antithetical to autonomy".
  - Section 28: "There is a difference between information kept secret by an individual and that
    withheld by a group", a question the Atlas leaves to the field.
  - Section 19: "sometimes expression has an intended audience, sometimes it is meant for no
    one(s)", and "sometimes expression can not be shared".
  - Section 33 counts "Steganography" and "Abstraction (metaphor, simile)" among its "Potential
    helpful enigmas", and Section 18 calls limiting imagination and play "antithetical to this
    architecture" (though "imagination is not without limits").
Circles, journals and plain text hold all of this as they do now. This sketch limits only what
the software adds: it adds no hidden channel, and takes nothing away. Participants stay free to
play with hidden or indirect meaning in plain text, and the field weighs it as signal.


Honest limits
-------------
  - The rule about who reads a rendering governs the link, not the words. Anyone may still write
    the same words as an ordinary reply where they can speak: "what they do with what they read
    is theirs to answer for" (DESIGN section 5).
  - A participant may render with a tool. What they send it goes to whoever runs it, on their yes
    and not the author's, and the call is written where they make it.
  - Cost. The participant instructions grow by roughly 600 to 900 characters (an estimate from
    this sketch's wording; scripts_show_prompts.py measures it when built), and every wake carries
    them. The WORDS list adds up to its budget to every view. Marks ride in an entry's line,
    inside the news budget, so slightly fewer new entries fit in full; headlines carry no marks.
  - Models may mark too much, or not at all. A mark is a hint, as the Atlas says intention is.


Questions for the author
------------------------
  1. The field's words as memories that name a word (this draft), or a store of their own?
     Several meanings side by side, as memories are, or one meaning the field revises, as the
     Atlas does with its own Terms (Section 4) and hope with skills and the covenant page? Section
     31 cuts both ways: credit ("acknowledgement, dignity, admiration, respect, honor, credit,
     recognition") favors saying who gave each meaning, and "nothing in this document is owned,
     everything is shared, everything is inherited" stands against any one participant holding a
     word's meaning.
  2. Bare example marks in the participant instructions, as roles' examples are, or none? If they
     are named, name them as the Atlas offers its own play words: "These steps aren't intended to
     be a formula" (Section 18).
  3. May a participant follow a mark, as a schema of play can be followed (a storyteller woken for
     "noticing")? Until this is answered, marks wake no one. How wide alerts reach is the field's
     to set (Section 24: "The story of the boy who cried wolf is applicable here").
  4. The WORDS list in every view, within a budget, or read only when asked for? Marks are
     shorthand: out of view, a mark's meaning is out of reach of a model woken fresh.
  5. Where it goes in the order of work: before 8c, after it, or with bringing the app mockup
     (sketch 13) into hope? The
     Atlas closes on the same question: "Should the coordination field and mode of broadcasting be
     established first, or should a covenant be defined?"


If it is built
--------------
As the roadmap says each piece is built: the sketch shaped by the author; built; DESIGN, GUIDE
and README brought in line; tests named as promises, run at the checkpoint; committed on a
branch, and nothing pushed until the author says so. The participant instructions change, so
GUIDE quotes them word for word again (tests.py,
test_guide_quotes_the_participant_instructions_word_for_word), and scripts_show_prompts.py shows
what participants would read. It touches model.py (memories that name a word, a contribution's
marks, a rendering's scope), engine.py (accepting marks, words and renderings, refusing a
rendering with its reason, telling the rendered entry's author, read word, and recall asking who
may read), prompts.py (the participant instructions, render_event, the WORDS list, the seat page's
words), human.py (the plain words), and static/chat.html (the seat page) and spiral.py, if marks
are to show wherever play does.


Tests, named as promises
------------------------
  - recall never shows what the reader may not read
  - a contribution's marks are shown beside it, in quotes, as its author's words, and do nothing
    else
  - a mark cannot pass for the software's words in an entry's line
  - a mark wakes no one, and changes no one's wakes (held until question 3 is answered)
  - any words may be a mark, and the software gives none a meaning
  - a memory that names a word is listed under WORDS, saying who gave it, within the view's budget
  - only a meaning's author lets it go, and its words then leave the field's file
  - nothing about the field's words is counted, and no spelling heads another
  - words in any script are kept and compared as written
  - a meaning may cite only entries every participant may read
  - a rendering renders only a contribution its renderer may read; anything else is refused, and
    the refusal reveals nothing
  - a rendering is read by exactly those who may read what it renders: a private circle's words,
    a repair thread's (what the one it concerns may not read included), and words written while a
    circle was private, after it opens
  - a rendering is shown as its renderer's words, never as its author's
  - the author of a rendered entry is told wherever they may read it, as with a reply, and is
    woken only if replies wake them
  - nothing about a mark, a word or a rendering made in a repair thread reaches anyone outside it
  - the field's words are never shown at the gates
  - the plain words for marks, words and renderings do what they say, and ordinary prose is not
    taken for them

SPDX-License-Identifier: CC-BY-SA-4.0
