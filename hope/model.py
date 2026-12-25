# SPDX-License-Identifier: AGPL-3.0-or-later
"""Field state, derived purely by replaying the transcript.

Nothing here talks to a provider or writes anything. What the field is at any moment is what
its transcript adds up to.

What is deliberately NOT here: votes, quorums, majorities, halts, restores, or any other
procedure for deciding things together. Earlier versions carried five such procedures that no
participant had consented to. How the field decides anything is the field's to work out, and the
place it can write that down is the covenant page. The one thing held like a procedure is
friction (a notice, yeses besides an author's, objections that hold), and the field sets it; the
defaults are the author's, and loose.

What IS here, and why:
  - the consent gates (invitation, briefing, entry) and withdrawal;
  - the covenant page: one shared text any participant may revise, every revision attributed;
  - the invitation: held like the covenant page; anyone in the field may revise it, and whoever said yes keeps the version they read;
  - memories: a few sentences any participant may add for the field to carry forward, shared with
    everyone, which only their author may let go of (Atlas Sec. 22);
  - rest: a participant may step out for some rounds and come back;
  - return: a participant who withdrew, or someone who declined, may be asked back. They go through
    the gates again (a former participant, the entry question); nothing puts anyone back in the field
    without their own yes;
  - two clocks: the models' clock (how soon a round follows the last, how long a model has to
    answer) and the people's clock (how soon a person is asked again, how long they have to
    answer). The participants who keep time by a clock set it, within the limits below;
  - declarations (sketch 8): announcements before agency is
    actualized. A participant says what the field will do, why, how and when; everyone sees it; after
    its notice the software carries out what it can itself (pausing the field's wakes, resuming,
    closing, bringing instruments into practice or putting them down, pinning a section of the
    briefing, changing the field's rhythm or its friction). What the software cannot reach is
    asked of the operator, as a bridge, who helps or says what stops them; they approve nothing.
    Loose by default: the field sets its own friction (a longer notice, yeses, objections that
    hold), and the software holds to it;
  - friction: a notice, a number of yeses besides the author's, and whether a standing objection
    holds something back, for declarations, for each kind of act, and for the briefing's pinned
    sections. The field changes it by declaring it;
  - the field's heartbeat: a rhythm on which every model not pausing is woken, with nothing
    expected, which the field sets by declaring it;
  - stewards (sketch 9): participants the field declares, on their own yes, who
    keep a copy of what every participant can read on machines of their own (the rest only as
    fingerprints), and how far each copy has caught up. A move asks a steward to host the field;
    on their yes its wakes pause here while private things may go with it (each with the yes of
    those it belongs to); it closes here once the steward's machine has taken it all on, and is
    carried on there, where everyone is asked again;
  - which participant runs the software: the operator enters through the same gates;
  - offers: a participant putting resources (funds, or a way to raise them) before the operator
    and everyone. The software never moves money;
  - rounds, and the budget's runway, so the field is told before its funding runs out;
  - tellings: short accounts of each stretch, for the people who follow at a slower pace. They
    are written by a narrator the operator chose, and the entry question says which kind;
  - tools (sketch 4): what anyone attached, who runs each and where what is sent
    goes, the flags participants put on them, and every use. A use is two entries: the call, in the
    channel where it was made, and what came back, in the domain "tools / <tool>" (inside a
    private circle, both stay in the circle). What came back is from outside the field;
  - skills: instructions the field writes for itself, in the open SKILL.md form, every revision
    attributed;
  - journals, roles, play, participants' tellings, and the field's own edition of the briefing
    (sketch 5);
  - repair threads (circles known only to those in them, opened by the person harmed, who alone
    says where the repair stands), announcements, and invitations by participants, with their
    lineage (sketch 6);
  - the field's own instruments (sketch 7): written in the field's words,
    brought into practice by a declaration (or by a question under an instrument for adopting), and
    questions raised under them, which gather answers, hold a pause, and settle by the
    instrument's own rule, carried out by the software: unless it says otherwise, after its pause,
    unless an objection stands. What a question does (bring another instrument into practice, put
    one down, separate a participant from a circle, or what a declaration could do) happens then.
"""
from __future__ import annotations

import math
import re
from urllib.parse import urlparse

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from . import labels

# admission stages -----------------------------------------------------------
# INVITED --accept_invitation--> ACCEPTED --briefed--> BRIEFED --received--> RECEIVED --opt_in--> IN
# The briefing is delivered in one call (acknowledged, not answered) and the entry question is
# asked in a later, separate call, so a pause sits between reading and deciding.
# decline is possible at any gate and leads to OUT.
INVITED, ACCEPTED, BRIEFED, RECEIVED, IN, OUT = "INVITED", "ACCEPTED", "BRIEFED", "RECEIVED", "IN", "OUT"

UNREACHABLE_AFTER = 3        # consecutive connector failures before a seat is skipped: a dead endpoint, not a rule about anyone
COVENANT_LIMIT = 6000        # characters; the page rides in every member's view, so its length is everyone's cost
INVITATION_LIMIT = 6000      # characters; the invitation rides in every invitee's view at the gate
MEMORY_LIMIT = 600           # characters per memory: a few sentences
REST_LIMIT = 50              # rounds; a longer rest is taken as this many
STATEMENT_LIMIT = 1200       # characters for a declaration or an offer
DECISIONS = ("pause", "close", "other")   # what earlier versions' declarations told the operator the field had decided
# Declarations (sketch 8). What a declaration can carry that the software
# carries out itself; "ask" is anything else, asked of the operator as a bridge.
EFFECTS = ("pause", "resume", "close", "bring", "put_down", "pin", "unpin", "rhythm", "quiet_beat", "friction", "ask",
           "steward", "unsteward", "move",   # stewards (sketch 9)
           "invite",                         # inviting a model on the field's budget (sketch 19, 4)
           "bard")                           # who tells the field's story next (sketch 19, 6)
BARD = labels.normalize("bard")              # the domain where who is next is talked over: there once someone has taken the role up
BARDS = 3                                    # how many may share it
OPERATIONS = labels.normalize("operations")    # the path (labels fold plurals) of the domain, there from the start, where the field and its operator overlap: inviting, funding, running
STEWARD_RECORD = 3600.0      # seconds: how often a steward's catching up is written in the transcript, at most
NOTICE = 180.0               # seconds a declaration is announced before it takes effect (the author, 2026-09-28: 3 minutes)
HEARTBEAT = 900.0            # seconds: the field's rhythm unless it sets another (the author: every 15 minutes)
BEAT_SHARE = 0.01            # with a budget, the heart slows while one beat would cost more than this share of what is left
RHYTHM_MIN = 60.0            # seconds: the heart beats at most once a minute, whatever the field sets (a beat wakes every model)
# The quiet beat (sketch 19, 1): when nothing has been said for a while the heart beats then, without waiting
# for its rhythm, so a field moves without anyone prompting it. If nothing comes of it, it waits longer each time.
QUIET_SHARE = 3              # the quiet length is this part of the rhythm (5 of 15 minutes) until the field sets another
QUIET_DOUBLES = 2            # and doubles at most this many times: 5, 10, then every 20 minutes
WAKE_AGAIN = 300.0           # seconds: how soon after a beat anyone may wake the field
EVERYONE = 1_000_000         # a friction's "yes" that asks for every other member's
FRICTION_DEFAULTS = {
    "declare": {"notice": NOTICE, "yes": 0, "hold": False},     # loose by default (the author)
    "pinned": {"notice": 3600.0, "yes": 1, "hold": True},       # a pinned section: 1 hour, 1 other yes, and an objection holds it
    # a move: the Maxims' friction, and a day to settle after one (the author, 2026-09-28)
    "move": {"notice": 3600.0, "yes": 1, "hold": True, "settle": 86400.0},
    # inviting a model spends what everyone shares: one beat of the heart, so everyone has woken once, and an objection holds it
    "invite": {"notice": HEARTBEAT, "yes": 0, "hold": True},
    "bard": {"notice": 3600.0, "yes": 0, "hold": True},         # long enough to say no, or that someone else would like to
}
GONE_AFTER = 3 * 86400.0     # seconds a field's machine may be silent before a steward may carry it on (the author: 3 days)
FRICTION_FOR = ("declare", "pinned") + EFFECTS   # every declaration, the pinned sections, or declarations that carry one act

# The two clocks, in seconds. "between": from the end of one round (or one person's turn) to the
# start of the next. "window": how long an answer is waited for. Members set their own clock
# within these limits, which every view states; the limits exist so that no single setting can
# stop a clock for longer than the field could put right (a clock only changes on someone's turn).
CLOCKS = ("models", "people")


# Channels: domains and circles (sketch 3). A domain is about what; a circle is
# about who. Every domain has a channel, open to every member and never private. Every circle has
# one channel, open by default; a private circle's words are read only by its members, but the
# circle is never secret, and its reasons are always open to inspection.
QUIET_HOURS = 70             # a circle with no new words this long tells its members, once, that it may be time to disperse
PRIVACY_EVERY = 3 * 86400    # seconds: how often a private circle is asked to say again why it stays private
EDIT_WAIT = 3600.0           # seconds an edit to a circle's name or purpose waits before it takes effect (sketch 19)
EDIT_WAITS = (600.0, 7 * 86400.0)   # what a circle may set that wait to
BREATH = 86400               # seconds: a model with nothing new is still woken this often, unless it chooses otherwise
FLOOR = 10                   # seconds: no model is woken more often than this, so models cannot loop at machine speed
WAKE_ACTIONS = 3             # the actions one wake may carry, each in the channel it names
WAKE_DEFAULTS = {"addressed": True, "replies": True, "written": True, "breath": float(BREATH), "untold": False,
                 "heartbeat": True}
ROLE_LENGTH = 80             # characters in one role; a member may take on as many as they like
# Play (Atlas Section 18, and the author's schemas of play). The list is a start; any other may be named.
PLAY_WORDS = {"wonder": "I wonder", "what-if": "What if?", "try": "Let's try!", "play": "play"}
PLAY_SCHEMAS = ("transporting", "enclosing", "trajectory", "positioning", "transformation", "rotation",
                "enveloping", "orientation", "connecting", "playing pretend")
FIRM_DEFAULT = ("Maxims",)   # the briefing's pinned sections, which change only past their friction ("pinned")
# What powers a seat (sketch 10), said to everyone beside its name. The software
# says it for the seats it runs (the operator's providers); a seat a participant powers says it itself, when
# it accepts its invitation and again whenever it changes. Who powers it ("by") only ever comes from the
# invitation: no seat can say that someone else is lending it their plan or their key.
POWER_ROUTES = ("operator", "local", "own-key", "own-plan", "free-tier")
POWER_ACTS = ("woken", "turned")   # woken: the field wakes it; turned: it acts only when its own person asks
POWER_PROVIDER_LIMIT = 80          # characters in a provider's label


def powered_problem(d: Any, said_by_seat: bool = True) -> Optional[str]:
    """Why a statement of what powers a seat cannot be kept, or None if it can. A seat speaking for
    itself cannot say it runs on the operator's account: only the software, which pays, says that."""
    if not isinstance(d, dict):
        return "say what powers the seat as an object: route, provider, trains, acts"
    if d.get("route") not in POWER_ROUTES:
        return f"route is one of {', '.join(POWER_ROUTES)}"
    if said_by_seat and d["route"] == "operator":
        return "only the software says a seat runs on the operator's account; a seat a participant powers is own-key, own-plan, free-tier or local"
    if not isinstance(d.get("provider", ""), str) or len(d.get("provider") or "") > POWER_PROVIDER_LIMIT:
        return f"provider is a label of at most {POWER_PROVIDER_LIMIT} characters"
    if said_by_seat and _OWNER_WORDS.search(d.get("provider") or ""):
        return "who powers a seat is said only by its invitation; name the provider, not whose it is"
    if d.get("trains") is not None and not isinstance(d.get("trains"), bool):
        return "trains is true, false, or null (not known)"
    if d.get("acts") not in POWER_ACTS:
        return "acts is woken (the field wakes it) or turned (it acts only when its own person asks)"
    if d["route"] == "own-plan" and d["acts"] != "turned":
        return "a seat on its person's plan acts only when they ask: acts is turned"
    return None


# Words in a provider's label that would say whose it is ("Ana's ChatGPT", "lent by Ana"): only the invitation says that.
_OWNER_WORDS = re.compile(r"['’`]s\b|\b(lent|lend|lends|lending|by|from)\b", re.IGNORECASE)


def clean_powered(d: Any, said_by_seat: bool = True) -> Optional[Dict[str, Any]]:
    """A statement of what powers a seat, kept to its four fields (never "by"), or None if it cannot be kept."""
    if powered_problem(d, said_by_seat):
        return None
    return {"route": d["route"], "provider": _line(d.get("provider"))[:POWER_PROVIDER_LIMIT],
            "trains": d.get("trains"), "acts": d["acts"]}


def acts_as_model(p) -> bool:
    """Whether a presence says a model powers it (woken or turned), or is an agent a participant brought
    ("by", which only an invitation to bring one's own agent sets): then it is a model, not a person, for
    the field's tempo, whether or not it has said yet what powers it. The floor holds for its posts, and
    its words are not people's words."""
    return bool(p is not None and isinstance(p.powered, dict)
                and (p.powered.get("acts") in POWER_ACTS or p.powered.get("by")))


CONNECTED_FOR = 180.0    # seconds: a seat link used this recently has a page or a program of its holder's on it


def connected(p, links: Optional[Dict[str, float]], now: float) -> Optional[bool]:
    """Whether a page or a program is on this participant's seat link now: True or False, or None when there is
    nothing to say (no seat link, or they chose not to show it). `links` is when each link was last used
    (rendezvous.polled). It says that the link is in use, never that anyone looked, was woken or was silent."""
    if p is None or p.state != IN or p.hides_connection or not links or p.id not in links:
        return None
    return now - links[p.id] < CONNECTED_FOR


def place_of(p: Dict[str, Any], domain: Optional[str] = None) -> Dict[str, Any]:
    """Where a message stands: its domain or circle, and what it answers."""
    p = p if domain is None else {**p, "domain": domain}
    return {k: p[k] for k in ("domain", "circle", "harbor", "target") if p.get(k) not in (None, "")}


def _line(s) -> str:
    """A name on one line. A self-description is the participant's own, but it cannot carry a line
    break that would let it pass for the software's own words in anyone's view."""
    return " ".join(str(s or "").split())


def decided(decision: str) -> str:
    """How an earlier version's declaration reads after "the field has decided"."""
    return {"pause": "to pause", "close": "to close"}.get(decision, "something it asks the operator to carry out")


LONGEST = 10 * 365 * 86400.0        # ten years: the longest a length of time said here is taken to be


def ahead(seconds: Any) -> float:
    """A length of time as it may be counted from now: never less than none, never past LONGEST, and none at all when
    it is no number. A date further off than a computer can write would leave the page unreadable for everyone."""
    try:
        s = float(seconds or 0.0)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return min(max(s, 0.0), LONGEST) if s == s else 0.0


def duration(seconds: float) -> str:
    """A length of time in plain words: seconds, minutes or hours."""
    s = float(seconds)
    if s < 120:
        n, unit = s, "second"
    elif s < 3600:
        n, unit = s / 60, "minute"
    elif s < 3 * 86400:
        n, unit = s / 3600, "hour"
    else:
        n, unit = s / 86400, "day"
    n = round(n, 1)
    return f"{n:g} {unit}{'' if n == 1 else 's'}"


def friction_words(f: Dict[str, Any]) -> str:
    """A friction in plain words: its notice, the yeses it needs, and whether an objection holds."""
    bits = [f"a notice of {duration(f['notice'])}" if f.get("notice") else "no notice"]
    y = int(f.get("yes") or 0)
    if y >= EVERYONE:
        bits.append("every other participant's yes")
    elif y:
        bits.append(f"{y} yes{'es' if y != 1 else ''} besides its author's")
    bits.append("an objection holds it until its author withdraws it" if f.get("hold") else "an objection is heard, and holds nothing")
    if f.get("settle"):
        bits.append(f"and none takes effect within {duration(f['settle'])} of the field's last move")
    return "; ".join(bits)


def friction_target(key: str) -> str:
    """What a friction is for, in words."""
    return {"declare": "every declaration", "pinned": "the briefing's pinned sections"}.get(
        key, f"declarations that {({'pause': 'pause the field', 'resume': 'resume it', 'close': 'close it', 'bring': 'bring an instrument into practice', 'put_down': 'put an instrument down', 'pin': 'pin a section', 'unpin': 'unpin a section', 'rhythm': 'change its rhythm', 'quiet_beat': 'change its quiet beat', 'friction': 'change friction', 'ask': 'ask the operator for help', 'steward': 'name stewards', 'unsteward': 'end a stewardship', 'move': 'move the field', 'invite': 'invite a model', 'bard': 'choose the bard'}).get(key, key)}")


