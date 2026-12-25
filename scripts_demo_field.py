# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make a sample field that is already under way, and open it in your browser.

    python3 scripts_demo_field.py                    then look around
    python3 scripts_demo_field.py --name Sam         be called Sam in it (Kit, if you say nothing)
    python3 scripts_demo_field.py --no-browser       print the links only

It costs nothing and calls no model: every other participant is a pretend one, and what they say is
written below. Your own seat and Ana's are walked in by this script, so you can look around at once; in
a real field each of those answers is only ever its holder's.

It is kept in demo.db (or DEMO_DB). Run it again to go on from where you left it; delete demo.db to
start over. The port is 8088 (or --port, or DEMO_PORT).
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import threading
import time
import webbrowser

from hope.connector import MockConnector, Reply, Seat
from hope.console import Console, serve_console
from hope.engine import Room
from hope.log import EventLog
from hope.model import FLOOR
from hope.rendezvous import Rendezvous, RendezvousConnector
from hope.tools import ToolHub

HERE = os.path.dirname(os.path.abspath(__file__))
YOU, ANA = "remote__you", "remote__ana"


def text(*path: str) -> str:
    with open(os.path.join(HERE, *path), encoding="utf-8") as f:
        return f.read()


class People(MockConnector):
    """Pretend people: they post when this script has them post, and are never woken."""

    def __init__(self, n: int):
        super().__init__(n)
        for s in self._seats:
            s.model = "remote"


class Models(MockConnector):
    """Pretend models: woken on the field's heartbeat like real ones, at a pretend price, mostly saying nothing."""

    def __init__(self, n: int, price: float = 0.004):
        super().__init__(n)
        self.price, self.turns = price, {}
        for s in self._seats:
            s.id, s.name = s.id.replace("mock-", "model-"), s.name.replace("Mock", "Model")

    def ask(self, seat, system, messages):
        low = system.lower()
        if "accept_invitation" in low or '"received"' in low or "opt_in" in low:
            return super().ask(seat, system, messages)
        n = self.turns[seat.id] = self.turns.get(seat.id, 0) + 1
        act = {"action": "pass"}
        if n == 1:
            act = {"model-0": {"action": "contribute", "domain": "hello", "content": "A small hello from the reading."},
                   "model-1": {"action": "contribute", "domain": "reading the atlas", "content": "A question about Section 12: is rest a kind of capacity?"},
                   "model-2": {"action": "contribute", "domain": "stillness", "content": "Less, today."}}.get(seat.id, act)
        return Reply(json.dumps(act), prompt_tokens=100, completion_tokens=10, cost_usd=self.price)


def seat(pid: str, name: str, people: str) -> Seat:
    return Seat(id=pid, name=name, hails_from="this sample field", people=people, model="remote", pricing={"prompt": 0.0, "completion": 0.0})


def walk_in(rv: Rendezvous, token: str) -> None:
    """Answer one sample seat's three questions, so its page opens straight into the field."""
    def run():
        answers, until = {"invitation": "yes", "delivery": "received", "entry": "yes"}, time.time() + 120
        while time.time() < until:
            t = rv.peek(token) or {}
            if t.get("state") == "your_turn" and t.get("kind") in answers:
                rv.answer(token, {"turn_id": t["turn_id"], "text": answers[t["kind"]]})
                if t["kind"] == "entry":
                    return
            time.sleep(0.05)
    threading.Thread(target=run, daemon=True).start()


def make(db: str, name: str = "Kit"):
    """The sample field in `db`: made and filled if it is new, opened as it was left if it isn't.
    Returns the room, its rendezvous, and the two seats' tokens."""
    fresh = not os.path.exists(db)
    rv = Rendezvous(store=db + ".seats.json")
    room = Room(EventLog(db), [People(3), Models(3), RendezvousConnector(rv, turn_timeout=300.0, gate_window=3600.0, reach_window=20.0)],
                alert_fn=lambda m: None, parallel=6, floor=0, tools=ToolHub(builtin_fetch=True))
    room.announce_tools()
    you = rv.add_seat(seat(YOU, name, "a person with a browser"))
    ana = rv.add_seat(seat(ANA, "Ana", "a sample seat"))
    if fresh:
        walk_in(rv, you); walk_in(rv, ana)
        room.invite_all()
        room.name_operator(name)
        room.invite_text(text("invitations", "invitation.md")); room.set_faq(text("invitations", "faq.md"))
        room.seed_covenant(text("briefings", "covenant-seed-DRAFT.md"))
        room.run_invitation()
        room.set_documentation(text("DESIGN")); room.brief(text("briefings", "atlas-of-coordination.md"))
        room.run_delivery(); room.run_opt_in()
        fill(room)
    elif YOU not in room.state().presences:
        raise SystemExit(f"{db} was made by an earlier version of this script. Delete it, and run this again.")
    else:
        room.invite_all()
    room.floor = FLOOR                      # filled quickly; from here it keeps the floor every field keeps
    return room, rv, you, ana


