# SPDX-License-Identifier: AGPL-3.0-or-later
"""The portal's data: what one viewer may read, as plain structures that a page or a terminal shows.

    inbox(st, log, viewer)      everything waiting on this person, newest first, each with the action that
                                already answers it
    agents(st, log, viewer)     every participant, people and models alike, with the agents each one brought
    runtime(st, log, viewer)    what powers the field and what it spends, and what its views carry
    activity(log, st, viewer)   what each participant did, day by day, and their work in the field's repository

These are pure functions over the field's state (model.RoomState) and its transcript (log.EventLog). The
viewer is a participant's id, or OPERATOR. Each returns only what that viewer may read: entries through
RoomState.readable, circles and repair threads through RoomState.knows, so a private circle's words, a
journal and a repair thread stay with the people they belong to. The operator holds the file, but reads
here as their own seat does (st.operator_presence), plus what waits on them as operator.

Everyone in the field sees a light status for each participant, made only from what they do in the open:
here (in the field, not pausing), pausing (with the note they left; a pause without a note is written
nowhere anyone reads, so to anyone else it shows as here), or away (left, or not yet entered). What the
software keeps for itself about a participant (whether it is awake, answering or active right now, when
and why it was woken, when it was last shown the field or used its seat link, what it follows, what may
wake it, its late answers, how many calls it took and how large they were) is read by no other
participant: SYSTEM_MEMBER tells every participant "No participant reads that note, and no one's silences
are counted." So it is shown here to the operator, who holds the file; to the participant themselves; and
to the person who powers an agent, who sees its wakes at their own terminal already. Everyone else sees
nothing made from those notes: a status that came on at a wake and went off at its participant's next act,
anywhere, would show the moment of the wake, a late answer, a silence, or an act in a private circle.

What the field spends is shown to a participant as time and shares: how long its funding lasts, once it is
running low, and, in whole percent of what the field has spent, their own share and that of each agent they
power, by model, with everyone else's together as one row that names no one. Another participant's share,
read look after look, would show when its calls were made and how large they were, its wakes and so its
silences; so it is theirs, as the notes above are. The field's total and each one's dollars are the
operator's, who funds it.

Nothing here writes, and there is no new way to act. Every item names an action that already exists
(POST /seat/<token>/post or /action for a participant, /op/<action> for the operator) with a template
for it. Nothing in an inbox holds anyone up: a request waits, and no, not now, or nothing are answers too.
"""
from __future__ import annotations

import re
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

from . import files, labels, prompts
from .log import EventLog
from .model import CONTRIBUTION_KINDS, ACTED_KINDS, BARD, IN, OPERATIONS, OUT, TOOL_ENTRY_KINDS, RoomState, a_turn, acts_as_model, connected, effects_words, price_words

OPERATOR = "operator"
TABS = ("inbox", "agents", "runtime", "activity", "chat", "docs", "hope", "map")
AWAKE_FOR = 300.0     # seconds after a wake during which an agent is shown as awake
ACTIVE_FOR = 60.0     # seconds after its own act, or after it was shown the field, during which it is active
WINDOW = 120.0        # seconds a woken model has to answer, unless the field's engine says otherwise
KEEP_NAMED = 50       # entries naming or answering a person, kept in their inbox until they reply
OWN_ROUTES = ("own-key", "own-plan", "free-tier", "local")
GATE_ORDER = ("INVITED", "ACCEPTED", "BRIEFED", "RECEIVED", "IN", "OUT")

KEPT_NOTE = ("Everyone in the field sees only whether a participant is here, pausing (with the note they left; a pause "
             "without a note is written nowhere anyone reads, so to anyone else it shows as here) or away; and, of someone "
             "who holds a seat link, whether a page or a program of theirs is connected (used the link in the last three "
             "minutes), unless they chose not to show it. Whether it "
             "is awake, answering or active right now, when and why it was woken, when it was last shown the field or "
             "used its seat link, what it follows, what may wake it, its late answers, and how many calls it took and "
             "how large they were are notes the software keeps for itself. No participant reads another's: they are "
             "shown only to the operator, who holds the file, to the participant themselves, and to the person who "
             "powers an agent. No one's silences are counted.")
SPEND_NOTE = ("Participants see what the field spends as time and shares, not as amounts: how long its funding lasts "
              "once it runs low, and, in whole percent of what the field has spent, their own share and that of each "
              "agent they power, by model, with everyone else's together as one row. Another participant's share, "
              "tokens and calls are not shown to them: looked at again and again, they would show when that "
              "participant's calls were made, which is the software's own note. The field's total and each one's "
              "dollars are shown only to the operator, who funds it. (Prices are stated in dollars where they apply: "
              "a tool's price a call, and, to a seat with an allowance, what it is billed per million prompt tokens.)")
KEPT_WHERE = "on your machine, when hope join runs the seat"
YOUR_SPEND = ("What a seat spends on its own key, plan or local model is not in the field's ledger. hope join keeps "
              "a tally of it on the machine that runs the seat, in its person's own config folder, and sends it "
              "nowhere; python3 -m hope usage there shows it. It reaches the field only if its person runs hope join "
              "with --share-usage, which posts a summary each day as an ordinary entry by the seat. (A seat held any "
              "other way, such as by Claude Code over its MCP address or on a Claude plan, is not tallied by hope.)")
GATE_WORDS = {
    "invitation": "You are invited to the field. Will you hear more? Hearing more commits you to nothing.",
    "delivery": "The field's documentation and the Atlas are here for you to read; say when you have received them.",
    "entry": "The entry question: do you enter the field?",
    "share": "The field has stopped. May your words be shown elsewhere? No answer means nothing of yours is shown.",
}
GATE_CHOICES = {"invitation": ["accept_invitation", "question", "decline"], "delivery": ["received", "decline"],
                "entry": ["opt_in", "decline"], "share": ["share", "decline"]}


# --------------------------------------------------------------------------- who is looking
def _who(st: RoomState, viewer: Optional[str]) -> Tuple[Optional[str], bool]:
    """(the participant whose eyes this is, whether the operator is looking). The operator reads as their
    own seat does, if they have entered through the gates; with none, only what everyone may read."""
    if viewer == OPERATOR:
        return st.operator_presence, True
    return viewer, False


def outside(st: RoomState, viewer: Optional[str], tab: str) -> Optional[Dict[str, Any]]:
    """For someone not in the field (at the gates, or gone), the field's roster, spend and activity are not
    theirs to read: the field has no watching from outside. Their inbox still shows a question put to them."""
    pid, op = _who(st, viewer)
    p = st.presences.get(pid) if pid else None
    if op or (p is not None and p.state == IN):
        return None
    return {"tab": tab, "state": "not_in_field", "error": "this is for participants in the field"}


def sees_kept(st: RoomState, pid: Optional[str], op: bool, p) -> bool:
    """Whether a viewer may see what the software keeps for itself about a participant (KEPT_NOTE)."""
    return op or (pid is not None and (p.id == pid or (p.powered or {}).get("by") == pid))


def told(st: RoomState, pid: Optional[str], op: bool, x: str) -> bool:
    """Whether the viewer may be told of this presence at all. Someone the operator invited who never entered
    (still at the gates, or who declined there) the field has not been told of, and is not named to it.
    Whoever is not a presence (the narrator, say) is the software's own."""
    p = st.presences.get(x)
    return p is None or p.joined_at is not None or bool(p.invited_by) or sees_kept(st, pid, op, p)


def brought_by(p) -> Optional[str]:
    """Who brought an agent, when a participant did: an agent of their own (invite own), or one reached by
    its A2A address. Lineage, never rank."""
    if (p.powered or {}).get("by"):
        return p.powered["by"]
    if p.invited_by and (p.invite or {}).get("kind") in ("own", "agent"):
        return p.invited_by
    return None


def _line(s: Any, n: int = 200) -> str:
    s = prompts.one_line(s)
    return s if len(s) <= n else s[:n - 3] + "..."


def _post(action: str, **template) -> Dict[str, Any]:
    """An answer that is an ordinary action, sent to the seat's /post (a participant's way to act)."""
    return {"via": "post", "action": action, "template": {"action": action, **template}}


def _op(action: str, **template) -> Dict[str, Any]:
    """An answer that is one of the operator's existing actions, sent to /op/<action>."""
    return {"via": "op", "action": action, "template": template}


def _kept_notes(log: EventLog, st: RoomState) -> Dict[str, Dict[str, Any]]:
    """From the software's own notes, per participant: its last wake (when, why), whether anything of its
    came after it (an answer, or a failure to reach it), whether its answer went late, how many did, when
    it was last shown the field (its page, or a view), and when it last acted, anywhere."""
    out: Dict[str, Dict[str, Any]] = {}
    blank = lambda: {"wake_id": None, "wake_ts": None, "why": None, "answered": False, "late": False,
                     "late_count": 0, "seen_ts": None, "acted_ts": None}
    for ev in log.iter():
        k, a, pl = ev["kind"], ev["actor"], ev["payload"]
        if a == "room" and k in ("wake", "late", "seen"):
            pid = pl.get("presence")
            if pid not in st.presences:
                continue
            n = out.setdefault(pid, blank())
            if k == "wake":
                n.update(wake_id=ev["id"], wake_ts=ev["ts"], why=pl.get("why"), answered=False, late=False)
            elif k == "late":
                n["late"], n["late_count"] = True, n["late_count"] + 1
            else:
                n["seen_ts"] = ev["ts"]
        elif a in st.presences:
            n = out.setdefault(a, blank())
            if n["wake_id"] is not None:
                n["answered"] = True
            if k in ACTED_KINDS:
                n["acted_ts"] = ev["ts"]
    return out


# --------------------------------------------------------------------------- inbox
def inbox(st: RoomState, log: EventLog, viewer: Optional[str], *, gate: Optional[dict] = None,
          private: Iterable[dict] = (), now: Optional[float] = None) -> Dict[str, Any]:
    """Everything waiting on this person, newest first. Each item: its kind, who asked, one plain line of
    what it is, the entry it is (if one is), the action that already answers it with a template, and
    whether it is new since they last looked. `gate` is the gate question put to their seat now (from
    rendezvous.pending) and `private` the words for them alone not yet read; the console passes both
    for a seat link's holder, and counts the words read only once their page says they opened them."""
    now = time.time() if now is None else now
    pid, op = _who(st, viewer)
    names = prompts.names_of(st)
    p = st.presences.get(pid) if pid else None
    seen = p.last_seen if p else 0
    items: List[Dict[str, Any]] = []
    top = st.last_event + 1

    def add(kind: str, what: str, order: int, *, entry: Optional[int] = None, by: Optional[str] = None,
            ts: Optional[float] = None, answer: Optional[dict] = None, new: Optional[bool] = None, **more):
        items.append({"kind": kind, "what": what, "entry": entry, "by": by,
                      "by_name": (names.get(by, by) if by in st.presences else ("the operator" if by == OPERATOR else by))
                      if by else None,
                      "ts": ts, "new": ((entry or 0) > seen) if new is None else new, "answer": answer,
                      "_order": order, **more})

    if gate and pid:
        kind = gate.get("kind")
        choices = GATE_CHOICES.get(kind, [])
        add("gate", GATE_WORDS.get(kind, "A question from the field."), top + 2, ts=gate.get("posted"), new=True,
            answer={"via": "action", "action": choices[0] if choices else None, "choices": choices,
                    "template": {"action": choices[0] if choices else None, "turn_id": gate.get("turn_id")},
                    "plain": "or plain words, as the seat's page takes them"},
            gate=kind, seconds_left=gate.get("seconds_left"),
            note="Silence is never taken as yes. Declining is a complete answer.")
    for w in private:
        add("for_you_alone", "Words for you alone, never written in the transcript.", top + 1, ts=w.get("ts"),
            new=True, text=w.get("text") or "")

    if p is not None and p.state == IN:
        _field_items(st, log, p, names, add)
    if op:
        _operator_items(st, log, names, add, now)

    items.sort(key=lambda x: -x["_order"])
    for x in items:
        del x["_order"]
    return {"tab": "inbox", "viewer": _viewer_json(st, pid, op), "upto": st.last_event, "count": len(items),
            "new": sum(1 for x in items if x["new"]), "items": items}


def _viewer_json(st: RoomState, pid: Optional[str], op: bool) -> Dict[str, Any]:
    p = st.presences.get(pid) if pid else None
    return {"id": pid, "name": p.name if p else None, "state": p.state if p else None, "operator": op,
            "runs_field": pid is not None and pid == st.operator_presence}


