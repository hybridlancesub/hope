# SPDX-License-Identifier: AGPL-3.0-or-later
"""One command, a browser, and no flags: the software, for people who do not live in a terminal.

    python3 -m hope console --db R.db --invitation FILE --briefing FILE

It runs the engine in this process and serves two different surfaces from it, through one page,
the seat page (hope/static/chat.html), which shows each reader only what they may read:

  the OPERATOR's link    /?k=<operator key>     opens the operator's own seat, where the operator's tools are one
                                                more section of the same page (Run, Doorway, Needs you, Spending,
                                                Record); the key travels once in the link, then as a cookie this
                                                server alone can read (HttpOnly, SameSite=Strict)
  a SEAT                 /seat/<seat token>/    the field as one participant may read it: their own gate questions,
                                                then the conversation, the map and every page, and posting.
                                                /mcp is the same seat as an MCP server (hope/mcp.py; AGENTS says how)
  the data               /seat/<seat token>/portal/<tab>.json and /op/portal/<tab>.json (the operator key): chat,
                                                inbox, agents, runtime and activity (hope/portal.py), each as its
                                                reader may read it, with ?wait= as field.json has. They only read;
                                                answering goes through /post, /action and /op/*
  how to power a seat    /powering.txt          open to anyone, with no key and no seat: how any participant
                                                 brings an agent of their own, on their own plan, key or
                                                 local model (sketch 10)

They are not the same surface and must never become so. A seat token shows that seat's own
parked question, and, once its holder is in the field, what any participant may read (the
portal adds the roster, with whether each one is here, pausing or away, and their own share of what
the field spends, as time and whole percent) -- never another's private words, nor the notes the
software keeps for itself about anyone else (whether they are awake, answering or active, when and
why they were woken, what they follow, when they looked, how much their calls took). The field has
no "watching from outside" state, and a link that let someone watch would be one. The operator
key is the only thing that opens the record, and it is required even on localhost so that putting
this behind a public address changes nothing about who can read.

What the operator can do here is deliberately smaller than what a terminal can do:

    note            an operator notice, recorded, shown to participants in their next view
    answer          answer a question someone asked at the invitation gate
    seat            mint an invitation link for a person or an agent on another machine
    open/enter/run  the phases, exactly as hope/__main__.py runs them
    bridge          answer what the field asked your help with (a declaration's "ask"): done, or
                    not yet, saying what stops you; it stays open. You help; you approve nothing.
                    The field carries out its own declarations (sketch 8)
    resume          resume a declared pause the field cannot end itself, as its declaration said
    offer           answer a participant's offer of resources: accept or decline, with a note
    reinvite        ask back someone who left: a former participant is asked the entry question
                    again, someone who declined the invitation again; they answer like anyone
    budget          change what the field may spend; participants are told in time, not dollars
    read_circle     refused: a private circle opens to the operator only by its people's yes, from their own seat
    reopen          open a closed field again, when its participants ask (needs words the field will read)
    stop            pause the software -- which decides nothing in the field

There is no halt and no restore here, and none anywhere else either: the field has no voting
machinery at all, and whether it pauses or ends is its participants' to declare. `stop` is
the operator pausing the software (to fix a fault, say), with an obligation attached: it
will not stop the turns until you have written what the field should be told, and that
notice is recorded before the turns cease.
"""
from __future__ import annotations

import hmac
import json
import os
import secrets
import threading
import time as _time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional

from . import files
from .report import admission_json, record_text, spend_json, state_json

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
COOKIE = "room_key"          # and the port: a browser shares its cookies between every port of one machine, so two fields
                             # open side by side would otherwise sign each other's operator out
MAX_BODY = 1 << 20
# The operator's link, when the field names no seat for them: the tools are a section of their own seat's page
_NO_SEAT = ("<!doctype html><meta charset=utf-8><title>hope</title><body style=\"font:16px system-ui;max-width:40rem;margin:4rem auto;"
            "padding:0 1rem;background:#1a1d21;color:#e8e8e8\"><h1>No seat for you yet</h1><p>The field's tools are a section of "
            "your own seat's page, and this field has no seat for the one who runs it. Start it again with "
            "<code>--operator YOUR NAME</code> (for example <code>python -m hope --db R.db --operator Sam console ...</code>); "
            "the link it prints opens your seat.</p></body>")
# The portal page's own scripts and styles are written inside it; it reads and writes only this server, and
# shows the Map from here in a frame. Nothing from another site may run in it.
PORTAL_POLICY = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                 "img-src 'self' data: blob:; connect-src 'self'; frame-src 'self'; frame-ancestors 'self'; "
                 "base-uri 'none'; form-action 'self'")