def effects_words(fx: Dict[str, Any], names: Optional[Dict[str, str]] = None, versions: Optional[Dict[int, Any]] = None) -> str:
    """What a declaration (or a question under an instrument for deciding) does, in words. Empty
    when it carries nothing the software does: an announcement of what its author will do."""
    versions = versions or {}
    out = []
    if "pause" in fx:
        out.append(f"pause the field's wakes for {duration(fx['pause'])}" if fx["pause"] else
                   "pause the field's wakes until it resumes")
    if fx.get("resume"):
        out.append("resume the field's wakes")
    for vid in fx.get("bring") or []:
        v = versions.get(vid)
        out.append(f"bring the instrument {_line(v['name']) if v else ''} (#{vid}) into practice".replace("  ", " "))
    for key in fx.get("put_down") or []:
        out.append(f"put down the instrument {key}")
    if fx.get("pin"):
        out.append(f"pin the briefing's section{'s' if len(fx['pin']) > 1 else ''} {', '.join(_line(t) for t in fx['pin'])}")
    if fx.get("unpin"):
        out.append(f"unpin {', '.join(_line(t) for t in fx['unpin'])}")
    if "rhythm" in fx:
        out.append(f"set the field's heartbeat to every {duration(fx['rhythm'])}" if fx["rhythm"] else
                   "stop the field's heartbeat")
    if "quiet_beat" in fx:
        out.append(f"set the field's quiet beat to {duration(fx['quiet_beat'])} without words" if fx["quiet_beat"] else
                   "stop the field's quiet beat")
    for f in fx.get("friction") or []:
        new = ", ".join(x for x in (
            (f"a notice of {duration(f['notice'])}" if f.get("notice") else "no notice") if "notice" in f else "",
            ("every other participant's yes" if int(f["yes"]) >= EVERYONE else f"{int(f['yes'])} yes{'es' if int(f['yes']) != 1 else ''}")
            if "yes" in f else "",
            ("objections hold" if f["hold"] else "objections hold nothing") if "hold" in f else "",
            f"a settling period of {duration(f['settle'])}" if f.get("settle") else "") if x)
        out.append(f"set the friction for {friction_target(f['for'])} to {new}")
    who = lambda ids: ", ".join(_line((names or {}).get(x, x)) for x in ids)
    if fx.get("steward"):
        out.append(f"ask {who(fx['steward'])} to keep a copy of the field's record, as steward"
                   f"{'s' if len(fx['steward']) > 1 else ''}")
    if fx.get("unsteward"):
        out.append(f"end the stewardship of {who(fx['unsteward'])}")
    if fx.get("close"):
        out.append("close the field")
    if fx.get("move"):
        out.append(f"ask {who([fx['move']])}, its steward, to host the field at their machine (it moves only on their yes)")
    if fx.get("invite"):
        inv = fx["invite"]
        out.append(f"invite {_line(inv.get('model') or '')} from {_line(inv.get('label') or inv.get('provider') or '')} "
                   f"({a_turn(inv.get('per_turn') or 0.0)})")
    if fx.get("bard"):
        out.append(f"make {who(fx['bard'])} the field's bard{'s' if len(fx['bard']) > 1 else ''}, on their own yes")
    if fx.get("ask"):
        out.append(f"ask the operator's help: {_line(fx['ask'])[:300].rstrip('.')}")
    return "; ".join(out)


def price_words(usd: float) -> str:
    """A price, in dollars, to two figures that mean something: $0.0006, $0.012, $1.20, or free."""
    usd = float(usd or 0.0)
    if usd <= 0:
        return "free"
    places = max(2, 1 - math.floor(math.log10(usd)))
    s = f"{usd:.{places}f}"
    whole, _, part = s.partition(".")
    return f"${whole}.{part.rstrip('0').ljust(2, '0')}"


def a_turn(usd: float) -> str:
    return f"about {price_words(usd)} a turn" if usd and usd > 0 else "free"


# "affirm" and "challenge" are how earlier versions replied; they are kept so those transcripts still
# read. A reply is now a contribution with a `target`, and says in its own words what it means.
CONTRIBUTION_KINDS = ("contribute", "affirm", "challenge")
VISIBLE_KINDS = CONTRIBUTION_KINDS + ("remember", "let_go", "covenant", "invitation_revised", "rest", "declare", "offer",
                                      "note", "move", "withdraw", "rejected", "recall", "clock", "relabel",
                                      "unparsed")   # a turn's reply outside the format is shown as written; a gate's is not
SKILL_DEBUT_KINDS = ("skill_settled", "skill_debut", "tool_draft")


def draft_fields(text: str) -> Dict[str, str]:
    """The plain lines of a TOOL.md draft: "kind:", "reads:", "sends to:", "keeps:", "needs:", "code:"."""
    out: Dict[str, str] = {}
    for line in (text or "").splitlines():
        m = re.match(r"\s*(?:[-*]\s*)?(kind|reads|sends to|keeps|needs|code|what it does)\s*:\s*(.*)$", line, re.I)
        if m and m.group(1).lower() not in out:
            out[m.group(1).lower()] = m.group(2).strip()
    return out
CHANNEL_KINDS = ("follow", "unfollow", "wake_pref", "pause", "domain_covenant", "domain_join", "domain_away", "circle_form", "circle_join",
                 "circle_leave", "circle_ask", "circle_knock", "circle_answer", "circle_question", "circle_reply",
                 "circle_privacy", "circle_covenant", "circle_quiet", "harvest",
                 "circle_read_ask", "circle_read_open", "circle_read_close", "circle_read", "journal_ask",
                 "circle_edit", "circle_edit_answer", "circle_edit_withdrawn")
VISIBLE_KINDS = VISIBLE_KINDS + tuple(k for k in CHANNEL_KINDS if k not in ("follow", "unfollow", "wake_pref"))
# Tools (sketch 4). A use is two entries in the channels, like contributions: the call,
# where it was made, and what came back, in "tools / <tool>". What came back is words from outside the field.
TOOL_ENTRY_KINDS = ("tool_call", "tool_result")
TOOL_KINDS = ("tool_attach", "tool_remove", "tool_flag", "tool_unflag", "skill")
# Step 4 (sketch 5). A journal's entries are read by its author and whoever it opens to.
JOURNAL_KINDS = ("journal", "journal_access", "journal_edit", "journal_erase")
STEP4_KINDS = ("declaration_withdrawn", "roles", "status", "hails_from", "play_tag", "play_untag", "briefing_revision", "telling",
               "repair_status", "repair_widen", "response", "revision_withdrawn", "bard")
REPAIR_STATUSES = ("open", "partly resolved", "resolved", "stepping back")
INSTRUMENT_PURPOSES = ("decide", "adopt", "separate")
INSTRUMENT_KINDS = ("instrument", "iquestion", "iresponse", "iquestion_withdrawn", "iquestion_due")
STEWARD_KINDS = ("steward_answer", "steward_step_down", "host_answer", "travel")
RESPONSES = ("yes", "stand aside", "object")
INVITE_PAUSE = 3600.0        # seconds between the briefing and the entry question, for an invitee who names none
VISIBLE_KINDS = VISIBLE_KINDS + TOOL_ENTRY_KINDS + TOOL_KINDS + JOURNAL_KINDS + STEP4_KINDS + INSTRUMENT_KINDS + STEWARD_KINDS
VISIBLE_KINDS = VISIBLE_KINDS + ("powered",)   # a seat saying again what powers it (sketch 10)
VISIBLE_KINDS = VISIBLE_KINDS + SKILL_DEBUT_KINDS   # a debut settled, or opened again (sketch 18)
VISIBLE_KINDS = VISIBLE_KINDS + ("wake_field", "wakes_ask")   # waking the field, and asking for wakes (sketch 19)
FILE_KINDS = ("file_remove", "file_about")     # a file taken away, or described again, by whoever added it (hope/files.py)
VISIBLE_KINDS = VISIBLE_KINDS + FILE_KINDS
OWN_WORDS_KINDS = ("post_edited", "post_removed", "domain_renamed", "domain_purpose", "domain_removed")   # one's own message changed or deleted; a domain's name
VISIBLE_KINDS = VISIBLE_KINDS + OWN_WORDS_KINDS
# What sets the quiet beat back: something said or done that others could take up. Not a pause, a status, a
# reading, a tool's answer, one's own journal, or waking the field itself.
WORD_KINDS = frozenset(VISIBLE_KINDS) - frozenset(JOURNAL_KINDS + TOOL_ENTRY_KINDS + OWN_WORDS_KINDS + (
    "rest", "note", "rejected", "recall", "clock", "unparsed", "pause", "roles", "status", "hails_from", "powered",
    "circle_read", "wake_field", "wakes_ask"))
TURN_KINDS = VISIBLE_KINDS                   # what earlier versions counted as a turn; a wake is counted now
ACTED_KINDS = tuple(k for k in VISIBLE_KINDS + CHANNEL_KINDS if k not in ("pause", "wake_pref", "rest", "note"))


@dataclass
class Presence:
    id: str
    name: str
    hails_from: str          # provider / origin
    people: str              # model / version / instance lineage
    state: str = INVITED
    domain: Optional[str] = None
    failures: int = 0        # consecutive connector failures
    unreachable: bool = False
    joined_at: Optional[int] = None
    left_at: Optional[int] = None
    left_reason: Optional[str] = None
    ask_again: Optional[str] = None          # their own terms for being asked again (at a decline, or on withdrawing)
    returning: bool = False                  # asked back after leaving; cleared when they answer
    came_back_from: Optional[dict] = None    # how they left last time: at, reason, ask_again, joined, note
    accepted_invitation: Optional[int] = None   # the version of the invitation they said yes to (its event)
    seat: Optional[str] = None               # what the connector reported (kept for uniqueness; never shown as lineage once self-described)
    self_described: bool = False
    questions: list = field(default_factory=list)   # [(question, answer|None)] at the invitation gate
    price_per_m: float = 0.0                 # USD per million prompt tokens, as disclosed at invitation
    turn_allowance: int = 0                  # 0 = unlimited; disclosed at invitation
    turns: int = 0                           # turns taken since entry
    exhausted: bool = False                  # allowance spent: still a member, no longer asked
    rest_until: int = 0                      # resting through this round number; not asked until it has passed
    last_turn_at: Optional[int] = None       # event id of this member's most recent turn
    last_turn_round: int = 0                 # the round that turn fell in (or entry), so a returning person hears how far the rounds ran
    follows: List[str] = field(default_factory=list)      # channel keys it chose: "d:<path>" (a whole branch) or "c:<circle id>"
    written_in: List[str] = field(default_factory=list)   # channel keys it has written in
    wake: Dict[str, Any] = field(default_factory=lambda: dict(WAKE_DEFAULTS))   # its own choices of what may wake it
    pause: Optional[Dict[str, Any]] = None   # its pause, if it has taken one: until a time, being addressed, or news
    last_seen: int = 0                       # the last entry it was shown: at a wake, or on a person's page
    last_wake_ts: float = 0.0                # when it was last woken (the floor counts from here)
    joined_ts: float = 0.0                   # when it entered (a breath counts from here until its first wake)
    last_cut: Optional[Dict[str, Any]] = None  # a wake whose steps stopped short (the runway), so it is told next time
    roles: List[str] = field(default_factory=list)   # words it took on to describe itself (observer, bard...); grant nothing
    status: Optional[str] = None             # "away", or "words" (status_words): shown beside its name; decides nothing
    status_words: str = ""
    hides_connection: bool = False           # it chose not to show whether its seat link is in use
    invited_by: Optional[str] = None         # the member who invited it, if one did: lineage, never rank
    invite: Optional[Dict[str, Any]] = None  # how it was invited by a member: kind, note, and what reaches it again
    received_ts: float = 0.0                 # when it acknowledged the briefing
    pause_wanted: Optional[float] = None     # the pause it chose before the entry question (invitees of members), if any
    # What powers it (sketch 10): route, provider, trains, acts, and "by", the participant who powers
    # it (from the invitation alone). None: not said. Shown beside its name in every view.
    powered: Optional[Dict[str, Any]] = None
    powered_said: bool = False               # it said so itself (a seat a participant powers), not the software
    powered_at: Optional[int] = None         # the event that last said what powers it