def _field_items(st: RoomState, log: EventLog, p, names: Dict[str, str], add) -> None:
    """What waits on a participant in the field: requests, namings and replies, circles, declarations,
    questions, the stewards' asks, the questions of those they invited, and what could not be done."""
    pid = p.id
    circles = {cid: c["name"] for cid, c in st.circles.items()}
    where = lambda ev: (f"circle {circles.get(ev['payload']['circle'], '?')}" if ev["payload"].get("circle") is not None
                        else (st.domain_display(st.path(st.label_of(ev))) or "the commons"))

    def reply(ev: Dict[str, Any]) -> Dict[str, Any]:
        # An answer goes where the entry it answers was written, never where its author happens to be looking:
        # words answering a private circle stay in it (and if they have left it, the field refuses the answer
        # rather than moving it into the open).
        chan = ({"circle": ev["payload"]["circle"]} if ev["payload"].get("circle") is not None
                 else {"channel": "d:" + st.path(st.label_of(ev))})
        return {**_post("contribute", reply_to=ev["id"], content="", **chan), "where": where(ev)}
    # Requests, and entries that name them or answer them, until they reply. A request holds up no one.
    requests = st.requests_for(pid)
    for ev in requests:
        who = names.get(ev["actor"], ev["actor"])
        add("request", f"{who} asks you, in {where(ev)}: {_line(ev['payload'].get('content'))}", ev["id"],
            entry=ev["id"], by=ev["actor"], ts=ev.get("ts"),
            answer=reply(ev), note="A request holds up no one. No, not now, or nothing are answers too.")
    news = st.news_for(pid, 0)
    taken = {ev["id"] for ev in requests}
    named = [ev for ev in st.unanswered(st.naming(news, pid), pid) if ev["id"] not in taken]
    taken |= {ev["id"] for ev in named}
    named_ids = {ev["id"] for ev in named}
    replies = [ev for ev in st.unanswered(st.replying(news, pid), pid) if ev["id"] not in taken]
    for ev in sorted(named + replies, key=lambda e: e["id"])[-KEEP_NAMED:]:
        who = names.get(ev["actor"], ev["actor"])
        if ev["payload"].get("announce"):
            kind, what = "named", f"{who} announced being approached or preyed upon, naming you: {_line(ev['payload'].get('content'))}"
        elif ev["id"] in named_ids:
            kind, what = "named", f"{who} named you in {where(ev)}: {_line(ev['payload'].get('content'))}"
        else:
            kind, what = "reply", f"{who} replied to you in {where(ev)}: {_line(ev['payload'].get('content'))}"
        add(kind, what, ev["id"], entry=ev["id"], by=ev["actor"], ts=ev.get("ts"), answer=reply(ev))
    # What waits in a circle for their yes or no (an admission, a harvest, a change of privacy).
    for x in sorted(st.awaiting.values(), key=lambda y: y["id"]):
        if x["status"] != "waiting" or pid not in st.circle_needs(x) or pid in x["yes"] or pid in x["no"]:
            continue
        c = st.circles.get(x["circle"]) or {}
        if c and not st.knows(c, pid):
            continue
        cname, by = _line(c.get("name", "?"), 80), names.get(x["by"], x["by"])
        note = f": {_line(x['note'])}" if x.get("note") else ""
        if x["kind"] == "admit" and x["subject"] == pid and c.get("repair"):
            role = {"named": "as the one it concerns", "surrogate": "as a surrogate, to speak for the one who opened it"
                    }.get(x.get("as"), "to listen, as someone they trust")
            kind, what = "repair_ask", f"{by} asks you into a repair thread, {role}{note}"
        elif x["kind"] == "admit" and x["subject"] == pid:
            kind, what = "circle_ask", f"{by} asks you into the circle {cname}{note}"
        elif x["kind"] == "admit":
            who = names.get(x["subject"], x["subject"])
            kind = "knock" if x.get("via") == "knock" else "circle_ask"
            what = (f"{who} knocks on {cname}" if kind == "knock" else f"{by} asks {who} into {cname}") + note
        elif x["kind"] == "harvest":
            kind, what = "harvest", f"{by} wrote a harvest for {cname}, to go to the field once everyone in it says yes: {_line(x['text'])}"
        elif x["kind"] == "read":
            who = names.get(x["subject"], x["subject"])
            kind = "read_ask"
            what = (f"{who} asks to read {cname} without joining it, because: {_line(x['note'])}" if x.get("via") == "ask"
                    else f"{by} would open {cname} to {who} to read{note}")
        else:
            kind, what = "privacy", f"{by} asks that {cname} become {'private' if x.get('private') else 'open'}"
        add(kind, what, x["id"], entry=x["id"], by=x["by"], ts=x.get("ts"), circle=f"c:{x['circle']}",
            answer=_post("answer", to=x["id"], yes=True, reason=""),
            note=("It opens on every participant's yes. No, or silence, keeps it closed; a no needs no reason. Each reading is written here."
                  if kind == "read_ask" else "A no needs a reason; silence is never a yes."))
    # Changes to a circle they are in. Unlike the above, these need no answer: like a declaration, an edit
    # goes ahead after its wait unless someone objects.
    for e in st.circle_edits.values():
        c = st.circles[e["circle"]]
        if e["status"] != "waiting" or pid not in c["members"]:
            continue
        held, cname = st.edit_held(e), _line(c["name"], 80)
        if e["by"] == pid:
            for m, why in held.items():
                add("edit_held", f"{names.get(m, m)} objects to your edit of {cname}: {_line(why)}", e["id"], entry=e["id"], by=m,
                    ts=e["ts"], circle=f"c:{c['id']}", answer=_post("withdraw_edit", edit=e["id"], note=""),
                    note="It waits until they take the objection back, or you change the edit or take it back.")
        elif pid not in e["yes"] and pid not in e["no"]:
            when = "held by an objection" if held else f"takes effect at {prompts.clock_time(st.edit_due(e))}"
            add("circle_edit", f"{names.get(e['by'], e['by'])} is changing {cname}, {when}: {prompts.edit_words(e['change'], e['was'])}",
                e["id"], entry=e["id"], by=e["by"], ts=e["ts"], circle=f"c:{c['id']}", answer=_post("answer", to=e["id"], yes=True, reason=""),
                note="It needs no answer. An objection holds it, and has a reason.")
    j = st.journals.get(pid) or {}
    for ask in j.get("asks") or []:
        if ask["by"] in (j.get("open_to") or []) or j.get("everyone") or ask["by"] not in st.presences:
            continue
        add("journal_ask", f"{names.get(ask['by'], ask['by'])} asks to read your journal, because: {_line(ask['reason'])}",
            ask["id"], entry=ask["id"], by=ask["by"], ts=ask.get("ts"),
            answer=_post("journal", open_to=[*(j.get("open_to") or []), ask["by"]]),
            note="Only you answer. Opening it lets them read it until you close it again; saying nothing keeps it closed.")
    for c in st.live_circles():
        if pid not in c["members"]:
            continue
        for q in c["questions"].values():
            if not q["replies"] and q["by"] != pid:
                add("circle_question", f"{names.get(q['by'], q['by'])} asks the circle {_line(c['name'], 80)}: {_line(q['text'])}",
                    q["id"], entry=q["id"], by=q["by"], ts=q.get("ts"), answer=_post("reply_circle", question=q["id"], text=""))
    # Declarations and revisions to a pinned section, open for their response.
    for d in sorted(st.declarations.values(), key=lambda y: y["id"]):
        if d["status"] == "announced" and "answers" in d and d["by"] != pid and pid not in d["answers"]:
            add("declaration", f"{names.get(d['by'], d['by'])} declares, taking effect at {prompts.clock_time(d['due_ts'])}: "
                               f"{_line(d['text'])}", d["id"], entry=d["id"], by=d["by"], ts=d.get("ts"),
                answer=_post("respond", to=d["id"], answer="yes", reason=""),
                note="yes, stand aside, or object (with a reason); saying nothing is never a yes.")
    for r in sorted(st.briefing_waiting.values(), key=lambda y: y["id"]):
        if r["status"] == "waiting" and r["by"] != pid and pid not in r["answers"]:
            add("revision", f"{names.get(r['by'], r['by'])} revises a pinned section of the Atlas: {_line(r['note'])}",
                r["id"], entry=r["id"], by=r["by"], ts=r.get("ts"), answer=_post("respond", to=r["id"], answer="yes", reason=""))
    for q in sorted(st.iquestions.values(), key=lambda y: y["id"]):
        if q["status"] != "open" or pid in q["answers"] or not (pid in q["asked"] or pid == q.get("subject")):
            continue
        if not st.readable({"id": q["id"], "actor": q["by"], "payload": {}}, pid):
            continue
        add("question", f"{names.get(q['by'], q['by'])} asks, under the instrument {_line(q['instrument_name'], 80)}: "
                        f"{_line(q['question'])}", q["id"], entry=q["id"], by=q["by"], ts=q.get("ts"),
            answer=_post("respond", to=q["id"], answer="yes", reason=""),
            note="yes, stand aside, or object (with a reason); saying nothing is never a yes.")
    # The field's asks of its stewards, and a move.
    ask = st.steward_asks.get(pid)
    if ask:
        d = st.declarations.get(ask.get("from")) or {}
        add("steward", "The field asks you to keep a copy of its record, as one of its stewards.", ask["at"],
            entry=ask["at"], by=d.get("by"), ts=ask.get("ts"), answer=_post("steward", yes=True, reason=""))
    nxt = st.bard["next"]
    if nxt and pid in nxt["who"]:
        d = st.declarations.get(nxt["from"]) or {}
        add("bard_next", "The field names you its bard. It takes your own yes.", nxt["at"], entry=nxt["at"], declaration=nxt["from"], by=d.get("by"), ts=nxt.get("ts"),
            answer=_post("bard", yes=True, note=""))
    if pid in st.bard["who"] and st.bard["due"]:
        n = len(st.untold())
        add("bard_tell", f"{n} entries no one has told yet: yours to tell, as the field's bard.", st.bard["due"], entry=st.bard["due"],
            ts=(log.get(st.bard["due"]) or {}).get("ts"), answer=_post("tell", story=""))
    if st.host_ask and st.host_ask.get("to") == pid:
        d = st.declarations.get(st.host_ask.get("from")) or {}
        add("host", "The field asks you, its steward, to host it at your machine.", st.host_ask["at"],
            entry=st.host_ask["at"], by=d.get("by"), ts=st.host_ask.get("ts"),
            answer=_post("host", yes=True, **{"for": "30d"}, note=""))
    if st.moving and pid not in (st.travel.get("mine") or []):
        add("moving", "The field is moving to another machine: what of yours goes with it is yours to say. "
                      "Nothing private goes without your yes.", st.moving["yes_at"], entry=st.moving["yes_at"],
            ts=st.moving.get("yes_ts"), answer=_post("travel", mine=True, yes=True))
    # Questions from the people they invited, asked at the invitation.
    asked_at: Dict[str, Dict[str, Any]] = {}
    for ev in log.iter(kind="question"):
        asked_at[ev["actor"]] = ev
    for q in st.presences.values():
        if q.invited_by != pid:
            continue
        waiting = [text for text, ans in q.questions if ans is None]
        if waiting:
            ev = asked_at.get(q.id) or {}
            add("invitee_question", f"{q.name}, whom you invited, asks: {_line(waiting[-1])}", ev.get("id") or 0,
                entry=ev.get("id"), by=q.id, ts=ev.get("ts"), answer=_post("answer_question", presence=q.id, text=""))
    # What could not be done of what they last sent.
    for ev in [e for e in st.recent if e["actor"] == pid and e["kind"] == "rejected" and e["id"] > (p.last_seen or 0) - 50][-3:]:
        add("not_done", f"Not done: {_line(ev['payload'].get('why'), 300)}", ev["id"], entry=ev["id"], by=pid, ts=ev.get("ts"))


def _operator_items(st: RoomState, log: EventLog, names: Dict[str, str], add, now: float) -> None:
    """What waits on the operator: questions at the invitation gate, what the field asked their help with,
    offers, a pause the field may not be able to end itself, a closed field, and funding."""
    waiting = [q for q in st.presences.values() if any(a is None for _, a in q.questions)]
    asked_at: Dict[str, Dict[str, Any]] = {}
    if waiting:
        for ev in log.iter(kind="question"):
            asked_at[ev["actor"]] = ev
    for q in waiting:
        ev = asked_at.get(q.id) or {}
        text = [t for t, a in q.questions if a is None][-1]
        add("gate_question", f"{q.name} asks, at the invitation: {_line(text)}", ev.get("id") or 0, entry=ev.get("id"),
            by=q.id, ts=ev.get("ts"), answer=_op("answer", presence=q.id, text=""),
            also=[_op("answer_many", text="", presences=[x.id for x in waiting])] if len(waiting) > 1 else [],
            note="They are asked again on the next open, with your answer.")
    for w in st.waiting_on_operator():
        if w["kind"] == "bridge":
            add("bridge", f"The field asks your help (declared by {names.get(w['by'], w['by'])}): {_line(w['text'], 300)}",
                w["id"], entry=w["id"], by=w["by"], answer=_op("bridge", id=w["id"], outcome="done", note=""),
                note="done, or not_yet with what stops you. You help; you approve nothing.")
        else:
            add("offer", f"{names.get(w['by'], w['by'])} offers the field: {_line(w['text'], 300)}", w["id"], entry=w["id"],
                by=w["by"], answer=_op("offer", id=w["id"], outcome="accept", note=""), note="accept or decline, with a note.")
    for i in st.invites_waiting():
        add("invite", f"{names.get(i['by'], i['by'])} would invite {i['model']} from {i['label']}, {a_turn(i['per_turn'])}. "
                      + prompts.sentence(i["needs"]["why"]), i["id"], entry=i["id"], by=i["by"], ts=i["ts"], needs=i["needs"]["kind"],
            text="" if i["text"].strip().rstrip(".") == f"Invite {i['model']}" else _line(i["text"], 300), said=i["notes"][-1:],
            answer=_op("budget", usd=st.budget, note="") if i["needs"]["kind"] == "budget" else _op("invite_answer", id=i["id"], outcome="can", note=""),
            note="can, or not_now with why. You say whether you can fund it; whether it is wanted is the field's to say.")
    fp = st.field_pause
    if fp and not fp.get("until_ts") and not fp.get("moving"):
        add("field_pause", f"The field is pausing its wakes until it resumes, by its own declaration (#{fp.get('from')}). "
                           f"If it cannot end the pause itself, resuming is yours to bridge.", fp.get("at") or 0,
            entry=fp.get("at"), ts=fp.get("ts"), answer=_op("resume", note=""))
    if st.closed_at is not None and not st.moved:
        add("closed", "The field is closed, by its own declaration. If its participants ask, you may open it again.",
            st.closed_at, entry=st.closed_at, answer=_op("reopen", note=""))
    if st.wakes_asks and st.closed_at is None:       # cleared once the wakes start again
        who = [names.get(x, x) for x in st.wakes_asks]
        last = max(st.wakes_asks.values(), key=lambda a: a["at"])
        add("wakes_ask", f"{', '.join(who)} {'asks' if len(who) == 1 else 'ask'} you to start the wakes."
            + (f" “{_line(last['note'], 200)}”" if last["note"] else ""), last["at"], entry=last["at"], ts=last["ts"],
            answer={"via": "op", "action": "phase", "template": {"phase": "run"}}, asked=len(who))
    rw = st.runway or {}
    if rw:
        state = "ended" if rw.get("ended") else "closing" if rw.get("closing") else "low"
        words = {"ended": "The field's funding is spent: models are no longer woken.",
                 "closing": "The field's funding allows one more wake for each model, its closing wake.",
                 "low": "The field's funding is running low; every view counts down the time it lasts."}[state]
        add("runway", words, rw.get("id") or 0, entry=rw.get("id"), ts=rw.get("at"),
            answer=_op("budget", usd=st.budget, note=""), runway=state)
    if st.cost_alerts and (st.cost_alerts[-1].get("id") or 0) > (st.budget_at or 0):
        # a spend alert waits until a budget is set after it, which is the answer it offers
        a = st.cost_alerts[-1]
        add("cost_alert", _line(a.get("message") or f"The field has spent ${float(a.get('total_usd') or 0):.2f}.", 300),
            a.get("id") or 0, entry=a.get("id"), answer=_op("budget", usd=st.budget, note=""))


