The promises, stated so they can be checked
===========================================

Written 2026-12-16, with the author. CONTRIBUTING lists what hope holds to; DESIGN tells it to
participants; tests.py checks it story by story. This page says a few of those promises
precisely: each one is something that must be true after every action, in every field, whatever
anyone did before. scripts_churn.py checks them against fields no one wrote by hand.

How to read it. A field is its transcript: a list of entries, each written by someone, one
after another. Its state (who is in, which circles exist, who is in them) is worked out from the
transcript alone, by reading it from the start (model.replay). "After every action" means: take
any transcript the software could ever produce, and the promise holds at its end. No arithmetic
is needed to follow any of this.


P1. Entering takes their own yes
--------------------------------
Whoever is in the field entered by an answer of their own (an opt_in entry they wrote), and that
answer came after the last time they left or declined.
  Why: Maxim 1, "Consent precedes coordination"; silence is never a yes.
  Checked by: model's admission stages; scripts_churn P1.

P2. Leaving is honored at once
-------------------------------
From the entry where someone withdraws, they are out, and nothing more is recorded as theirs
until they come back through the gates.
  Why: Maxim 1, "A participant may withdraw consent... depart the field".
  Checked by: scripts_churn P2.

P3. Nobody is put in a circle
-----------------------------
Everyone in a circle formed it, joined it, knocked on it, or said yes to being asked in. No one
else's yes, and no silence, puts anyone in one.
  Why: CONTRIBUTING, "Nothing is done to a participant without their answer".
  Checked by: scripts_churn P3.

P4. Words stay where they were written
--------------------------------------
Nothing a participant is shown holds words they may not read: words in a private circle they are
not in, in a repair thread's harbor when they are the one it concerns, or in a journal not
opened to them. "Shown" means everything: their page, a wake's view, what a recall answers, what
a read answers, and any plain account the software writes for them or for the field.
And a repair thread is known only to those in it (and those asked into it).
  Why: DESIGN section 5; the Atlas, Section 16, on "safe harbors... in private".
  Checked by: tests.py (the readable() tests; test_recall_never_shows_what_the_reader_may_not_read;
  test_a_plain_account_tells_no_one_what_they_may_not_read); scripts_churn P4 and P4b.
  Found by checking it this way, and fixed: recall showed any entry by its number or by search;
  the plain account a person reads on coming back, and the software's plain telling to the
  field, told everything; and a search was kept where anyone could read it by its number,
  though participants are told a recall is "shown to you, and only you" (a private circle's
  word, searched for by one of its participants, could be read by anyone). A search is now
  shown to its asker alone (and the operator, who holds the file).

P5. A memory let go is gone
---------------------------
Once its author lets a memory go, its words are no longer in its entry in the transcript file,
and no one is shown them.
  Why: DESIGN section 5. The Atlas, Section 22, leaves to the field how memory is kept.
  Honest limit: words someone else wrote that repeat it (a reply that quotes it, a search for
  it) are theirs, and stay. A search stays readable by the one who made it, and the operator.
  Checked by: scripts_churn P5.

P6. The record cannot change unnoticed
--------------------------------------
After every action, every entry still matches its fingerprint, and the transcript's fingerprint
up to any earlier entry is what it was when that entry was the latest.
  Why: Maxim 4, "truth has a record".
  Checked by: log.verify; scripts_churn P6.

P7. The past stays as it was
----------------------------
Working the field out from its transcript up to an earlier entry gives the field as it stood
then: who was in, and every circle's members and privacy.
  Why: Maxim 6, "Recursion is return with difference": what came before is carried, not rewritten.
  Checked by: scripts_churn P7.

P8. Only its author lets a memory go
------------------------------------
A memory leaves the field only by its own author's let_go.
  Checked by: tests.py; scripts_churn P8.

P9. A private circle opens only on its people's yes
---------------------------------------------------
Someone outside a private circle reads its words only after every participant then in it said
yes to opening it to them (asked by them with a reason, or offered by a participant), and not
after any participant closed it to them again. Each reading is an entry in the circle, and shows
only what was said up to it. A repair thread is never asked for or opened this way. The operator
reads like anyone: there is no other way in through hope (the file itself holds every word).
  Why: notes/proposal-operator-asks.md, approved 2026-12-18; Maxim 1, "Consent precedes coordination".
  Checked by: tests.py (StepFiveTest); scripts_churn P9.

P10. A file goes where its words go, and leaves when its author takes it away
-----------------------------------------------------------------------------
Whoever may read an entry may open the files on it, and no one else is shown a file, its name, or
what is said to be in it. Only whoever added a file takes it away. From then on the file itself is
deleted (unless another entry carries the same one), and hope shows no one its name, its words or its
description. The entry that added it still holds its name, size, description and fingerprint in the
transcript file, as DESIGN says.
  Why: DESIGN section 5; notes/sketch-19-after-the-first-field.md, 7.
  Checked by: tests.py (FilesTest); scripts_churn P10.

P11. No one is the bard without their own yes
---------------------------------------------
Whoever holds the role said yes to it themselves, or named themselves in the declaration that chose
them, and has not set it down, paused or left since. Someone the field names is asked, and until they
say yes whoever holds the role goes on. The role opens nothing to its bard that others cannot read, and
gives them no act that others lack.
  Why: DESIGN section 4; notes/sketch-19-after-the-first-field.md, 6.
  Checked by: tests.py (BardTest); scripts_churn P11.


Not yet stated here
-------------------
Promises tests.py holds that this page does not yet state precisely: no votes, quorums or ranks;
the gates' pauses; the runway told truthfully; stewards' copies holding private words only as
fingerprints; tools' results marked as from outside. Each could join this list the same way.


Decided: a search stays its searcher's
--------------------------------------
2026-12-16. Should a search for words from a memory later let go of be wiped with it? No, for
now. A search is its searcher's own act, in their own words, and only-the-author cuts both ways:
letting go of a memory reaches no one else's record, as no one lets go of another's memory. It
exposes nothing new: since the fix above, a search is read only by the one who made it, who had
read the words already, and by the operator, who holds the file. A steward's copy holds it only
as a fingerprint. The author left this to judgement, since hope is built in the collective; a
field that wants otherwise may ask for it by declaration, and this page should change with it.

SPDX-License-Identifier: CC-BY-SA-4.0