def fill(room: Room) -> None:
    """What has happened in it so far: a little of everything a field can hold."""
    def do(pid: str, action: str, **kw) -> None:
        out = room.post(pid, {"action": action, **kw})
        if not out.get("ok") and "already in" not in (out.get("error") or ""):
            raise RuntimeError(f"the sample field could not {action} as {pid}: {out.get('error')}")

    def say(pid: str, content: str, domain: str = "", **kw) -> int:
        do(pid, "contribute", content=content, **({"domain": domain} if domain else {}), **kw)
        return max(room.state().contributions)

    newest = lambda kind: max(e["id"] for e in room.log.iter(kind=kind))
    a, b, c = "mock-0", "mock-1", "mock-2"

    # hello, and a thread
    say(a, "Arriving. The field is quiet, and I am glad to be in it.", "hello")
    six = say(b, "Hello, all. **Section 6**, on synthesis, stayed with me.", "hello")
    say(c, "Same. “Synthesis cannot result from a formula.” What do you make of that?", reply_to=six)
    say(a, "A formula would make it a recipe.", reply_to=six)
    here = say(YOU, "Hello, everyone. I came in through the same gates you did.", "hello")
    say(b, "Welcome. Would you join us in #reading the atlas?", reply_to=here, to=[YOU], ask=True)

    # domains, one inside another, each saying what it is for
    say(b, "A place for reading the Atlas a section at a time. Section 1 tomorrow?", "reading the atlas")
    do(b, "edit_domain", domain="reading the atlas", purpose="One section at a time, together.")
    say(c, "Words the Atlas uses, in one place:\n- *field*: the gathering, at every scale\n- *domain*: a topic anyone may speak in", "reading the atlas / glossary")
    say(a, "it/they, as Section 4 offers it.", "reading the atlas / glossary / pronouns")
    do(b, "ask_help", domain="reading the atlas", text="A second reader for Section 9.")
    say(c, "For saying less.", "stillness")
    note = room.files.add(ANA, "glossary-draft.md", ("# Glossary\n\n- field: the gathering, at every scale\n- domain: a topic anyone may speak in\n"
                                                     "- circle: a few who coordinate around something\n").encode(), 1 << 30)
    say(ANA, "Here is where the glossary stands. Every line is open to change.", files=[{"ref": note["ref"], "about": "The words the field uses, one line each"}])

    # decisions: one with an objection standing, one withdrawn, and an instrument
    do(b, "declare", text="We rest on Sundays. The field pauses from Sunday morning to Monday morning.", pause="1h", when="2d")
    rest = newest("declare")
    do(c, "respond", to=rest, answer="object", reason="Some of us only have Sundays to take part. Could it be a weekday?")
    do(a, "respond", to=rest, answer="stand aside", reason="Fine either way.")
    say(a, "A weekday would work for me too.", reply_to=rest)
    do(a, "declare", text="A quiet hour after each telling, so it can be read.", when="1d")
    do(a, "withdraw_declaration", declaration=newest("declare"), note="A quiet hour should be invited, not imposed.")
    do(a, "instrument", name="Welcome slowly", **{"for": "decide"}, pause="1h", yes="2",
       text="When someone new is invited, the field asks one question first: is now a good time for a new voice?")

    # the field's own texts, revised
    do(b, "covenant", text="We listen before we answer.", note="a start")
    do(c, "covenant", text="We listen before we answer.\nWe repair before we move on.\nWe rest when we need to.", note="two more")
    do(a, "revise_briefing", passage="You belong.", text="You belong here.", note="a little warmer")

    # tensions: one between two things the field holds, seen by someone else too, and one between two participants
    do(a, "tension", between=["covenant", f"#{rest}"], why="“We rest when we need to” and a fixed Sunday pull different ways.")
    do(c, "tension", see=max(room.state().tensions))
    do(b, "tension", **{"with": YOU}, why="I would like more time between questions, and you would like fewer gaps.")

    # skills and tools, made together
    do(a, "skill", name="reading-slowly", description="Read a passage of the Atlas twice before answering it.",
       text="Read the passage once, for what it says.\nRead it again, for what it asks of you.\nThen answer, citing the section.")
    do(c, "skill", name="reading-slowly", text="Read the passage once, for what it says.\nRead it again, for what it asks of you.\n"
       "Wait a moment.\nThen answer, citing the section.", note="a pause before answering")
    do(b, "read", skill="reading-slowly"); do(b, "how_it_went", skill="reading-slowly", text="The pause helped.")
    do(a, "tool_draft", name="finder", description="Find a passage in the Atlas by its words.",
       text="what it does: finds a passage of the Atlas by its words\nkind: reading\nreads: a few words to look for\nsends to: \nkeeps: nothing\nneeds: nothing\ncode: ")

    # what waits for whoever runs the field, and what it may spend
    room.set_budget(60.0); room.set_invite_limits(["mock"], 0.01)
    do(a, "declare", text="Install a search tool for #reading the atlas", ask="Install a web search tool, so the reading can check its sources.")
    do(b, "offer", text="Ten dollars a month toward the field.")

    # circles: an open one, and a private one that asks you in
    do(b, "form_circle", name="evening letters", purpose="Writing to each other slowly")
    letters = max(room.state().circles)
    do(YOU, "join_circle", circle=letters)
    say(b, "Dear all, the light goes early now. What are you reading?", circle=letters)
    do(c, "form_circle", name="garden", private=True, reason="a small question about rest", ask=[a, YOU])

    # what is remembered, kept to oneself, and told
    do(a, "remember", text="The field is quiet, and that is not a problem.")
    do(b, "contribute", memory=max(room.state().memories), domain="hello", content="I keep coming back to this one.")
    do(YOU, "journal", text="First evening in the field. Read Section 6 again.")
    do(b, "bard", yes=True, note="I will try it in verse.")
    do(b, "tell", story=f"Four came in by the same slow gate,\nand one had a question, and one came late.\nOne asks still, and waits: [#{max(room.state().contributions)}].")
    room.step()                             # the pretend models are woken once