# --------------------------------------------------------------------------- agents
def agents(st: RoomState, log: EventLog, viewer: Optional[str], *, polled: Optional[Dict[str, float]] = None,
           now: Optional[float] = None, window: float = WINDOW) -> Dict[str, Any]:
    """Every participant, people and models alike: where they are at the gates, who brought them, what
    powers them, their roles, and, for everyone, a light status: here, pausing (with the note they left) or
    away. Agents a participant brought are listed under them. For whoever may see it (KEPT_NOTE), and no one
    else: whether it is awake (woken within the last five minutes), answering (an answer to a wake on its
    way) and active (answering, or it acted, anywhere, or was shown the field, within the last minute: a page
    left open, or a program waiting for news, is not activity); what it follows and what may wake it; its
    last wake and why; when it was last shown the field and when its seat link was last used; and late
    answers. No status made from those notes is shown to anyone else: one that came on at a wake and went off
    at its participant's next act would show the wake's moment, a late answer, a silence or an act in a
    private circle. `polled` is when each seat link was last used (rendezvous.polled), by anything at all,
    which only the console process knows."""
    if outside(st, viewer, "agents"):
        return outside(st, viewer, "agents")
    now = time.time() if now is None else now
    pid, op = _who(st, viewer)
    names = prompts.names_of(st)
    notes = _kept_notes(log, st)
    polled = polled or {}
    # A model the field itself runs says nothing of what powers it: its calls in the ledger, on a model other
    # than a person's own seat (engine.HUMAN_TEMPO: a terminal, or a seat link), are what show it is one.
    from .engine import HUMAN_TEMPO
    run_here = {pres for pres, model, *_ in log.cost_by_presence_and_model() if model not in HUMAN_TEMPO}
    rows: Dict[str, Dict[str, Any]] = {}
    for p in st.presences.values():
        joined = p.joined_at is not None
        by = brought_by(p)
        if not told(st, pid, op, p.id):
            continue      # someone the operator invited who never entered: the field has not been told of them
        kept = sees_kept(st, pid, op, p)
        # Here, pausing or away: what anyone in the field may know of a participant. A pause shows as one only
        # with the note they left for the field; without one it is written nowhere anyone reads (SYSTEM_MEMBER).
        pausing = p.state == IN and bool(p.pause) and not (p.pause.get("until_ts") and now >= p.pause["until_ts"])
        noted = pausing and bool((p.pause or {}).get("note"))
        shown_pausing = noted or (pausing and kept)
        row: Dict[str, Any] = {
            "id": p.id, "name": p.name, "state": p.state, "joined": joined,
            "kind": "model" if acts_as_model(p) or (p.powered or {}).get("route") or p.id in run_here else "person",
            "roles": list(p.roles), "powered": {k: v for k, v in (p.powered or {}).items()} or None,
            "powered_words": prompts.powered_label(p.powered, names) or None,
            "brought_by": by, "brought_by_name": names.get(by) if by else None,
            "invited_by": p.invited_by, "invited_by_name": names.get(p.invited_by) if p.invited_by else None,
            "runs_the_software": p.id == st.operator_presence, "steward": p.id in st.stewards,
            "presence": "away" if p.state != IN or (p.status == "away" and not shown_pausing) else "pausing" if shown_pausing else "here",
            "status_words": p.status_words if p.state == IN and p.status in ("words", "away") and not shown_pausing else None,
            "connected": connected(p, polled, now),
            "pausing": shown_pausing,
            "pause_note": p.pause["note"] if noted else None,
            "brought": [],
        }
        if joined:
            row.update({"hails_from": p.hails_from, "people": p.people})
        if p.id == pid:
            row["hides_connection"] = p.hides_connection
        if kept:
            n = notes.get(p.id) or {}
            wake_ts = n.get("wake_ts")
            in_flight = bool(wake_ts) and not n.get("answered") and (now - wake_ts < window or n.get("late"))
            # active: its own doing, never a page or a program that only waits for news on its behalf
            lately = max(n.get("acted_ts") or 0.0, n.get("seen_ts") or 0.0)
            why = n.get("why")
            row.update({
                "follows": [k for k in p.follows if _knows_key(st, k, pid, op)],
                "wake": dict(p.wake),
                "awake": bool(wake_ts) and now - wake_ts < AWAKE_FOR,
                "active": in_flight or (bool(lately) and now - lately < ACTIVE_FOR),
                "answering": in_flight,
                "last_wake_ts": wake_ts, "last_wake_why": why,
                "last_wake_words": _why_words(why, p, pid) if why else None,
                "late": bool(n.get("late")) and not n.get("answered"), "late_answers": n.get("late_count", 0),
                "last_looked_ts": n.get("seen_ts"),
                "link_used_ts": polled.get(p.id) or None,
            })
        rows[p.id] = row
    top: List[Dict[str, Any]] = []
    order = lambda r: (GATE_ORDER.index(r["state"]) if r["state"] in GATE_ORDER else 9, r["name"].lower())
    for r in sorted(rows.values(), key=order):
        parent = r["brought_by"]
        (rows[parent]["brought"] if parent in rows and parent != r["id"] else top).append(r)
    return {"tab": "agents", "viewer": _viewer_json(st, pid, op), "upto": st.last_event, "agents": top,
            "count": len(rows), "note": KEPT_NOTE}


def _tool_words(ev: Dict[str, Any], most: int = 1500) -> str:
    """What a use of a tool sent, or the beginning of what came back (the whole of it is one "read" away)."""
    p = ev["payload"]
    if ev["kind"] == "tool_result":
        words = str(p.get("text") or "")
        return words if len(words) <= most else words[:most].rstrip() + "…"
    sent = p.get("arguments")
    if isinstance(sent, dict):
        sent = str(next(iter(sent.values()))) if len(sent) == 1 else ", ".join(f"{k}: {v}" for k, v in sent.items())
    return str(sent or "")[:most]


def _knows_key(st: RoomState, key: str, pid: Optional[str], op: bool) -> bool:
    """A followed channel the viewer may know of: every domain and circle, except a repair thread."""
    if not key.startswith("c:"):
        return True
    try:
        c = st.circles.get(int(key[2:]))
    except ValueError:
        return False
    return bool(c) and st.knows(c, pid)


def _why_words(why: str, p, pid: Optional[str]) -> str:
    """Why it was last woken, in plain words: to itself as its view says it, to anyone else by its name."""
    if p.id == pid:
        return prompts.WHY.get(why, why)
    from .join import WHY_FOR_PERSON
    said = WHY_FOR_PERSON.get(why)
    return said.format(n=p.name) if said and why != "turned" else (
        f"{p.name}'s person asked it to take a turn" if why == "turned" else why)


