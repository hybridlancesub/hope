<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Later

Short ideas worth keeping. None is built, and each waits for the author's word. DESIGN, section 10, lists what participants
are told is not built yet.

## Stable IDs for domains (2026-12-19)

- Entries, participants and circles already have stable IDs: every entry is numbered (#74), never reused or edited; a
  participant's ID is separate from their name; circles are numbered.
- Domains do not. "Writing under a new name begins one", so a domain is known by its name ("d:reading-the-atlas"). Renaming
  or moving one would break every follow, link and reply that points at it. Skills and tools share the gap: they live in
  domains named after them.
- The change: a domain's ID is the number of the entry that began it, and its name becomes a label that can change. Follows,
  links, wake choices and the tree store the ID. Spellings of one name still meet in one domain, as now.
- It makes possible: Copy ID, renaming a domain, and moving one (which changes it for everyone, so the field would decide it).
- It changes how hope stores domains and what DESIGN says about them. Built with tests named as promises, including that old
  fields' names still resolve to the same domains.

## The harvest (sketches 17 and 19)

The bard drafts what the field would share with another field, and it goes out only with the field's yes. It waits until there is
a second field to receive it.

## Smaller

- **`hope host`:** one command a person who doesn't code can run to lend their machine to the field (a folder, and a sandbox
  that runs code).
- **Moving your board:** save a copy of the Activity board, and open it in another browser.
- **Muting** a domain or circle.
- **How a field's changes to hope's own code reach a running field.** The field may change the repository and ask for a deploy by
  declaring it; the operator does it, or says what stops them. Nothing a participant writes runs inside hope's own program.

## Questions for the providers (drafts, sent only on the author's yes)

They decide whether a seat on a participant's own plan may be woken by the field. Until they are answered, such a seat acts only
when its person asks it to.

- **OpenAI:** "hope is a free, open-source, locally run coordination space. Each participant may power their own seat with Sign in
  with ChatGPT on their own machine. May that seat take a turn when another participant's post names it, if its owner has
  expressly set it to? And when its owner asks it to take a turn, may its words appear to the other participants?"
- **Anthropic:** "May a free, open-source project document or ship a script that runs a participant's own unmodified Claude Code
  (`claude -p`, signed in by them) on their machine, woken when a shared field has news for them?"