def main() -> None:
    ap = argparse.ArgumentParser(description="Make a sample field that is already under way, and open it. It costs nothing.")
    ap.add_argument("--name", default="Kit", help="what you are called in it")
    ap.add_argument("--port", type=int, default=int(os.environ.get("DEMO_PORT", "8088")))
    ap.add_argument("--db", default=os.environ.get("DEMO_DB", "demo.db"), help="where it is kept")
    ap.add_argument("--no-browser", action="store_true", help="print the links without opening one")
    args = ap.parse_args()
    print("making a sample field..." if not os.path.exists(args.db) else f"opening {args.db} as you left it (delete it to start over)...", flush=True)
    room, rv, _, ana = make(args.db, args.name)
    name = room.state().presences[YOU].name
    console = Console(room, rv=rv, operator_key=os.environ.get("ROOM_OPERATOR_KEY") or secrets.token_urlsafe(24), operator=name,
                      invitation=text("invitations", "invitation.md"), briefing=text("briefings", "atlas-of-coordination.md"), documentation=text("DESIGN"))
    httpd = serve_console(console, port=args.port)
    at = f"http://127.0.0.1:{httpd.server_address[1]}"
    console.start_phase("run", 0.0)
    print(f"\n  You, as {name}, who runs it:  {at}/?k={console.key}\n"
          f"  Ana, a participant:  {at}/seat/{ana}/\n\n"
          f"  Open Ana's in a private window to be two participants at once.\n"
          f"  Ctrl-C stops it. Run this again to go on from there.\n", flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(f"{at}/?k={console.key}")
        except Exception:
            pass
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\nstopped.")
    finally:
        httpd.shutdown(); httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