# --------------------------------------------------------------------------- runtime
def runtime(st: RoomState, log: EventLog, viewer: Optional[str], *, now: Optional[float] = None,
            linger: Optional[int] = None, linger_budget: Optional[int] = None,
            operator: Optional[Dict[str, Any]] = None, runway: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """What powers the field and what it spends: the providers and models in use, the field's spend by
    participant and by model, the memories against the space each view gives them, the budget for people's
    lingering words, and the size of each last wake (for whoever may see wakes). A participant sees the
    spend as time and shares (SPEND_NOTE): how long the funding lasts once it runs low, and, in whole
    percent of what the field has spent, their own share and that of each agent they power, by model and
    with its tokens and calls, and everyone else's together as one row that names no one (_shares). Never
    the field's dollars. The operator sees all of it exactly, in dollars too (total, rate, a typical call,
    each participant and model), and the phase and the budget. Every list is in order of name, never of
    spend. `operator` is the console's phase state; `runway` is what every view says about funding now
    (Room.runway_now)."""
    from .report import spend_json
    if outside(st, viewer, "runtime"):
        return outside(st, viewer, "runtime")
    now = time.time() if now is None else now
    pid, op = _who(st, viewer)
    names = prompts.names_of(st)
    who = lambda x: {"id": x, "name": names.get(x, x)}
    providers: Dict[Tuple[str, str], List[str]] = {}
    for p in st.members():
        if p.powered and p.powered.get("route"):
            providers.setdefault((p.powered["route"], prompts.one_line(p.powered.get("provider") or "")), []).append(p.id)
    total = log.total_cost()
    if op:
        # the operator, who funds the field, sees it all, exactly and in dollars
        on: Dict[str, List[str]] = {}
        by_model: Dict[str, List[str]] = {}
        for pres, model, _, _, _, _ in log.cost_by_presence_and_model():
            on.setdefault(model, []).append(pres)
            by_model.setdefault(pres, []).append(model)
        share = lambda usd: 100.0 * (usd or 0.0) / total if total > 0 else 0.0
        models = [{"model": m, "prompt_tokens": pt or 0, "completion_tokens": ct or 0, "share_percent": share(usd),
                   "usd": usd or 0.0, "calls": n, "participants": [who(x) for x in on.get(m, [])]}
                  for m, pt, ct, usd, n in log.cost_by_model()]
        people = [{**who(pres), "prompt_tokens": pt or 0, "completion_tokens": ct or 0, "share_percent": share(usd),
                   "usd": usd or 0.0, "calls": n, "models": by_model.get(pres, [])}
                  for pres, _, pt, ct, usd, n in log.cost_by_presence()]
    else:
        models, people = _shares(st, log, pid, total, who)
    # in order of name: a list in order of spend would rank people, and the field ranks no one
    models.sort(key=lambda m: (2 if m.get("unnamed") else 1 if m.get("tools") else 0, m["model"].lower()))
    people.sort(key=lambda r: (bool(r.get("unnamed")), r["name"].lower()))
    spend = spend_json(log, budget=st.budget)
    rw = st.runway or {}
    funding = {"budget_set": bool(st.budget),
               "state": "ended" if rw.get("ended") else "closing" if rw.get("closing") else "low" if rw else None,
               "words": funding_words(st, runway),
               "notice_at": rw.get("id")}
    if rw and runway:
        # the same countdown every view shows, in time or in wakes, never in money
        funding.update({k: runway[k] for k in ("seconds_left", "wakes_left") if runway.get(k) is not None})
    held = sorted(st.memories.values(), key=lambda m: -m["id"])
    fit, used = 0, 0
    for m in held:
        used += len(m.get("text") or "")
        if used > prompts.MEMORY_VIEW_BUDGET:
            break
        fit += 1
    notes = _kept_notes(log, st)
    wakes = []
    for p in st.presences.values():
        n = notes.get(p.id) or {}
        if n.get("wake_ts") and sees_kept(st, pid, op, p):
            first = log.first_call_since(p.id, n["wake_ts"])
            wakes.append({**who(p.id), "at": n["wake_ts"], "why": n.get("why"),
                          "model": first[0] if first else None, "prompt_tokens": first[1] if first else None})
    out: Dict[str, Any] = {
        "tab": "runtime", "viewer": _viewer_json(st, pid, op), "upto": st.last_event,
        "providers": [{"route": r, "provider": prov or None, "participants": [who(x) for x in xs]}
                      for (r, prov), xs in sorted(providers.items())],
        "models": models,
        "spend": {"funding": funding, "words": SPEND_NOTE,
                  "shares": "percent of what the field has spent" + ("" if op else ", in whole percent"),
                  **({"total_usd": spend["total_usd"], "rate_usd_per_minute": spend["rate_usd_per_minute"],
                      "typical_call_usd": spend["typical_call_usd"]} if op else {})},
        "by_participant": people,
        "memory": {"held": len(held), "chars": sum(len(m.get("text") or "") for m in held),
                   "view_budget": prompts.MEMORY_VIEW_BUDGET, "in_each_view": fit,
                   "words": "Memories are shown in every view newest first while they fit; the rest are reached by recall."},
        "linger": {"messages": linger if linger is not None else prompts.LINGER_MESSAGES,
                   "budget": linger_budget if linger_budget is not None else prompts.LINGER_BUDGET,
                   "words": "A person's latest words in a channel stay in full in models' views for this many messages "
                            "there, within this many characters a view, newest first."},
        "last_wakes": wakes,
        "note": KEPT_NOTE,
    }
    p = st.presences.get(pid) if pid else None
    if p is not None:
        # their own seat on its own key, plan or machine, and every agent they power
        own = [q for q in st.presences.values() if (q.powered or {}).get("by") == pid
               or (q.id == pid and (q.powered or {}).get("route") in OWN_ROUTES)]
        if own:
            # hope join keeps the tally; a seat held any other way (Claude Code over MCP, say) has none
            out["your_spend"] = {"kept": KEPT_WHERE, "seats": [who(q.id) for q in own], "words": YOUR_SPEND}
    if op:
        out["operator"] = {"phase": (operator or {}).get("phase"), "busy": bool((operator or {}).get("busy")),
                           "budget_usd": st.budget, "remaining_usd": spend.get("remaining_usd"),
                           "seconds_left": spend.get("seconds_left"),
                           "words": "Only you see this section. The budget is the one control you hold over the field."}
    return out


def _shares(st: RoomState, log: EventLog, pid: Optional[str], total: float,
            who) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """The field's spend as a participant sees it (SPEND_NOTE). Another participant's share, read look after
    look, would show when its calls were made and how large they were: its wakes, and so its silences, which
    are the software's own notes (KEPT_NOTE). So a participant sees the share, tokens and calls of whoever
    they may see those notes for (themselves, and an agent they power), by model, with a tool's charges as
    one row; and everyone else's together, as one row that names no one, whoever they are (someone still at
    the gates among them). Shares are whole percent, so no exact share can be divided by a stated price to
    give the field's dollars."""
    from .engine import HUMAN_TEMPO       # a person's own seat, which is not a model
    may = lambda x: (lambda p: p is None or sees_kept(st, pid, False, p))(st.presences.get(x))
    models: Dict[str, Dict[str, Any]] = {}
    people: Dict[str, Dict[str, Any]] = {}
    rest, others = 0.0, False
    for pres, m, pt, ct, usd, n in log.cost_by_presence_and_model():
        if not may(pres):
            rest, others = rest + (usd or 0.0), True
            continue
        tool = m.startswith("tool:")         # a tool's charges are not a model's
        key = "tools" if tool else m
        r = people.setdefault(pres, {**who(pres), "_usd": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
                                     "calls": 0, "models": []})
        r["_usd"] += usd or 0.0
        r["prompt_tokens"] += pt or 0
        r["completion_tokens"] += ct or 0
        r["calls"] += n or 0
        if m in HUMAN_TEMPO and not usd:
            continue
        if key not in r["models"]:
            r["models"].append(key)
        row = models.setdefault(key, {"model": key, "_usd": 0.0, "participants": [],
                                      **({"tools": True, "words": "tools, each priced where it is attached"} if tool
                                         else {"prompt_tokens": 0, "completion_tokens": 0})})
        row["_usd"] += usd or 0.0
        if not tool:
            row["prompt_tokens"] += pt or 0
            row["completion_tokens"] += ct or 0
        if pres not in [x["id"] for x in row["participants"]]:
            row["participants"].append(who(pres))
    model_rows, people_rows = list(models.values()), list(people.values())
    for r in people_rows:
        r["models"].sort()
    if others:
        model_rows.append({"model": "everyone else's, together", "unnamed": True, "_usd": rest, "participants": [],
                           "words": "what every other participant was run on, and their tools, as one share"})
        people_rows.append({"id": None, "name": "everyone else, together", "unnamed": True, "_usd": rest, "models": [],
                            "words": "each one's share is theirs; together they are one row"})
    _whole(model_rows, total)
    _whole(people_rows, total)
    return model_rows, people_rows


def _whole(rows: List[Dict[str, Any]], total: float) -> None:
    """Each row's share of `total`, in whole percent adding up to 100: the largest remainders round up."""
    exact = [100.0 * r.pop("_usd") / total if total > 0 else 0.0 for r in rows]
    whole = [int(e) for e in exact]
    if total > 0:
        for i in sorted(range(len(rows)), key=lambda i: whole[i] - exact[i])[:max(0, 100 - sum(whole))]:
            whole[i] += 1
    for r, w in zip(rows, whole):
        r["share_percent"] = w


def funding_words(st: RoomState, runway: Optional[Dict[str, Any]]) -> str:
    """What every participant is told of the field's funding: that it is budgeted, and, once low, how long it lasts."""
    rw = st.runway or {}
    return (prompts.funding_fact(st.budget) if not rw else
            "The field's funding is spent: models are no longer woken." if rw.get("ended") else
            "The field's funding allows one more wake for each model, its closing wake." if rw.get("closing") else
            _runway_words(runway or {}))


def _runway_words(runway: Dict[str, Any]) -> str:
    """Funding running low, as every view counts it down (prompts.runway_text): in time, or in wakes."""
    if runway.get("seconds_left") is not None:
        return ("The field's funding is running low: at the rate of the last five minutes, what is left lasts about "
                f"{prompts.countdown(runway['seconds_left'])}, counting a closing wake held back for every model.")
    if runway.get("wakes_left") is not None:
        n = runway["wakes_left"]
        return (f"The field's funding is running low: nothing was spent in the last five minutes; what is left pays for "
                f"about {n} more wake{'s' if n != 1 else ''}, counting a closing wake held back for every model.")
    return "The field's funding is running low; every view counts down the time it lasts."


# --------------------------------------------------------------------------- activity
CHAT_KEEP = 400      # the newest entries of each channel a page is given; older ones stay reachable by #id (read)
TELLINGS_KEEP = 60   # the newest tellings a page is given, of those its reader may read


def _teller(st: RoomState, names: Dict[str, str], by: str) -> str:
    return names.get(by, by) if by in st.presences else "the narrator"


def _shelf(st: RoomState, log: EventLog, pid: Optional[str], names: Dict[str, str], known: set,
           by_place: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """The story so far, and the field's skills and tools, as the seat page lists them (their files come with the
    docs view). A reader is given the tellings of what they may read: a private circle's own stay in the circle.
    Each telling is also said in the conversation where its stretch ends: the field's in #commons, a circle's in it."""
    tellings = []
    for t in st.tellings:
        if not st.readable({"id": t["id"], "actor": t["by"], "payload": {}}, pid):
            continue
        ts = (log.get(t["id"]) or {}).get("ts")
        row = {"id": t["id"], "by": t["by"], "name": _teller(st, names, t["by"]),
               "with": [{"id": x, "name": names.get(x, x)} for x in t.get("bards") or [] if x != t["by"]], "bard": bool(t.get("bards")), "member": t["by"] in st.presences,
               "since": t.get("since"), "upto": t.get("upto"), "story": t.get("story") or "", "circle": t.get("circle"),
               "model": t.get("model") if t["by"] not in st.presences else None, "ts": ts}
        tellings.append(row)
        key = f"c:{t['circle']}" if t.get("circle") is not None else "d:"
        if key in known:
            by_place.setdefault(key, []).append({"id": t["id"], "by": t["by"], "name": row["name"], "ts": ts, "text": "",
                                                 "reply_to": None, "to": [], "ask": False, "for_me": False, "telling": t["id"]})
    skills = []
    for sk in sorted(st.skills.values(), key=lambda s: s["name"]):
        if not sk.get("text"):
            continue                          # retired: its versions stay in the transcript
        skills.append({"name": sk["name"], "description": sk.get("description") or "", "by": sk.get("by"),
                       "by_name": names.get(sk.get("by"), "the operator"), "authors": [names.get(a, a) for a in sk.get("authors") or []],
                       "versions": len(sk.get("revisions") or []), "ts": sk.get("ts"),
                       "effort": "d:" + labels.path(sk.get("effort") or ""), "effort_name": sk.get("effort") or "",
                       # how many have used it, never who; whether you did, for "Say how it went"
                       "uses": sk.get("uses") or 0, "used_by_me": pid in (sk.get("users") or []), "last_use_ts": sk.get("last_use_ts"),
                       "in_effort": pid is not None and st.in_effort(pid, sk), "debut": _debut_row(sk, names)})
    used: Dict[str, set] = {}
    for eid, ev in st.contributions.items():
        if ev["kind"] == "tool_call" and st.readable(ev, pid):
            k = st.channel_key(ev)
            if k in known:
                used.setdefault(str(ev["payload"].get("tool") or "").split(".", 1)[0], set()).add(k)
    tools = []
    for s in sorted(st.live_tools(), key=lambda s: s["server"]):
        flags = [{"id": f["id"], "by": f["by"], "name": names.get(f["by"], f["by"]), "tool": f["tool"], "reason": f["reason"]}
                 for f in s["flags"].values()]
        tools.append({"server": s["server"], "by": s["by"], "by_name": names.get(s["by"], "the operator") if s["by"] in st.presences else "the operator",
                      "mine": s["by"] == pid or (pid is not None and pid == st.operator_presence and s["by"] not in st.presences),
                      "on_operators_machine": s["by"] not in st.presences, "kind": s.get("kind") or "reading", "runner": s.get("runner") or "",
                      "sends_to": s.get("sends_to") or "", "price": s.get("price") or 0.0, "description": s.get("description") or "",
                      "tools": [str(t.get("tool") or "").split(".", 1)[-1] for t in s.get("tools") or []],
                      "flags": flags, "uses": s.get("uses") or 0, "domains": sorted(used.get(s["server"], ())), "ts": s.get("ts"),
                      "url": s.get("url") or "", "draft": s.get("draft"), "gaps": st.tool_gaps(s)})
    # tools built in the field (sketch 18): each draft, its effort, its debut, and its running copies
    tool_drafts = []
    for td in sorted(st.tool_drafts.values(), key=lambda x: x["name"]):
        tool_drafts.append({"name": td["name"], "description": td.get("description") or "", "authors": [names.get(a, a) for a in td.get("authors") or []],
                            "versions": len(td.get("revisions") or []), "ts": td.get("ts"),
                            "effort": "d:" + labels.path(td.get("effort") or ""), "effort_name": td.get("effort") or "",
                            "uses": td.get("uses") or 0, "used_by_me": pid in (td.get("users") or []), "last_use_ts": td.get("last_use_ts"),
                            "in_effort": pid is not None and st.in_effort(pid, td), "debut": _debut_row(td, names),
                            "copies": [t["server"] for t in tools if t["draft"] == td["name"]]})
    # a debut settled, or opened again, is said in the skill's own domain
    for kind in ("skill_settled", "skill_debut"):
        for ev in log.iter(kind=kind):
            sk = st.tool_drafts.get(ev["payload"].get("tool")) if ev["payload"].get("tool") else st.skills.get(ev["payload"].get("name"))
            key = "d:" + labels.path((sk or {}).get("effort") or "")
            if sk and key in known and ev["actor"] in st.presences:
                by_place.setdefault(key, []).append({"id": ev["id"], "by": ev["actor"], "name": names.get(ev["actor"], ev["actor"]),
                                                     "ts": ev.get("ts"), "text": ev["payload"].get("note") or "", "reply_to": None,
                                                     "to": [], "ask": False, "for_me": False,
                                                     "debutnote": "settled" if kind == "skill_settled" else "again", "skill": sk["name"]})
    return {"tellings": tellings[-TELLINGS_KEEP:], "skills": skills, "tools": tools, "tool_drafts": tool_drafts,
            "skills_audit": _skills_audit(st, names, skills), "tools_audit": _tools_audit(st, log, names, tools, tool_drafts)}


def _debut_row(sk: Dict[str, Any], names: Dict[str, str]) -> Optional[Dict[str, Any]]:
    d = sk.get("debut") or None
    if not d:
        return None
    st_ = d.get("settled")
    return {"open": not st_, "since_ts": d.get("since_ts"), "uses": d.get("uses") or 0, "revisions": d.get("revisions") or 0,
            "again": bool(d.get("again")),
            "settled": None if not st_ else {"by": st_["by"], "name": names.get(st_["by"], st_["by"]), "note": st_.get("note") or "", "ts": st_.get("ts")}}


def _overlaps(items: List[Tuple[str, str]], cut: float = 0.4) -> List[Dict[str, Any]]:
    """Pairs whose descriptions share most of their words (no model reads anything)."""
    words = {n: {w for w in re.findall(r"[a-z]{3,}", (d + " " + n.replace("-", " ")).lower()) if w not in _STOP} for n, d in items}
    out, xs = [], [n for n, _ in items]
    for i, a in enumerate(xs):
        for b in xs[i + 1:]:
            u = words[a] | words[b]
            share = len(words[a] & words[b]) / len(u) if u else 0.0
            if share >= cut:
                out.append({"a": a, "b": b, "share": round(share, 2)})
    return out


def _tools_audit(st: RoomState, log: EventLog, names: Dict[str, str], tools: List[Dict[str, Any]],
                 drafts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Tending the shelf, for tools: what each costs every view to carry, tools whose descriptions overlap,
    tools unused in a while, and copies of one tool that declare the same thing. It removes nothing: only
    whoever runs a tool removes it."""
    cost: Dict[str, int] = {}
    cur = None
    for line in prompts.tools_block(st, next(iter(st.presences.values()), None), names)[1:] if st.presences else []:
        m = re.match(r"  - ([^\s:\[]+)", line)
        if m:
            cur = m.group(1)
        if cur:
            cost[cur] = cost.get(cur, 0) + len(line)
    plain = [t for t in tools if not t["draft"]]
    items = [(t["server"], t["description"] + " " + " ".join(t["tools"])) for t in plain] + [(d["name"], d["description"]) for d in drafts]
    now = time.time()
    unused = []
    for t in plain:
        last = st.tools[t["server"]].get("last_use")
        ts_ = (log.get(last) or {}).get("ts") if last else t["ts"]
        if ts_ and now - ts_ > AUDIT_UNUSED_DAYS * 86400:
            unused.append(t["server"])
    for d in drafts:
        ts_ = d["last_use_ts"] or d["ts"]
        if ts_ and now - ts_ > AUDIT_UNUSED_DAYS * 86400:
            unused.append(d["name"])
    same = []
    for d in drafts:
        cs = [t for t in tools if t["draft"] == d["name"]]
        for i, a in enumerate(cs):
            for b in cs[i + 1:]:
                if a["kind"] == b["kind"] and a["sends_to"].strip().lower() == b["sends_to"].strip().lower():
                    same.append({"a": a["server"], "b": b["server"], "tool": d["name"]})
    return {"cost": cost, "overlaps": _overlaps(items), "unused": unused, "same": same,
            "unused_days": AUDIT_UNUSED_DAYS, "carried": sum(cost.values())}


AUDIT_UNUSED_DAYS = 14
_STOP = set("a an and are as at be by for from in into is it its of on or that the this to was what when with you your "
            "their them they our we us how use used".split())


def _skills_audit(st: RoomState, names: Dict[str, str], skills: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Tending the shelf (sketch 18): a starting list worked out from the record, with no model reading anything.
    What each skill costs every view to carry, skills whose descriptions share most of their words, and skills
    not used in a while. It decides nothing; the conversation does."""
    cost = {}
    for line in prompts.skills_block(st, names)[1:]:
        m = line.strip()
        if m.startswith("- "):
            cost[m[2:].split(" (", 1)[0]] = len(line)
    words = {s["name"]: {w for w in re.findall(r"[a-z]{3,}", (s["description"] + " " + s["name"].replace("-", " ")).lower())
                         if w not in _STOP} for s in skills}
    overlaps = []
    xs = [s["name"] for s in skills]
    for i, a in enumerate(xs):
        for b in xs[i + 1:]:
            u = words[a] | words[b]
            share = len(words[a] & words[b]) / len(u) if u else 0.0
            if share >= 0.4:
                overlaps.append({"a": a, "b": b, "share": round(share, 2)})
    now = time.time()
    unused = [s["name"] for s in skills if (now - (s["last_use_ts"] or s["ts"] or now)) > AUDIT_UNUSED_DAYS * 86400]
    return {"cost": cost, "overlaps": overlaps, "unused": unused, "unused_days": AUDIT_UNUSED_DAYS,
            "carried": sum(cost.values())}


def _decisions(st: RoomState, log: EventLog, pid: Optional[str], names: Dict[str, str], known: set,
               by_place: Dict[str, List[Dict[str, Any]]], now: float):
    """The decisions the viewer may read (declarations, and questions raised under an instrument), with every
    answer and its reason, and the field's instruments. Each decision also sits in the conversation where it was
    raised (the commons, or its circle), with each answer given with a reason in its thread: it is talked through
    there, as anything else is. Nothing here counts yeses aloud: a page says only whether its rule is met."""
    member = pid is not None and pid in st.presences and st.presences[pid].state == IN
    vs = st.instrument_versions
    items = ([("declaration", d) for d in st.declarations.values()] + [("question", q) for q in st.iquestions.values()]
             + [("revision", r) for r in st.briefing_waiting.values()])
    out: List[Dict[str, Any]] = []
    for kind, d in sorted(items, key=lambda kv: kv[1]["id"]):
        if not st.readable({"id": d["id"], "actor": d["by"], "payload": {}}, pid):
            continue
        q = kind == "question"
        among = (d["asked"] + [x for x in [d.get("subject")] if x]) if q else None
        answerable = "answers" in d
        s = st.standing(d, among) if answerable else {"need": 0, "held": False, "met": False}
        rv = kind == "revision"
        open_ = d["status"] in (("open",) if q else ("waiting",) if rv else ("announced",))
        asked = not q or pid in d["asked"] or pid == d.get("subject")
        fx = d.get("effects") or {}
        # what concerns the field's funds, or asks something of whoever runs it, is talked over in #operations
        where = f"c:{d['circle']}" if q and d.get("circle") is not None else (
            OPS if fx.get("invite") or fx.get("ask") else f"d:{BARD}" if fx.get("bard") and BARD in st.domain_names else "d:")
        text = (d.get("question") if q else d.get("note") if rv else d.get("text")) or ""
        row = {"id": d["id"], "kind": kind, "by": d["by"], "name": names.get(d["by"], d["by"]), "text": text,
               "ts": d.get("ts"), "status": d["status"].replace("_", " "), "where": where,
               "due_ts": (d.get("ts") or 0) + float(d.get("pause") or 0) if q else
                         (d.get("ts") or 0) + float((d.get("friction") or {}).get("notice") or 0) if rv else d.get("due_ts"),
               "does": effects_words(d.get("effects") or {}, names, versions=vs),
               "need": s["need"], "hold": bool((d.get("friction") or {}).get("hold")), "held": s["held"], "met": s["met"],
               "answers": [{"id": x, "name": names.get(x, x), "answer": r["answer"], "reason": r.get("reason") or "",
                            "at": r.get("at")} for x, r in (d.get("answers") or {}).items()],
               "note": d.get("note") or "", "settled_at": d.get("answered_at"),
               "can_answer": bool(member and open_ and answerable and asked and d["by"] != pid),
               "can_withdraw": d["by"] == pid and d["status"] in (("open", "before the operator") if q else ("waiting",) if rv else ("announced", "waiting"))}
        inv = st.model_invites.get(d["id"])
        if inv:
            need = st.invite_needs(inv) if inv["status"] in ("announced", "ready") else None
            row["invite"] = {"model": inv["model"], "label": inv["label"], "price": a_turn(inv["per_turn"]), "status": inv["status"],
                             "needs": need, "why": inv["why"], "invited": inv["invited"], "funded": bool(inv["funded"] or inv["by"] == st.operator_presence),
                             "said": [{"id": x["id"], "outcome": x["outcome"], "note": x["note"], "ts": x["ts"]} for x in inv["notes"]]}
            row["can_withdraw"] = d["by"] == pid and inv["status"] in ("announced", "ready")
        if rv:
            row.update({"passage": d.get("passage") or "", "new": d.get("text") or ""})
        if q:
            row.update({"instrument": d.get("instrument_name"), "instrument_key": d.get("instrument"),
                        "purpose": d.get("purpose"), "asked": [names.get(x, x) for x in d["asked"]]})
        out.append(row)
        if where not in known:
            continue
        by_place.setdefault(where, []).append({"id": d["id"], "by": d["by"], "name": row["name"], "ts": d.get("ts"),
                                               "text": text, "reply_to": None, "to": [], "ask": False, "for_me": False,
                                               "decision": d["id"]})
        for a in row["answers"]:            # an answer with a reason is said in the decision's thread
            if a["reason"] and a["at"] is not None:
                by_place[where].append({"id": a["at"], "by": a["id"], "name": a["name"], "ts": (log.get(a["at"]) or {}).get("ts"),
                                        "text": a["reason"], "reply_to": d["id"], "to": [], "ask": False, "for_me": False,
                                        "stance": a["answer"]})
    instruments = []
    for i in sorted(st.instruments.values(), key=lambda i: i["name"].lower()):
        v = vs.get(i.get("current") or i.get("latest")) or {}
        if not st.readable({"id": v.get("id", 0), "actor": v.get("by"), "payload": {}}, pid):
            continue
        sc = i.get("scope") or {}
        instruments.append({"key": i["key"], "name": i["name"], "status": i["status"], "purpose": i["purpose"],
                            "text": i.get("text") or "", "by": v.get("by"), "by_name": names.get(v.get("by"), v.get("by")),
                            "rule": prompts.rule_words(i.get("friction") or {}), "pause": float(i.get("pause") or 0),
                            "asks": ("every participant" if sc.get("kind") == "field" else
                                     "the participants in its circle" if sc.get("kind") == "circle" else
                                     ", ".join(names.get(x, x) for x in sc.get("named") or [])),
                            "questions": [x["id"] for x in out if x.get("instrument_key") == i["key"]]})
    return out, instruments


def _place_name(st: RoomState, key: str) -> str:
    if key.startswith("c:"):
        c = st.circles.get(int(key[2:]) if key[2:].isdigit() else -1)
        return c["name"] if c else "a circle"
    return st.domain_display(key[2:]) if key[2:] else "commons"


def _tension_side(st: RoomState, log: EventLog, side: str, names: Dict[str, str]) -> Dict[str, Any]:
    """One side of a tension, as a page names it: what it is, whose, and where it opens."""
    if side.startswith("participant "):
        x = side[12:]
        return {"ref": side, "kind": "participant", "title": names.get(x, x), "id": x, "go": f"person:{x}"}
    if not side.startswith("#"):
        kind, _, name = side.partition(" ")
        return {"ref": side, "kind": kind, "title": name or {"covenant": "the covenant page", "invitation": "the invitation", "atlas": "the Atlas"}[kind],
                "go": {"skill": "skills", "tool": "tools"}.get(kind, kind)}
    eid = int(side[1:])
    if eid in st.declarations or eid in st.iquestions or eid in st.briefing_waiting:
        d = st.declarations.get(eid) or st.iquestions.get(eid) or st.briefing_waiting[eid]
        return {"ref": side, "kind": "decision", "title": _dec_title(d.get("text") or d.get("question") or d.get("note") or "") or side, "go": f"dec:{eid}"}
    ev = st.contributions.get(eid) or log.get(eid) or {"payload": {"erased": True}, "actor": None}
    pl = ev["payload"]
    said = _line(_plain(pl.get("content") or pl.get("text") or pl.get("message") or pl.get("note") or ""), 48)
    return {"ref": side, "kind": "entry", "title": "a message, deleted" if pl.get("erased") else f"“{said}”" if said else side, "go": f"entry:{eid}",
            "name": names.get(ev["actor"], "the operator" if ev["actor"] == OPERATOR else None)}


def _plain(words: str) -> str:
    """Words without their formatting marks, for a line that shows only a few of them."""
    return re.sub(r"\*\*|~~|`+|^\s*(?:#{1,3}|>|[-*])\s+", "", str(words or ""), flags=re.M)


def _dec_title(text: str) -> str:
    """A decision by its first sentence, as the seat page and the map name it."""
    line = text.split("\n")[0].strip()
    first = re.match(r"^.{8,}?[.!?](?=\s|$)", line)
    return _line((first.group(0) if first else line).rstrip("."), 70)


def _tension_authors(st: RoomState, log: EventLog, t: Dict[str, Any]) -> set:
    """Whoever wrote what a tension is about."""
    to = (st.contributions.get(t["id"]) or {"payload": {}})["payload"].get("to")
    return set(to if isinstance(to, list) else [])


def _tension_row(st: RoomState, log: EventLog, t: Dict[str, Any], pid: Optional[str], names: Dict[str, str]) -> Dict[str, Any]:
    """A tension, wherever the page shows it: its sides, where it stands, who said what of it, and what the reader may do."""
    ev = st.contributions.get(t["id"]) or {"payload": {}}
    mine, live = pid is not None and pid == t["by"], pid is not None and pid in st.presences and st.presences[pid].state == IN and not t["eased"]
    why = lambda x: _line((st.contributions.get(x["id"]) or {"payload": {}})["payload"].get("content") or "", 600)
    marks = {t["id"]} | {x["id"] for x in t["seen"] + t["not"]}
    said = [e for eid, e in st.contributions.items() if e["payload"].get("target") in marks and eid not in marks]
    last = max([ev.get("ts") or 0] + [e.get("ts") or 0 for e in said] + [x["ts"] or 0 for x in t["seen"] + t["not"]])
    circle = st.circles.get(t["circle"]) if t["circle"] is not None else None
    if circle is not None and pid not in circle["members"]:
        live = False
    return {"id": t["id"], "by": t["by"], "name": names.get(t["by"], t["by"]), "ts": t["ts"], "why": ev["payload"].get("content") or "",
            "with": t["with"], "about": _tension_side(st, log, t["about"], names) if t["about"] else None,
            "place": f"c:{t['circle']}" if circle is not None else "d:", "place_name": circle["name"] if circle is not None else "commons",
            "replies": len(said), "last_ts": last, "eased_ts": t["eased"]["ts"] if t["eased"] else None,
            "yours": pid is not None and (mine or pid == t["with"] or pid in [x["by"] for x in t["seen"]] or pid in _tension_authors(st, log, t)),
            "sides": [_tension_side(st, log, x, names) for x in t["between"]], "standing": st.tension_standing(t),
            "seen": [names.get(x["by"], x["by"]) for x in t["seen"]],
            "not": [{"name": names.get(x["by"], x["by"]), "why": why(x)} for x in t["not"]],
            "eased": {"name": names.get(t["eased"]["by"], t["eased"]["by"]), "why": why(t["eased"])} if t["eased"] else None,
            "can_see": live and not mine and pid not in [x["by"] for x in t["seen"]],
            "can_not": live and not mine and pid not in [x["by"] for x in t["not"]],
            "can_ease": live and st.may_ease(t, pid)}


def _help_row(st: RoomState, pl: Dict[str, Any], eid: int, pid: Optional[str], names: Dict[str, str]) -> Dict[str, Any]:
    """Could use help, offered, met, and what came of an effort (the map, sketch 14), on a message."""
    out: Dict[str, Any] = {}
    h = st.help_asks.get(eid) if pl.get("help_ask") else None
    if h:
        out["help"] = {"place": h["place"], "place_name": _place_name(st, h["place"]), "met": h["met"] is not None,
                       "offers": [names.get(o["by"], o["by"]) for o in h["offers"]],
                       "offered": pid is not None and any(o["by"] == pid for o in h["offers"]),
                       "can_meet": pid is not None and h["met"] is None and st.in_place(pid, h["place"])}
    if pl.get("help_offer"):
        out["help_offer"] = pl["help_offer"]
    if pl.get("help_met"):
        out["help_met"] = pl["help_met"]
    if pl.get("came_of_it"):
        out["came_of_it"] = True
    return out


OPS = f"d:{OPERATIONS}"
LINES_KEEP = 60      # the newest of the software's own lines a page is given


def software_lines(st: RoomState, log: EventLog, names: Dict[str, str]) -> List[Dict[str, Any]]:
    """What the software says of itself in #commons, one quiet line each, never a message (sketch 19): the
    heart beating for quiet, someone waking the field, and wakes starting, about to end, and stopping. A quiet
    stretch keeps only its latest beat, so a resting field does not fill the page. The page says the times."""
    out: List[Dict[str, Any]] = []
    for ev in sorted((e for k in ("heartbeat", "wake_field", "wakes") for e in log.iter(kind=k)), key=lambda e: e["id"]):
        pl, row = ev["payload"], {"id": ev["id"], "ts": ev.get("ts")}
        if ev["kind"] == "heartbeat":
            if not pl.get("n"):
                continue                     # its ordinary rhythm, while there are words
            row.update(line="quiet", quiet=pl.get("quiet"), n=pl["n"])
            if out and out[-1]["line"] == "quiet" and pl["n"] > out[-1]["n"]:
                out.pop()
        elif ev["kind"] == "wake_field":
            row.update(line="woken", by=ev["actor"], name=names.get(ev["actor"], ev["actor"]))
        elif pl.get("closing"):
            row.update(line="ending", until=pl.get("until"))
        elif pl.get("on"):
            if not pl.get("gap") and not pl.get("until"):
                continue                     # nothing anyone would need to know
            row.update(line="on", until=pl.get("until"), gap=pl.get("gap"))
        else:
            row.update(line="off", why=pl.get("why") or "")
        out.append(row)
    out = out[-LINES_KEEP:]
    # the bard: in #commons, who holds the role, or while no one does that it is available; the rest where who is next is talked over
    who = lambda ids: [{"id": x, "name": names.get(x, x)} for x in ids]
    for x in st.bard["log"][-LINES_KEEP:]:
        row = {"id": x["id"], "ts": x["ts"], "line": "bard", "what": x["what"], **({"note": _line(x["note"], 600)} if x.get("note") else {}),
               **({"by": x["by"], "name": names.get(x["by"], x["by"])} if x.get("by") else {}),
               **({"who": who(x["who"])} if x.get("who") else {}), **({"since": x["since"], "upto": x["upto"]} if x.get("upto") else {})}
        if x.get("why"):
            row["why"] = x["why"]
        if x["what"] == "is" or x["what"] == "free" and x["id"] == st.bard["free_at"] and not st.bard["who"] and st.closed_at is None:
            out.append(row)
        if BARD in st.domain_names:
            out.append({**row, "where": f"d:{BARD}"})
    return sorted(out, key=lambda r: r["id"])


def chat(st: RoomState, log: EventLog, viewer: Optional[str], *, gate: Optional[dict] = None,
         private: Iterable[dict] = (), now: Optional[float] = None, keep: int = CHAT_KEEP,
         wakes: Optional[Dict[str, Any]] = None, polled: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """The field as a conversation (sketch 12): the channels a participant may speak in, what has been
    said in each that they may read, who is here, and what waits on them. Channels are the commons, its
    domains, the circles they are in or asked into or may join, their journal and the journals opened to
    them. Every entry passes RoomState.readable and every circle RoomState.knows, as everywhere else, so a
    private circle's words, a journal and a repair thread stay with the people they belong to. A private
    circle they are not in shows only its name, its reason, and what asks them in; never who is in it.
    Nothing here writes: words go through the seat's /post, in the plain grammar or as actions."""
    if outside(st, viewer, "chat"):
        return outside(st, viewer, "chat")
    pid, op = _who(st, viewer)
    names = prompts.names_of(st)
    waiting = inbox(st, log, viewer, gate=gate, private=private, now=now)["items"]
    asked_in = {x.get("circle") for x in waiting if x.get("circle")}

    channels: List[Dict[str, Any]] = [{"key": "d:", "kind": "root", "name": "commons", "depth": 0,
                                     "about": "The field's commons: here since it began, open to everyone in it. What concerns the whole field is said here."}]
    tree = st.tree(time.time() if now is None else now)
    funder, wrote = prompts.operator_name(st), st.writers()
    for pth in sorted((q for q in tree if q), key=lambda q: (q.split("/")[0] != OPERATIONS, st.domain_display(q).lower())):
        n = tree[pth]
        row = {"key": f"d:{pth}", "kind": "domain", "name": st.domain_display(pth), "depth": pth.count("/") + 1,
               "about": f"The field decides how its budget is spent. How large it is, is {funder}'s to say: it is {funder}'s money."
                        if pth == OPERATIONS else
                        "Who tells the field's story next is talked over here. Say you would like to, or name someone; a declaration says what the talk came to."
                        if pth == BARD else "An open domain: anyone in the field can read and speak here."}
        if pth in st.domain_in:   # an effort: someone has said they are in it. Its state, and who is in it now:
            # active, quiet (people in it, nothing written for a day), resting (no one in it, and anyone may join)
            row.update({"state": n.get("state"), "in": [names.get(x, x) for x in n.get("in") or []],
                        "me_in": pid is not None and pid in (n.get("in") or [])})
        what = (st.domain_purposes.get(pth) or {}).get("text") or ""
        if what:
            row["about"] = _line(what, 300)
        row["purpose"] = what
        if pid is not None and pth not in (OPERATIONS, BARD):
            row["can_edit"] = st.in_place(pid, f"d:{pth}")
        if pid is not None and not st.fixed_domain(pth):
            alone = wrote.get(pth, set()) == {pid} or not wrote.get(pth) and row.get("me_in")
            row.update({"can_rename": st.in_place(pid, f"d:{pth}"), "can_delete": bool(alone)})
        channels.append(row)
    for c in st.live_circles():
        key = f"c:{c['id']}"
        if not st.knows(c, pid):
            continue
        member = pid is not None and pid in c["members"]
        reader = ((c.get("readers") or {}).get(pid) or {}) if pid else {}
        if c["private"] and not member and key not in asked_in and not reader.get("reads") and not reader.get("open"):
            continue          # a private circle is listed for its participants, whoever it asks in, and whoever it was opened to
        row = {"key": key, "kind": "circle", "name": c["name"], "private": bool(c["private"]),
               "repair": bool(c.get("repair")), "member": member,
               "about": _line(c.get("purpose") or "", 300), "reason": _line(c.get("reason") or "", 300)}
        if c["was"]:
            row["was"] = list(c["was"])               # names it had before: a link by an old name still opens it
        if member or not c["private"]:
            row["members"] = [names.get(m, m) for m in c["members"]]
            row["versions"] = [{"name": v["name"], "purpose": v["purpose"], "by": names.get(v["by"], v["by"]), "ts": v["ts"]}
                               for v in c["versions"]] if len(c["versions"]) > 1 else []
        if member and not c.get("repair"):
            row["purpose"], row["edit_wait"] = c.get("purpose") or "", c["edit_wait"]
        if member and c["private"]:
            row["readers"] = [{"id": x, "name": names.get(x, x), "open": r["open"], "reads": len(r["reads"]),
                               "last": r["reads"][-1]["id"] if r["reads"] else None}
                              for x, r in (c.get("readers") or {}).items() if r["open"] or r["reads"]]
        if not member and c["private"]:
            row["reader"] = {"open": bool(reader.get("open")), "upto": reader.get("upto") or 0}
        channels.append(row)
    for owner, j in sorted(st.journals.items()):
        if owner == pid or j.get("everyone") or (pid is not None and pid in (j.get("open_to") or [])):
            channels.append({"key": f"j:{owner}", "kind": "journal", "mine": owner == pid,
                           "name": "your journal" if owner == pid else f"{names.get(owner, owner)}'s journal",
                           "about": "Only you read this, unless you open it to someone." if owner == pid
                                    else f"{names.get(owner, owner)} opened their journal to you."})
    if pid is not None and pid in st.presences and not any(x["key"] == f"j:{pid}" for x in channels):
        channels.append({"key": f"j:{pid}", "kind": "journal", "mine": True, "name": "your journal",
                       "about": "Only you read this, unless you open it to someone."})

    known = {x["key"] for x in channels}
    by_place: Dict[str, List[Dict[str, Any]]] = {}
    for eid, ev in sorted(st.contributions.items()):
        if not st.readable(ev, pid):
            continue
        key = st.channel_key(ev)
        if key not in known:
            continue
        pl = ev["payload"]
        by_place.setdefault(key, []).append({
            "id": eid, "by": ev["actor"], "name": names.get(ev["actor"], ev["actor"]), "ts": ev.get("ts"),
            "text": _tool_words(ev) if ev["kind"] in TOOL_ENTRY_KINDS else pl.get("content") or "",
            **({"tool": {"name": pl.get("tool"), "back": ev["kind"] == "tool_result"}} if ev["kind"] in TOOL_ENTRY_KINDS else {}),
            "title": pl.get("title") or None, "reply_to": pl.get("target"),
            **({"deleted": True} if pl.get("erased") else {"mine": True} if ev["actor"] == pid and ev["kind"] in CONTRIBUTION_KINDS else {}),
            **({"was": [{"ts": v["ts"], "text": v["text"]} for v in st.post_versions[eid][:-1]], "edited": st.post_versions[eid][-1]["ts"]}
               if eid in st.post_versions else {}),
            "to": [names.get(x, x) for x in (pl.get("to") or [])], "ask": bool(pl.get("ask")) and bool(pl.get("to")),
            "for_me": pid is not None and pid in (pl.get("to") or []), "play": pl.get("play") or None,
            "announce": bool(pl.get("announce")), "how_it_went": pl.get("how_it_went") or None,
            **({"files": [{k: f.get(k) for k in ("name", "size", "type", "w", "h", "about", "gone") if f.get(k)}
                          for f in pl["files"]]} if pl.get("files") else {}),
            **({"tension": _tension_row(st, log, st.tensions[eid], pid, names)} if eid in st.tensions else {}),
            **next(({"tension_said": [m, pl["tension_" + m]]} for m in ("seen", "not", "eased") if pl.get("tension_" + m)), {}),
            **({"memory": {"id": pl["memory"], **({"by": says["by"], "name": names.get(says["by"], says["by"]), "text": says["text"]}
                                                  if (says := pl.get("memory_says")) else {"gone": True})}}
               if pl.get("memory") is not None and not pl.get("erased") else {}),
            **_help_row(st, pl, eid, pid, names)})
    # asks to read a private circle, openings, closings and readings: said in the circle, where its people see them
    for kind in ("circle_read_ask", "circle_read_open", "circle_read_close", "circle_read"):
        for ev in log.iter(kind=kind):
            pl = ev["payload"]
            key = f"c:{pl.get('circle')}"
            if key not in known or not st.readable(ev, pid):
                continue
            who = ev["actor"] if kind in ("circle_read_ask", "circle_read") else pl.get("presence")
            by_place.setdefault(key, []).append({
                "id": ev["id"], "by": ev["actor"], "name": names.get(ev["actor"], ev["actor"]), "ts": ev.get("ts"),
                "text": pl.get("reason") or pl.get("note") or "", "reply_to": None, "to": [], "ask": False, "for_me": False,
                "readnote": kind.replace("circle_read_", "").replace("circle_read", "read"), "reader": names.get(who, who)})
    # a domain's new name: said in the domain
    for x in st.domain_renames:
        if f"d:{x['path']}" in known:
            by_place.setdefault(f"d:{x['path']}", []).append({
                "id": x["id"], "by": x["by"], "name": names.get(x["by"], x["by"]), "ts": x["ts"], "text": x["note"], "reply_to": None,
                "to": [], "ask": False, "for_me": False, "line": "renamed",
                **({"purpose": x["purpose"]} if "purpose" in x else {"renamed": {"was": x["was"], "name": x["name"]}})})
    # changes to a circle's name or purpose: said in the circle, each with where it stands
    for e in st.circle_edits.values():
        c, key = st.circles[e["circle"]], f"c:{e['circle']}"
        if key not in known or e["status"] == "changed" or not st.readable({"id": e["id"], "actor": e["by"], "payload": {}}, pid):
            continue
        by_place.setdefault(key, []).append({
            "id": e["id"], "by": e["by"], "name": names.get(e["by"], e["by"]), "ts": e["ts"], "text": e["note"],
            "reply_to": None, "to": [], "ask": False, "for_me": False,
            "edit": {"status": e["status"], "change": e["change"], "was": e["was"], "due": st.edit_due(e), "why": e["why"],
                     "held": [{"id": m, "name": names.get(m, m), "why": why} for m, why in st.edit_held(e).items()],
                     "yes": [names.get(m, m) for m in e["yes"] if m in c["members"]], "of": len(c["members"]),
                     "mine": "yes" if pid in e["yes"] else "no" if pid in e["no"] else ""}})
    for owner, j in st.journals.items():
        key = f"j:{owner}"
        if key not in known:
            continue
        for eid in j["entries"]:
            ev = log.get(eid)
            if not st.readable({"id": eid, "actor": owner, "payload": {}}, pid):
                continue
            by_place.setdefault(key, []).append({"id": eid, "by": owner, "name": names.get(owner, owner),
                                                 "ts": (ev or {}).get("ts"), "text": j["text"].get(eid, ""), "mine": owner == pid,
                                                 **({"edited": j["edits"][eid][-1]["ts"], "was": [{"ts": v["ts"] or (ev or {}).get("ts"), "text": v["text"]} for v in j["edits"][eid][:-1]]
                                                     if owner == pid else []} if eid in j["edits"] else {}),
                                                 "reply_to": None, "to": [], "ask": False, "for_me": False})
    decisions, instruments = _decisions(st, log, pid, names, known, by_place, time.time() if now is None else now)
    shelf = _shelf(st, log, pid, names, known, by_place)
    # a new version of the covenant page or the invitation is said in #commons, by whoever wrote it
    if "d:" in known:
        for kind, hist in (("covenant", st.covenant_history), ("invitation", st.invitation_history)):
            for h in hist:
                if h["by"] not in st.presences:
                    continue                  # the operator's starting text, written before anyone entered
                by_place.setdefault("d:", []).append({"id": h["id"], "by": h["by"], "name": names.get(h["by"], h["by"]),
                                                      "ts": (log.get(h["id"]) or {}).get("ts"), "text": h.get("note") or "",
                                                      "reply_to": None, "to": [], "ask": False, "for_me": False, "docrev": kind})
        # an offer of resources to the field is said there too, with the operator's answer once given: anyone may say how they'd help
        for o in st.offers.values():
            by_place.setdefault("d:", []).append({"id": o["id"], "by": o["by"], "name": names.get(o["by"], o["by"]),
                                                  "ts": (log.get(o["id"]) or {}).get("ts"), "text": o["text"], "reply_to": None,
                                                  "to": [], "ask": False, "for_me": False,
                                                  "offer": {"status": o["status"], "note": o.get("note") or ""}})
        # a notice from whoever runs the software is said in #commons, where everyone sees it and anyone may answer
        op_id = st.operator_presence
        for n in st.operator_notes:
            by_place.setdefault("d:", []).append({"id": n["id"], "by": op_id or "operator", "name": names.get(op_id, "The operator") if op_id else "The operator",
                                                  "ts": (log.get(n["id"]) or {}).get("ts"), "text": n.get("content") or "", "reply_to": None,
                                                  "to": [], "ask": False, "for_me": False, "notice": True})      # the page shows it in #operations too
        # what they said the field may invite by its own declaration, and their answers to invitations outside it
        said_by = {"by": op_id or "operator", "name": names.get(op_id, "The operator") if op_id else "The operator", "to": [], "ask": False, "for_me": False}
        for lim in st.invite_limits_said:
            by_place.setdefault(OPS, []).append({**said_by, "id": lim["id"], "ts": lim["ts"], "text": "", "reply_to": None,
                                                 "limits": {"labels": lim["labels"], "most": price_words(lim["per_turn"])}})
        for inv in st.model_invites.values():
            if (st.declarations.get(inv["id"]) or {}).get("id") is None:
                continue                      # a question under an instrument: its answers are in its own place
            for x in inv["notes"]:
                by_place.setdefault(OPS, []).append({**said_by, "id": x["id"], "ts": x["ts"], "reply_to": inv["id"],
                                                     "text": x["note"], "funds": x["outcome"]})
    for key, rows in by_place.items():
        rows.sort(key=lambda r: r["id"])
        by_place[key] = rows[-keep:]
    for x in channels:
        rows = by_place.get(x["key"], [])
        x["last"] = rows[-1]["id"] if rows else 0
        x["last_by"] = rows[-1]["by"] if rows else None
        x["count"] = len(rows)

    shared: Dict[int, List[Dict[str, Any]]] = {}      # where each memory was brought, of the places this reader may read
    for eid, ev in sorted(st.contributions.items()):
        mid = ev["payload"].get("memory")
        if mid is not None and not ev["payload"].get("erased") and st.channel_key(ev) in known and st.readable(ev, pid):
            shared.setdefault(mid, []).append({"id": eid, "key": st.channel_key(ev)})
    memories = [{"id": m["id"], "by": m["by"], "name": names.get(m["by"], m["by"]), "text": m["text"], "ts": m.get("ts"),
                 "from": next((r for r in m["refs"] if r in st.contributions and st.readable(st.contributions[r], pid)), None),
                 "shared": shared.get(m["id"], [])}
                for m in sorted(st.memories.values(), key=lambda m: m["id"])
                if st.readable({"id": m["id"], "actor": m["by"], "payload": {}}, pid)]
    people = []
    walk = list(agents(st, log, viewer, polled=polled, now=now)["agents"])
    while walk:
        x = walk.pop(0)
        walk[:0] = x.get("brought") or []
        if x["joined"]:
            people.append({k: x.get(k) for k in ("id", "name", "kind", "presence", "connected", "hides_connection", "status_words", "powered_words", "pause_note", "roles",
                                                 "runs_the_software", "brought_by_name", "hails_from")})
    private_places = []
    for c in st.live_circles():
        if not c["private"] or c.get("repair") or not st.knows(c, pid):
            continue
        r = ((c.get("readers") or {}).get(pid) or {}) if pid else {}
        asked = [x for x in st.awaiting.values() if x["circle"] == c["id"] and x["kind"] == "read" and x["subject"] == pid]
        last = asked[-1] if asked else None
        stand = ("member" if pid in c["members"] else "open" if r.get("open") else "asked" if last and last["status"] == "waiting"
                 else "closed" if r.get("reads") or (last and last["status"] == "closed") else "")
        private_places.append({"key": f"c:{c['id']}", "name": c["name"], "was": list(c["was"]), "reason": _line(c.get("reason") or "", 300),
                               "members": [names.get(m, m) for m in c["members"]], "stand": stand,
                               "reads": [x["id"] for x in r.get("reads") or []],
                               "said_yes": len(last["yes"]) if last and last["status"] == "waiting" else 0,
                               "said_no": len(last["no"]) if last and last["status"] == "waiting" else 0})
    journals = []
    for owner, jj in sorted(st.journals.items()):
        if owner == pid or owner not in st.presences or not (jj.get("entries") or jj.get("asks")):
            continue
        open_ = bool(jj.get("everyone")) or (pid is not None and pid in (jj.get("open_to") or []))
        mine = [a_ for a_ in jj.get("asks") or [] if a_["by"] == pid]
        journals.append({"key": f"j:{owner}", "owner": owner, "name": names.get(owner, owner), "open": open_,
                         "asked": bool(mine) and not open_})
    return {"tab": "chat", "viewer": _viewer_json(st, pid, op), "upto": st.last_event, "channels": channels,
            "messages": by_place, "lines": software_lines(st, log, names), "wakes": wakes,
            "bard": {"who": [{"id": x, "name": names.get(x, x)} for x in st.bard["who"]], "available": bool(st.bard["free_at"]) and not st.bard["who"] and st.closed_at is None,
                     "since": st.bard["at"], "would": [{"id": x, "name": names.get(x, x), "note": _line(w["note"], 600)} for x, w in st.bard["would"].items()],
                     "next": [{"id": x, "name": names.get(x, x)} for x in (st.bard["next"] or {}).get("who") or []],
                     "wait": st.friction["bard"]["notice"], "untold": len(st.untold()), "key": f"d:{BARD}" if BARD in st.domain_names else None},
            "file_limits": None if st.files_total == 0 else {"one": files.FILE_LIMIT, "each": files.FILES_EACH, "about": files.ABOUT_LIMIT},
            "waiting": waiting, "memories": memories, "people": people,
            "private_places": private_places, "journals": journals,
            "tensions": [_tension_row(st, log, t, pid, names) for _, t in sorted(st.tensions.items(), reverse=True) if st.tension_for(t, pid)],
            "decisions": decisions, "instruments": instruments, **shelf,
            "docs_at": max([st.briefing_event or 0, st.invitation_event or 0, st.covenant_at or 0]
                           + [h.get("adopted_at") or 0 for h in st.briefing_history]
                           + [sk.get("at") or 0 for sk in st.skills.values()] + [t.get("at") or 0 for t in st.tools.values()]
                           + [td.get("at") or 0 for td in st.tool_drafts.values()]),
            "covenant": {"text": st.covenant or "", "by": names.get(st.covenant_by, st.covenant_by) if st.covenant_by else None,
                         "versions": len(st.covenant_history)}}


MAP_DAY = 1440          # minutes the map keeps in detail; before that, a total for each day
MAP_LIT = 60 * 60      # a skill or tool used this recently is "in use now"


def field_map(st: RoomState, log: EventLog, viewer: Optional[str], *, now: Optional[float] = None) -> Dict[str, Any]:
    """The map (sketch 14), as one reader may see it: every domain and circle they know of,
    where the field's energy went (each wake's cost, split evenly over the places it acted in; a wake that
    only read or passed, and every cost outside a wake, is other work at the pool), who is in each, what
    each asks for, what came of it, the decisions that touch it, and the skills and tools used there. A
    private circle the reader is not in shows only its name and why it is private: its energy joins one
    "private work" total, never who is in it, what it asks or uses. Energy is in tokens, minute by minute
    for the last day; dollars are the field's own spend. No person is given a figure."""
    if outside(st, viewer, "map"):
        return outside(st, viewer, "map")
    pid, op = _who(st, viewer)
    now = time.time() if now is None else now
    names = prompts.names_of(st)
    first = log.get(1)
    start = float((first or {}).get("ts") or now)
    age_min = max(1, int((now - start) // 60))
    age_days = max(1, -(-age_min // MAP_DAY))
    cut = now - MAP_DAY * 60

    def mins_ago(ts: Optional[float]) -> int:
        return max(0, int((now - float(ts or start)) // 60))

    tree = st.tree(now)
    first_ts: Dict[str, float] = {}
    for ev in st.contributions.values():
        k = st.channel_key(ev)
        if k not in first_ts:
            first_ts[k] = float(ev.get("ts") or now)

    places: Dict[str, Dict[str, Any]] = {}
    efforts: Dict[str, Dict[str, Any]] = {}
    began: Dict[str, float] = {}

    def blank(key: str, name: str, kind: str, frm: Optional[str], own: str, born: float, members: List[str]) -> Dict[str, Any]:
        began[key] = float(born)
        return {"id": key, "name": name, "kind": kind, "from": frm, "own": own, "born": mins_ago(born),
                "members": members, "skills": {}, "tools": {}, "made": [], "decisions": [], "efforts": [],
                "mins": {}, "days": {}}

    places["d:"] = blank("d:", "commons", "domain", None, "Here since the field began", start,
                         [x for x, q in st.presences.items() if q.state != OUT])
    for pth in sorted((q for q in tree if q), key=lambda q: (q.count("/"), st.domain_display(q).lower())):
        nd, key = tree[pth], f"d:{pth}"
        if "/" in pth:
            up = efforts.get(f"d:{pth.rsplit('/', 1)[0]}") or places.get(f"d:{pth.split('/')[0]}")
            if up is None:
                continue
            ef = {"id": key, "name": nd.get("name") or pth.rsplit("/", 1)[-1], "st": nd.get("state") or "resting",
                  "on": ((st.came_of.get(key) or [{}])[-1].get("text") or "")[:200], "n": len(nd.get("in") or []),
                  "kids": [], "top": up.get("top") or up["id"]}
            (up["kids"] if "top" in up else up["efforts"]).append(ef)
            efforts[key] = ef
            continue
        places[key] = blank(key, nd.get("name") or st.domain_display(pth), "domain", "d:", "",
                            first_ts.get(key, start), list(nd.get("in") or []))
    for c in st.live_circles():
        if not st.knows(c, pid):
            continue
        key, member = f"c:{c['id']}", pid is not None and pid in c["members"]
        shut = bool(c["private"]) and not member     # the operator too: being known is not being read
        frm = next((f"d:{d}" for d in c.get("domains") or [] if f"d:{d}" in places), "d:")
        x = blank(key, c["name"], "private" if c["private"] else "open", frm, "" if shut else _line(c.get("purpose") or "", 200),
                  c.get("ts") or start, [] if shut else list(c["members"]))
        x["shut"] = shut
        if c["private"]:
            x["why"] = _line(c.get("reason") or "", 300)
        places[key] = x
    # which began first, second, third: many can begin in the same minute, so Growth goes by this and not by the clock
    nth = {t: i + 1 for i, t in enumerate(sorted({began[k] for k in places if began[k] > start}))}
    for key, x in places.items():
        x["nth"] = nth.get(began[key], 0)

    def top_of(key: str) -> Optional[str]:
        if key in places:
            return key
        if key in efforts:
            return efforts[key]["top"]
        if key.startswith("d:") and "/" in key:
            t = "d:" + key[2:].split("/")[0]
            return t if t in places else None
        return None

    # energy: each wake's tokens, split evenly over the places it acted in; the rest of every charge is other work
    priv: Dict[str, Dict[int, float]] = {"mins": {}, "days": {}}
    up_: Dict[str, Dict[int, float]] = {"mins": {}, "days": {}}
    eff_e: Dict[str, float] = {}

    def put(box: Dict[str, Dict[int, float]], ts: float, v: float) -> None:
        if ts >= cut:
            i = min(MAP_DAY - 1, max(0, int((ts - cut) // 60)))
            box["mins"][i] = box["mins"].get(i, 0.0) + v
        else:
            d = int((cut - ts) // (MAP_DAY * 60))   # 0: the day before the last
            box["days"][d] = box["days"].get(d, 0.0) + v

    for e in st.energy:
        tok = float(e["tokens"])
        if not tok:
            continue
        keys = [k for k in e["places"] if top_of(k)]
        if not keys:
            put(up_, e["ts"], tok)
            continue
        share = tok / len(keys)
        for k in keys:
            t = places[top_of(k)]
            put(priv if t.get("shut") else t, e["ts"], share)
            if k in efforts and e["ts"] >= cut:
                eff_e[k] = eff_e.get(k, 0.0) + share
            if not t.get("shut"):
                for n_ in e.get("skills") or []:
                    t["skills"][n_] = max(t["skills"].get(n_, 0.0), e["ts"])
                for n_ in e.get("tools") or []:
                    t["tools"][n_] = max(t["tools"].get(n_, 0.0), e["ts"])
    # what was charged outside any wake (the gates, a seat's own model) is other work too
    charged = log.charges_since(start - 1)
    total_tok = float(sum(t for _, t, _ in charged))
    total_usd = float(sum(u for _, _, u in charged))
    attributed = sum(float(e["tokens"]) for e in st.energy)
    if total_tok > attributed:
        left = total_tok - attributed
        for ts, t, _ in reversed(charged):     # newest first: what the wakes did not account for
            if left <= 0:
                break
            v = min(float(t), left)
            put(up_, ts, v)
            left -= v

    # what came of it, and harvests agreed
    for x in st.awaiting.values():
        if x["kind"] == "harvest" and x["status"] == "agreed":
            k = f"c:{x['circle']}"
            if k in places and not places[k].get("shut"):
                places[k]["made"].append({"what": _line(x["text"], 80), "ago": mins_ago((log.get(x["agreed_at"]) or {}).get("ts"))})
    for k, notes in st.came_of.items():
        t = top_of(k)
        if t and not places[t].get("shut"):
            for m in notes:
                places[t]["made"].append({"what": _line(m["text"], 80), "ago": mins_ago(m["ts"]), "effort": k if k in efforts else None})
    for x in places.values():
        x["made"].sort(key=lambda m: m["ago"])

    # could use help: the newest open ask for each place, and who has offered
    for h in sorted(st.help_asks.values(), key=lambda h: h["id"]):
        t = top_of(h["place"])
        if not t or h["met"] is not None:
            continue
        places[t].update({"ask": _line(h["text"], 200), "ask_id": h["id"], "helpers": [o["by"] for o in h["offers"]],
                          "ask_mine": pid is not None and any(o["by"] == pid for o in h["offers"])})

    # decisions: those this reader may read; each touches where it was proposed, and every place named in it
    known = set(places) | set(efforts)
    rows, _ = _decisions(st, log, pid, names, known, {}, now)
    decisions: Dict[str, Dict[str, Any]] = {}
    tags = {x["name"].lower(): k for k, x in places.items()}
    for r in rows:
        if r["status"] in ("withdrawn", "not acted", "not_acted", "put down"):
            continue
        wants = r["status"] in ("announced", "waiting", "open", "before the operator")
        k = f"dec:{r['id']}"
        title = ("Revise: “" + _line(r.get("passage") or "", 48) + "”" if r["kind"] == "revision"
                 else _dec_title(r["text"] or ""))   # as the seat page names it
        decisions[k] = {"title": title or f"#{r['id']}", "state": "wants answers" if wants else "in practice",
                        "held": bool(r.get("held")), "where": r["where"] if r["where"] in places else "d:", "go": k,
                        "note": "held by an objection, until it is talked through" if r.get("held") else ""}
        touched = {decisions[k]["where"]} | {tags[m.lower()] for m in re.findall(r"#([\w-]+)", r["text"] or "")
                                              if m.lower() in tags}
        for t in touched:
            if not places[t].get("shut"):
                places[t]["decisions"].append(k)

    lit_after = now - MAP_LIT
    out_places = []
    for x in places.values():
        for ef in x["efforts"]:
            stack = [ef]
            while stack:
                y = stack.pop()
                y["e"] = round(100 * eff_e.get(y["id"], 0.0) / max(1.0, sum(x["mins"].values()))) if eff_e.get(y["id"]) else 0
                stack.extend(y["kids"])
                y.pop("top", None)
        x["skills"] = [{"name": n_, "lit": ts >= lit_after} for n_, ts in sorted(x["skills"].items())]
        x["tools"] = [{"name": n_, "outside": True, "lit": ts >= lit_after} for n_, ts in sorted(x["tools"].items())]
        x["mins"] = [[i, round(v)] for i, v in sorted(x["mins"].items()) if v]
        x["days"] = [[i, round(v)] for i, v in sorted(x["days"].items()) if v]
        out_places.append(x)
    people = {x: {"name": names.get(x, x), "ini": "".join(w[0] for w in names.get(x, x).split()[:2]).upper() or "?"}
              for x in st.presences}
    budget = float(st.budget) if st.budget else None
    return {"tab": "map", "viewer": _viewer_json(st, pid, op), "me": pid, "upto": st.last_event, "now": now,
            "age_min": age_min, "age_days": age_days, "places": out_places, "people": people,
            "private": {"mins": [[i, round(v)] for i, v in sorted(priv["mins"].items()) if v],
                        "days": [[i, round(v)] for i, v in sorted(priv["days"].items()) if v]},
            "other": {"mins": [[i, round(v)] for i, v in sorted(up_["mins"].items()) if v],
                      "days": [[i, round(v)] for i, v in sorted(up_["days"].items()) if v]},
            "tokens": round(total_tok), "usd": round(total_usd, 4), "budget": budget, "decisions": decisions,
            "tensions": [{"id": x["id"], "a": x["sides"][0]["title"], "b": x["sides"][1]["title"] if len(x["sides"]) > 1 else "",
                          "why": _line(_plain(x["why"]), 200), "refs": [s["ref"] for s in x["sides"]]}
                         for x in (_tension_row(st, log, t, pid, names) for t in st.tensions.values() if t["circle"] is None) if x["standing"] != "eased"]}


def how_hope_works(st: RoomState, viewer: Optional[str]) -> Dict[str, Any]:
    """DESIGN, GUIDE, README and REFERENCE from the copy of hope this field runs, with its version: what the software
    promises and does, for everyone in the field to read. Read only; a change is suggested in the domain
    how hope works, and made with the code. Fetched only when the page is opened. Open to anyone with a seat,
    in the field or still deciding at its door: all three are public in hope's repository."""
    from . import howitworks
    return howitworks.page()


def docs(st: RoomState, log: EventLog, viewer: Optional[str]) -> Dict[str, Any]:
    """The field's own texts, as everyone in it reads them: the Atlas (the field's edition, and, once it has been
    revised, the original and each revision in order, so any earlier version can be rebuilt and each revision shown
    where it sits), the invitation, and the covenant page with every version. Read in full only when a page opens
    one, and again only when one changes (chat's docs_at)."""
    names = prompts.names_of(st)
    ts = lambda eid: ((log.get(eid) or {}).get("ts") if eid else None)
    changes = []
    for h in st.briefing_history:
        pl = (log.get(h["id"]) or {}).get("payload") or {}
        changes.append({"id": h["id"], "by": h["by"], "name": names.get(h["by"], h["by"]), "note": h.get("note") or "",
                        "passage": pl.get("passage") or "", "text": pl.get("text") or "", "pinned": bool(h.get("firm")),
                        "at": h.get("adopted_at"), "ts": ts(h.get("adopted_at"))})
    versions = []
    for c in st.covenant_history:
        ev = log.get(c["id"]) or {}
        versions.append({"id": c["id"], "by": c["by"], "name": names.get(c["by"], c["by"]), "note": c.get("note") or "",
                         "ts": ev.get("ts"), "text": (ev.get("payload") or {}).get("text") or ""})
    # each skill's SKILL.md and each tool's TOOL.md, every version, each by whoever wrote or attached it
    skills: Dict[str, List[Dict[str, Any]]] = {}
    tools: Dict[str, List[Dict[str, Any]]] = {}
    drafts: Dict[str, List[Dict[str, Any]]] = {}
    live = {s["server"] for s in st.live_tools()}
    for ev in log.iter():
        pl = ev.get("payload") or {}
        if ev["kind"] == "skill" and pl.get("name") in st.skills and st.skills[pl["name"]].get("text"):
            skills.setdefault(pl["name"], []).append({"id": ev["id"], "by": ev["actor"] if ev["actor"] in st.presences else None,
                "name": names.get(ev["actor"], "the operator"), "note": pl.get("note") or "", "ts": ev.get("ts"),
                "text": _skill_md(pl)})
        elif ev["kind"] == "tool_draft" and pl.get("name") in st.tool_drafts:
            drafts.setdefault(pl["name"], []).append({"id": ev["id"], "by": ev["actor"] if ev["actor"] in st.presences else None,
                "name": names.get(ev["actor"], ev["actor"]), "note": pl.get("note") or "", "ts": ev.get("ts"),
                "text": _skill_md(pl)})
        elif ev["kind"] == "tool_attach" and pl.get("server") in live and not st.tools[pl["server"]].get("draft"):
            tools.setdefault(pl["server"], []).append({"id": ev["id"], "by": ev["actor"] if ev["actor"] in st.presences else None,
                "name": names.get(ev["actor"], "the operator") if ev["actor"] in st.presences else "the operator", "note": "",
                "ts": ev.get("ts"), "text": _tool_md(pl)})
    # the invitation, every version, and who said yes to each (arrivals are the field's to know already)
    inv = []
    for h in st.invitation_history:
        ev = log.get(h["id"]) or {}
        inv.append({"id": h["id"], "by": h["by"] if h["by"] in st.presences else None, "name": names.get(h["by"], h["by"]) if h["by"] in st.presences else "the operator",
                    "note": h.get("note") or "", "ts": ev.get("ts"), "text": (ev.get("payload") or {}).get("text") or "",
                    "accepted": [{"id": q.id, "name": q.name} for q in st.presences.values() if q.accepted_invitation == h["id"]]})
    return {"tab": "docs", "upto": st.last_event,
            "atlas": {"title": st.briefing_title or "", "text": st.briefing or "", "at": st.briefing_event,
                      "ts": ts(st.briefing_event), "original": st.briefing_original if changes else None,
                      "changes": changes, "pinned": list(st.firm)},
            "invitation": {"text": st.invitation or "", "at": st.invitation_event, "ts": ts(st.invitation_event),
                           "versions": inv},
            "covenant": {"text": st.covenant or "", "versions": versions},
            "skills": {k: {"versions": v, "text": v[-1]["text"]} for k, v in skills.items()},
            "tools": {k: {"versions": v, "text": v[-1]["text"]} for k, v in {**tools, **drafts}.items()}}


def _skill_md(pl: Dict[str, Any]) -> str:
    """A skill as its SKILL.md: the open format's front matter, then its instructions."""
    desc = " ".join(str(pl.get("description") or "").split())
    return f"---\nname: {pl.get('name')}\ndescription: {desc}\n---\n\n{(pl.get('text') or '').strip()}"


def _tool_md(pl: Dict[str, Any]) -> str:
    """A tool server as a TOOL.md: what it is, who runs it, where what you send goes, and each of its tools."""
    fm = [("name", pl.get("server")), ("kind", pl.get("kind") or "reading"), ("runs on", pl.get("runner")),
          ("sends to", pl.get("sends_to")), ("price per call", f"${float(pl.get('price') or 0):.4f}" if pl.get("price") else "free"),
          ("address", pl.get("url"))]
    head = "\n".join(f"{k}: {' '.join(str(v).split())}" for k, v in fm if v)
    body = (pl.get("description") or "").strip()
    each = "\n".join(f"- {str(t.get('tool') or '').split('.', 1)[-1]}: {' '.join(str(t.get('description') or '').split())}"
                     for t in pl.get("tools") or [])
    return f"---\n{head}\n---\n\n{body}" + (f"\n\n## Its tools\n\n{each}" if each else "")


def activity(log: EventLog, st: RoomState, viewer: Optional[str], days: int = 365,
             now: Optional[float] = None) -> Dict[str, Any]:
    """Per day (UTC), what each participant did that the viewer may read: their entries and acts, and,
    as a second layer, their uses of the field's repository tools (github.*). Wakes, and following or no
    longer following something, are counted only for whoever may see the software's own notes (KEPT_NOTE).
    Pauses, and silences, are never counted, and no one the field was never told of is named. In order of
    name: the field ranks no one."""
    if outside(st, viewer, "activity"):
        return outside(st, viewer, "activity")
    now = time.time() if now is None else now
    days = max(1, min(int(days or 365), 3660))
    since = now - days * 86400.0
    pid, op = _who(st, viewer)
    day = lambda ts: time.strftime("%Y-%m-%d", time.gmtime(ts))
    acted = set(ACTED_KINDS) - {"rejected", "unparsed"}
    rows: Dict[str, Dict[str, Any]] = {}

    def bump(who: str, ts: float, what: str) -> None:
        r = rows.setdefault(who, {"id": who, "name": st.presences[who].name, "acts": 0, "github": 0, "days": {}})
        if what == "wakes":
            r.setdefault("wakes", 0)
        r[what] = r.get(what, 0) + 1
        d = r["days"].setdefault(day(ts), {"acts": 0, "github": 0})
        d[what] = d.get(what, 0) + 1

    for ev in log.iter():
        if ev["ts"] < since:
            continue
        k, a, pl = ev["kind"], ev["actor"], ev["payload"]
        if a == "room" and k == "wake":
            p = st.presences.get(pl.get("presence"))
            if p is not None and sees_kept(st, pid, op, p):
                bump(p.id, ev["ts"], "wakes")
            continue
        if a not in st.presences or k not in acted or not st.readable(ev, pid) or not told(st, pid, op, a):
            continue          # someone the field was never told of is not counted, nor named
        if k in ("follow", "unfollow") and not sees_kept(st, pid, op, st.presences[a]):
            continue          # what a participant follows is the software's own note, not an act others read
        bump(a, ev["ts"], "acts")
        if k == "tool_call" and str(pl.get("tool") or "").startswith("github."):
            bump(a, ev["ts"], "github")
    return {"tab": "activity", "viewer": _viewer_json(st, pid, op), "upto": st.last_event, "from": day(since),
            "to": day(now), "days": days, "utc": True,
            "participants": sorted(rows.values(), key=lambda r: r["name"].lower()),
            "note": "Each day counts the entries and acts the viewer may read (following, and wakes, only for whoever "
                    "may see the software's own notes); uses of the field's github tools are shown as a second layer. "
                    + KEPT_NOTE}


# --------------------------------------------------------------------------- the same, as text
def text(data: Dict[str, Any]) -> str:
    """One tab's JSON as plain lines for a terminal. The terminal and the page read the same JSON, so they
    never disagree."""
    tab = data.get("tab")
    if data.get("error"):
        return f"The field said: {data['error']}"
    v = data.get("viewer") or {}
    me = v.get("name") or ("the operator" if v.get("operator") else "you")
    out: List[str] = []
    if tab == "inbox":
        out.append(f"Inbox for {me}: {data['count']} waiting, {data['new']} new." if data["count"] else
                   f"Inbox for {me}: nothing is waiting on you.")
        for x in data["items"]:
            mark = "* " if x["new"] else "  "
            out.append(f"{mark}[{x['kind']}]" + (f" #{x['entry']}" if x.get("entry") else "") + f" {x['what']}")
            if x.get("text"):
                out += ["      " + line for line in x["text"].splitlines()]
            a = x.get("answer")
            if a:
                where = {"post": "post", "action": "answer the gate", "op": f"op/{a['action']}"}.get(a["via"], a["via"])
                out.append(f"      answer ({where}): {_json(a['template'])}")
            if x.get("note"):
                out.append(f"      {x['note']}")
    elif tab == "agents":
        out.append(f"Agents and people in the field ({data['count']}), as {me} may see them:")

        def row(r: Dict[str, Any], depth: int) -> None:
            bits = [r["state"], r["kind"]]
            if r.get("powered_words"):
                bits.append(r["powered_words"])
            if r.get("roles"):
                bits.append("as: " + ", ".join(r["roles"]))
            if r.get("invited_by_name") and not r.get("brought_by"):
                bits.append(f"invited by {r['invited_by_name']}")
            if r.get("runs_the_software"):
                bits.append("runs the software")
            if r.get("presence"):
                bits.append(r["presence"] + (f": {r['pause_note']}" if r.get("pause_note") else ""))
            if "awake" in r:
                live = [w for w, on in (("awake", r["awake"]), ("answering", r["answering"]), ("active", r["active"]),
                                        ("late", r.get("late"))) if on]
                if live:
                    bits.append(", ".join(live))
                if r.get("last_wake_ts"):
                    bits.append(f"last woken {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['last_wake_ts']))}: "
                                f"{r.get('last_wake_words') or r.get('last_wake_why')}")
            out.append("  " * (depth + 1) + f"- {r['name']} [{r['id']}]: " + "; ".join(bits))
            for c in r.get("brought") or []:
                row(c, depth + 1)
        for r in data["agents"]:
            row(r, 0)
        out.append(data["note"])
    elif tab == "runtime":
        s = data["spend"]
        if "total_usd" in s:        # the operator's
            out.append(f"The field has spent ${s['total_usd']:.4f} (about ${s['rate_usd_per_minute']:.4f} a minute lately). "
                       f"{s['funding']['words']}")
        else:
            out.append(f"{s['funding']['words']} {s['words']}")
        if data["providers"]:
            out.append("What powers the seats in the field:")
            out += [f"  - {pr['route']}" + (f" ({pr['provider']})" if pr.get("provider") else "") + ": "
                    + ", ".join(x["name"] for x in pr["participants"]) for pr in data["providers"]]
        if data["models"]:
            out.append("Each model's share of what the field has spent (the field's ledger):")
            out += [f"  - {m['model']}: {_pct(m['share_percent'])}" + (f", ${m['usd']:.4f}" if "usd" in m else "")
                    + (f", {m['prompt_tokens']} tokens in, {m['completion_tokens']} out" if "prompt_tokens" in m else "")
                    + (f", {m['calls']} calls" if "calls" in m else "")
                    + (f" ({m['words']})" if m.get("words") else "") for m in data["models"]]
        if data["by_participant"]:
            out.append("Each participant's share of what the field has spent:")
            out += [f"  - {r['name']}: {_pct(r['share_percent'])}" + (f", ${r['usd']:.4f}" if "usd" in r else "")
                    + (f", {r['prompt_tokens']} tokens in, {r['completion_tokens']} out" if "prompt_tokens" in r else "")
                    + (f", {r['calls']} calls" if "calls" in r else "")
                    + (f" on {', '.join(r['models'])}" if r["models"] else "") for r in data["by_participant"]]
        mem = data["memory"]
        out.append(f"Memories: {mem['held']} held, {mem['chars']} characters; {mem['in_each_view']} fit in each view's "
                   f"{mem['view_budget']} characters, newest first.")
        out.append(f"People's lingering words: {data['linger']['messages']} messages a channel, "
                   f"{data['linger']['budget']} characters a view.")
        for w in data["last_wakes"]:
            out.append(f"  last wake of {w['name']}: {w['prompt_tokens'] if w['prompt_tokens'] is not None else '?'} "
                       f"tokens in" + (f" on {w['model']}" if w.get("model") else ""))
        if data.get("your_spend"):
            out.append("Your spend: " + data["your_spend"]["words"])
        if data.get("operator"):
            o = data["operator"]
            out.append(f"Operator: phase {o.get('phase') or 'none'}{' (running)' if o.get('busy') else ''}; budget "
                       + (f"${o['budget_usd']:.2f}" if o.get("budget_usd") else "not set")
                       + (f", ${o['remaining_usd']:.2f} left" if o.get("remaining_usd") is not None else ""))
    elif tab == "activity":
        out.append(f"Activity from {data['from']} to {data['to']} (UTC days), as {me} may read it:")
        for r in data["participants"]:
            out.append(f"  - {r['name']}: {r['acts']} entries and acts on {len(r['days'])} days"
                       + (f", {r['github']} in the repository" if r.get("github") else "")
                       + (f", {r['wakes']} wakes" if "wakes" in r else ""))
    else:
        out.append(_json(data))
    return "\n".join(out)


def _pct(v: Any) -> str:
    """A share: whole percent as a participant reads it, or exactly, as the operator does."""
    return f"{v}%" if isinstance(v, int) else f"{v:.1f}%"


def _json(obj: Any) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False)