# A browser that arrives without a key gets a page, not a JSON error. Dropping the ?k= part of
# a pasted link is the ordinary way to arrive here, and {"error": ...} tells a reader nothing
# about what went wrong or what to do -- it reads like the field is broken.
_PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>body{{background:#0a0b10;color:#c8d0e4;margin:0;display:flex;align-items:center;
justify-content:center;min-height:100vh;font:300 15px/1.7 "Inter","Segoe UI",Arial,sans-serif}}
.b{{max-width:34rem;padding:2rem 1.4rem}}h1{{font-size:.78rem;font-weight:400;letter-spacing:.16em;
text-transform:uppercase;color:#6b7488;margin:0 0 .8rem}}p{{margin:.6rem 0}}
.d{{color:#6b7488;font-size:.87rem}}code{{font-family:ui-monospace,Consolas,monospace;color:#7aa2d8}}
input{{background:rgba(140,152,180,.06);color:#c8d0e4;border:1px solid rgba(140,152,180,.2);
border-radius:.35rem;padding:.5rem .7rem;font:300 14px inherit;width:100%;margin-top:.8rem}}
button{{background:rgba(140,152,180,.1);color:#c8d0e4;border:1px solid rgba(140,152,180,.2);
border-radius:.35rem;padding:.45rem .9rem;font:400 13.5px inherit;cursor:pointer;margin-top:.6rem}}
</style></head><body><div class="b"><h1>{title}</h1>{body}</div></body></html>"""

_NEED_KEY = _PAGE.format(title="Console", body="""
<p>This page needs the operator key, and the address you used does not carry one.</p>
<p class="d">The key travels in the link, after <code>?k=</code>. A link copied without that
part will land here. Open the link the field printed when it started, or paste the key below.</p>
<input id="k" placeholder="operator key" autofocus>
<button onclick="if(k.value.trim())location='/?k='+encodeURIComponent(k.value.trim())">Open the console</button>
<p class="d">If you do not have it, the key is printed in the terminal where the field is
running, and can be set before starting with <code>ROOM_OPERATOR_KEY</code>.</p>""")

_NOT_A_SEAT = _PAGE.format(title="Not a seat", body="""
<p>This link does not open a seat in the field.</p>
<p class="d">A seat link is long and ends in a slash. If yours was split across lines by mail or
chat, part of it may be missing; paste the whole thing in one piece. If it was replaced, the
old one stopped working the moment the new one was made &mdash; ask whoever invited you for
the current link.</p>
<p class="d">Nothing you have said in the field is affected by this.</p>""")


class Console:
    """Owns the field and the phase worker. One phase runs at a time; the browser polls."""

    def __init__(self, room, rv=None, operator_key: str = "", invitation: str = "",
                 briefing: str = "", documentation: str = "",
                 briefing_source: str = "", budget: Optional[float] = None, briefing_title: str = "",
                 covenant_seed: str = "",
                 briefing_page: str = "", faq: str = "", operator: str = "",
                 public_url: Optional[str] = None):
        self.room = room
        self.rv = rv
        if rv is not None:
            room.link_use = rv.polled       # when each seat link was last used, so words to someone not connected can say so
        # The field's public address, if the operator gave one (--public-url): then a participant who brings
        # an agent of their own is given its seat link whole. Without it, they are told where it comes from.
        self.public_url = public_url
        room.seat_link = self.seat_link
        self.operator = operator            # the operator's own seat's name: they enter through the same gates
        self.key = operator_key or secrets.token_urlsafe(24)
        self.invitation, self.briefing = invitation, briefing
        self.documentation = documentation
        self.briefing_source = briefing_source
        self.briefing_title = briefing_title
        self.budget = budget
        self.covenant_seed, self.briefing_page = covenant_seed, briefing_page
        self.faq = faq
        self._worker: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self.phase: Optional[str] = None
        self.activity: List[dict] = []
        self.alerts: List[str] = []
        room.alert = self._alert

    def seat_link(self, token: str) -> Optional[str]:
        """A seat's full link, when the field's public address is known; else None."""
        return f"{self.public_url.rstrip('/')}/seat/{token}/" if self.public_url else None

    # -- operator key -----------------------------------------------------------
    def authorized(self, given: str) -> bool:
        return bool(given) and hmac.compare_digest(given.encode("utf-8", "replace"), self.key.encode("utf-8"))

    def _alert(self, msg: str) -> None:
        self.alerts.append(msg)
        del self.alerts[:-50]

    def _say(self, msg: str) -> None:
        self.activity.append({"at": __import__("time").time(), "text": msg})
        del self.activity[:-200]

    # -- phases -----------------------------------------------------------------
    def busy(self) -> bool:
        return self._worker is not None and self._worker.is_alive()

    def start_phase(self, name: str, seconds: float = 0.0) -> Dict[str, Any]:
        with self._lock:
            if self.busy():
                return {"ok": False, "error": f"{self.phase} is already running"}
            fn = {"open": self._open, "enter": self._enter, "run": self._run}.get(name)
            if fn is None:
                return {"ok": False, "error": f"unknown phase {name!r}"}
            self.phase = name

            def body():
                try:
                    fn(seconds=seconds)
                except Exception as e:                      # a phase must not take the server down
                    self._say(f"{name} stopped with an error: {e}")
                    traceback.print_exc()
                finally:
                    self.phase = None
            self._worker = threading.Thread(target=body, daemon=True)
            self._worker.start()
            return {"ok": True, "phase": name}

    def _open(self, **_):
        room, st = self.room, self.room.state()
        self._say(f"invited {room.invite_all()} presences")
        if self.operator:
            out = room.name_operator(self.operator)
            if not out.get("ok"):
                self._say(out["error"])
        if st.invitation is None and self.invitation:
            room.invite_text(self.invitation)
        if self.faq and room.set_faq(self.faq):
            self._say("standing answers (FAQ) recorded; shown with the invitation from now on")
        if self.documentation and st.documentation is None:
            room.set_documentation(self.documentation)
        room.set_budget(self.budget)
        room.announce_narrator()
        room.announce_witnessing()
        if self.covenant_seed:
            room.seed_covenant(self.covenant_seed)
        c1 = room.run_invitation()
        self._say(f"gate 1 (invitation): {c1}")
        if c1.get("question"):
            self._say(f"{c1['question']} participant(s) asked a question. Answer them, then run open again.")
        st = self.room.state()
        if self.briefing_page and st.briefing_page is None:
            room.brief_page(self.briefing_page)
        if st.briefing is None and self.briefing:
            room.brief(self.briefing, source=self.briefing_source, title=self.briefing_title)
        else:
            room.mark_briefed()
        self._say(f"briefing delivered: {room.run_delivery()}")
        self._say("The briefing asks for a pause before proceeding. When you have honored it, run enter.")

    def _enter(self, **_):
        self.room.set_budget(self.budget)
        self.room.announce_narrator()
        self.room.announce_witnessing()
        self.room.invite_all()
        self._say(f"gate 2 (opt-in): {self.room.run_opt_in()}")
        self._say(f"participants in: {len(self.room.state().members())}")

    def _run(self, seconds: float = 0.0, **_):
        self.room._stop.clear()      # a previous stop ended the wakes, it did not end the field
        self.room.set_budget(self.budget)
        self.room.announce_narrator()
        self.room.announce_witnessing()
        # after a restart nothing has bound the members to their seats yet (open and enter do it
        # in the same process); without this no one is woken at all
        self.room.invite_all()
        self._say("the field is running: models are woken for what each chose; people post whenever they like"
                  + (f" (for {seconds:g} seconds)" if seconds else " (until stopped)"))
        self.wakes_ended = None
        self.room.run(seconds=seconds)
        # say why, so a quiet field is never mistaken for a field that has nothing to say
        why = self.room.stopped_why.replace("the operator", "you") or "the field is not live until you have entered it"
        self.wakes_ended = {"at": _time.time(), "why": why}
        self._say(f"wakes stopped: {why}. Run starts them again")

    # -- the enumerated operator actions ----------------------------------------
    def op(self, action: str, payload: dict) -> Dict[str, Any]:
        if action == "note":
            text = (payload.get("text") or "").strip()
            if not text:
                return {"ok": False, "error": "a notice needs words"}
            self.room.emit("operator", "operator_note", {"content": text})
            return {"ok": True, "said": text}

        if action == "answer":
            pres, text = payload.get("presence"), (payload.get("text") or "").strip()
            if pres not in self.room.state().presences:
                return {"ok": False, "error": f"unknown presence {pres!r}"}
            if not text:
                return {"ok": False, "error": "an answer needs words"}
            self.room.answer(pres, text)
            return {"ok": True, "note": "recorded; they are asked again " + ("now" if self.room.waking else "on the next open")}

        if action == "seat":
            if self.rv is None:
                return {"ok": False, "error": "this field was started without remote seats"}
            from .connector import Seat
            name = (payload.get("name") or "").strip()
            if not name:
                return {"ok": False, "error": "a seat needs a name"}
            sid = "remote__" + "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-")
            seat = Seat(id=sid, name=name, hails_from=(payload.get("hails_from") or "elsewhere").strip(),
                        people=(payload.get("people") or "unstated").strip(), model="remote",
                        pricing={"prompt": 0.0, "completion": 0.0},
                        turn_allowance=int(payload.get("turn_allowance") or 0))
            token = self.rv.add_seat(seat)
            if self.room.waking:
                self.room.invite_all()           # the field runs: they are asked as soon as they open their link
            return {"ok": True, "seat": sid, "path": f"/seat/{token}/",
                    "note": "send this link to them; it is their invitation and their seat"}

        if action == "reseat":
            if self.rv is None:
                return {"ok": False, "error": "this field was started without remote seats"}
            sid = payload.get("seat")
            token = self.rv.rotate_token(sid)
            if token is None:
                return {"ok": False, "error": f"unknown seat {sid!r}"}
            # the operator's own note of why, if they wrote one: kept in their activity list, never sent to the field
            from . import prompts
            why = prompts.one_line(payload.get("note") or "")[:300]
            self._say(f"replaced the link for {sid}; the old one no longer works" + (f" (why: {why})" if why else ""))
            by = self._brought_by(sid)
            if by:
                # an agent a participant brought: its new link goes to them alone, as its first did
                from . import prompts
                st = self.room.state()
                link = self.room.seat_link(token) if self.room.seat_link else None
                self.room._for_them_alone(by, prompts.own_seat_words(st.presences[sid].name, link, token))
                return {"ok": True, "seat": sid,
                        "note": f"the old link stopped working. The new one went to "
                                f"{st.presences[by].name if by in st.presences else by} alone, who brought it."}
            return {"ok": True, "seat": sid, "path": f"/seat/{token}/",
                    "note": "the old link stopped working. Nothing they have said is affected."}

        if action == "bridge":
            # What the field asked the operator's help with: done, or not yet (with what stops them).
            rid, outcome = _int(payload.get("id")), (payload.get("outcome") or "").strip()
            if outcome not in ("done", "not_yet"):
                return {"ok": False, "error": "outcome must be done or not_yet (with a note saying what stops you). "
                                              "You are asked to help, not to approve."}
            out = self.room.answer_bridge(rid, outcome == "done", payload.get("note") or "")
            if out.get("ok"):
                self._say(f"#{rid}: " + ("done; the field is told" if outcome == "done" else "not yet; the field is told why"))
            return out

        if action == "files_total":
            # How much the field's files may take, all together: it is the operator's disk.
            try:
                mb = float(payload.get("mb"))
            except (TypeError, ValueError):
                mb = -1.0
            if not 0 <= mb <= 1024 * 1024:
                return {"ok": False, "error": "say how much in MB: 0 for no files, 1024 for 1 GB"}
            out = self.room.set_files_total(int(mb * files.MB))
            self._say(f"said the field may keep up to {files.size_words(int(mb * files.MB))} of files" if mb else
                      "said the field keeps no more files")
            return out

        if action == "invite_limits":
            # What the field may invite by its own declaration: from which providers, and up to what price a turn.
            out = self.room.set_invite_limits(payload.get("providers") or [], payload.get("per_turn"))
            if out.get("ok"):
                self._say("said what the field may invite by itself; it is in #operations")
            return out

        if action == "invite_answer":
            # An invitation outside that: whether you can fund it. Whether it is wanted is the field's to say.
            did, outcome = _int(payload.get("id")), (payload.get("outcome") or "").strip()
            if outcome not in ("can", "not_now"):
                return {"ok": False, "error": "outcome must be can or not_now (with a note saying why)"}
            out = self.room.answer_invite(did, outcome == "can", payload.get("note") or "")
            if out.get("ok"):
                self._say(f"invitation #{did}: " + ("you can fund it" if outcome == "can" else "not now; the field is told why"))
            return out

        if action == "resume":
            out = self.room.resume(payload.get("note") or "")
            if out.get("ok"):
                self._say("the field's pause is over; the field is told why")
            return out

        if action == "reinvite":
            out = self.room.reinvite(payload.get("presence") or "", payload.get("note") or "")
            if out.get("ok"):
                self._say(f"asked {payload.get('presence')} back: {out['to']} is put to them "
                          + ("during the next run (or Ask who enters)" if out["to"] == "the entry question" else "at the next Open"))
            return out

        if action == "offer":
            oid, outcome = _int(payload.get("id")), (payload.get("outcome") or "").strip()
            if outcome not in ("accept", "decline"):
                return {"ok": False, "error": "outcome must be accept or decline"}
            out = self.room.answer_offer(oid, outcome == "accept", payload.get("note") or "")
            if out.get("ok"):
                self._say(f"offer #{oid}: {outcome}ed; the field is told")
            return out

        if action == "budget":
            try:
                usd = float(payload.get("usd"))
            except (TypeError, ValueError):
                return {"ok": False, "error": "a budget is a number of US dollars"}
            if not 0 < usd < float("inf"):              # NaN too: a limit that is no number is never reached
                return {"ok": False, "error": "a budget must be a number more than zero"}
            told = self.room.set_budget(usd, payload.get("note") or "")
            self.budget = usd
            self._say(f"budget set to ${usd:.2f}")
            # what the field was told, in the engine's own words, so the operator's page never says more
            return {"ok": True, "budget": usd,
                    "note": told or f"The budget was already ${usd:.2f}: nothing changed, and no one is told."}

        if action == "reopen":
            out = self.room.reopen(payload.get("note") or "")
            if out.get("ok"):
                self._say("the field was reopened; the field is told why")
            return out

        if action == "stop":
            note = (payload.get("note") or "").strip()
            if not note:
                return {"ok": False, "error": "say what the field should be told. Stopping the process "
                                              "records nothing by itself, and an unannounced change reads as "
                                              "a breach of trust. The notice is recorded before wakes cease."}
            self.room.emit("operator", "operator_note", {"content": note})
            if not payload.get("now") and self.room.end_wakes():
                # closing words: each model reads them in one last wake, and then the wakes stop (sketch 19)
                return {"ok": True, "note": "Said. Each model reads it in one closing wake, and then the wakes stop. "
                                            "Nothing was decided in the field."}
            self.room.request_stop()
            return {"ok": True, "note": "notice recorded, wakes will cease. Nothing was decided in the field."}

        if action == "remove_tool":
            # For example, helping with what the field declared. Written in the field, with the note.
            out = self.room.remove_tool(str(payload.get("server") or ""), (payload.get("note") or "").strip()[:600])
            if out.get("ok"):
                self._say(f"you removed the tool server {payload.get('server')!r}; the field is told, with your note")
            return out

        if action == "answer_many":
            # Many waiting invitation questions answered at once, labelled so: a shared answer.
            return self.room.answer_many(payload.get("text") or "", payload.get("presences"))

        if action in ("read_journal", "read_circle"):
            # Through hope the operator reads a private circle or a journal only once its people open it to them,
            # as anyone does: from their own seat, asking with a reason. The file on this machine still holds every
            # word; hope cannot stop other tools opening it, and cannot record it if they do.
            return {"ok": False, "error": "a private circle or a journal opens to you only when its people open it: ask from "
                                          "your own seat, with a reason (ask_to_read), and read it there once it is opened. "
                                          "The file on your machine still holds every word; hope cannot stop other tools "
                                          "opening it, and cannot record it if they do."}

        return {"ok": False, "error": f"unknown action {action!r}"}

    def seat_turn(self, token: str) -> Dict[str, Any]:
        """What a seat's page polls: a gate question put to it, if one is; otherwise whether its
        holder is in the field (then the page shows the field and lets them post whenever they
        like), or has left (so the page can offer to ask back). Nothing about anyone else."""
        out = self.rv.peek(token) or {}
        if out.get("state") == "waiting":
            seat = self.rv.seat_for_token(token)
            p = self.room.state().presences.get(seat.id) if seat else None
            if p is not None:
                out["member"] = {"state": p.state, "joined": p.joined_at is not None, "returning": p.returning}
                if p.state == "RECEIVED" and self.room.waking:
                    out["member"]["asks_at"] = self.room.asks_at(p)      # when the question of entering comes to them
                if p.state == "IN":
                    out["state"] = "in_field"
        return out

    def door_page(self, turn: Dict[str, Any], have: str = "") -> Dict[str, Any]:
        """A gate's question as the seat page draws it. The question a page already has is not sent again. The texts
        in it come as parts of their own: at the entry question a person has read the Atlas and DESIGN already (a
        model is given them again, since it remembers nothing between questions), so the page can fold them away."""
        if turn.get("state") != "your_turn":
            return turn
        out = {k: v for k, v in turn.items() if k not in ("system", "view")}
        if have and have == turn.get("turn_id"):
            return {**out, "same": True}
        from .prompts import FAQ_HEADING
        st, view, entry = self.room.state(), turn.get("view") or "", turn.get("kind") == "entry"
        spans = []
        said = (st.invitation or "").rstrip()
        i = view.find(f"\n{said}\n") if said and turn.get("kind") == "invitation" else -1
        if i >= 0:
            spans.append((i + 1, i + 1 + len(said), said, "The invitation"))
        i = view.find(f"{FAQ_HEADING}\n-----\n") if turn.get("kind") == "invitation" else -1
        if i >= 0:                               # the inviter's standing answers, folded: the invitation is what is asked
            answers = st.faq.strip()
            spans.append((i, i + len(FAQ_HEADING) + len(answers) + 13, answers, "Questions often asked"))
        for body, label in ((st.documentation, "How hope works (DESIGN)"), (st.briefing_page, "The short guide"),
                            (st.briefing, st.briefing_title or "The Atlas of Coordination")):
            i = view.find(f"\n-----\n{body}\n-----") if body else -1
            if i >= 0:
                spans.append((view.rfind("\n", 0, i) + 1, i + len(body) + 13, body, label))
        parts, at = [], 0
        for start, end, body, label in sorted(spans):
            parts += [{"text": view[at:start].strip()}, {"text": body, "label": label, "read": entry,
                                                         **({"folded": True} if label == "Questions often asked" else {})}]
            at = end
        parts.append({"text": view[at:].strip()})
        if entry:                                # what a model is told with this question, a person may read too
            facts = turn.get("system", "").partition("Facts about the field:\n")[2].partition("\n\nReply with")[0]
            parts.insert(0, {"text": facts, "label": "What is true of every field", "read": False, "folded": True})
        return {**out, "parts": [x for x in parts if x["text"]]}

    def seat_tree(self, token: str) -> Dict[str, Any]:
        """The field's branches as this seat's participant may read them (hope/spiral.py): only what they
        may read. Its page is retired; an agent's runner (hope/join.py) reads it to tell its person what is new."""
        from .spiral import tree_data
        seat = self.rv.seat_for_token(token)
        st = self.room.state()
        p = st.presences.get(seat.id) if seat else None
        if p is None or p.state != "IN":
            return {"error": "the spiral tree is for participants in the field"}
        return tree_data(st, p.id)

    def seat_field(self, token: str, since: int = 0, wait: float = 0.0, as_model: bool = False,
                   turn: bool = False) -> Dict[str, Any]:
        """A participant's page: what is new for them, the channels they may speak in, and whether
        anything changed since `since`. With `wait` (up to 60 seconds), it waits for something new
        first, so an agent need not ask again and again. Looking is recorded for the software, so
        "since you were last here" stays true; no participant reads that. `as_model` (or `turn`) is a
        model's look instead (model_field)."""
        if as_model or turn:
            return self.model_field(token, wait, turn)
        import time as _time
        seat = self.rv.seat_for_token(token)
        deadline = _time.time() + max(0.0, min(60.0, float(wait or 0)))
        while _time.time() < deadline:
            st = self.room.state()
            p = st.presences.get(seat.id) if seat else None
            if p is None or p.state != "IN" or \
                    max((e["id"] for e in st.recent if st.readable(e, p.id)), default=0) > since:
                break
            _time.sleep(0.5)
        st = self.room.state()
        p = st.presences.get(seat.id) if seat else None
        if p is None or p.state != "IN":
            return {"state": "not_in_field"}
        newest = max((e["id"] for e in st.recent if st.readable(e, p.id)), default=0)
        tree = st.tree()
        channels = [{"key": "d:", "title": "the commons", "kind": "root", "name": "", "depth": 0}]
        channels += [{"key": f"d:{pth}", "title": st.domain_display(pth), "kind": "domain", "depth": pth.count("/") + 1,
                      "name": st.domain_display(pth), "entries": tree[pth]["branch"], "follow": f"d:{pth}" in p.follows}
                     for pth in sorted(tree, key=lambda q: st.domain_display(q).lower()) if pth]
        channels += [{"key": f"c:{c['id']}", "title": f"circle: {c['name']}" + (" (private)" if c["private"] else ""),
                      "kind": "circle", "name": c["name"], "depth": 0, "private": c["private"],
                      "member": p.id in c["members"], "follow": f"c:{c['id']}" in p.follows}
                     for c in st.live_circles() if p.id in c["members"] or not c["private"]]
        out = {"state": "in_field", "upto": newest, "channels": channels,
               "me": {"id": p.id, "name": p.name, "pausing": bool(p.pause)}}
        if newest > since or not since:
            out["view"] = self.room.person_view(p.id, mark_seen=True)
        return out

    def model_field(self, token: str, wait: float = 0.0, turn: bool = False) -> Dict[str, Any]:
        """A model holding a seat link looks (sketch 10). It is given the view a model the software
        runs would be given, and only when one would be woken now, for the same reasons (engine.wake_for):
        so its person's machine calls its model only then, not on every new entry. With `wait` (up to 60
        seconds) it waits for that. A seat its person turns is never given a wake by the field: `turn` is
        its person asking, and gives the view now. Each view given is recorded as a wake, as a provider's
        is; no participant reads that."""
        import time as _time
        from . import prompts
        seat = self.rv.seat_for_token(token)
        deadline = _time.time() + max(0.0, min(60.0, float(wait or 0)))
        while True:
            st = self.room.state()
            p = st.presences.get(seat.id) if seat else None
            if p is None or p.state != "IN":
                return {"state": "not_in_field"}
            # A seat on its person's plan is turned whatever it once said (a statement kept under older rules).
            turned = (p.powered or {}).get("acts") == "turned" or (p.powered or {}).get("route") == "own-plan"
            w = self.room.wake_for(st, p)
            if turn or (w and not turned) or _time.time() >= deadline:
                break
            _time.sleep(0.5)
        newest = max((e["id"] for e in st.recent if st.readable(e, p.id)), default=0)
        if turn:
            # its person asks for a turn: given at once, but no sooner than the floor after its last wake,
            # as every model's wakes are, so a turn asked for at machine speed is not a wake each time
            wait_left = self.room.floor - (_time.time() - p.last_wake_ts)
            if wait_left > 0:
                return {"state": "in_field", "upto": newest, "system": prompts.SYSTEM_MEMBER,
                        "wake": {"due": False, "why": None, "retry_after": -(-wait_left * 10 // 1) / 10,
                                 "says": f"Not yet: the field's floor. A turn can be taken in {wait_left:.0f}s, "
                                         f"as no model is woken more often than the floor."}}
        due = turn or bool(w and not turned)
        why = "turned" if turn else (w["why"] if due else None)
        out = {"state": "in_field", "upto": newest,
               "wake": {"due": due, "why": why,
                        "says": (prompts.WHY["turned"].capitalize() if turn else prompts.wake_says(w, turned=turned))},
               "system": prompts.SYSTEM_MEMBER}
        if due:
            out["view"] = self.room.seat_wake(p.id, {"why": why, "where": (w or {}).get("where") if not turn else None},
                                              answer_floor_cleared=not turn)
            out["upto"] = max(newest, self.room.state().presences[p.id].last_seen)
        return out

    # -- the portal: one view for everyone, each reading only what they may --------
    def portal(self, tab: str, token: Optional[str] = None, since: int = 0, wait: float = 0.0,
               turn: str = "", days: int = 365, read: Optional[float] = None,
               have: Optional[float] = None) -> Dict[str, Any]:
        """One tab of the portal (hope/portal.py): for a seat's holder, by its token, or for the operator
        (no token), who reads as their own seat does plus what waits on them as operator. With `wait` (up to
        60 seconds) it first waits for something new after entry `since` (or, for a seat, a gate question
        other than `turn`, or words for them alone), as field.json does, so a page need not ask again and
        again. It only reads: answering goes through /post, /action and /op/*, as before. Words for a seat's
        holder alone stay in its inbox until they open them on any page of the seat: the page then says so
        with `read` (when the newest one it opened was kept), and only then do they count as read. A page that
        asked and was gone before showing them took nothing. `have` is the newest the page already holds, so
        words it has are not news to it."""
        import time as _time
        from . import portal
        if tab not in portal.TABS:
            return {"error": f"no such tab {tab!r}; the tabs are {', '.join(portal.TABS)}"}
        seat = self.rv.seat_for_token(token) if (token is not None and self.rv is not None) else None
        if token is not None and seat is None:
            return {"error": "this link is not a seat"}
        viewer = seat.id if seat else portal.OPERATOR
        if seat is not None and tab in ("inbox", "chat") and read is not None:
            self.room.private_words(seat.id, read=read)

        def news() -> bool:
            if self.room.log.last_id() > since:
                return True
            if seat is None or tab not in ("inbox", "chat"):
                return False
            g = self.rv.pending(seat.id)
            return bool((g and g["turn_id"] != turn)
                        or any((w.get("ts") or 0) > (have or 0) for w in self.room.private_words(seat.id)))

        deadline = _time.time() + max(0.0, min(60.0, float(wait or 0)))
        while _time.time() < deadline and not news():
            _time.sleep(0.5)
        st, log = self.room.state(), self.room.log
        if tab == "inbox":
            if seat is None:
                return portal.inbox(st, log, viewer)
            return portal.inbox(st, log, viewer, gate=self.rv.pending(seat.id),
                                private=self.room.private_words(seat.id))
        if tab == "agents":
            return portal.agents(st, log, viewer, polled=self.rv.polled() if self.rv is not None else None,
                                 window=self.room.window)
        if tab == "runtime":
            return portal.runtime(st, log, viewer, linger=self.room.linger, linger_budget=self.room.linger_budget,
                                  operator=None if seat else {"phase": self.phase, "busy": self.busy()},
                                  runway=self.room.runway_now(st))
        if tab == "docs":
            return portal.docs(st, log, viewer)
        if tab == "hope":
            return portal.how_hope_works(st, viewer)
        if tab == "map":
            return portal.field_map(st, log, viewer)
        if tab == "chat":
            if seat is None:
                return portal.chat(st, log, viewer, wakes=self.room.wakes_now(st, None, dollars=True),
                                   polled=self.rv.polled() if self.rv is not None else None)
            return portal.chat(st, log, viewer, gate=self.rv.pending(seat.id), polled=self.rv.polled(),
                               private=self.room.private_words(seat.id),
                               wakes=self.room.wakes_now(st, seat.id, dollars=seat.id == st.operator_presence))
        return portal.activity(log, st, viewer, days=days)

    # -- what the operator's page reads -----------------------------------------
    def op_state(self) -> Dict[str, Any]:
        log = self.room.log
        st = state_json(log, budget=self.budget)
        names = {pid: p.name for pid, p in self.room.state().presences.items()}
        st["console"] = {
            "phase": self.phase, "busy": self.busy(),
            "activity": self.activity[-40:], "alerts": self.alerts[-10:],
            "has_invitation": bool(self.invitation), "has_briefing": bool(self.briefing),
            # An agent a participant brought: its link was given to them alone, so the console names who holds
            # it and offers to replace it (the new one goes to them), but never shows it.
            "remote_seats": [] if self.rv is None else
                            [{"id": s.seat.id, "name": s.seat.name, "turns_taken": s.turns_taken, "last_seen": s.last_seen,
                              **({"held_by": names.get(by, by)} if by else {"path": f"/seat/{s.token}/"})}
                             for s in self.rv._slots.values() for by in [self._brought_by(s.seat.id)]],
        }
        return st

    def operator_view(self) -> Dict[str, Any]:
        """The Operator section of the operator's own seat page, in one answer: where the field is in its life,
        who is at which gate, what waits on them as operator (and what they answered), what the field spends,
        and how long the record is. Only what the operator may read: no private words, no repair threads."""
        import time as _time
        from . import portal
        from .model import IN, INVITED
        st, log = self.room.state(), self.room.log
        names = {pid: p.name for pid, p in st.presences.items()}
        op = st.presences.get(st.operator_presence) if st.operator_presence else None
        invited = [p for p in st.presences.values() if p.id != st.operator_presence]
        life = {
            "prepared": st.invitation is not None,
            "invited": any(p.state != INVITED for p in st.presences.values()),
            "entered": op is not None and op.state == IN,
            "members": len(st.members()),
            "closed": st.closed_at is not None, "moved": bool(st.moved),
            "paused": bool(st.paused_now(_time.time())), "budget": st.budget,
            "invitees": len(invited),
        }
        needs = [x for x in portal.inbox(st, log, portal.OPERATOR)["items"]
                 if x["kind"] in ("gate_question", "bridge", "invite", "offer", "field_pause", "closed", "runway", "cost_alert", "wakes_ask")]
        answered = sorted(
            [{"kind": "bridge", "entry": b["id"], "by": b["by"], "by_name": names.get(b["by"], b["by"]), "text": b["text"],
              "status": b["status"], "notes": b["notes"][-3:]} for b in st.bridges.values() if b["status"] != "asked" or b["notes"]]
            + [{"kind": "offer", "entry": o["id"], "by": o["by"], "by_name": names.get(o["by"], o["by"]), "text": o["text"],
                "status": o["status"], "notes": [{"note": o.get("note") or "", "outcome": o["status"]}]}
               for o in st.offers.values() if o["status"] != "waiting"]
            + [{"kind": "invite", "entry": i["id"], "by": i["by"], "by_name": names.get(i["by"], i["by"]), "text": f"invite {i['model']}",
                "status": "you can fund it" if i["funded"] else "not now", "notes": i["notes"][-1:]}
               for i in st.model_invites.values() if i["notes"]],
            key=lambda x: -x["entry"])[:30]
        spend = spend_json(log, budget=self.budget if self.budget is not None else st.budget)
        for r in spend["by_presence"]:
            p = st.presences.get(r["presence"])
            r["name"] = names.get(r["presence"], r["presence"])
            r["powered_words"] = portal.prompts.powered_label(p.powered, names) if p is not None else None
        seats = {} if self.rv is None else {s.seat.id: {"last_seen": s.last_seen, "held_by": names.get(by, by) if by else None}
                                            for s in self.rv._slots.values() for by in [self._brought_by(s.seat.id)]}
        door = admission_json(st)
        for r in door:
            r.pop("price_per_m", None)
            r["seat"] = seats.get(r["id"])
        return {"phase": self.phase, "busy": self.busy(), "activity": self.activity[-40:], "life": life,
                "wakes_ended": getattr(self, "wakes_ended", None), "ending": bool(self.room._ending or self.room._end_asked),
                "operator": st.operator_presence, "door": door, "needs": needs, "answered": answered,
                "spend": spend, "entries": log.last_id(), "remote": self.rv is not None,
                "inviting": {"providers": self.room.invite_providers(), "limits": st.invite_limits,
                             "tokens": list(self.room.turn_tokens())},
                "files": {**dict(zip(("count", "used"), self.room.files.used())), "total": self.room.files_total(st)},
                "at": _time.time()}

    def operator_seat_path(self) -> Optional[str]:
        """The operator's own seat page, when they hold a seat link: where their tools are, as one more section."""
        if self.rv is None:
            return None
        pid = self.room.state().operator_presence
        for s in self.rv._slots.values():
            # once the field is opened, the seat it named; before, the seat made for --operator NAME
            if (s.seat.id == pid) if pid else (self.operator and s.seat.name.lower() == self.operator.lower()):
                return f"/seat/{s.token}/"
        return None

    def _brought_by(self, sid: str) -> Optional[str]:
        """Who brought this seat's agent, when a participant did ({"action":"invite","own":...}), or None."""
        p = self.room.state().presences.get(sid)
        return ((p.powered or {}).get("by") or None) if p is not None else None


# --------------------------------------------------------------------------- HTTP
def make_console_handler(console: Console):
    rv = console.rv

    class H(BaseHTTPRequestHandler):
        server_version = "field-console"
        timeout = 120                                   # a caller that stops halfway does not hold its line for good

        def handle_one_request(self):
            """Whatever goes wrong with one request, its caller hears so, and the fault is printed for the operator."""
            try:
                super().handle_one_request()
            except ConnectionError:                     # the page was closed before its answer came
                self.close_connection = True
            except Exception:
                traceback.print_exc()
                self.close_connection = True
                try:
                    self._json({"ok": False, "error": "something went wrong on the machine that runs the field; look whether what you sent is there before sending it again"}, 500)
                except OSError:
                    pass

        # -- plumbing ----------------------------------------------------------
        def _send(self, code: int, body: bytes, ctype: str, headers: Optional[dict] = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            if "Cache-Control" not in (headers or {}):
                self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")          # keep tokens out of referers
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8", "replace"), "application/json; charset=utf-8")

        def _static(self, name: str, headers: Optional[dict] = None):
            if name in ("chat.html", "map.html"):
                # the conversation and the map load no code from other sites, and the browser is told to refuse any
                headers = {**(headers or {}), "Content-Security-Policy": PORTAL_POLICY}
            path = os.path.join(STATIC, name)
            if not os.path.isfile(path):
                return self._json({"error": f"{name} is missing"}, 404)
            with open(path, "rb") as f:
                self._send(200, f.read(), "font/woff2" if name.endswith(".woff2") else "text/html; charset=utf-8", headers)

        def _query_key(self) -> str:
            from urllib.parse import parse_qs, urlparse
            return ((parse_qs(urlparse(self.path).query).get("k") or [""])[0] or "").strip()

        def _key(self) -> str:
            """The operator key: a header, the link's ?k=, or the cookie the console page set."""
            from http.cookies import SimpleCookie
            given = (self.headers.get("X-Field-Key") or self._query_key() or "").strip()
            if given:
                return given
            jar = SimpleCookie()
            try:
                jar.load(self.headers.get("Cookie") or "")
            except Exception:
                return ""
            return jar[self._cookie()].value.strip() if self._cookie() in jar else ""

        def _cookie(self) -> str:
            return f"{COOKIE}_{self.server.server_address[1]}"

        def _body(self) -> dict:
            n = _int(self.headers.get("Content-Length")) or 0
            if n <= 0 or n > MAX_BODY:
                return {}
            try:
                got = json.loads(self.rfile.read(n) or b"{}")
            except (ValueError, RecursionError):
                return {}
            return got if isinstance(got, dict) else {}

        def _seat_token(self, route: str) -> Optional[str]:
            parts = [p for p in route.split("/") if p]
            return parts[1] if len(parts) >= 2 and parts[0] == "seat" else None

        def _wants_html(self) -> bool:
            """A browser asked; a script did not. Only the shape of the answer changes."""
            return "text/html" in (self.headers.get("Accept") or "")

        def _refuse(self, code: int, message: str, page: str):
            if self._wants_html():
                return self._send(code, page.encode("utf-8"), "text/html; charset=utf-8")
            return self._json({"error": message}, code)

        def log_message(self, *a):
            pass

        def _file(self, pid: str, which: str):
            """GET a file on an entry this seat may read, by the entry's number and the file's. A picture may be
            shown in the page; anything else is only ever downloaded, and nothing in either may run."""
            from urllib.parse import quote
            from .model import IN
            entry, _, n = which.partition("/")
            st = console.room.state()
            p, ev, f = st.presences.get(pid), st.contributions.get(_int(entry)), st.file_on(_int(entry), _int(n))
            if not p or p.state != IN or f is None or not st.readable(ev, pid):
                return self._json({"error": "there is no such file that you may open"}, 404)
            data = console.room.files.read(f["sha256"]) if not f.get("gone") else None
            if data is None:
                return self._json({"error": "that file was removed by whoever added it" if f.get("gone") else
                                   "that file is no longer kept on the machine that runs the field"}, 410)
            shown = f.get("type") in files.PICTURES and files.picture_type(data) == f["type"]     # by its own bytes, again
            return self._send(200, data, f["type"] if shown else "application/octet-stream", {
                "Content-Disposition": f"{'inline' if shown else 'attachment'}; filename*=UTF-8''{quote(f['name'], safe='')}",
                "Content-Security-Policy": "default-src 'none'; sandbox", "Cross-Origin-Resource-Policy": "same-origin",
                # pictures are asked for again whenever the page is drawn: the browser may keep them for a while
                **({"Cache-Control": "private, max-age=3600"} if shown else {})})

        def _take_file(self, pid: str):
            """POST a file's bytes, for the message this seat is writing. It is rebuilt or refused before anything is
            written (hope/files.py), and only a message its sender sends makes it anyone else's to see."""
            from urllib.parse import parse_qs, urlparse
            from .model import IN
            n = _int(self.headers.get("Content-Length") or "") or 0
            if n > files.FILE_LIMIT or n <= 0 or self.headers.get("Transfer-Encoding"):
                self.close_connection = True
                left = min(max(n, 0), 4 * files.FILE_LIMIT)
                while left > 0:                          # read past it, so the browser hears the answer and not a broken line
                    got = len(self.rfile.read(min(left, 1 << 16)))
                    if not got:
                        break
                    left -= got
                return self._json({"ok": False, "error": f"a file may be up to {files.size_words(files.FILE_LIMIT)}"
                                   if n > 0 else "send the file's bytes, with their length"}, 413 if n > 0 else 411)
            data = self.rfile.read(n)
            st = console.room.state()
            p = st.presences.get(pid)
            if len(data) != n or not p or p.state != IN:
                return self._json({"ok": False, "error": "the file did not arrive whole" if len(data) != n else
                                   "only a participant in the field can add a file"}, 409)
            q = parse_qs(urlparse(self.path).query)
            out = console.room.files.add(pid, (q.get("name") or [""])[0], data, console.room.files_total(st),
                                         keep_place=(q.get("keep_place") or [""])[0] == "1")
            return self._json(out, 200 if out["ok"] else 409)

        def _portal(self, tab: str, token: Optional[str]):
            """GET one portal tab: ?since=<entry>&wait=<seconds> waits for something new, as field.json does;
            ?turn=<a gate question's id> says which one the page already shows; ?days=N for activity; for the
            inbox, ?read=<ts> says its holder opened the words for them alone kept until then, and ?have=<ts>
            the newest the page already holds."""
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            one = lambda k, d="": (q.get(k) or [d])[0].strip()
            try:
                wait = float(one("wait", "0"))
            except ValueError:
                wait = 0.0
            def when(k: str) -> Optional[float]:
                try:
                    return float(one(k)) if one(k) else None
                except ValueError:
                    return None
            out = console.portal(tab, token, since=_int(one("since", "0")) or 0, wait=wait, turn=one("turn"),
                                 days=_int(one("days", "365")) or 365, read=when("read"), have=when("have"))
            return self._json(out, 403 if out.get("state") == "not_in_field" else 404 if out.get("error") else 200)

        def _mcp(self, token: str):
            from urllib.parse import urlparse
            from . import mcp
            if rv is None or rv.seat_for_token(token) is None:
                return self._json({"jsonrpc": "2.0", "error": {"code": -32001, "message": "this address is not a seat"}}, 404)
            rv.saw(token)
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != (self.headers.get("Host") or ""):
                return self._json({"jsonrpc": "2.0", "error": {"code": -32600, "message": "Origin not allowed"}}, 403)
            n = _int(self.headers.get("Content-Length")) or 0
            if n <= 0 or n > MAX_BODY:
                return self._json({"jsonrpc": "2.0", "error": {"code": -32600, "message": "Invalid Request"}}, 400)
            raw = self.rfile.read(n)
            headers = {k.lower(): v for k, v in self.headers.items()}
            status, body = mcp.handle(console, token, headers, raw)
            if body is None:
                return self._send(status, b"", "text/plain")
            return self._send(status, json.dumps(body, ensure_ascii=False).encode(), "application/json")

        # -- GET ---------------------------------------------------------------
        def do_GET(self):
            from urllib.parse import urlparse
            route = urlparse(self.path).path

            # a seat: its own question, and nothing else in the field
            token = self._seat_token(route)
            if token is not None:
                if rv is None or rv.seat_for_token(token) is None:
                    return self._refuse(404, "this link is not a seat", _NOT_A_SEAT)
                tail = route.split(token, 1)[1]
                rv.saw(token)                       # the link was used, by a person, a page or a program: never "active"
                if tail in ("", "/"):
                    # the field as a conversation (sketch 12): channels, what is said in each, one box to speak
                    return self._static("chat.html")
                if tail == "/icons.woff2":
                    return self._static("icons.woff2", {"Cache-Control": "private, max-age=86400"})
                if tail == "/map":
                    # the map (sketch 14), shown inside the conversation's Map page
                    return self._static("map.html")
                if tail.startswith("/portal/") and tail.endswith(".json"):
                    # the portal (hope/portal.py), as this seat's participant may read it
                    return self._portal(tail[len("/portal/"):-len(".json")], token)
                if tail == "/turn.json":
                    turn = console.seat_turn(token)
                    if console.operator_seat_path() == f"/seat/{token}/":
                        turn = {**turn, "runs_field": True}      # they open the field from here, before they are in it
                    from urllib.parse import parse_qs
                    q = parse_qs(urlparse(self.path).query)
                    if q.get("page"):
                        turn = console.door_page(turn, (q.get("have") or [""])[0])
                    return self._json(turn)
                if tail.startswith("/file/"):
                    return self._file(rv.seat_for_token(token).id, tail[len("/file/"):])
                if tail == "/field.json":
                    from urllib.parse import parse_qs
                    q = parse_qs(urlparse(self.path).query)
                    since = _int((q.get("since") or ["0"])[0]) or 0
                    try:
                        wait = float((q.get("wait") or ["0"])[0])
                    except ValueError:
                        wait = 0.0
                    yes = lambda k: (q.get(k) or [""])[0].strip().lower() in ("1", "true", "yes", "model")
                    as_model = yes("turn") or (q.get("as") or [""])[0].strip().lower() == "model"
                    out = console.seat_field(token, since, wait, as_model=as_model, turn=yes("turn"))
                    ra = (out.get("wake") or {}).get("retry_after")
                    if ra:
                        # a turn asked for sooner than the floor after the seat's last wake
                        return self._send(429, json.dumps(out).encode(), "application/json; charset=utf-8",
                                          {"Retry-After": str(max(1, int(-(-ra // 1))))})
                    return self._json(out)
                if tail == "/mcp":
                    # MCP has no standalone stream in this revision: POST only
                    return self._send(405, b"", "text/plain", {"Allow": "POST"})
                if tail == "/tree.json":
                    return self._json(console.seat_tree(token))
                if tail == "/words.json":
                    from .prompts import SEAT_PAGE
                    return self._json(SEAT_PAGE)
                if tail == "/witness.json":
                    # the transcript's fingerprint: a short code and a number, no one's words
                    w = console.room.log.witness()
                    return self._json({"upto": w["upto"], "fingerprint": w["fingerprint"]})
                return self._json({"error": "a seat link addresses only that seat"}, 404)

            # how to power a seat of your own: open knowledge, for anyone (sketch 10)
            if route == "/powering.txt":
                from .prompts import POWERING
                return self._send(200, POWERING.encode("utf-8"), "text/plain; charset=utf-8")

            # everything else is the operator's, key or no answer
            if not console.authorized(self._key()):
                return self._refuse(401, "the operator key is required", _NEED_KEY)
            if route == "/state.json":
                return self._json(state_json(console.room.log, budget=console.budget))
            if route in ("/", "/index.html"):
                # one app: the operator is a participant, so their tools are a section of their own seat's page.
                # The key travels once in the link, then as a cookie only this server reads.
                given = self._query_key()
                cookie = ({"Set-Cookie": f"{self._cookie()}={given}; HttpOnly; SameSite=Strict; Path=/"}
                          if given and console.authorized(given) else None)
                mine = console.operator_seat_path()
                if mine:
                    return self._send(302, b"", "text/plain", {"Location": mine, **(cookie or {})})
                return self._send(200, _NO_SEAT.encode("utf-8"), "text/html; charset=utf-8",
                                  {"Content-Security-Policy": PORTAL_POLICY, **(cookie or {})})
            if route == "/op/state.json":
                return self._json(console.op_state())
            if route == "/op/operator.json":
                return self._json(console.operator_view())
            if route.startswith("/op/portal/") and route.endswith(".json"):
                # the portal as the operator reads it: their own seat's view, and what waits on them as operator
                return self._portal(route[len("/op/portal/"):-len(".json")], None)
            if route == "/op/witness.json":
                return self._json(console.room.log.verify())
            if route == "/spend.json":
                return self._json(spend_json(console.room.log, budget=console.budget))
            if route == "/admission.json":
                return self._json(admission_json(console.room.state()))
            if route == "/record.txt":
                everything = "everything" in (urlparse(self.path).query or "")
                return self._send(200, record_text(console.room.log, everything).encode("utf-8"),
                                  "text/plain; charset=utf-8")
            return self._json({"error": "no such page"}, 404)

        # -- POST --------------------------------------------------------------
        def do_POST(self):
            from urllib.parse import urlparse
            route = urlparse(self.path).path
            token = self._seat_token(route)
            if token is not None and route.split(token, 1)[1] == "/files" and rv is not None and rv.seat_for_token(token):
                rv.saw(token)
                return self._take_file(rv.seat_for_token(token).id)
            if token is not None and route.split(token, 1)[1] == "/mcp":
                # the seat as an MCP server (hope/mcp.py); the token in the address is the seat
                return self._mcp(token)
            payload = self._body()

            parts = [x for x in route.split("/") if x]
            if len(parts) == 3 and parts[0] == "steward" and parts[2] == "copy.json":
                # a steward's machine catching its copy up (hope/steward.py); the link is the steward's
                out = console.room.serve_copy(parts[1], payload.get("since"), payload.get("held"))
                return self._json(out, 200 if out.get("ok") else 404)
            if len(parts) == 3 and parts[0] == "steward" and parts[2] == "file":
                data = console.room.serve_file(parts[1], payload.get("entry"), payload.get("file"))
                return self._json({"error": "no such file for this copy"}, 404) if data is None else \
                    self._send(200, data, "application/octet-stream")
            if len(parts) == 3 and parts[0] == "steward" and parts[2] == "handover":
                # the steward the field is moving to: their machine has it all, up to an entry
                out = console.room.hand_over(parts[1], payload.get("upto"))
                return self._json(out, 200 if out.get("ok") else 409)

            if token is not None:
                if rv is None or rv.seat_for_token(token) is None:
                    return self._json({"error": "this link is not a seat"}, 404)
                rv.saw(token)
                tail = route.split(token, 1)[1]
                if tail == "/return":
                    # Someone who left asks to come back. They are asked again, and answer like anyone.
                    seat = rv.seat_for_token(token)
                    out = console.room.reinvite(seat.id, "asked to return from their seat", requested=True)
                    if out.get("ok"):
                        console._say(f"{seat.name} asked to return; {out['to']} is put to them "
                                     + ("during the next run (or Ask who enters)" if out["to"] == "the entry question" else "at the next Open"))
                    return self._json(out, 200 if out.get("ok") else 409)
                if tail == "/files/drop":
                    # a file added and not sent, taken back
                    return self._json({"ok": console.room.files.drop(rv.seat_for_token(token).id, str(payload.get("ref") or ""))})
                if tail == "/check":
                    # does an old fingerprint still match? Answers yes or no, and reveals no words
                    try:
                        r = console.room.log.check(int(payload.get("upto")), str(payload.get("fingerprint") or ""))
                    except (TypeError, ValueError):
                        return self._json({"error": "give the entry number and the fingerprint from the old line"}, 400)
                    return self._json({"matches": r["matches"], "upto": r["upto"]})
                if tail == "/post":
                    # a member says or does something, whenever they like
                    seat = rv.seat_for_token(token)
                    out = console.room.post(seat.id, payload)
                    if out.get("error") == "floor":
                        # a model holding a seat link, sooner than the floor after it last acted
                        return self._send(429, json.dumps(out).encode(), "application/json; charset=utf-8",
                                          {"Retry-After": str(max(1, int(-(-out["retry_after"] // 1))))})
                    return self._json(out, 200 if out.get("ok") else 409)
                if tail != "/action":
                    return self._json({"error": "a seat may only answer its own questions, or post"}, 404)
                out = rv.answer(token, payload)
                return self._json(out, 200 if out.get("ok") else 409)

            if not console.authorized(self._key()):
                return self._json({"error": "the operator key is required"}, 401)
            if route == "/op/phase":
                try:
                    seconds = float(payload.get("seconds") or 0.0)
                except (TypeError, ValueError):
                    seconds = 0.0
                out = console.start_phase((payload.get("phase") or "").strip(), seconds=seconds)
                return self._json(out, 200 if out.get("ok") else 409)
            if route == "/op/check":
                try:
                    return self._json(console.room.log.check(int(payload.get("upto")), str(payload.get("fingerprint") or "")))
                except (TypeError, ValueError):
                    return self._json({"error": "give the entry number and the fingerprint from the old line"}, 400)
            if route.startswith("/op/"):
                out = console.op(route[len("/op/"):], payload)
                return self._json(out, 200 if out.get("ok") else 400)
            return self._json({"error": "no such action"}, 404)

    return H


def serve_console(console: Console, port: int = 8080, bind: str = "127.0.0.1") -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer((bind, port), make_console_handler(console))
    last = [0.0]

    def keep_time() -> None:
        # While hope is open, an edit to a circle takes effect when its wait ends, though no model is being woken.
        if _time.time() - last[0] >= 5.0:
            last[0] = _time.time()
            try:
                console.room._settle_edits()
                console.room._settle_invites()
            except Exception:                           # the page must stay up whatever happens here
                traceback.print_exc()
    httpd.service_actions = keep_time
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def _int(v) -> Optional[int]:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None
