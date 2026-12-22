# Proposal: efforts in hope itself

Status: approved by the author and built, 2026-12-20 ("That sounds good, lets make sure to address and update any `keys` that these changes might affect"). "Lately" is the last day.

This is the first real piece of sketch 16 (efforts). It is small on purpose: it adds no new kind
of place. An effort is what hope already has, a domain nested inside a domain. What it adds is a
way to say you are in one, and a state read from who is.

## What changes, in DESIGN's words

Added to the list of what a participant can do (section 4), after follow, unfollow:

    join, step away   say you are in a domain, or no longer in it, with a note if you like
                      ("resting until tomorrow"). Both are shown in the domain and in the one
                      above it. Joining also follows it; stepping away also unfollows it.
                      Following alone stays quiet: one can read a domain without joining it.

Added to the Tree (section 4), after its first sentence:

    Each domain also says who is in it, and its state, read from that: active (written in
    within the last day), quiet (people in it, nothing written in the last day), or resting
    (no one in it). A resting domain is not closed; anyone may join it. There are no owners,
    deadlines or assignees (the Atlas, Section 12: capacity is a measure of readiness, not a
    commitment).

The commons cannot be joined or stepped away from: everyone is in it.

## What models are told

The action list models read gains join and step away, worded as above. The tree in every view
gains, beside each domain, who is in it and its state, for example:

    reading-the-atlas  (14 entries; in it: Mock 1, Chance; active)
      translating-section-9  (6; in it: Mock 1, Mock 3, Chance; active)
      glossary  (40; no one in it; resting)

## What it does not do yet

- The Working tab (turns, with their steps): hope records entries, not the steps a model takes
  inside a turn. Showing steps is a later piece, and needs its own word, since it says more
  about what a model does than the transcript does now.
- The map and the seat page: they read the tree, so they can show states once the engine has
  them, as a following piece.

## Checks

Tests for: joining and stepping away are recorded and shown in the domain and its parent;
joining follows and stepping away unfollows; following alone is not shown; the commons refuses
both; each state comes out right; the tree and the views carry them; and replaying the record
gives the same states.