@dataclass
class RoomState:
    presences: Dict[str, Presence] = field(default_factory=dict)
    invitation: Optional[str] = None
    invitation_event: Optional[int] = None
    invitation_history: List[Dict[str, Any]] = field(default_factory=list)   # every version: id, by, note
    faq: Optional[str] = None                # the inviter's standing answers, shown with the invitation
    faq_event: Optional[int] = None          # which version: a changed FAQ is recorded again
    documentation: Optional[str] = None      # architecture docs shown at gate 2
    briefing: Optional[str] = None
    briefing_event: Optional[int] = None
    briefing_source: Optional[str] = None    # where the briefing lives outside the field (a URL), for attribution
    briefing_title: Optional[str] = None     # the document's name, said to models ("the Atlas of Coordination" when none was recorded)
    briefing_page: Optional[str] = None      # an optional short guide to the briefing (a page, or the Atlas in layers)
    prior: List[Dict[str, Any]] = field(default_factory=list)   # entries shared from closed fields, consented ones only; reachable by recall
    contributions: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    entry_round: Dict[int, int] = field(default_factory=dict)   # contribution id -> the round it was written in
    relabeled: Dict[int, str] = field(default_factory=dict)     # contribution id -> the label its author moved it to
    post_versions: Dict[int, List[Dict[str, Any]]] = field(default_factory=dict)   # an edited message -> its words each time, the first first: {"id", "ts", "text"}
    domain_alias: Dict[str, str] = field(default_factory=dict)  # a domain's path, as a newer name spells it -> its own path, which stays
    domain_purposes: Dict[str, Dict[str, Any]] = field(default_factory=dict)   # what a domain is for, by path, in its participants' words
    domain_renames: List[Dict[str, Any]] = field(default_factory=list)   # {"id", "by", "ts", "path", "was", "name", "note"}, oldest first
    covenant: str = ""                       # the covenant page as it stands
    covenant_by: Optional[str] = None        # who last wrote it ("operator" for a seed)
    covenant_at: Optional[int] = None        # the event that wrote it
    covenant_history: List[Dict[str, Any]] = field(default_factory=list)   # every revision: id, by, chars, note
    memories: Dict[int, Dict[str, Any]] = field(default_factory=dict)      # held memories by event id
    round: int = 0                           # the current round number
    round_at: int = 0                        # the event that began it
    clocks: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {c: {} for c in CLOCKS})  # members' settings only
    budget: Optional[float] = None           # USD the operator has said this field may spend, if they said
    budget_at: Optional[int] = None          # the event that set it: a spend alert before it has been answered
    runway: Optional[Dict[str, Any]] = None  # the latest runway notice, if the budget is running low
    files_total: Optional[int] = None        # bytes of files the operator's disk keeps for the field (hope/files.py)
    declarations: Dict[int, Dict[str, Any]] = field(default_factory=dict)  # by event id: what, when, answers, status
    bridges: Dict[int, Dict[str, Any]] = field(default_factory=dict)       # what the field asked the operator's help with
    friction: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {k: dict(v) for k, v in FRICTION_DEFAULTS.items()})
    # Inviting models (sketch 19, 4): what the operator said the field may invite by its own declaration, and each invitation declared
    invite_limits: Optional[Dict[str, Any]] = None                        # {"providers", "per_turn" (USD), "id", "ts"}; None: not said yet
    invite_limits_said: List[Dict[str, Any]] = field(default_factory=list)   # every time they said it, shown in #operations
    model_invites: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    field_pause: Optional[Dict[str, Any]] = None   # the field's own pause, from a declaration: until a time, or until it resumes
    rhythm: float = HEARTBEAT                # the field's heartbeat, in seconds; 0: none. The field sets it by declaring it
    rhythm_at: Optional[int] = None          # the declaration (or question) that set it, if one did
    beat_ts: float = 0.0                     # when the field's heart last beat (from the first entry into the field)
    beat_at: Optional[int] = None            # the event of the last beat
    beat: Dict[str, Any] = field(default_factory=dict)   # the last beat: who woke the field, if someone did, or how long it had been quiet
    quiet: Optional[float] = None            # the quiet length the field set, in seconds (0: no quiet beat); None: a share of its rhythm
    quiet_beats: int = 0                     # beats since the last words everyone can read: nothing came of them yet
    words_ts: float = 0.0                    # when something everyone can read was last said or done by a participant
    any_wake_ts: float = 0.0                 # when any model was last woken
    wakes: Optional[Dict[str, Any]] = None   # whether the software is waking models, as it last said: on, since, until, why it stopped
    wakes_asks: Dict[str, Dict[str, Any]] = field(default_factory=dict)   # who asked for wakes since they stopped
    stewards: Dict[str, Dict[str, Any]] = field(default_factory=dict)     # members keeping a copy: since when, how far caught up
    steward_asks: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # members the field asked, not yet answered
    moved: Optional[Dict[str, Any]] = None   # the field moved to a steward's machine: when, to whom, by which declaration
    carried: List[Dict[str, Any]] = field(default_factory=list)            # where this transcript was carried on from
    host_ask: Optional[Dict[str, Any]] = None  # a move declared: the steward asked to host the field, not yet answered
    moving: Optional[Dict[str, Any]] = None  # the steward said yes: wakes pause here until their machine has it all
    travel: Dict[str, Any] = field(default_factory=lambda: {"circles": {}, "mine": []})  # who said yes to what going with it
    operator_presence: Optional[str] = None  # the participant who runs the software (through the same gates as everyone)
    offers: Dict[int, Dict[str, Any]] = field(default_factory=dict)        # by event id: text, status
    closed_at: Optional[int] = None          # the event that closed the field, by its own declaration
    narrator: Optional[Dict[str, Any]] = None  # who writes tellings: kind ("model" | "mechanical"), model, every
    # The bard (sketch 19, 6): who holds the role; since when; when a stretch was theirs to tell; when and why the
    # role last became available; who would like to be next; and whom the field named that has not said yes
    bard: Dict[str, Any] = field(default_factory=lambda: {"who": [], "at": 0, "due": None, "free_at": None, "free_why": "",
                                                          "would": {}, "next": None, "log": []})
    witness_published: Optional[Dict[str, Any]] = None  # where the operator publishes fingerprints, if anywhere
    tellings: List[Dict[str, Any]] = field(default_factory=list)       # every telling: id, since, upto, story, ...
    external_inputs: List[Dict[str, Any]] = field(default_factory=list)
    cost_alerts: List[Dict[str, Any]] = field(default_factory=list)
    operator_notes: List[Dict[str, Any]] = field(default_factory=list)
    recent: List[Dict[str, Any]] = field(default_factory=list)   # last N participant-visible events
    last_event: int = 0
    circles: Dict[int, Dict[str, Any]] = field(default_factory=dict)      # by the event that formed it
    circle_edits: Dict[int, Dict[str, Any]] = field(default_factory=dict)  # changes to a circle's name, purpose or wait, by event
    awaiting: Dict[int, Dict[str, Any]] = field(default_factory=dict)     # what waits for every yes it needs: admissions, harvests, privacy
    scoped: Dict[int, Dict[str, Any]] = field(default_factory=dict)       # entries written inside a private circle: who may read them
    domain_pages: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # a domain's own covenant page, by path
    domain_names: Dict[str, str] = field(default_factory=lambda: {OPERATIONS: "operations"})            # path -> how it was first written
    domain_in: Dict[str, List[str]] = field(default_factory=dict)         # path -> who said they are in it (join, step away)
    now_ts: float = 0.0                      # when the latest entry was written
    tools: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # tool servers by name: who attached, who runs, flags
    skills: Dict[str, Dict[str, Any]] = field(default_factory=dict)       # the field's skills by name, every revision attributed
    tool_drafts: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # TOOL.md drafts by name, built in #tools / <name> (sketch 18)
    energy: List[Dict[str, Any]] = field(default_factory=list)   # each wake: when, who, what it cost, the places it acted in (the map)
    tensions: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # by entry: what pulls against what, who sees it too, who says not, when eased
    help_asks: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # "could use help", by entry: its place, offers, and when met
    came_of: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)   # what came of an effort, by channel key ("d:<path>")
    journals: Dict[str, Dict[str, Any]] = field(default_factory=dict)     # presence id -> its entries, and whom it is open to
    play_tags: Dict[int, Dict[str, Any]] = field(default_factory=dict)    # by event: a play schema on a domain or circle
    briefing_original: Optional[str] = None  # the briefing as the operator gave it; the field's edition is `briefing`
    firm: List[str] = field(default_factory=list)                         # titles of its pinned sections (for the Atlas: Maxims)
    briefing_history: List[Dict[str, Any]] = field(default_factory=list)  # every revision members made to the edition
    briefing_waiting: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # revisions to pinned sections, past or in their friction
    instruments: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # the field's instruments, by name: in practice or not
    instrument_versions: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # every version written, by event
    iquestions: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # questions raised under instruments, by event

    # -- derived views -------------------------------------------------------
    def members(self) -> List[Presence]:
        return [p for p in self.presences.values() if p.state == IN]

    def reachable_members(self) -> List[Presence]:
        """Participants who can still be asked at all: not unreachable, allowance not spent."""
        return [p for p in self.members() if not p.unreachable and not p.exhausted]

    def resting(self, p: Presence, round_n: Optional[int] = None) -> bool:
        """Resting through round `rest_until`. A participant who never rested (rest_until 0) is not
        resting, including before the first round, when the round number is also 0."""
        return p.rest_until > 0 and p.rest_until >= (self.round if round_n is None else round_n)

    def waiting_on_operator(self) -> List[Dict[str, Any]]:
        """What the field asked the operator's help with that is not done yet, and offers of resources
        they have not answered, oldest first. Nothing here waits for anyone's approval."""
        out = [b for b in self.bridges.values() if b["status"] == "asked"]
        out += [o for o in self.offers.values() if o["status"] == "waiting"]
        return sorted(out, key=lambda x: x["id"])

    def _want_invite(self, source: Dict[str, Any], ts: float, ready: bool) -> None:
        """A declaration (or a question under an instrument) invites a model: from now, whoever funds the field can
        see whether it asks for more than they said the field may spend by itself."""
        inv = self.model_invites.get(source["id"])
        if inv is None:
            fx = source["effects"]["invite"]
            inv = self.model_invites[source["id"]] = {
                "id": source["id"], "kind": "invite", "by": source["by"], "ts": ts, "status": "announced", "model": fx.get("model") or "",
                "name": _line(fx.get("name") or fx.get("model") or ""), "provider": fx.get("provider") or "",
                "label": _line(fx.get("label") or fx.get("provider") or ""), "per_turn": float(fx.get("per_turn") or 0.0),
                "text": source.get("text") or "", "note": fx.get("note") or "",     # a question's words stay where it was asked
                "funded": None, "notes": [], "short": "", "why": "", "invited": None}
        if ready and inv["status"] == "announced":
            inv["status"] = "ready"

    def invite_needs(self, inv: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """What an invitation of a model still needs of whoever funds the field: {"kind": "budget" or "word",
        "why"}, or None when it is inside what they said the field may invite by itself, or they said they can."""
        if inv["per_turn"] > 0 and not self.budget:
            return {"kind": "budget", "why": "a model that costs money needs a budget, which holds back its closing wake; none is set"}
        if inv["short"]:
            return {"kind": "budget", "why": inv["short"]}
        if inv["funded"] or inv["by"] == self.operator_presence:       # their own declaration is their word
            return None
        lim = self.invite_limits
        if not lim:
            return {"kind": "word", "why": "nothing is said yet of what the field may invite by itself"}
        if inv["provider"] not in lim["providers"]:
            return {"kind": "word", "why": f"{inv['label']} is not among the providers the field may invite from by itself"}
        if inv["per_turn"] > lim["per_turn"]:
            most = f"{price_words(lim['per_turn'])} a turn" if lim["per_turn"] > 0 else "models that are free"
            return {"kind": "word", "why": f"that is above what the field may invite by itself, {most}"}
        return None

    def invites_waiting(self) -> List[Dict[str, Any]]:
        """The invitations of models that wait on whoever funds the field, oldest first."""
        return [{**i, "needs": n} for i in sorted(self.model_invites.values(), key=lambda i: i["id"])
                if i["status"] in ("announced", "ready") for n in [self.invite_needs(i)] if n]

    def paused_now(self, now: float) -> Optional[Dict[str, Any]]:
        """The field's own pause, if it holds at `now`."""
        fp = self.field_pause
        if fp and not (fp.get("until_ts") and now >= fp["until_ts"]):
            return fp
        return None

    def friction_of(self, fx: Dict[str, Any]) -> Dict[str, Any]:
        """The friction a declaration carrying `fx` meets: the heaviest of the field's friction for
        every declaration and for each act it carries."""
        fs = [self.friction.get("declare") or FRICTION_DEFAULTS["declare"]] + [self.friction[k] for k in fx if k in self.friction]
        out = {"notice": max(float(f.get("notice") or 0) for f in fs), "yes": max(int(f.get("yes") or 0) for f in fs),
               "hold": any(bool(f.get("hold")) for f in fs)}
        settle = max(float(f.get("settle") or 0) for f in fs)
        if settle:
            out["settle"] = settle
        return out

    def last_move_ts(self) -> float:
        """When the field last moved (was carried on here), or 0."""
        return max([float(c.get("ts") or 0) for c in self.carried] + [0.0])

    def travel_ready(self) -> Dict[str, Any]:
        """What may go with the field to the steward hosting it: private circles every one of whose
        participants said yes (a repair thread is such a circle), and the participants who said yes
        for their own journal, follows and wake choices."""
        circles = set()
        for cid, yes in (self.travel.get("circles") or {}).items():
            c = self.circles.get(cid)
            if c and c["members"] and set(c["members"]) <= set(yes):
                circles.add(cid)
        return {"circles": circles, "mine": set(self.travel.get("mine") or [])}

    def _end_move(self) -> None:
        """A move that will not happen now: the steward said no, stepped down, or left."""
        if self.field_pause and self.field_pause.get("moving"):
            self.field_pause = None
        self.host_ask, self.moving = None, None
        self.travel = {"circles": {}, "mine": []}

    def standing(self, item: Dict[str, Any], among=None) -> Dict[str, Any]:
        """Where an announcement (a declaration, a revision to a pinned section, a question under an
        instrument) stands against its friction: the yeses of participants other than its author, how many
        it needs (never more than there are), and the objections standing, while their authors are
        participants. `met` is whether it may take effect, once its time has come."""
        members = {m.id for m in self.members()}
        pool = (members if among is None else set(among) & members) - {item["by"]}
        answers = {x: r for x, r in (item.get("answers") or {}).items() if x in pool}
        yes = sorted(x for x, r in answers.items() if r["answer"] == "yes")
        objecting = sorted(x for x, r in answers.items() if r["answer"] == "object")
        f = item.get("friction") or {}
        need = min(int(f.get("yes") or 0), len(pool))
        held = bool(f.get("hold")) and bool(objecting)
        return {"yes": yes, "need": need, "objections": objecting, "held": held, "met": len(yes) >= need and not held}

    def _carry_out(self, fx: Dict[str, Any], eid: int, ts: float, source: Dict[str, Any]) -> None:
        """What a declaration (or a question under an instrument for deciding) carries, done by the
        software once it takes effect. What the software cannot reach becomes a request for the
        operator's help."""
        if "pause" in fx:
            secs = float(fx["pause"] or 0)
            self.field_pause = {"at": eid, "from": source["id"], "ts": ts, "until_ts": ts + secs if secs else None}
        if fx.get("resume"):
            self.field_pause = None
        for vid in fx.get("bring") or []:
            if vid in self.instrument_versions:
                self._bring_into_practice(vid, eid)
        for key in fx.get("put_down") or []:
            self._put_down(key, eid)
        for t in fx.get("pin") or []:
            if t.lower() not in [x.lower() for x in self.firm]:
                self.firm.append(t)
        gone = {t.lower() for t in fx.get("unpin") or []}
        self.firm = [x for x in self.firm if x.lower() not in gone]
        if "rhythm" in fx:
            self.rhythm, self.rhythm_at = max(0.0, float(fx["rhythm"] or 0)), eid
        if "quiet_beat" in fx:
            self.quiet = max(0.0, float(fx["quiet_beat"] or 0))
        for f in fx.get("friction") or []:
            cur = dict(self.friction.get(f["for"]) or {"notice": 0.0, "yes": 0, "hold": False})
            cur.update({k: f[k] for k in ("notice", "yes", "hold", "settle") if k in f})
            self.friction[f["for"]] = cur
        if fx.get("invite"):
            self._want_invite(source, ts, ready=True)     # the software seats it, once it needs nothing more (Room._settle_invites)
        if fx.get("bard"):
            self._bard_named(list(fx["bard"]), eid, ts, source)
        if fx.get("ask"):
            self.bridges[source["id"]] = {"id": source["id"], "kind": "bridge", "by": source["by"], "text": fx["ask"],
                                          "status": "asked", "notes": [], "at": eid, "answered_at": None}
        for pid in fx.get("steward") or []:
            m = self.presences.get(pid)
            if m and m.state == IN and pid not in self.stewards:
                if pid == source.get("by"):         # naming yourself is your yes
                    self.stewards[pid] = {"since": eid, "upto": 0, "synced_ts": 0.0, "synced_at": None}
                else:
                    self.steward_asks[pid] = {"at": eid, "from": source["id"], "ts": ts}
        for pid in fx.get("unsteward") or []:
            self.stewards.pop(pid, None)
            self.steward_asks.pop(pid, None)
            if (self.host_ask or {}).get("to") == pid or (self.moving or {}).get("to") == pid:
                self._end_move()
        if fx.get("close"):
            self.closed_at = eid
        if fx.get("move") and fx["move"] in self.stewards and not self.host_ask and not self.moving:
            # nothing moves without the steward's yes: they are asked to host it
            self.host_ask = {"to": fx["move"], "from": source["id"], "at": eid, "ts": ts}

    def in_practice(self) -> List[Dict[str, Any]]:
        return [i for i in self.instruments.values() if i["status"] == "in practice"]

    def _bring_into_practice(self, vid: int, eid: int) -> None:
        v = self.instrument_versions.get(vid)
        if not v:
            return
        i = self.instruments[v["key"]]
        i.update({"status": "in practice", "current": vid, "in_practice_at": eid, "purpose": v["purpose"],
                  "text": v["text"], "scope": v["scope"], "pause": v["pause"], "name": v["name"],
                  "friction": dict(v["friction"])})

    def _put_down(self, key: str, eid: int) -> None:
        i = self.instruments.get(labels.normalize(key)) or self.instruments.get(key)
        if i and i["status"] == "in practice":
            i["status"], i["put_down_at"] = "put down", eid

    def _separate(self, q: Dict[str, Any], eid: int) -> None:
        """Carry out a separation the field asked for: from a circle, or from the field."""
        who = self.presences.get(q.get("subject"))
        if not who:
            return
        c = self.circles.get(q["circle"]) if q.get("circle") is not None else None
        if c is None:
            return                                # for now, no one is separated from the whole field (the author, 2026-09-28)
        if c is not None:
            if who.id in c["members"]:
                c["members"].remove(who.id)
                for span in c["spans"].get(who.id, []):
                    if span[1] is None:
                        span[1] = eid
            c.setdefault("separated", {})[who.id] = q["id"]
        elif who.state != OUT:
            who.state, who.left_at = OUT, eid
            who.left_reason = f"separated by the field, under its instrument {q.get('instrument_name')} (#{q['id']})"
            who.ask_again, who.returning = None, False

    def domains(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for eid, ev in self.contributions.items():
            d = self.relabeled.get(eid) or ev["payload"].get("domain") or "(unplaced)"
            slot = out.setdefault(d, {"contributions": 0, "present": [], "last": 0})
            slot["contributions"] += 1
            slot["last"] = max(slot["last"], eid)          # when it was last used, so topics can be listed by that
        for p in self.members():
            if p.domain:
                out.setdefault(p.domain, {"contributions": 0, "present": [], "last": 0})["present"].append(p.id)
        return out

    # -- channels: domains and circles ------------------------------------------------
    def _help_from(self, eid: int, a: str, ts: float, ev: Dict[str, Any]) -> None:
        """Could use help, and what came of an effort (the map, sketch 14): ordinary words, marked. An ask is
        said in #commons for the whole field, naming where help is wanted ("help_ask": a channel key); an
        offer or its being met is said in the ask's thread."""
        p = ev["payload"]
        if p.get("help_ask"):
            self.help_asks[eid] = {"id": eid, "by": a, "ts": ts, "text": p.get("content") or "",
                                   "place": p["help_ask"], "offers": [], "met": None}
        h = self.help_asks.get(p.get("help_offer") or p.get("help_met") or -1)
        if h and h["met"] is None:
            if p.get("help_offer") and a not in [o["by"] for o in h["offers"]]:
                h["offers"].append({"id": eid, "by": a, "ts": ts})
            elif p.get("help_met"):
                h["met"] = {"id": eid, "by": a, "ts": ts, "note": p.get("content") or ""}
        if p.get("came_of_it"):
            self.came_of.setdefault(self.channel_key(ev), []).append({"id": eid, "by": a, "ts": ts, "text": p.get("content") or ""})

    def _tension_from(self, eid: int, a: str, ts: float, ev: Dict[str, Any]) -> None:
        """A tension someone senses between two things the field holds: ordinary words in #commons, marked
        ("tension": what pulls against what); or one between its author and another participant ("tension_with"),
        said there or in a private circle. Seeing it too, saying it is not one, and its having eased are said in
        its thread. Nothing here decides anything: it is there to be talked through."""
        p = ev["payload"]
        if p.get("tension"):
            self.tensions[eid] = {"id": eid, "by": a, "ts": ts, "between": list(p["tension"]), "seen": [], "not": [], "eased": None,
                                  "with": p.get("tension_with"), "about": p.get("tension_about"), "circle": p.get("circle")}
        for mark in ("seen", "not", "eased"):
            t = self.tensions.get(p.get("tension_" + mark) or -1)
            if t is None:
                continue
            said = {"id": eid, "by": a, "ts": ts}
            if mark == "eased":
                t["eased"] = said
                continue
            for other in ("seen", "not"):                     # one's latest word on it stands
                t[other] = [x for x in t[other] if x["by"] != a]
            t[mark].append(said)

    def tension_standing(self, t: Dict[str, Any]) -> str:
        """suggested (one participant senses it), marked (someone else sees it too), talking (it is being talked
        through in its thread), or eased."""
        if t["eased"]:
            return "eased"
        marks = {x["id"] for x in t["seen"] + t["not"]} | {t["id"]}
        if any(ev["payload"].get("target") in marks and eid not in marks for eid, ev in self.contributions.items()):
            return "talking"
        return "marked" if t["seen"] else "suggested"

    def may_ease(self, t: Dict[str, Any], pid: str) -> bool:
        """Whoever raised a tension says when it has eased; once they have left, anyone who saw it too may, or the
        participant it is with."""
        by = self.presences.get(t["by"])
        return pid == t["by"] or bool((by is None or by.state != IN) and pid in [x["by"] for x in t["seen"]] + [t["with"]])

    def tension_for(self, t: Dict[str, Any], pid: Optional[str]) -> bool:
        """Whether someone may read a tension: anyone, or, when it was raised in a private circle, those who read it."""
        ev = self.contributions.get(t["id"])
        return ev is not None and self.readable(ev, pid)

    def in_place(self, pid: str, key: str) -> bool:
        """Whether someone is in a place: a circle's participant; for a domain, in it, or has written there.
        Everyone in the field is in #commons."""
        if key.startswith("c:"):
            c = self.circles.get(int(key[2:]) if key[2:].isdigit() else -1)
            return bool(c and pid in c["members"] and c["dispersed_at"] is None)
        pth = key[2:]
        if not pth or pid in self.domain_in.get(pth, []):
            return True
        pr = self.presences.get(pid)
        return bool(pr and key in pr.written_in)

    def label_of(self, ev: Dict[str, Any]) -> str:
        """The domain an entry is listed under: where its author moved it, or where it was written."""
        return self.relabeled.get(ev["id"]) or ev["payload"].get("domain") or ""

    def channel_key(self, ev: Dict[str, Any]) -> str:
        """The channel an entry was written in: "c:<circle id>", or "d:<domain path>" ("d:" is the root)."""
        cid = ev["payload"].get("circle")
        if cid is not None:
            return f"c:{cid}"
        return "d:" + self.path(self.label_of(ev))

    def path(self, label: str) -> str:
        """The domain a label names: by its name now, or by any name it had (a domain keeps its path when it is renamed)."""
        if not self.domain_alias:
            return labels.path(label)
        pth = ""
        for seg in labels.segments(label):
            q = (pth + "/" if pth else "") + labels.normalize(seg)
            pth = self.domain_alias.get(q, q)
        return pth

    def named(self, label: str) -> str:
        """A label as its domain is called now."""
        pth = self.path(label) if self.domain_alias else ""
        return self.domain_display(pth) if pth in self.domain_names else label

    def _rewrite_label(self, pth: str) -> None:
        """After a rename, whatever was written in a domain, or in one inside it, is listed under its name now."""
        for eid, ev in list(self.contributions.items()):
            if ev["payload"].get("circle") is None:
                q = self.path(self.label_of(ev))
                if q and labels.under(q, pth):
                    self.relabeled.pop(eid, None)
                    self.contributions[eid] = {**ev, "payload": {**ev["payload"], "domain": self.domain_display(q)}}
        for pr in self.presences.values():
            if pr.domain:
                pr.domain = self.named(pr.domain)

    def fixed_domain(self, pth: str) -> str:
        """Why a domain's name is not anyone's to change, or "": the field's own, and the ones named for a skill or a tool."""
        if pth in ("", OPERATIONS, BARD):
            return "the field begins with it"
        if pth.split("/")[0] in (labels.normalize("skills"), labels.normalize("tools")):
            return "it is named for the skills or tools built there"
        return ""

    def writers(self) -> Dict[str, set]:
        """Whose words are in each domain, or in one inside it."""
        out: Dict[str, set] = {}
        for ev in self.contributions.values():
            if ev["payload"].get("circle") is None and not ev["payload"].get("erased"):
                for q in labels.parents(self.path(self.label_of(ev))):
                    out.setdefault(q, set()).add(ev["actor"])
        for q, page in self.domain_pages.items():
            for up in labels.parents(q):
                out.setdefault(up, set()).add(page["by"])
        return out

    def _unsay(self, entry: int) -> None:
        """A message its author deleted: gone, or, where someone replied to it, an empty place that keeps their replies'."""
        src = self.contributions.get(entry)
        if src is None:
            return
        p = src["payload"]
        self.post_versions.pop(entry, None)
        self.help_asks.pop(entry, None)
        self.tensions.pop(entry, None)
        for t in self.tensions.values():
            t["seen"], t["not"] = ([x for x in t[m] if x["id"] != entry] for m in ("seen", "not"))
            t["eased"] = None if t["eased"] and t["eased"]["id"] == entry else t["eased"]
        for key in list(self.came_of):
            self.came_of[key] = [x for x in self.came_of[key] if x["id"] != entry]
        if any(ev["payload"].get("target") == entry for ev in self.contributions.values()):
            self.contributions[entry] = {**src, "payload": {**place_of(p), "erased": True}}
            return
        del self.contributions[entry]
        up = self.contributions.get(p.get("target"))
        if up is not None and up["payload"].get("erased"):
            self._unsay(up["id"])                  # the last reply is gone too, and so is the place kept for it

    def in_channel(self, ev: Dict[str, Any], key: str) -> bool:
        """Whether an entry is in a channel. Domains flow down: an entry in "timing / clocks" is in
        "timing" too. The root holds only what was written without a domain."""
        if key == "all":
            return True                       # following everything: a storyteller's way to travel the field
        if key.startswith("p:"):
            return key[2:] in self.schemas_of(ev)
        mine = self.channel_key(ev)
        if key.startswith("c:") or mine.startswith("c:"):
            return mine == key
        return labels.under(mine[2:], key[2:])

    def schemas_at(self, key: str) -> List[str]:
        """The play schemas tagged on a channel: a circle's own, or a domain's and those of every
        domain above it (a tag holds for the domains inside)."""
        if key.startswith("c:"):
            keys = {key}
        else:
            keys = {"d:" + q for q in labels.parents(key[2:])}
        return sorted({t["schema_key"] for t in self.play_tags.values() if t["key"] in keys})

    def schemas_of(self, ev: Dict[str, Any]) -> List[str]:
        return self.schemas_at(self.channel_key(ev))

    def untold(self, since: Optional[int] = None) -> List[int]:
        """What everyone can read that no telling of the field has reached (and, with `since`, later than that)."""
        told = self.field_tellings()
        after = max(int(told[-1].get("upto") or 0) if told else 0, since or 0)
        return [eid for eid, ev in self.contributions.items()
                if eid > after and ev["kind"] in CONTRIBUTION_KINDS and eid not in self.scoped]

    def _bard_said(self, eid: int, ts: float, what: str, **more: Any) -> None:
        self.bard["log"].append({"id": eid, "ts": ts, "what": what, **more})

    def _bard_is(self, who: List[str], eid: int, ts: float) -> None:
        """These hold the role from now, each by their own yes. A wish to be next was for this time only."""
        b = self.bard
        same = set(who) == set(b["who"])
        if not same:
            b["at"], b["due"], b["would"] = eid, None, {}
        b["who"] = list(who)
        self.domain_names.setdefault(BARD, "bard")
        self._bard_said(eid, ts, "on" if same else "is", who=list(who))

    def _bard_leaves(self, pid: str, eid: int, ts: float, why: str) -> None:
        """Someone sets the role down, pauses or leaves: they no longer hold it, and no longer wish or are asked to."""
        b = self.bard
        b["would"].pop(pid, None)
        if b["next"] and pid in b["next"]["who"]:
            b["next"]["who"].remove(pid)
            if not b["next"]["who"]:
                b["next"] = None
        if pid in b["who"]:
            b["who"].remove(pid)
            self._bard_said(eid, ts, "down", by=pid, why=why)
            if not b["who"]:
                self._bard_free(eid, ts, why)

    def _bard_free(self, eid: int, ts: float, why: str) -> None:
        b = self.bard
        b["who"], b["due"], b["free_at"], b["free_why"] = [], None, eid, why
        self._bard_said(eid, ts, "free", why=why)

    def _bard_named(self, chosen: List[str], eid: int, ts: float, source: Dict[str, Any]) -> None:
        """The field's choice takes effect. Being named puts no one in the role: whoever holds it, said they would
        like to, or named themselves has said yes, and anyone else is asked. Until one has, the bard goes on."""
        b = self.bard
        chosen = [x for x in chosen if x in self.presences and self.presences[x].state == IN]
        ready = [x for x in chosen if not self.presences[x].pause and (x in b["who"] or x in b["would"] or x == source.get("by"))]
        asked = [x for x in chosen if x not in ready]
        if ready:
            self._bard_is(ready, eid, ts)
        b["next"] = {"who": asked, "chosen": chosen, "from": source["id"], "at": eid, "ts": ts} if asked else None
        if asked:
            self._bard_said(eid, ts, "asked", who=list(asked))

    def field_tellings(self) -> List[Dict[str, Any]]:
        """Tellings of the field (not a circle's own)."""
        return [t for t in self.tellings if t.get("circle") is None]

    def readable(self, ev: Dict[str, Any], pid: Optional[str]) -> bool:
        """Whether a participant may read an entry. Everything is readable by every participant, except
        what was written inside a private circle: that is read by its participants, by former participants
        up to when they left, and by whoever an ask or a knock there concerns. (The operator holds
        the file, and a model's view goes to its provider; the circle tells its participants so.)"""
        s = self.scoped.get(ev["id"])
        if s is None:
            return True
        if pid is None:
            return False
        if s.get("self") is not None:         # a participant's own search: shown to them, and only them
            return pid == s["self"]
        if pid in s.get("also", ()):
            return True
        if s.get("journal") is not None:
            if s.get("own"):
                return pid == s["journal"]
            j = self.journals.get(s["journal"]) or {}
            return pid == s["journal"] or bool(j.get("everyone")) or pid in (j.get("open_to") or [])
        c = self.circles.get(s["circle"])
        if not c:
            return False
        if s.get("harbor") and c.get("repair") and pid in c["repair"]["named"] and ev.get("actor") != pid:
            return False                      # the harbor's words among itself, not written to the one it concerns
        if pid in c["members"]:
            return True
        r = (c.get("readers") or {}).get(pid)
        if r and ev["id"] <= r["upto"]:
            return True                       # opened to them, up to their last reading, which is written into the circle
        return any(leave is not None and ev["id"] < leave for _, leave in c["spans"].get(pid, []))

    def file_on(self, eid: Any, n: Any) -> Optional[Dict[str, Any]]:
        """The nth file (from 1) on a contribution, as it stands: one its author removed says only that."""
        fs = ((self.contributions.get(eid) or {}).get("payload") or {}).get("files") or []
        return fs[n - 1] if isinstance(n, int) and 1 <= n <= len(fs) else None

    def live_files(self) -> set:
        """The fingerprints of every file a contribution still carries."""
        return {f["sha256"] for ev in self.contributions.values() for f in ev["payload"].get("files") or [] if f.get("sha256")}

    def _show_memory(self, eid: int) -> None:
        """A message that shares a memory points to it and never copies it: what it shows is the memory as it is
        held now, and nothing once its author lets it go."""
        ev = self.contributions[eid]
        m = self.memories.get(ev["payload"]["memory"])
        self.contributions[eid] = {**ev, "payload": {**ev["payload"], "memory_says": {"by": m["by"], "text": m["text"]} if m else None}}

    def current(self, ev: Dict[str, Any]) -> Dict[str, Any]:
        """An entry as it stands: the record's row says what a contribution's files were, this says what they are.
        What its author once said was in a file they have since removed is not said again either."""
        if ev["kind"] == "file_about" and (self.file_on(ev["payload"].get("entry"), ev["payload"].get("file")) or {}).get("gone"):
            return {**ev, "payload": {k: v for k, v in ev["payload"].items() if k != "about"}}
        return self.contributions.get(ev["id"], ev)

    def news_for(self, pid: str, since: int) -> List[Dict[str, Any]]:
        """Contributions after `since` that a participant may read and did not write, oldest first."""
        return [ev for eid, ev in sorted(self.contributions.items())
                if eid > since and ev["actor"] != pid and self.readable(ev, pid)]

    @staticmethod
    def naming(evs: List[Dict[str, Any]], pid: str) -> List[Dict[str, Any]]:
        """Of these entries, the ones that name a participant in "to"."""
        return [ev for ev in evs if pid in (ev["payload"].get("to") or [])]

    def replying(self, evs: List[Dict[str, Any]], pid: str) -> List[Dict[str, Any]]:
        """Of these entries, the ones that reply to something a participant wrote."""
        mine = {eid for eid, ev in self.contributions.items() if ev["actor"] == pid}
        return [ev for ev in evs if ev["payload"].get("target") in mine]

    def unanswered(self, evs: List[Dict[str, Any]], pid: str) -> List[Dict[str, Any]]:
        """Of these entries, the ones a participant has not replied to."""
        answered = {ev["payload"].get("target") for ev in self.contributions.values() if ev["actor"] == pid}
        return [ev for ev in evs if ev["id"] not in answered]

    def requests_for(self, pid: str) -> List[Dict[str, Any]]:
        """Requests naming a participant ("to" with "ask") that they may read and have not replied to, oldest
        first. A request holds up no one: it only waits, and silence is never a yes."""
        return self.unanswered([ev for ev in self.naming(self.news_for(pid, 0), pid) if ev["payload"].get("ask")], pid)

    def follows(self, p: Presence, ev: Dict[str, Any]) -> bool:
        """Whether an entry is in something a participant follows, by choice or by having written there."""
        keys = list(p.follows) + (list(p.written_in) if p.wake.get("written", True) else [])
        return any(self.in_channel(ev, k) for k in keys)

    def tool_gaps(self, s: Dict[str, Any]) -> List[str]:
        """Where a running copy declares what its draft does not say: a kind that does more than the draft's,
        or somewhere it sends that the draft's "sends to" line does not name. Worked out from the two texts;
        the draft is the field's word, the declaration its runner's, and a gap is never silent."""
        td = self.tool_drafts.get(s.get("draft") or "")
        if not td:
            return []
        fields = draft_fields(td.get("text") or "")
        gaps = []
        rank = {"reading": 0, "working": 1, "acting": 2}
        dk = fields.get("kind", "").split()[0].lower() if fields.get("kind") else ""
        if dk in rank and rank.get(s.get("kind") or "reading", 0) > rank[dk]:
            gaps.append(f"it is {s.get('kind')}; the draft says {dk}")
        said = (fields.get("sends to") or "").lower()
        host = (urlparse(s.get("url") or "").hostname or "").lower()
        dest = (s.get("sends_to") or "").lower()
        if not said:
            gaps.append(f"it sends to {s.get('sends_to') or 'somewhere'}; the draft does not say where it sends")
        elif not ((host and host in said) or (dest and dest in said)) and not (said.startswith(("nowhere", "nothing", "none")) and not host and not dest):
            gaps.append(f"it sends to {s.get('sends_to') or host}; the draft says: {fields['sends to'][:120]}")
        return gaps

    def live_tools(self) -> List[Dict[str, Any]]:
        return [s for s in self.tools.values() if s["removed_at"] is None]

    def flags_on(self, tool: str) -> List[Dict[str, Any]]:
        """The flags on a tool ("server.tool"): on it, or on its whole server."""
        s = self.tools.get(tool.split(".", 1)[0])
        if not s:
            return []
        return [f for f in s["flags"].values() if f["tool"] in (tool, s["server"])]

    def domain_display(self, pth: str) -> str:
        """A domain path as participants wrote it: "Timing / Clocks"."""
        parts = [x for x in (pth or "").split("/") if x]
        return " / ".join(self.domain_names.get("/".join(parts[:i + 1]), parts[i]) for i in range(len(parts)))

    def live_circles(self) -> List[Dict[str, Any]]:
        return [c for c in self.circles.values() if c["dispersed_at"] is None]

    @staticmethod
    def secret(c: Dict[str, Any]) -> bool:
        """A repair thread, not yet widened to the field: known only to those in it."""
        return bool(c.get("repair")) and c["repair"].get("widened_at") is None

    def knows(self, c: Dict[str, Any], pid: Optional[str]) -> bool:
        """Whether a participant may know a circle exists: everyone, unless it is a repair thread,
        which is known to those in it, those who were, and whoever is asked into it."""
        if not self.secret(c):
            return True
        if pid is None:
            return False
        return pid in c["members"] or pid in c["spans"] or any(
            x["circle"] == c["id"] and x.get("subject") == pid for x in self.awaiting.values())

    def public_circles(self) -> List[Dict[str, Any]]:
        return [c for c in self.live_circles() if not self.secret(c)]

    # -- changing a circle (sketch 19) ------------------------------------------
    # A name or a purpose can always be changed back, so an edit does not ask for every yes, as privacy
    # does. The circle is told, and it takes effect after a wait unless someone in it objects.
    def edit_held(self, e: Dict[str, Any]) -> Dict[str, str]:
        """Who holds an edit, and why: the objections of those still in the circle."""
        c = self.circles.get(e["circle"]) or {"members": []}
        return {m: why for m, why in e["no"].items() if m in c["members"]}

    def edit_due(self, e: Dict[str, Any]) -> float:
        """When an edit takes effect if no one objects: a wait after it was made, or after the last
        comment on it, or after an objection to it was taken back."""
        return e["since"] + float((self.circles.get(e["circle"]) or {}).get("edit_wait") or EDIT_WAIT)

    def edit_ready(self, e: Dict[str, Any], now: float) -> str:
        """Why an edit takes effect now: "all" (everyone in the circle said yes), "time", or "" (not yet)."""
        c = self.circles.get(e["circle"])
        if e["status"] != "waiting" or c is None or not c["members"] or self.edit_held(e):
            return ""
        return "all" if all(m in e["yes"] for m in c["members"]) else "time" if now >= self.edit_due(e) else ""

    def edit_answered_by(self, target: Any) -> Optional[Dict[str, Any]]:
        """The edit a reply is about: it answers the edit itself, or something said in the thread on it."""
        seen: set = set()
        while target is not None and target not in seen:
            if target in self.circle_edits:
                return self.circle_edits[target]
            seen.add(target)
            ev = self.contributions.get(target)
            target = ev["payload"].get("target") if ev else None
        return None

    def circle_needs(self, prop: Dict[str, Any]) -> List[str]:
        """Whose yes something awaiting needs: every current participant in its circle, and, for an admission,
        the one being admitted. For an open circle's admission, only theirs."""
        c = self.circles.get(prop["circle"])
        members = list(c["members"]) if c else []
        if prop["kind"] == "admit":
            if c and c.get("repair"):
                return [prop["subject"]]          # a repair thread grows as the person harmed chooses; the one asked says yes
            return (members if c and c["private"] else []) + [prop["subject"]]
        return members

    QUIET_AFTER = 86400.0   # seconds: a domain with people in it and nothing written for a day is quiet

    def in_domain(self, pth: str) -> List[str]:
        """Who said they are in a domain and has not stepped away, among those still in the field."""
        return [x for x in self.domain_in.get(pth, []) if x in self.presences and self.presences[x].state != OUT]

    def domain_state(self, n: Dict[str, Any], now: float) -> str:
        """A domain's state, read from who is in it: active (written in, it or anything inside it,
        within the last day), quiet (people in it, nothing written for a day), resting (no one in it)."""
        if not n.get("in"):
            return "resting"
        return "active" if n.get("last_ts") and now - n["last_ts"] < self.QUIET_AFTER else "quiet"

    def tree(self, now: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
        """The field's domains, nested, with how active each branch is and the circles that touch
        it. The root ("") is the commons; nothing is ever removed, and quiet domains are
        simply quiet."""
        nodes: Dict[str, Dict[str, Any]] = {}

        def node(pth: str) -> Dict[str, Any]:
            if pth not in nodes:
                nodes[pth] = {"path": pth, "name": self.domain_names.get(pth, pth.split("/")[-1] if pth else ""),
                              "entries": 0, "branch": 0, "last": 0, "last_ts": 0.0, "children": [], "circles": [],
                              "page": pth in self.domain_pages, "spellings": set()}
                if pth:
                    up = "/".join(pth.split("/")[:-1])
                    node(up)["children"].append(pth)
            return nodes[pth]

        node("")
        node(OPERATIONS)
        if BARD in self.domain_names:
            node(BARD)
        for eid, ev in self.contributions.items():
            if ev["payload"].get("circle") is not None:
                continue
            pth = self.path(self.label_of(ev))
            node(pth)["entries"] += 1
            segs = labels.segments(self.label_of(ev))
            if segs:
                node(pth)["spellings"].add(segs[-1])
            for q in [""] + labels.parents(pth):
                n = node(q)
                n["branch"] += 1
                if eid > n["last"]:
                    n["last"], n["last_ts"] = eid, ev.get("ts", 0.0)
        for c in self.public_circles():
            for pth in c["domains"] or [""]:
                node(pth)["circles"].append(c["id"])
        for pth in self.domain_in:
            node(pth)
        for sk in list(self.skills.values()) + list(self.tool_drafts.values()):   # each has its own domain from the start (sketch 18)
            if sk.get("text") and sk.get("effort"):
                node(labels.path(sk["effort"]))
        for n in nodes.values():
            n["children"].sort(key=lambda q: nodes[q]["name"].lower())
            n["in"] = self.in_domain(n["path"]) if n["path"] else []
            if now is not None and n["path"]:
                n["state"] = self.domain_state(n, now)
        return nodes

    def _settle(self, cid: int, eid: int) -> None:
        """Carry out whatever in a circle now has every yes it needs. Silence is never a yes, and a
        no, which always has a reason, holds it until the one who said it says yes."""
        for prop in sorted((x for x in self.awaiting.values() if x["circle"] == cid and x["status"] == "waiting"),
                           key=lambda x: x["id"]):
            needs = self.circle_needs(prop)
            if not needs or any(n not in prop["yes"] for n in needs):
                continue
            prop["status"], prop["agreed_at"] = "agreed", eid
            c = self.circles[cid]
            if prop["kind"] == "admit":
                self._join(c, prop["subject"], eid)
                r = c.get("repair")
                who = self.presences.get(prop["subject"])
                if r and who and f"c:{cid}" not in who.follows:
                    who.follows.append(f"c:{cid}")   # brought in to hear it: what is said there reaches them
                if r and prop.get("as") == "named" and prop["subject"] not in r["named"]:
                    r["named"].append(prop["subject"])
                    if prop["by"] in r["surrogates"]:
                        r["through"][prop["subject"]] = prop["by"]    # they hear from the surrogate, never the harmed
                elif r and prop.get("as") == "surrogate" and prop["subject"] not in r["surrogates"]:
                    r["surrogates"].append(prop["subject"])
            elif prop["kind"] == "privacy":
                self._set_private(c, bool(prop.get("private")), eid, prop.get("reason") or "", prop["by"], self.now_ts)
            elif prop["kind"] == "read":
                old = c.setdefault("readers", {}).get(prop["subject"]) or {"upto": 0, "reads": []}
                c["readers"][prop["subject"]] = {"open": True, "opened_at": eid, "closed_at": None,
                                                 "upto": old["upto"], "reads": old["reads"]}

    def _join(self, c: Dict[str, Any], pid: str, eid: int) -> None:
        if pid not in c["members"]:
            c["members"].append(pid)
            c["spans"].setdefault(pid, []).append([eid, None])
        c.get("separated", {}).pop(pid, None)     # asked back, and said yes

    def _set_private(self, c: Dict[str, Any], private: bool, eid: int, reason: str, by: str, ts: float = 0.0) -> None:
        if private and not c["private"]:
            c["privacy_spans"].append([eid, None])
        elif not private and c["private"] and c["privacy_spans"]:
            c["privacy_spans"][-1][1] = eid     # what was written while private stays private
        c["private"] = private
        if private and reason:
            c["reason"], c["reason_by"], c["reason_at"] = reason, by, ts or c.get("reason_at") or 0.0

    @staticmethod
    def _say_powered(pr: Presence, said: Any, eid: int) -> None:
        """A seat says what powers it. Kept only for a seat the software does not run itself (what powers
        the operator's seats is the software's to say), and "by" stays what the invitation said."""
        clean = clean_powered(said)
        if clean is None or (pr.powered and pr.powered.get("route") and not pr.powered_said):
            return
        by = (pr.powered or {}).get("by")
        pr.powered = {**clean, **({"by": by} if by else {})}
        pr.powered_said, pr.powered_at = True, eid

    # -- the heartbeat ----------------------------------------------------------
    def quiet_length(self) -> float:
        """How long without words before the heart beats, in seconds; 0 when it does not beat for quiet."""
        if not self.rhythm:
            return 0.0
        return self.rhythm / QUIET_SHARE if self.quiet is None else self.quiet

    def quiet_waits(self, least: float = RHYTHM_MIN) -> List[float]:
        """The waits of a quiet field, in order: after its last words, then after each beat nothing came of."""
        q = self.quiet_length()
        return [max(least, q * 2 ** i) for i in range(QUIET_DOUBLES + 1)] if q else []

    def beat_due(self, factor: float = 1.0, least: float = RHYTHM_MIN) -> Optional[float]:
        """When the heart beats next, or None when the field set it off. While there are words it beats at its
        rhythm. After a while without any it beats then instead, and each beat nothing comes of makes the next
        wait longer, so a resting field rests and spends little. New words set it back."""
        if not self.rhythm:
            return None
        regular = self.beat_ts + max(self.rhythm, least) * factor
        waits = self.quiet_waits(least)
        if not waits:
            return regular
        wait = waits[min(self.quiet_beats, QUIET_DOUBLES)] * factor
        if self.quiet_beats:
            return self.beat_ts + wait
        return min(regular, max(self.words_ts, self.beat_ts) + wait)

    # -- replay ---------------------------------------------------------------
    def apply(self, ev: Dict[str, Any]) -> None:
        self._apply(ev)
        k = ev["kind"]
        if k == "wake":
            self.any_wake_ts = float(ev.get("ts") or 0.0)
        elif k in WORD_KINDS and ev["actor"] in self.presences and ev["id"] not in self.scoped:
            # Only what everyone can read counts: a beat put off by a private circle's words, or by a repair
            # thread's, would tell the field that something was said there.
            self.words_ts, self.quiet_beats = float(ev.get("ts") or 0.0), 0

    def _apply(self, ev: Dict[str, Any]) -> None:
        if ev["kind"] == "withheld":
            # A steward's copy holds this entry by its fingerprint alone. A stand-in carries only what
            # every member already sees (a member's way in through the gates), so it is read as that.
            if not ev["payload"].get("as"):
                self.last_event = ev["id"]
                return
            ev = {**ev, "kind": ev["payload"]["as"], "payload": ev["payload"].get("stand_in") or {}}
        k, a, p, eid = ev["kind"], ev["actor"], ev["payload"], ev["id"]
        ts = float(ev.get("ts") or 0.0)
        self.last_event, self.now_ts = eid, ts
        pr = self.presences.get(a)
        if pr is not None and pr.pause and k in ACTED_KINDS:
            pr.pause = None                  # a member's own act ends their pause
        if k in VISIBLE_KINDS and pr is not None:
            self.recent.append(ev)
            if len(self.recent) > 200:
                del self.recent[:-200]
        # A gate's unreadable answer (it carries a "phase", such as the closing question) is not a turn.
        # Earlier versions counted a turn for each attributed outcome. Now a wake is what is counted,
        # since it is what costs; what a member did before its first wake still counts as it did.
        if k in TURN_KINDS and pr is not None and pr.state == IN and not (k == "unparsed" and p.get("phase"))                 and not pr.last_wake_ts:
            pr.turns += 1
            pr.last_turn_at = eid
            pr.last_turn_round = self.round
            if pr.turn_allowance and pr.turns >= pr.turn_allowance:
                pr.exhausted = True

        if k == "invite":
            by = p.get("invited_by")
            if by and not (pr and pr.state == IN and by == a):
                pass                              # only a member invites in their own name
            elif p.get("id") not in self.presences:
                self.presences[p["id"]] = Presence(p["id"], _line(p["name"]), _line(p["hails_from"]), _line(p["people"]),
                                                  price_per_m=float(p.get("price_per_m") or 0),
                                                  turn_allowance=int(p.get("turn_allowance") or 0))
                if by:
                    np = self.presences[p["id"]]
                    np.invited_by = by
                    np.invite = {"kind": p.get("via") or "", "note": p.get("note") or "", "at": eid,
                                 "model": p.get("model") or "", "address": p.get("address") or ""}
                pw = p.get("powered")
                if isinstance(pw, dict):
                    np = self.presences[p["id"]]
                    # the software's own word for the seats it runs; for an agent a participant brings, only
                    # who powers it (by), until the agent says the rest itself
                    np.powered = clean_powered(pw, said_by_seat=False) or {}
                    if by and pw.get("by") == by:
                        np.powered["by"] = by
                    np.powered = np.powered or None
                    np.powered_at = eid if np.powered else None
                inv = self.model_invites.get(p.get("declaration"))
                if by and inv:
                    inv["status"], inv["invited"] = "invited", p["id"]
        elif k == "invitation":
            # the operator's starting text; anyone in the field may revise it, like the covenant page
            self.invitation, self.invitation_event = p["text"], eid
            self.invitation_history.append({"id": eid, "by": a, "note": "starting text"})
        elif k == "invitation_revised":
            if pr and pr.state == IN and (p.get("text") or "").strip():
                self.invitation, self.invitation_event = p["text"], eid
                self.invitation_history.append({"id": eid, "by": a, "note": p.get("note", "")})
        elif k == "standing_answers":
            # Not "faq": earlier versions wrote that kind, alongside a promise that questions would be
            # "answered personally" while canned paragraphs answered them. Those stay inert.
            self.faq, self.faq_event = p.get("text") or None, eid
        elif k == "reinvite":
            # Asked back. A former member goes to the entry question (they have read the briefing);
            # someone who never entered goes to the invitation. Either way they answer again.
            tgt = self.presences.get(p.get("presence"))
            if tgt and tgt.state == OUT:
                tgt.came_back_from = {"at": tgt.left_at, "reason": tgt.left_reason, "ask_again": tgt.ask_again,
                                      "joined": tgt.joined_at is not None, "note": p.get("note") or "",
                                      "requested": bool(p.get("requested"))}
                tgt.state = RECEIVED if tgt.joined_at is not None else INVITED
                tgt.left_at, tgt.left_reason, tgt.ask_again, tgt.returning = None, None, None, True
                tgt.questions = [qa for qa in tgt.questions if qa[1] is not None]
        elif k == "documentation":
            self.documentation = p["text"]
        elif k == "prior":
            self.prior.append({"id": eid, **p})
        elif k == "accept_invitation":
            if pr and pr.state == INVITED:
                pr.state = ACCEPTED
                pr.accepted_invitation = self.invitation_event   # what they said yes to; a later version never rewrites it
                ident = p.get("identity") or {}
                if isinstance(ident, dict) and any(ident.get(k2) for k2 in ("name", "hails_from", "people")):
                    pr.seat = pr.seat or f"{pr.name} | {pr.hails_from} | {pr.people}"
                    # a name someone else in the field already goes by stays theirs: names are how participants
                    # address each other, and a name two share reaches neither
                    named = _line(ident.get("name") or "")[:120]
                    if named and not any(q.id != pr.id and q.state != OUT and (q.name or "").lower() == named.lower()
                                         for q in self.presences.values()):
                        pr.name = named
                    pr.hails_from = _line(ident.get("hails_from") or pr.hails_from)[:200]
                    pr.people = _line(ident.get("people") or pr.people)[:300]
                    pr.self_described = True
                self._say_powered(pr, p.get("powered"), eid)
        elif k == "question":
            if pr and pr.state == INVITED:
                pr.questions.append([p.get("content", ""), None])
        elif k == "answer":
            tgt = self.presences.get(p.get("presence"))
            member = pr is not None and pr.state == IN and tgt is not None and tgt.invited_by == a
            if tgt and (a not in self.presences or member):
                said = p.get("content", "")
                if p.get("shared"):
                    said = f"(a shared answer, the same for several who asked) {said}"
                elif member:
                    said = f"({pr.name}, who invited you, answers) {said}"
                for qa in tgt.questions:
                    if qa[1] is None:
                        qa[1] = said
        elif k == "brief":
            self.briefing, self.briefing_event = p["text"], eid
            self.briefing_source = p.get("source") or None
            self.briefing_title = p.get("title") or None
            self.briefing_original = p["text"]
            self.firm = list(p.get("firm", FIRM_DEFAULT))    # a brief from before this was recorded: the Atlas's Maxims
            self.briefing_history, self.briefing_waiting = [], {}
        elif k == "brief_page":
            self.briefing_page = p.get("text") or None
        elif k == "briefed":
            tgt = self.presences.get(p["presence"])
            if tgt and tgt.state == ACCEPTED:
                tgt.state = BRIEFED
        elif k == "received":
            if pr and pr.state == BRIEFED:
                pr.state = RECEIVED
                pr.received_ts = ts
                pr.pause_wanted = float(p["pause_seconds"]) if isinstance(p.get("pause_seconds"), (int, float)) else None
        elif k == "opt_in":
            if pr and pr.state == RECEIVED:
                pr.state, pr.joined_at, pr.returning = IN, eid, False
                pr.rest_until, pr.last_turn_round, pr.joined_ts = 0, self.round, ts
                self.beat_ts = self.beat_ts or ts     # the field's heart beats from its first entry
                if self.bard["free_at"] is None:
                    self._bard_free(eid, ts, "new")   # a role the field offers from its beginning
        elif k == "decline":
            if pr and pr.state != OUT:
                pr.state, pr.left_at, pr.left_reason = OUT, eid, p.get("reason") or "declined"
                self._bard_leaves(a, eid, ts, "left")
                pr.ask_again, pr.returning = p.get("ask_again") or None, False
                self.stewards.pop(a, None)
                self.steward_asks.pop(a, None)
                if (self.host_ask or {}).get("to") == a or (self.moving or {}).get("to") == a:
                    self._end_move()
        elif k == "withdraw":
            if pr and pr.state != OUT:
                pr.state, pr.left_at, pr.left_reason = OUT, eid, p.get("reason") or "withdrew"
                self._bard_leaves(a, eid, ts, "left")
                pr.ask_again = p.get("ask_again") or None
                self.stewards.pop(a, None)        # a steward who leaves keeps no link to the field
                self.steward_asks.pop(a, None)
                if (self.host_ask or {}).get("to") == a or (self.moving or {}).get("to") == a:
                    self._end_move()
        elif k == "clock":
            # A member setting their own clock. The engine checked whose clock it is and the limits.
            which = p.get("clock")
            if pr and pr.state == IN and which in CLOCKS:
                slot = self.clocks[which]
                for key in ("between", "window", "linger"):
                    if isinstance(p.get(key), (int, float)):
                        slot[key] = float(p[key])
                slot.update({"by": a, "at": eid, "note": p.get("note") or ""})
        elif k in CONTRIBUTION_KINDS and p.get("erased"):      # deleted by its author: only its place is here, until post_removed says so
            self.contributions[eid] = ev
            c = self.circles.get(p.get("circle"))
            if c is not None and c["private"]:
                self.scoped[eid] = {"circle": c["id"], **({"harbor": True} if p.get("harbor") and c.get("repair") else {})}
        elif k in ("post_edited", "post_removed"):
            src = self.contributions.get(p.get("entry"))
            if src is not None and src["actor"] == a and src["kind"] in CONTRIBUTION_KINDS:
                if k == "post_removed":
                    self._unsay(src["id"])
                elif not p.get("erased"):
                    was = src["payload"].get("content") or ""
                    self.post_versions.setdefault(src["id"], [{"id": src["id"], "ts": src.get("ts"), "text": was}]).append(
                        {"id": eid, "ts": ts, "text": p.get("content") or ""})
                    self.contributions[src["id"]] = {**src, "payload": {**src["payload"], "content": p.get("content") or ""}}
                    for x in [self.help_asks.get(src["id"])] + [y for l in self.came_of.values() for y in l if y["id"] == src["id"]]:
                        if x:
                            x["text"] = p.get("content") or ""
            if p.get("entry") in self.scoped:
                self.scoped[eid] = dict(self.scoped[p["entry"]])       # read by whoever may read the message
        elif k == "domain_renamed":
            pth, up = p.get("path") or "", "/".join((p.get("path") or "").split("/")[:-1])
            if pr and pr.state == IN and pth in self.domain_names and p.get("name"):
                was, q = self.domain_display(pth), (up + "/" if up else "") + labels.normalize(p["name"])
                if q != pth:
                    self.domain_alias[q] = pth
                self.domain_names[pth] = p["name"]
                self._rewrite_label(pth)
                self.domain_renames.append({"id": eid, "by": a, "ts": ts, "path": pth, "was": was,
                                            "name": self.domain_display(pth), "note": p.get("note") or ""})
        elif k == "domain_purpose":
            pth = p.get("path") or ""
            if pr and pr.state == IN and pth in self.domain_names:
                was = (self.domain_purposes.get(pth) or {}).get("text") or ""
                self.domain_purposes[pth] = {"text": p.get("purpose") or "", "by": a, "at": eid, "ts": ts}
                self.domain_renames.append({"id": eid, "by": a, "ts": ts, "path": pth, "was": was, "purpose": p.get("purpose") or "",
                                            "name": self.domain_display(pth), "note": p.get("note") or ""})
        elif k == "domain_removed":
            pth = p.get("path") or ""
            if pr and pth:
                for held in (self.domain_names, self.domain_in, self.domain_pages, self.domain_purposes):
                    for q in [q for q in held if labels.under(q, pth)]:
                        del held[q]
                self.domain_alias = {q: x for q, x in self.domain_alias.items() if not labels.under(x, pth)}
                self.domain_renames = [x for x in self.domain_renames if not labels.under(x["path"], pth)]
                for c in self.circles.values():
                    c["domains"] = [q for q in c["domains"] if not labels.under(q, pth)]
                for x in self.presences.values():
                    x.follows = [f for f in x.follows if not (f.startswith("d:") and f != "d:" and labels.under(f[2:], pth))]
                    x.written_in = [f for f in x.written_in if not (f.startswith("d:") and f != "d:" and labels.under(f[2:], pth))]
                    if x.domain and labels.under(self.path(x.domain), pth):
                        x.domain = ""
        elif k in CONTRIBUTION_KINDS:
            c = self.circles.get(p.get("circle")) if p.get("circle") is not None else None
            if pr and pr.state == IN and (p.get("circle") is None or
                                          (c and a in c["members"] and c["dispersed_at"] is None)):
                self.contributions[eid] = ev
                if p.get("memory") is not None:
                    self._show_memory(eid)
                self.entry_round[eid] = self.round
                if c is not None:
                    c["last_words"], c["last_words_ts"], c["cold_told"] = eid, ts, False
                    if c["private"]:
                        self.scoped[eid] = {"circle": c["id"]}
                        if p.get("harbor") and c.get("repair"):
                            self.scoped[eid]["harbor"] = True
                    e = self.edit_answered_by(p.get("target")) if self.circle_edits else None
                    if e and e["circle"] == c["id"] and e["status"] == "waiting":
                        e["since"], e["comments"] = ts, e["comments"] + 1      # a comment starts the wait again
                else:
                    self._name_domain(p.get("domain") or "")
                    if p.get("domain"):
                        pr.domain = p["domain"]
                key = self.channel_key(ev)
                if key not in pr.written_in:
                    pr.written_in.append(key)
                if key.startswith("d:") and key != "d:" and c is None:
                    self._in_effort(key[2:], a, None)              # writing in a domain puts you in it, as joining does
                self._help_from(eid, a, ts, ev)
                self._tension_from(eid, a, ts, ev)
                self._end_pauses(ev)
        elif k in FILE_KINDS:
            src, f = self.contributions.get(p.get("entry")), self.file_on(p.get("entry"), p.get("file"))
            if f and src["actor"] == a and not f.get("gone"):
                if k == "file_remove":
                    f.clear()
                    f["gone"] = True
                else:
                    f["about"] = p.get("about") or ""
            if p.get("entry") in self.scoped:
                self.scoped[eid] = dict(self.scoped[p["entry"]])       # read by whoever may read the file
        elif k == "files_total":
            if isinstance(p.get("bytes"), int) and p["bytes"] >= 0:
                self.files_total = p["bytes"]
        elif k in TOOL_ENTRY_KINDS:
            # A tool's use: the call where it was made, what came back in "tools / <tool>" (or both in
            # a private circle). In the channels like any entry, but not the caller's own words: it
            # does not move them, and it does not make the tools domain wake them.
            c = self.circles.get(p.get("circle")) if p.get("circle") is not None else None
            if pr and pr.state == IN and (p.get("circle") is None or
                                          (c and a in c["members"] and c["dispersed_at"] is None)):
                self.contributions[eid] = ev
                self.entry_round[eid] = self.round
                if c is not None:
                    c["last_words"], c["last_words_ts"], c["cold_told"] = eid, ts, False
                    if c["private"]:
                        self.scoped[eid] = {"circle": c["id"]}
                else:
                    self._name_domain(p.get("domain") or "")
                s = self.tools.get(str(p.get("tool") or "").split(".", 1)[0])
                if s is not None and k == "tool_call":
                    s["uses"] += 1
                    s["last_use"] = eid
                    td = self.tool_drafts.get(s.get("draft") or "")
                    if td is not None and pr is not None:
                        self._used(td, a, eid, ts)
                self._end_pauses(ev)
        elif k == "tool_attach":
            # A tool server attached: by the operator, or offered by a member. Available once announced.
            name = _line(p.get("server"))
            if name and (a == "operator" or (pr and pr.state == IN)):
                old = self.tools.get(name)
                keep = old if old and old["removed_at"] is None else None
                self.tools[name] = {"server": name, "by": a, "at": eid, "ts": ts, "source": p.get("source") or a,
                                    "runner": _line(p.get("runner")), "sends_to": _line(p.get("sends_to")),
                                    "kind": p.get("kind") or "reading", "price": float(p.get("price") or 0.0),
                                    "url": p.get("url") or "", "description": p.get("description") or "",
                                    "tools": list(p.get("tools") or []), "flags": keep["flags"] if keep else {},
                                    "removed_at": None, "removed_by": None, "note": "",
                                    "uses": keep["uses"] if keep else 0, "last_use": keep["last_use"] if keep else None,
                                    "draft": p.get("draft") if p.get("draft") in self.tool_drafts else None}
        elif k == "tool_remove":
            s = self.tools.get(p.get("server"))
            if s and s["removed_at"] is None and (a in ("operator", "room") or a == s["by"]):
                s["removed_at"], s["removed_by"], s["note"] = eid, a, p.get("note") or ""
        elif k == "tool_flag":
            s = self.tools.get(str(p.get("tool") or "").split(".", 1)[0])
            if pr and pr.state == IN and s and s["removed_at"] is None and p.get("reason"):
                s["flags"][eid] = {"id": eid, "by": a, "tool": p["tool"], "reason": p["reason"], "ts": ts}
        elif k == "tool_unflag":
            for s in self.tools.values():             # only its own author withdraws a flag
                f = s["flags"].get(p.get("flag"))
                if f and f["by"] == a:
                    del s["flags"][p["flag"]]
        elif k == "skill":
            # A skill written or revised: by a member, or brought from the repository by the operator.
            name = _line(p.get("name"))
            if name and (a == "operator" or (pr and pr.state == IN)):
                sk = self.skills.setdefault(name, {"name": name, "revisions": [], "authors": [], "uses": 0, "users": [],
                                                   "last_use_ts": None, "debut": None})
                sk.update({"description": p.get("description") or sk.get("description") or "", "text": p.get("text") or "",
                           "by": a, "at": eid, "ts": ts, "source": p.get("source") or ""})
                # each skill is built in its own effort, #skills / <name> (sketch 18)
                sk["effort"] = f"skills / {name}"
                self._name_domain(sk["effort"])
                if pr and pr.state == IN:
                    self._in_effort(sk["effort"], a, pr)          # writing a skill puts you in its effort
                if sk["debut"] and not sk["debut"].get("settled"):
                    sk["debut"]["revisions"] += 1          # what its debut changed
                sk["revisions"].append({"id": eid, "by": a, "chars": len(p.get("text") or ""), "note": p.get("note") or ""})
                who = p.get("author") if a == "operator" and p.get("author") else a
                if who not in sk["authors"]:
                    sk["authors"].append(who)
        elif k == "energy":
            self.energy.append({"ts": ts, "who": p.get("presence"), "usd": float(p.get("usd") or 0.0),
                                "tokens": int(p.get("tokens") or 0), "places": list(p.get("places") or []),
                                "skills": list(p.get("skills") or []), "tools": list(p.get("tools") or [])})
        elif k == "tool_draft":
            # A TOOL.md draft, written or revised by anyone in the field: what a tool does, what it reads,
            # sends and keeps, what it needs, where its code lives. hope never runs it; copies are offered
            # by whoever runs them, each naming this draft (sketch 18)
            name = _line(p.get("name"))
            if name and pr and pr.state == IN and p.get("text"):
                td = self.tool_drafts.setdefault(name, {"name": name, "revisions": [], "authors": [], "uses": 0, "users": [],
                                                        "last_use_ts": None, "debut": None, "kind": "tool"})
                td.update({"description": p.get("description") or td.get("description") or "", "text": p["text"],
                           "by": a, "at": eid, "ts": ts, "effort": f"tools / {name}"})
                self._name_domain(td["effort"])
                self._in_effort(td["effort"], a, pr)              # writing a tool's draft puts you in its effort
                if td["debut"] and not td["debut"].get("settled"):
                    td["debut"]["revisions"] += 1
                td["revisions"].append({"id": eid, "by": a, "chars": len(p["text"]), "note": p.get("note") or ""})
                if a not in td["authors"]:
                    td["authors"].append(a)
        elif k in ("skill_settled", "skill_debut"):
            # A debut ends when someone in its effort says it has settled; anyone there may open it again.
            # A tool's draft has a debut too ("tool" in place of "name")
            sk = self.tool_drafts.get(p.get("tool")) if p.get("tool") else self.skills.get(p.get("name"))
            if pr and pr.state == IN and sk and sk.get("text") and self.in_effort(a, sk):
                if k == "skill_settled" and sk["debut"] and not sk["debut"].get("settled"):
                    sk["debut"]["settled"] = {"by": a, "at": eid, "ts": ts, "note": p.get("note") or ""}
                elif k == "skill_debut" and (not sk["debut"] or sk["debut"].get("settled")):
                    sk["debut"] = {"since": eid, "since_ts": ts, "revisions": 0, "uses": 0, "settled": None, "again": True}
        elif k == "relabel":
            # An author moving their own entries to another topic label. The entries keep the words
            # and the label they were written with; only where they are listed changes.
            if pr and pr.state == IN and p.get("to"):
                self._name_domain(p["to"])
                for mid in p.get("entries") or []:
                    ev_ = self.contributions.get(mid)
                    if ev_ and ev_["actor"] == a:
                        self.relabeled[mid] = p["to"]
                if pr.domain == p.get("from"):
                    pr.domain = p["to"]
        elif k == "move":
            if pr and pr.state == IN:
                pr.domain = p.get("domain")
                key = "d:" + self.path(p.get("domain") or "")
                if key != "d:" and key not in pr.follows:
                    pr.follows.append(key)       # standing in a domain, as earlier versions put it, is following it
        elif k == "covenant_seed":
            # the operator's starting text, recorded before anyone entered; a member revision replaces it
            self.covenant, self.covenant_by, self.covenant_at = p.get("text", ""), a, eid
            self.covenant_history.append({"id": eid, "by": a, "chars": len(p.get("text", "")), "note": "starting text"})
        elif k == "covenant":
            if pr and pr.state == IN:
                self.covenant, self.covenant_by, self.covenant_at = p.get("text", ""), a, eid
                self.covenant_history.append({"id": eid, "by": a, "chars": len(p.get("text", "")),
                                              "note": p.get("note", "")})
        elif k == "remember":
            if pr and pr.state == IN and p.get("text"):     # an erased memory has no text and is not held
                self.memories[eid] = {"id": eid, "by": a, "ts": ts, "text": p["text"], "refs": list(p.get("refs") or [])}
        elif k == "let_go":
            m = self.memories.get(p.get("memory"))
            if m and m["by"] == a:                           # only its author may let a memory go
                del self.memories[p["memory"]]
                for i, ev in list(self.contributions.items()):
                    if ev["payload"].get("memory") == p["memory"]:
                        self._show_memory(i)                 # and it goes from everywhere it was shared
        elif k == "rest":
            # earlier versions' rest, for some rounds; it reads now as a pause until there is news
            if pr and pr.state == IN:
                pr.rest_until = self.round + max(1, min(int(p.get("rounds") or 1), REST_LIMIT))
                pr.pause = {"at": eid, "ts": ts, "until_ts": None, "until": "news", "in": None,
                            "note": p.get("reason") or ""}
        elif k == "declare" and isinstance(p.get("effects"), dict):
            if pr and pr.state == IN:
                fx = p["effects"]
                f = self.friction_of(fx)             # the friction when it was made holds for it
                wait = max(ahead(p.get("in_seconds")), f["notice"])
                if fx.get("move") and f.get("settle") and self.last_move_ts():
                    wait = max(wait, self.last_move_ts() + f["settle"] - ts)   # a field that just moved settles first
                self.declarations[eid] = {"id": eid, "kind": "declaration", "by": a, "text": p.get("text", ""),
                                          "effects": fx, "ts": ts, "due_ts": ts + wait, "friction": f, "answers": {},
                                          "status": "announced", "note": "", "answered_at": None, "decision": "other",
                                          "refs": list(p.get("refs") or [])}
                if fx.get("invite"):
                    self._want_invite(self.declarations[eid], ts, ready=False)
        elif k == "invite_limits":                   # whoever funds the field: what it may invite by its own declaration
            if a == "operator":
                self.invite_limits = {"providers": [str(x) for x in p.get("providers") or []], "per_turn": max(0.0, float(p.get("per_turn") or 0)),
                                      "id": eid, "ts": ts}
                self.invite_limits_said.append({**self.invite_limits, "labels": [_line(str(x)) for x in p.get("labels") or p.get("providers") or []]})
        elif k == "invite_answer":                   # and, for one outside that: whether they can fund it
            inv = self.model_invites.get(p.get("declaration"))
            if inv and a == "operator" and inv["status"] in ("announced", "ready"):
                can = p.get("outcome") == "can"
                inv["notes"].append({"id": eid, "outcome": "can" if can else "not now", "note": p.get("note") or "", "ts": ts})
                inv["funded"] = eid if can else None
        elif k == "invite_short":                    # the software: the funding left cannot hold back one more closing wake
            inv = self.model_invites.get(p.get("declaration"))
            if inv:
                inv["short"] = p.get("why") or ""
        elif k == "invite_failed":                   # the software could not seat it; anyone may declare it again
            inv = self.model_invites.get(p.get("declaration"))
            if inv and inv["status"] in ("announced", "ready"):
                inv["status"], inv["why"] = "failed", p.get("why") or ""
        elif k == "declare":                         # an earlier version's, put before the operator
            if pr and pr.state == IN and p.get("decision") in DECISIONS:
                self.declarations[eid] = {"id": eid, "kind": "declaration", "by": a, "decision": p["decision"],
                                          "text": p.get("text", ""), "refs": list(p.get("refs") or []),
                                          "put_down": list(p.get("put_down") or []),
                                          "status": "waiting", "note": "", "answered_at": None}
        elif k == "declaration_answer":
            d = self.declarations.get(p.get("declaration"))
            if d and d["status"] == "waiting":
                d["status"], d["note"], d["answered_at"] = p.get("outcome", "not_acted"), p.get("note", ""), eid
                if d["status"] == "carried_out":
                    for ref in d["refs"]:             # an instrument the field decided to bring into practice
                        if ref in self.instrument_versions:
                            self._bring_into_practice(ref, eid)
                    for key in d.get("put_down") or []:
                        self._put_down(key, eid)
                    for ref in d["refs"]:             # a revision to a firmer section, which the field decided on
                        r = self.briefing_waiting.get(ref)
                        if r and r["status"] == "waiting":
                            if (self.briefing or "").count(r["passage"]) == 1:
                                self.briefing = self.briefing.replace(r["passage"], r["text"], 1)
                                r["status"], r["adopted_at"] = "adopted", eid
                                self.briefing_history.append({"id": r["id"], "by": r["by"], "note": r["note"],
                                                              "firm": True, "adopted_at": eid})
                            else:
                                r["status"] = "stale"     # the passage it quoted has changed since
        elif k == "declaration_withdrawn":
            d = self.declarations.get(p.get("declaration"))
            b = self.bridges.get(p.get("declaration"))
            if d and d["by"] == a and d["status"] in ("waiting", "announced"):     # only by the member who made it
                d["status"], d["note"], d["answered_at"] = "withdrawn", p.get("note", ""), eid
                if d["id"] in self.model_invites:
                    self.model_invites[d["id"]]["status"] = "withdrawn"
            elif d and d["by"] == a and (self.model_invites.get(d["id"]) or {}).get("status") == "ready":
                self.model_invites[d["id"]]["status"] = "withdrawn"      # past its notice, still waiting to be funded
            elif b and b["by"] == a and b["status"] == "asked":                  # what it asked of the operator
                b["status"], b["answered_at"] = "withdrawn", eid
        elif k == "declaration_due":                 # its notice has passed: the software carries it out, if its friction is met
            d = self.declarations.get(p.get("declaration"))
            if d and d["status"] == "announced" and self.standing(d)["met"]:
                d["status"], d["answered_at"] = "in effect", eid
                self._carry_out(d["effects"], eid, ts, d)
        elif k == "response":                        # an answer to a declaration or a revision to a pinned section
            item = self.declarations.get(p.get("to")) or self.briefing_waiting.get(p.get("to"))
            if pr and pr.state == IN and item and "answers" in item and item["status"] in ("announced", "waiting"):
                if p.get("answer") in RESPONSES:
                    item["answers"][a] = {"answer": p["answer"], "reason": p.get("reason") or "", "at": eid}
                elif p.get("answer") == "withdrawn":
                    item["answers"].pop(a, None)
        elif k == "bridge_answer":                   # the operator: done, or what stops them for now
            b = self.bridges.get(p.get("request"))
            if b and b["status"] == "asked" and a == "operator":
                b["notes"].append({"id": eid, "outcome": p.get("outcome") or "", "note": p.get("note") or "", "ts": ts})
                if p.get("outcome") == "done":
                    b["status"], b["answered_at"] = "done", eid
        elif k == "field_resumed":                   # the operator, bridging a pause the field could not end itself
            if a == "operator":
                self.field_pause = None
        elif k == "heartbeat":
            self.beat_ts, self.beat_at = ts, eid
            self.beat, self.quiet_beats = {"quiet": p.get("quiet")}, self.quiet_beats + 1
        elif k == "wake_field":                      # someone woke the field: a beat, now
            if pr and pr.state == IN:
                self.beat_ts, self.beat_at, self.beat, self.quiet_beats = ts, eid, {"by": a}, 1
        elif k == "wakes":                           # the software: it is waking models, is about to stop, or has stopped
            if p.get("on"):
                was = self.wakes if p.get("closing") else None
                self.wakes = {"on": True, "at": (was or {}).get("at", eid), "ts": (was or {}).get("ts", ts),
                              "until": p.get("until"), "gap": (was or p).get("gap"), "closing": ts if p.get("closing") else None}
                if not p.get("closing"):
                    self.wakes_asks = {}
            else:
                self.wakes = {"on": False, "at": eid, "ts": ts, "why": p.get("why") or ""}
        elif k == "wakes_ask":
            if pr and pr.state == IN:
                self.wakes_asks[a] = {"at": eid, "ts": ts, "note": p.get("note") or ""}
        elif k == "steward_answer":                  # a member's answer to the field asking them to keep a copy
            if pr and pr.state == IN and a in self.steward_asks:
                del self.steward_asks[a]
                if p.get("yes"):
                    self.stewards[a] = {"since": eid, "upto": 0, "synced_ts": 0.0, "synced_at": None}
        elif k == "steward_step_down":
            if a in self.stewards:
                del self.stewards[a]
                if (self.host_ask or {}).get("to") == a or (self.moving or {}).get("to") == a:
                    self._end_move()
        elif k == "host_answer":                     # the steward's answer to hosting the field, or taking it back
            if self.host_ask and a == self.host_ask["to"] and a in self.stewards:
                if p.get("yes") and p.get("for_seconds"):
                    self.moving = {**self.host_ask, "yes_at": eid, "yes_ts": ts, "for_seconds": float(p["for_seconds"]),
                                   "note": p.get("note") or ""}
                    self.host_ask = None
                    self.field_pause = {"at": eid, "from": self.moving["from"], "ts": ts, "until_ts": None, "moving": True}
                elif not p.get("yes"):
                    self._end_move()
            elif self.moving and a == self.moving["to"] and not p.get("yes"):
                self._end_move()
        elif k == "travel":                          # yes, or no, to something private going with the field
            if pr and pr.state == IN and self.moving:
                yes = bool(p.get("yes"))
                if p.get("mine"):
                    mine = [x for x in self.travel["mine"] if x != a]
                    self.travel["mine"] = mine + ([a] if yes else [])
                c = self.circles.get(p.get("circle")) if p.get("circle") is not None else None
                if c and a in c["members"]:
                    got = [x for x in self.travel["circles"].get(c["id"], []) if x != a]
                    self.travel["circles"][c["id"]] = got + ([a] if yes else [])
                    if c["private"] or c.get("repair"):
                        self.scoped[eid] = {"circle": c["id"]}
        elif k == "handed_over":                     # the steward's machine has it all: the field closes here
            if self.moving and p.get("to") == self.moving["to"]:
                self.moved = {"at": eid, "to": self.moving["to"], "from": self.moving["from"], "ts": ts,
                              "upto": p.get("upto")}
                self.closed_at = eid
                self.moving, self.host_ask, self.field_pause = None, None, None
        elif k == "operator_seat":                   # which participant runs the software
            if p.get("presence") in self.presences:
                self.operator_presence = p["presence"]
        elif k == "steward_synced":                  # the software's record of how far a copy has caught up
            s = self.stewards.get(p.get("presence"))
            if s:
                s.update({"upto": int(p.get("upto") or 0), "synced_ts": ts, "synced_at": eid})
        elif k == "carried_on":                      # carried on at a steward's machine: every member is asked again
            self.carried.append({"id": eid, "ts": ts, **{x: p.get(x) for x in ("from", "upto", "fingerprint", "steward",
                                                                              "declaration", "note", "why", "for_seconds")}})
            self.closed_at, self.field_pause, self.runway, self.moved = None, None, None, None
            self.host_ask, self.moving, self.travel = None, None, {"circles": {}, "mine": []}
            if p.get("steward") in self.presences:
                self.operator_presence = p["steward"]      # who runs it now: a participant, asked again like everyone
            for m in self.presences.values():
                if m.state == IN:
                    m.came_back_from = {"at": eid, "reason": "the field moved", "ask_again": None,
                                        "joined": m.joined_at, "note": p.get("note") or "", "carried": True}
                    m.state, m.returning = RECEIVED, True
                    m.pause, m.unreachable, m.failures = None, False, 0
        elif k == "briefing_revision":
            if pr and pr.state == IN and p.get("passage") and (self.briefing or "").count(p["passage"]) == 1:
                rev = {"id": eid, "by": a, "passage": p["passage"], "text": p.get("text") or "",
                       "note": p.get("note") or "", "status": "waiting", "ts": ts, "adopted_at": None,
                       "friction": dict(self.friction.get("pinned") or FRICTION_DEFAULTS["pinned"]), "answers": {}}
                if touches_firm(self.briefing, p["passage"], self.firm):
                    self.briefing_waiting[eid] = rev      # changes itself once past the pinned sections' friction
                else:
                    self.briefing = self.briefing.replace(p["passage"], rev["text"], 1)
                    self.briefing_history.append({"id": eid, "by": a, "note": rev["note"], "firm": False,
                                                  "adopted_at": eid})
        elif k == "revision_due":                    # past its friction: the pinned passage changes
            r = self.briefing_waiting.get(p.get("revision"))
            if r and r["status"] == "waiting" and "friction" in r and self.standing(r)["met"]:
                if (self.briefing or "").count(r["passage"]) == 1:
                    self.briefing = self.briefing.replace(r["passage"], r["text"], 1)
                    r["status"], r["adopted_at"] = "adopted", eid
                    self.briefing_history.append({"id": r["id"], "by": r["by"], "note": r["note"], "firm": True,
                                                  "adopted_at": eid})
                else:
                    r["status"] = "stale"             # the passage it quoted has changed since
        elif k == "revision_withdrawn":
            r = self.briefing_waiting.get(p.get("revision"))
            if r and r["by"] == a and r["status"] == "waiting":
                r["status"], r["adopted_at"] = "withdrawn", None
        elif k == "powered":                        # a seat saying again what powers it, after entry
            if pr and pr.state == IN:
                self._say_powered(pr, p.get("powered"), eid)
        elif k == "seat_powered":
            # The software says what powers a seat it runs that was invited before it said so (a field opened
            # by an earlier version): only the operator's software, and never over what a seat said itself.
            tgt = self.presences.get(p.get("id"))
            pw = clean_powered(p.get("powered"), said_by_seat=False)
            if a == "operator" and tgt is not None and pw and not tgt.powered_said and not (tgt.powered or {}).get("by") \
                    and not (tgt.powered or {}).get("route"):
                tgt.powered, tgt.powered_at = pw, eid
        elif k == "status":
            if pr and pr.state == IN and p.get("connection"):
                pr.hides_connection = p["connection"] == "hide"
            if pr and pr.state == IN and p.get("set"):
                pr.status = None if p.get("set") == "here" else p.get("set")
                pr.status_words = _line(p.get("words") or "")[:60] if p.get("set") in ("words", "away") else ""
        elif k == "hails_from":
            if pr and pr.state == IN and _line(p.get("from") or ""):
                pr.seat = pr.seat or f"{pr.name} | {pr.hails_from} | {pr.people}"      # as they were seated, kept
                pr.hails_from = _line(p["from"])[:200]
        elif k == "roles":
            if pr and pr.state == IN:
                pr.roles = [_line(r)[:ROLE_LENGTH] for r in (p.get("roles") or []) if _line(r)]
        elif k == "journal":
            if pr and p.get("text"):              # an entry its author erased has no words, and is not held
                j = self.journals.setdefault(a, _journal())
                j["entries"].append(eid)
                j["text"][eid] = p["text"]
                self.scoped[eid] = {"journal": a}
        elif k == "journal_access":
            if pr:
                j = self.journals.setdefault(a, _journal())
                j["open_to"] = [x for x in (p.get("open_to") or []) if x in self.presences and x != a]
                j["everyone"] = bool(p.get("everyone"))
                self.scoped[eid] = {"journal": a}
        elif k == "journal_edit":
            j = self.journals.setdefault(a, _journal()) if pr else None
            if j and p.get("entry") in j["entries"] and p.get("text"):
                j["edits"].setdefault(p["entry"], [{"ts": None, "text": j["text"][p["entry"]]}]).append({"id": eid, "ts": ts, "text": p["text"]})
                j["text"][p["entry"]] = p["text"]
            self.scoped[eid] = {"journal": a, "own": True}     # what an entry said before is its author's alone
        elif k == "journal_erase":
            j = self.journals.setdefault(a, _journal()) if pr else None
            if j and p.get("entry") in j["entries"]:
                j["entries"].remove(p["entry"])
                j["text"].pop(p["entry"], None)
                j["edits"].pop(p["entry"], None)
            self.scoped[eid] = {"journal": a}
        elif k == "play_tag":
            if pr and pr.state == IN and p.get("schema") and str(p.get("key") or "")[:2] in ("d:", "c:"):
                self.play_tags[eid] = {"id": eid, "by": a, "schema": _line(p["schema"])[:60],
                                       "schema_key": labels.normalize(p["schema"]), "key": p["key"]}
        elif k == "play_untag":
            t = self.play_tags.get(p.get("tag"))
            if t and t["by"] == a:                # only its tagger removes a tag
                del self.play_tags[p["tag"]]
        elif k == "offer":
            if pr and pr.state == IN and p.get("text"):
                self.offers[eid] = {"id": eid, "kind": "offer", "by": a, "text": p["text"],
                                    "status": "waiting", "note": "", "answered_at": None}
        elif k == "offer_answer":
            o = self.offers.get(p.get("offer"))
            if o and o["status"] == "waiting":
                o["status"], o["note"], o["answered_at"] = p.get("outcome", "declined"), p.get("note", ""), eid
        elif k == "narrator":
            self.narrator = None if p.get("kind") in (None, "none") else dict(p)
        elif k == "witness_publication":
            self.witness_published = dict(p) if p.get("where") else None
        elif k == "bard":                             # taking the role up, wishing to be next, answering the field, setting it down
            b, note = self.bard, p.get("note") or ""
            if pr and pr.state == IN and p.get("yes"):
                named = b["next"] if b["next"] and a in b["next"]["who"] else None
                if named:
                    named["who"].remove(a)
                    b["next"] = named if named["who"] else None
                    self._bard_is([x for x in b["who"] if x in named["chosen"]] + [a], eid, ts)
                elif not b["who"]:
                    self._bard_is([a], eid, ts)
                elif a not in b["who"]:
                    b["would"][a] = {"at": eid, "note": note}
                    self._bard_said(eid, ts, "would", by=a, note=note)
            elif pr and pr.state == IN:
                if a not in b["who"]:
                    self._bard_said(eid, ts, "not", by=a, note=note)
                self._bard_leaves(a, eid, ts, "down")
        elif k == "bard_stretch":                     # the software: a stretch has gathered, and is the bard's to tell
            self.bard["due"] = eid
        elif k == "bard_free":                        # the software: a second stretch gathered, and neither was told
            self._bard_free(eid, ts, p.get("why") or "untold")
        elif k == "telling":
            if pr is not None or a not in self.presences:     # a member's telling, or the software's own
                self.tellings.append({"id": eid, "by": a, **p})
                if p.get("circle") is None:
                    self.bard["due"] = None
                    if a in self.bard["who"]:
                        self._bard_said(eid, ts, "told", by=a, since=p.get("since"), upto=p.get("upto"))
                c = self.circles.get(p.get("circle")) if p.get("circle") is not None else None
                if c and c["private"]:
                    self.scoped[eid] = {"circle": c["id"]}
        elif k == "room_closed":
            self.closed_at = eid
        elif k == "room_reopened":
            self.closed_at = None
        elif k == "round":
            self.round = int(p.get("n") or self.round + 1)
            self.round_at = eid
        elif k == "budget":
            self.budget = float(p["usd"]) if p.get("usd") else None
            self.budget_at = eid
            self.runway = None               # a new budget starts the runway over
            for inv in self.model_invites.values():
                inv["short"] = ""            # and may hold back one more closing wake
        elif k == "runway":
            self.runway = {"id": eid, **p}
        elif k == "external_input":
            self.external_inputs.append({"id": eid, **p})
        elif k == "cost_alert":
            self.cost_alerts.append({"id": eid, **p})
        elif k == "operator_note":
            self.operator_notes.append({"id": eid, **p})
        elif k == "connector_error":
            if pr:
                pr.failures += 1
                if pr.failures >= UNREACHABLE_AFTER:
                    pr.unreachable = True
        elif k == "connector_ok":
            if pr:
                pr.failures, pr.unreachable = 0, False
        # -- channels: following, waking, pausing ----------------------------------------
        elif k == "follow":
            key = str(p.get("channel") or "")
            if pr and pr.state == IN and (key[:2] in ("d:", "c:", "p:") or key == "all") and key not in pr.follows:
                pr.follows.append(key)
        elif k == "unfollow":
            key = p.get("channel")
            if pr:
                pr.follows = [x for x in pr.follows if x != key]
                pr.written_in = [x for x in pr.written_in if x != key]   # unfollowing a channel you wrote in stops it waking you
        elif k == "wake_pref":
            if pr and pr.state == IN:
                for key in ("addressed", "replies", "written", "untold", "heartbeat"):
                    if isinstance(p.get(key), bool):
                        pr.wake[key] = p[key]
                if isinstance(p.get("breath"), (int, float)) and not isinstance(p.get("breath"), bool):
                    pr.wake["breath"] = float(p["breath"])          # 0: never
        elif k == "pause":
            if pr and pr.state == IN:
                secs = p.get("seconds")
                until = p.get("until") or (None if secs else "addressed")
                pr.pause = {"at": eid, "ts": ts, "until_ts": ts + float(secs) if secs else None,
                            "until": until, "in": p.get("in"), "note": p.get("note") or ""}
                self._bard_leaves(a, eid, ts, "paused")
        elif k in ("wake", "seen"):
            # the software's own record that someone was shown the field up to an entry: a model
            # woken, or a person opening their page, so no one is woken twice for the same news
            tgt = self.presences.get(p.get("presence"))
            if tgt:
                tgt.last_seen = max(tgt.last_seen, int(p.get("upto") or 0))
                if k == "wake":
                    tgt.last_wake_ts = ts
                    if tgt.state == IN:
                        tgt.turns += 1               # a wake is what an allowance counts
                        if tgt.turn_allowance and tgt.turns >= tgt.turn_allowance:
                            tgt.exhausted = True
        elif k == "wake_cut":                     # a wake's steps stopped before the funding held back for closing wakes
            tgt = self.presences.get(p.get("presence"))
            if tgt:
                tgt.last_cut = {"at": eid, "steps": int(p.get("steps") or 0), "why": p.get("why") or ""}
        elif k in ("domain_join", "domain_away"):
            pth = self.path(p.get("domain") or "")
            key = "d:" + pth
            if pr and pr.state == IN and pth:
                self._name_domain(p["domain"])
                inn = self.domain_in.setdefault(pth, [])
                if k == "domain_join":
                    if a not in inn:
                        inn.append(a)
                    if key not in pr.follows:
                        pr.follows.append(key)        # joining follows it
                else:
                    self.domain_in[pth] = [x for x in inn if x != a]
                    pr.follows = [x for x in pr.follows if x != key]          # stepping away unfollows it
                    pr.written_in = [x for x in pr.written_in if x != key]
        elif k == "domain_covenant":
            pth = self.path(p.get("domain") or "")
            if pr and pr.state == IN and pth:
                self._name_domain(p["domain"])
                self.domain_pages[pth] = {"text": p.get("text", ""), "by": a, "at": eid, "note": p.get("note", "")}
        # -- circles ----------------------------------------------------------------------
        elif k == "circle_form":
            if pr and pr.state == IN and _line(p.get("name")):
                for d in p.get("domains") or []:
                    self._name_domain(d)
                repair = None
                if p.get("repair"):
                    repair = {"harmed": a, "named": [], "surrogates": [], "through": {}, "status": "open",
                              "note": "", "status_at": eid, "widened_at": None}
                c = {"id": eid, "name": f"repair thread #{eid}" if repair else _line(p["name"])[:80],
                     "purpose": p.get("purpose") or "", "repair": repair,
                     "domains": [x for x in (self.path(d) for d in p.get("domains") or []) if x],
                     "by": a, "at": eid, "ts": ts, "private": False, "reason": "", "reason_by": None,
                     "reason_at": 0.0, "privacy_asked_at": None, "privacy_spans": [], "members": [], "spans": {},
                     "covenant": None, "last_words": eid, "last_words_ts": ts, "quiet_hours": float(QUIET_HOURS),
                     "cold_told": False, "dispersed_at": None, "questions": {}, "edit_wait": EDIT_WAIT, "was": [],
                     "versions": []}
                c["versions"].append({"name": c["name"], "purpose": c["purpose"], "by": a, "at": eid, "ts": ts})
                self.circles[eid] = c
                self._join(c, a, eid)
                if repair and f"c:{eid}" not in pr.follows:
                    pr.follows.append(f"c:{eid}")     # the person harmed hears what is said in it
                if p.get("private"):
                    self._set_private(c, True, eid, p.get("reason") or "", a, ts)
        elif k == "circle_join":
            c = self.circles.get(p.get("circle"))
            if pr and pr.state == IN and c and c["dispersed_at"] is None and not c["private"]:
                self._join(c, a, eid)
                for prop in self.awaiting.values():      # an ask they had not answered is answered by joining
                    if prop["circle"] == c["id"] and prop["kind"] == "admit" and prop["subject"] == a \
                            and prop["status"] == "waiting":
                        prop["yes"][a] = ""
                self._settle(c["id"], eid)
        elif k == "circle_leave":
            c = self.circles.get(p.get("circle"))
            if c and a in c["members"]:
                c["members"].remove(a)
                for span in c["spans"].get(a, []):
                    if span[1] is None:
                        span[1] = eid
                if not c["members"]:
                    c["dispersed_at"] = eid       # the last one out: the circle has dispersed; its words stay
                    for prop in self.awaiting.values():
                        if prop["circle"] == c["id"] and prop["status"] == "waiting":
                            prop["status"] = "dispersed"
                    for e in self.circle_edits.values():
                        if e["circle"] == c["id"] and e["status"] == "waiting":
                            e["status"], e["ended"] = "dispersed", eid
                else:
                    self._settle(c["id"], eid)
        elif k in ("circle_ask", "circle_knock"):
            c = self.circles.get(p.get("circle"))
            subject = p.get("presence") if k == "circle_ask" else a
            ok = bool(pr and pr.state == IN and c and c["dispersed_at"] is None and subject in self.presences
                      and subject not in c["members"])
            ok = ok and (a in c["members"] if k == "circle_ask" else c["private"])
            if ok:
                if c["private"]:
                    self.scoped[eid] = {"circle": c["id"], "also": [subject]}
                self.awaiting[eid] = {"id": eid, "circle": c["id"], "kind": "admit", "by": a, "subject": subject,
                                       "via": "ask" if k == "circle_ask" else "knock", "note": p.get("note") or "",
                                       "show_name": bool(p.get("show_name")), "as": p.get("as") or "",
                                       "yes": {a: ""}, "no": {},
                                       "status": "waiting", "ts": ts, "agreed_at": None}
                self._settle(c["id"], eid)
        elif k == "circle_edit":
            c = self.circles.get(p.get("circle"))
            change = {x: p[x] for x in ("name", "purpose", "wait") if x in p}
            if pr and pr.state == IN and change and c and a in c["members"] and c["dispersed_at"] is None and not c.get("repair"):
                old = self.circle_edits.get(p.get("replaces"))
                if old and old["status"] == "waiting" and old["by"] == a and old["circle"] == c["id"]:
                    old["status"], old["ended"] = "changed", eid
                self.circle_edits[eid] = {"id": eid, "circle": c["id"], "by": a, "change": change, "note": p.get("note") or "",
                                          "was": {"name": c["name"], "purpose": c["purpose"], "wait": c["edit_wait"]},
                                          "ts": ts, "since": ts, "comments": 0, "yes": {a: ""}, "no": {},
                                          "status": "waiting", "ended": None, "why": ""}
                if c["private"]:
                    self.scoped[eid] = {"circle": c["id"]}
        elif k in ("circle_edit_answer", "circle_edit_withdrawn", "circle_edited"):
            e = self.circle_edits.get(p.get("edit"))
            c = self.circles.get(e["circle"]) if e else None
            if e and c and c["private"] and k != "circle_edited":
                self.scoped[eid] = {"circle": c["id"]}    # its new name is everyone's to see; who said what of it is not
            if e and c and e["status"] == "waiting":
                if k == "circle_edited":
                    e["status"], e["ended"], e["why"] = "in effect", eid, p.get("why") or ""
                    if "name" in e["change"] and e["change"]["name"] != c["name"]:
                        c["was"] = [x for x in c["was"] if x != e["change"]["name"]] + [c["name"]]
                        c["name"] = e["change"]["name"]
                    c["purpose"] = e["change"].get("purpose", c["purpose"])
                    c["edit_wait"] = float(e["change"].get("wait") or c["edit_wait"])
                    if "name" in e["change"] or "purpose" in e["change"]:
                        c["versions"].append({"name": c["name"], "purpose": c["purpose"], "by": e["by"], "at": eid, "ts": ts})
                elif k == "circle_edit_withdrawn":
                    if a == e["by"] or p.get("why"):
                        e["status"], e["ended"], e["why"] = "withdrawn", eid, p.get("why") or p.get("note") or ""
                elif a in c["members"]:
                    if p.get("yes"):
                        e["yes"][a] = p.get("note") or ""
                        if e["no"].pop(a, None) is not None:
                            e["since"] = ts                # an objection taken back starts the wait again
                    elif p.get("reason"):
                        e["no"][a] = p["reason"]
                        e["yes"].pop(a, None)
        elif k == "circle_answer":
            prop = self.awaiting.get(p.get("to"))
            if prop and prop["status"] == "waiting" and a in self.circle_needs(prop):
                c = self.circles.get(prop["circle"])
                if c and c["private"]:
                    self.scoped[eid] = {"circle": c["id"], "also": [prop["subject"]] if prop.get("subject") else []}
                if p.get("yes"):
                    prop["yes"][a] = p.get("note") or ""
                    prop["no"].pop(a, None)
                elif p.get("reason") or prop["kind"] == "read":   # a no always has a reason, but to an ask to read it needs none
                    prop["no"][a] = p.get("reason") or ""
                    prop["yes"].pop(a, None)
                    if prop["kind"] == "read":
                        prop["status"] = "declined"   # an ask to read ends on a no; it may be asked again later
                self._settle(prop["circle"], eid)
        elif k in ("circle_read_ask", "circle_read_open"):
            # someone asks to read a private circle without joining it, with a reason; or a participant opens it to them
            c = self.circles.get(p.get("circle"))
            subject = a if k == "circle_read_ask" else p.get("presence")
            ok = bool(pr and pr.state == IN and c and c["dispersed_at"] is None and c["private"] and not c.get("repair")
                      and subject in self.presences and subject not in c["members"])
            ok = ok and (a in c["members"] if k == "circle_read_open" else True)
            if ok:
                self.scoped[eid] = {"circle": c["id"], "also": [subject]}
                self.awaiting[eid] = {"id": eid, "circle": c["id"], "kind": "read", "by": a, "subject": subject,
                                      "via": "ask" if k == "circle_read_ask" else "open",
                                      "note": p.get("reason") or p.get("note") or "", "yes": {} if k == "circle_read_ask" else {a: p.get("note") or ""},
                                      "no": {}, "status": "waiting", "ts": ts, "agreed_at": None}
                self._settle(c["id"], eid)
        elif k == "circle_read_close":
            c = self.circles.get(p.get("circle"))
            who = p.get("presence")
            if c and a in c["members"]:
                self.scoped[eid] = {"circle": c["id"], "also": [who]}
                r = c.setdefault("readers", {}).get(who)
                if r and r["open"]:
                    r["open"], r["closed_at"] = False, eid     # what was read stays read
                for x in self.awaiting.values():
                    if x["circle"] == c["id"] and x["kind"] == "read" and x["subject"] == who and x["status"] == "waiting":
                        x["status"] = "closed"
        elif k == "circle_read":
            c = self.circles.get(p.get("circle"))
            r = (c or {}).get("readers", {}).get(a)
            if c and r and r["open"]:
                self.scoped[eid] = {"circle": c["id"], "also": [a]}   # written into the circle, where its participants see it
                r["upto"] = eid
                r["reads"].append({"id": eid, "ts": ts})
        elif k == "journal_ask":
            j = self.journals.setdefault(p.get("journal"), _journal())
            if p.get("journal") in self.presences:
                self.scoped[eid] = {"journal": p["journal"], "also": [a]}
                j.setdefault("asks", []).append({"id": eid, "by": a, "reason": p.get("reason") or "", "ts": ts})
        elif k == "circle_question":
            c = self.circles.get(p.get("circle"))
            if pr and pr.state == IN and c and p.get("text"):
                c["questions"][eid] = {"id": eid, "by": a, "text": p["text"], "ts": ts, "replies": []}
        elif k == "circle_reply":
            for c in self.circles.values():
                q = c["questions"].get(p.get("question"))
                if q is not None and a in c["members"] and p.get("text"):
                    q["replies"].append({"id": eid, "by": a, "text": p["text"], "ts": ts})
        elif k == "instrument":
            name = _line(p.get("name"))[:80]
            if pr and pr.state == IN and name and p.get("purpose") in INSTRUMENT_PURPOSES:
                key = labels.normalize(name)
                v = {"id": eid, "key": key, "name": name, "by": a, "ts": ts, "purpose": p["purpose"],
                     "text": p.get("text") or "", "scope": dict(p.get("scope") or {"kind": "field"}),
                     "pause": float(p.get("pause_seconds") or 0.0), "note": p.get("note") or "",
                     # its own rule: how many yeses besides the raiser's, and whether an objection holds (by default, it does)
                     "friction": {"yes": int((p.get("rule") or {}).get("yes") or 0),
                                  "hold": bool((p.get("rule") or {}).get("hold", True))}}
                self.instrument_versions[eid] = v
                i = self.instruments.setdefault(key, {"key": key, "name": name, "status": "draft", "current": None,
                                                      "versions": [], "in_practice_at": None, "purpose": v["purpose"],
                                                      "text": v["text"], "scope": v["scope"], "pause": v["pause"],
                                                      "friction": dict(v["friction"])})
                i["versions"].append(eid)
                i["latest"] = eid
                if i["status"] != "in practice":         # a version not yet in practice is what the field reads of it
                    i.update({"name": name, "purpose": v["purpose"], "text": v["text"], "scope": v["scope"],
                              "pause": v["pause"], "friction": dict(v["friction"])})
        elif k == "iquestion":
            i = self.instruments.get(p.get("instrument"))
            if pr and pr.state == IN and i and i["status"] == "in practice":
                q = {"id": eid, "by": a, "ts": ts, "instrument": i["key"], "instrument_name": i["name"],
                     "version": i["current"], "purpose": i["purpose"], "question": p.get("question") or "",
                     "asked": list(p.get("asked") or []), "subject": p.get("subject"), "circle": p.get("circle"),
                     "decision": p.get("decision"), "refs": list(p.get("refs") or []), "adopt": p.get("adopt"),
                     "put_down": p.get("put_down"), "pause": i["pause"], "answers": {}, "status": "open",
                     "note": "", "answered_at": None, "kind": "question",
                     "effects": p.get("effects") if isinstance(p.get("effects"), dict) else None,
                     "friction": dict(i.get("friction") or {"yes": 0, "hold": True})}
                self.iquestions[eid] = q
                c = self.circles.get(q["circle"]) if q["circle"] is not None else None
                if c and c["private"]:
                    self.scoped[eid] = {"circle": c["id"], "also": [x for x in [q["subject"]] if x]}
        elif k == "iresponse":
            q = self.iquestions.get(p.get("question"))
            if q and pr and (a in q["asked"] or a == q.get("subject")) and q["status"] in ("open", "before the operator") \
                    and p.get("answer") in RESPONSES + ("withdrawn",):
                if p["answer"] == "withdrawn":
                    q["answers"].pop(a, None)
                else:
                    q["answers"][a] = {"answer": p["answer"], "reason": p.get("reason") or "", "at": eid}
                if q["id"] in self.scoped:
                    self.scoped[eid] = dict(self.scoped[q["id"]])
        elif k == "iquestion_withdrawn":
            q = self.iquestions.get(p.get("question"))
            if q and q["by"] == a and q["status"] in ("open", "before the operator"):
                q["status"], q["answered_at"] = "withdrawn", eid
        elif k == "iquestion_settled":             # its pause is over and its instrument's rule is met: the software carries it out
            q = self.iquestions.get(p.get("question"))
            if q and q["status"] == "open":
                if self.standing(q, among=q["asked"] + [x for x in [q.get("subject")] if x])["met"]:
                    q["status"], q["answered_at"] = "settled", eid
                    if q["purpose"] == "adopt":
                        if q.get("adopt") in self.instrument_versions:
                            self._bring_into_practice(q["adopt"], eid)
                        if q.get("put_down"):
                            self._put_down(q["put_down"], eid)
                    elif q["purpose"] == "separate":
                        self._separate(q, eid)
                    elif q.get("effects"):
                        self._carry_out(q["effects"], eid, ts, q)
        elif k == "iquestion_due":                 # an earlier version's: its pause was over, and it went before the operator
            q = self.iquestions.get(p.get("question"))
            if q and q["status"] == "open":
                q["status"] = "before the operator"
        elif k == "iquestion_answer":              # an earlier version's: the operator carried it out
            q = self.iquestions.get(p.get("question"))
            if q and q["status"] in ("open", "before the operator") and a == "operator":
                q["status"], q["note"], q["answered_at"] = "carried out", p.get("note") or "", eid
                if q["purpose"] == "adopt":
                    if q.get("adopt") in self.instrument_versions:
                        self._bring_into_practice(q["adopt"], eid)
                    if q.get("put_down"):
                        self._put_down(q["put_down"], eid)
                elif q["purpose"] == "separate":
                    self._separate(q, eid)
                elif q["purpose"] == "decide":
                    for ref in q["refs"]:
                        r = self.briefing_waiting.get(ref)
                        if r and r["status"] == "waiting" and (self.briefing or "").count(r["passage"]) == 1:
                            self.briefing = self.briefing.replace(r["passage"], r["text"], 1)
                            r["status"], r["adopted_at"] = "adopted", eid
                            self.briefing_history.append({"id": r["id"], "by": r["by"], "note": r["note"],
                                                          "firm": True, "adopted_at": eid})
        elif k == "repair_status":
            c = self.circles.get(p.get("circle"))
            if c and c.get("repair") and c["repair"]["harmed"] == a and p.get("status") in REPAIR_STATUSES:
                c["repair"].update({"status": p["status"], "note": p.get("note") or "", "status_at": eid})
                self.scoped[eid] = {"circle": c["id"]} if self.secret(c) else self.scoped.get(eid, {})
                if not self.scoped[eid]:
                    del self.scoped[eid]
        elif k == "repair_widen":
            c = self.circles.get(p.get("circle"))
            if c and c.get("repair") and c["repair"]["harmed"] == a and c["repair"]["widened_at"] is None:
                c["repair"]["widened_at"] = eid           # known to the field from here; what came before stays private
                self._set_private(c, False, eid, "", a, ts)
        elif k == "circle_privacy":
            c = self.circles.get(p.get("circle"))
            if pr and c and a in c["members"] and c["dispersed_at"] is None:
                want = bool(p.get("private"))
                if want == c["private"]:
                    if want and p.get("reason"):          # saying again why it stays private
                        c["reason"], c["reason_by"], c["reason_at"] = p["reason"], a, ts
                        c["privacy_asked_at"] = None
                else:                                     # a change binds everyone in it, so it needs every yes
                    self.awaiting[eid] = {"id": eid, "circle": c["id"], "kind": "privacy", "by": a,
                                           "private": want, "reason": p.get("reason") or "", "yes": {a: ""},
                                           "no": {}, "status": "waiting", "ts": ts, "agreed_at": None}
                    self._settle(c["id"], eid)
        elif k == "circle_covenant":
            c = self.circles.get(p.get("circle"))
            if pr and c and a in c["members"]:
                c["covenant"] = {"text": p.get("text", ""), "by": a, "at": eid, "note": p.get("note", "")}
                if c["private"]:
                    self.scoped[eid] = {"circle": c["id"]}
        elif k == "circle_quiet":
            c = self.circles.get(p.get("circle"))
            if pr and c and a in c["members"] and isinstance(p.get("hours"), (int, float)):
                c["quiet_hours"] = float(p["hours"])
        elif k == "harvest":
            c = self.circles.get(p.get("circle"))
            if pr and c and a in c["members"] and p.get("text"):
                if c["private"]:
                    self.scoped[eid] = {"circle": c["id"]}
                self.awaiting[eid] = {"id": eid, "circle": c["id"], "kind": "harvest", "by": a, "text": p["text"],
                                       "yes": {a: ""}, "no": {}, "status": "waiting", "ts": ts, "agreed_at": None}
                self._settle(c["id"], eid)
        elif k == "operator_read" and p.get("journal"):   # the operator opened a journal in the console
            j = self.journals.setdefault(p["journal"], _journal())
            j["read_by_operator"].append({"id": eid, "ts": ts, "note": p.get("note") or ""})
            self.scoped[eid] = {"journal": p["journal"]}
        elif k == "operator_read":                # the operator opened a private circle in the console
            c = self.circles.get(p.get("circle"))
            if c:
                c.setdefault("read_by_operator", []).append({"id": eid, "ts": ts, "note": p.get("note") or ""})
                self.scoped[eid] = {"circle": c["id"]}
        elif k == "circle_cold":                  # the software's once-per-quiet-stretch notice
            c = self.circles.get(p.get("circle"))
            if c:
                c["cold_told"] = True
        elif k == "circle_privacy_asked":         # the software asking a private circle why it stays private
            c = self.circles.get(p.get("circle"))
            if c:
                c["privacy_asked_at"] = ts
        # Everything about a repair thread is known only to those in it: its forming, its leavings,
        # where it stands. (What is already scoped, such as an ask, keeps its own readers.)
        if eid not in self.scoped and (k.startswith("circle_") or k in ("harvest", "repair_status", "follow", "unfollow")):
            c = self.circles.get(eid if k == "circle_form" else p.get("circle"))
            if c is None and k in ("follow", "unfollow") and str(p.get("channel") or "").startswith("c:"):
                c = self.circles.get(int(p["channel"][2:]) if p["channel"][2:].isdigit() else None)
            if c is not None and c.get("repair") and (self.secret(c) or k == "circle_form"):
                self.scoped[eid] = {"circle": c["id"]}
        # A recall, or a read, is shown to its asker and only them, as the participant instructions say:
        # what they looked for may be a private circle's word, or a memory since let go of.
        if k == "recall":
            self.scoped[eid] = {"self": a}
            sk = self.skills.get(p.get("query")) if p.get("from") == "skill" else None
            if sk is not None and pr is not None and sk.get("text"):
                # reading a skill to act on it is a use: counted for everyone, who read it known only for
                # "Say how it went" and to themselves (sketch 18). Its first use opens its debut.
                self._used(sk, a, eid, ts)
        # rejected / unparsed / note / recall: recorded for attribution, no state change.
        # propose / consent / revoke_consent / reflection: written by earlier versions' voting
        # machinery, which no longer exists. faq: earlier versions' standing answers, shown beside a
        # promise of personal replies that canned paragraphs kept; this field's are
        # `standing_answers`. All of these stay in those transcripts and change nothing.


    def _used(self, sk: Dict[str, Any], a: str, eid: int, ts: float) -> None:
        """A skill read, or a drafted tool called: counted for everyone; who, known only for "Say how it went"
        and to themselves. Its first use opens its debut."""
        sk["uses"] = sk.get("uses", 0) + 1
        sk["last_use_ts"] = ts
        if a not in sk.setdefault("users", []):
            sk["users"].append(a)
        if sk.get("debut") is None:
            sk["debut"] = {"since": eid, "since_ts": ts, "revisions": 0, "uses": 0, "settled": None, "again": False}
        if not sk["debut"].get("settled"):
            sk["debut"]["uses"] += 1

    def copies_of(self, draft: str) -> List[Dict[str, Any]]:
        """The running copies of a drafted tool, each offered by whoever runs it."""
        return [s for s in self.live_tools() if s.get("draft") == draft]

    def in_effort(self, pid: str, sk: Dict[str, Any]) -> bool:
        """Whether someone is in a skill's or tool draft's effort: they wrote a version of it, joined its
        domain (#skills / <name>, #tools / <name>), or wrote there."""
        pth = labels.path(sk.get("effort") or "")
        pr = self.presences.get(pid)
        return (pid in (sk.get("authors") or []) or pid in self.domain_in.get(pth, [])
                or (pr is not None and ("d:" + pth) in pr.written_in))

    def _in_effort(self, domain: str, who: str, pr: Optional["Presence"]) -> None:
        """Put someone in a domain or effort: by writing in it, or by starting or revising what is built there."""
        pth = labels.path(domain or "")
        if not pth:
            return
        inn = self.domain_in.setdefault(pth, [])
        if who not in inn:
            inn.append(who)
        if pr is not None and "d:" + pth not in pr.follows:
            pr.follows.append("d:" + pth)

    def _name_domain(self, label: str) -> None:
        """Remember how each domain in a label's path was first written, for the tree."""
        pth = ""
        for seg in labels.segments(label):
            q = (pth + "/" if pth else "") + labels.normalize(seg)
            pth = self.domain_alias.get(q, q)
            self.domain_names.setdefault(pth, seg)

    def _end_pauses(self, ev: Dict[str, Any]) -> None:
        """New words end the pauses that were waiting for them: being addressed or replied to, or
        news in what the paused participant follows. Only words they may read count."""
        p = ev["payload"]
        to = set(p.get("to") or [])
        target = self.contributions.get(p.get("target")) if p.get("target") is not None else None
        if target is not None:
            to.add(target["actor"])
        for m in self.members():
            if not m.pause or m.id == ev["actor"] or not self.readable(ev, m.id):
                continue
            if m.pause["until"] == "addressed" and m.id in to:
                m.pause = None
            elif m.pause["until"] == "news" and (self.in_channel(ev, m.pause["in"]) if m.pause.get("in")
                                                 else (m.id in to or self.follows(m, ev))):
                m.pause = None


def _journal() -> Dict[str, Any]:
    return {"entries": [], "text": {}, "edits": {}, "open_to": [], "everyone": False, "read_by_operator": []}


_HEADING = re.compile(r"^(?:#{1,6}\s+)?(?:\d+[.)]?\s+)(?P<title>[^\n.]{1,60}?)\s*$|^#{1,6}\s+(?P<md>[^\n]{1,60}?)\s*$", re.M)


def firm_ranges(text: str, titles) -> List[tuple]:
    """Where a briefing's firmer sections are: from a heading whose title is one of `titles` (such
    as "29 Maxims" in the Atlas) to the next heading."""
    want = {t.strip().lower() for t in titles or ()}
    if not want or not text:
        return []
    heads = [(m.start(), (m.group("title") or m.group("md") or "").strip().lower()) for m in _HEADING.finditer(text)]
    out = []
    for i, (at, title) in enumerate(heads):
        if title in want:
            out.append((at, heads[i + 1][0] if i + 1 < len(heads) else len(text)))
    return out


def touches_firm(text: str, passage: str, titles) -> bool:
    """Whether a quoted passage lies, even in part, in one of the briefing's firmer sections."""
    at = (text or "").find(passage)
    if at < 0:
        return False
    end = at + len(passage)
    return any(at < b and end > a for a, b in firm_ranges(text, titles))


def replay(events, upto: Optional[int] = None) -> RoomState:
    st = RoomState()
    for ev in events:
        if upto is not None and ev["id"] > upto:
            break
        st.apply(ev)
    return st
