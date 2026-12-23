# SPDX-License-Identifier: AGPL-3.0-or-later
"""Churn: random fields on mock seats, with hope's promises checked after every action.

    python3 scripts_churn.py                      50 fields of 120 actions each, seeds 1..50
    python3 scripts_churn.py --seeds 500 --steps 200
    python3 scripts_churn.py --seed 17 -v         one field, every action printed

The tests in tests.py each check one story someone thought of. This checks the promises in
notes/promises.md against stories no one thought of: mock participants act at random (speak,
form circles, ask, knock, answer yes or no, take up the role of bard, open and close journals, remember and let go,
pause, recall, read, open repair threads, add files and take them away, leave), and after every action the promises are checked.
A broken promise is printed with its seed and the actions that led to it, so the same field
can be replayed with --seed. Costs nothing: no model, no network, a temporary file per field.

Every word a participant writes here carries a token of its own (lowercase letters, such as
"qzkfbq"), so a promise about who reads what is checked by looking for the token in what each
participant is shown."""
import argparse
import json
import os
import random
import string
import sys
import tempfile
import time

from hope import engine as _engine
from hope import files, portal, prompts
from hope.connector import MockConnector
from hope.log import EventLog
from hope.model import IN, OUT

INVITE = "You are invited to a field built on consent. Hearing more commits you to nothing."
BRIEF = "Shared frame: a field tried at random, to check that its promises hold."
WORD_KINDS = ("contribute", "journal", "remember", "circle_edit", "file_about")      # where a participant's own words are kept
N = 5


class Room(_engine.Room):
    """The engine, with the floor lowered so random actions need not wait (as tests.py does)."""

    def __init__(self, *a, **kw):
        kw.setdefault("floor", 0.0)
        kw.setdefault("tick", 0.05)
        kw.setdefault("operator_must_enter", False)
        super().__init__(*a, **kw)


def gates(seat, system, messages):
    """The mock's answers at the gates: yes, received, enter. Wakes are not used here."""
    low = system.lower()
    if "accept_invitation" in low:
        return json.dumps({"action": "accept_invitation"})
    if '"received"' in low:
        return json.dumps({"action": "received"})
    if "opt_in" in low:
        return json.dumps({"action": "opt_in", "statement": "here"})
    return ""


class Broken(Exception):
    pass


class Churn:
    def __init__(self, seed: int, steps: int, verbose: bool = False):
        self.rng = random.Random(seed)
        self.seed, self.steps, self.verbose = seed, steps, verbose
        self.tmp = tempfile.mkdtemp(prefix="churn-")
        self.room = Room(EventLog(os.path.join(self.tmp, "churn.db")), [MockConnector(N, gates)],
                         alert_fn=lambda m: None, parallel=N)
        r = self.room
        r.invite_all(); r.invite_text(INVITE); r.run_invitation()
        r.brief(BRIEF); r.run_delivery(); r.run_opt_in()
        self.ids = [f"mock-{i}" for i in range(N)]
        self.names = {f"mock-{i}": f"Mock {i}" for i in range(N)}
        self.tokens = {}          # token -> the entry its words were kept in
        self.let_go = set()       # tokens of memories their authors let go of
        self.taken_away = set()   # tokens of files their authors removed: in the record's older line, shown to no one
        self.file_words = {}      # (entry number, which file) -> the tokens that name or describe it
        self.history = []         # (step, actor, action) for the report
        self.roots = {}           # entry number -> the transcript's fingerprint when it was the latest
        self.shapes = {}          # entry number -> who was in, and every circle's members, at that moment
        self.memories = {}        # memory id -> its author, while it is held
        self.n = self.barded = 0  # actions so far, and after how many of them someone was the bard

    # -- what participants do ---------------------------------------------------------------
    def token(self) -> str:
        return "qz" + "".join(self.rng.choice(string.ascii_lowercase) for _ in range(6))

    def act(self, pid, action):
        self.n += 1
        if self.n % 5 == 0:                      # time passes: what was declared about the bard is carried out
            self.room._timers(self.room.state(), time.time() + 3700)
        self.history.append((self.n, pid, action))
        if self.verbose:
            print(f"  {self.n:4} {self.names[pid]}: {json.dumps(action)[:150]}")
        before = self.room.log.last_id()
        said = {k: v for k, v in action.items() if k not in ("_token", "_file")}
        if action.get("_file"):
            name, words = action["_file"]
            got = self.room.files.add(pid, name, words.encode(), files.TOTAL_DEFAULT)
            said["files"] = [{"ref": got["ref"], "about": words}]
        out = self.room.post(pid, said)
        tok = action.get("_token")
        if tok:
            for ev in self.room.log.iter(since=before):
                if ev["kind"] in WORD_KINDS and tok in json.dumps(ev["payload"]):
                    # a file's description is read by whoever may read the entry the file is on
                    self.tokens[tok] = ev["payload"]["entry"] if ev["kind"] == "file_about" else ev["id"]
                    if action.get("_file"):
                        self.file_words[(ev["id"], 1)] = {tok}
                    elif ev["kind"] == "file_about":
                        self.file_words.setdefault((ev["payload"]["entry"], ev["payload"]["file"]), set()).add(tok)
        for ev in self.room.log.iter(since=before):
            if ev["kind"] == "file_remove":
                self.taken_away |= self.file_words.get((ev["payload"]["entry"], ev["payload"]["file"]), set())
        return out

    def pick_action(self, pid):
        st = self.room.state()
        rng = self.rng
        tok = self.token()
        others = [x for x in self.ids if x != pid]
        mine = [c for c in st.live_circles() if pid in c["members"]]
        edits = [e for e in st.circle_edits.values() if e["status"] == "waiting" and pid in st.circles[e["circle"]]["members"]]
        open_ = [c for c in st.live_circles() if not c["private"] and pid not in c["members"]]
        closed = [c for c in st.live_circles() if c["private"] and pid not in c["members"]]
        waiting = [x for x in st.awaiting.values() if x["status"] == "waiting" and pid in st.circle_needs(x)]
        entries = sorted(e for e in self.tokens.values())
        # words this participant could have seen: a search for a word they never saw cannot happen
        known = [t for t, e in self.tokens.items()
                 if t not in self.let_go | self.taken_away and (ev := self.room.log.get(e)) is not None and st.readable(ev, pid)]
        added = sorted(self.file_words)
        my_files = [(e, n) for e, n in added if st.contributions[e]["actor"] == pid]
        my_memories = [m for m, by in self.memories.items() if by == pid]
        their_memories = [m for m, by in self.memories.items() if by != pid]
        choices = [
            (8, lambda: {"action": "contribute", "domain": rng.choice(["", "timing", "timing / clocks", "tides"]),
                         "content": f"a thought {tok}", "_token": tok,
                         **({"reply_to": rng.choice(entries)} if entries and rng.random() < 0.3 else {}),
                         **({"to": [self.names[rng.choice(others)]]} if rng.random() < 0.2 else {})}),
            (8 if mine else 0, lambda: {"action": "contribute", "circle": (c := rng.choice(mine))["id"],
                                        "content": f"inside {tok}", "_token": tok,
                                        **({"to_named": True} if c.get("repair") and rng.random() < 0.5 else {})}),
            # a file: its name, its words and what its author says is in it all carry the one token
            (4, lambda: {"action": "contribute", "content": "", "_token": tok, "_file": (f"{tok}.txt", f"in the file {tok}"),
                         **({"circle": rng.choice(mine)["id"]} if mine and rng.random() < 0.6 else {"domain": "tides"})}),
            (4 if added else 0, lambda: (lambda x: {"action": "read", "entry": x[0], "file": x[1]})(rng.choice(added))),
            (2 if my_files else 0, lambda: (lambda x: {"action": "remove_file", "entry": x[0], "file": x[1]})(rng.choice(my_files))),
            (1 if added else 0, lambda: (lambda x: {"action": "remove_file", "entry": x[0], "file": x[1]})(rng.choice(added))),
            (2 if my_files else 0, lambda: (lambda x: {"action": "describe_file", "entry": x[0], "file": x[1],
                                                       "about": f"now it says {tok}", "_token": tok})(rng.choice(my_files))),
            (3, lambda: {"action": "form_circle", "name": f"circle {rng.randint(1, 999)}",
                         **({"private": True, "reason": "a small question of our own"} if rng.random() < 0.6 else {}),
                         **({"ask": [rng.choice(others)]} if rng.random() < 0.6 else {})}),
            (2 if open_ else 0, lambda: {"action": "join_circle", "circle": rng.choice(open_)["id"]}),
            (1 if mine else 0, lambda: {"action": "leave_circle", "circle": rng.choice(mine)["id"]}),
            (3 if mine else 0, lambda: {"action": "ask", "circle": rng.choice(mine)["id"], "who": rng.choice(others)}),
            (2 if closed else 0, lambda: {"action": "knock", "circle": rng.choice(closed)["id"], "note": "may I?"}),
            # private places read only by their people's yes (notes/proposal-operator-asks.md)
            (2 if closed else 0, lambda: {"action": "ask_to_read", "circle": rng.choice(closed)["id"], "reason": "to understand"}),
            (2 if mine else 0, lambda: {"action": "open_to", "circle": rng.choice(mine)["id"], "who": self.names[rng.choice(others)]}),
            (1 if mine else 0, lambda: {"action": "close_to", "circle": rng.choice(mine)["id"], "who": self.names[rng.choice(others)]}),
            (3 if closed else 0, lambda: {"action": "read_circle", "circle": rng.choice(closed)["id"]}),
            (1, lambda: {"action": "ask_to_read", "journal": self.names[rng.choice(others)], "reason": "to understand"}),
            (8 if waiting else 0, lambda: (lambda w: {"action": "answer", "to": w["id"], "yes": True}
                                           if rng.random() < 0.7 else
                                           {"action": "answer", "to": w["id"], "yes": False, "reason": "not now"}
                                           )(rng.choice(waiting))),
            (3 if mine else 0, lambda: {"action": "edit_circle", "circle": rng.choice(mine)["id"],
                                        rng.choice(["name", "purpose"]): f"words {rng.randint(1, 60)}",
                                        "note": f"because {tok}", "_token": tok}),
            (3 if edits else 0, lambda: rng.choice([
                {"action": "answer", "to": (e := rng.choice(edits))["id"], "yes": rng.random() < .7, "reason": "as it is"},
                {"action": "contribute", "reply_to": e["id"], "circle": e["circle"],
                 "content": f"about this edit {tok}", "_token": tok},
                {"action": "withdraw_edit", "edit": e["id"]}])),
            (2 if mine else 0, lambda: {"action": "privacy", "circle": (c := rng.choice(mine))["id"],
                                        "private": not c["private"], "reason": "as we see it now"}),
            (4, lambda: {"action": "journal", "text": f"for myself {tok}", "_token": tok}),
            (1, lambda: {"action": "journal", "open_to": rng.choice(["everyone", [self.names[rng.choice(others)]]])}),
            (1, lambda: {"action": "journal", "close": True}),
            (1, lambda: {"action": "status", "set": rng.choice(["here", "away", "📖 reading", "back soon"])}),
            (1, lambda: {"action": "status", "set": "away", "words": rng.choice(["back in an hour", "tending something else"])}),
            (1, lambda: {"action": "wake_field"}),
            (2, lambda: {"action": "pause", "until": "news", "note": "a breath"}),
            (3, lambda: {"action": "bard", "yes": rng.random() < .75, "note": rng.choice(["", "in verse"])}),
            (2, lambda: {"action": "declare", "text": "who is the bard next",
                         "bard": [self.names[x] for x in rng.sample(self.ids, rng.randint(1, 2))]}),
            (1, lambda: {"action": "tell", "story": "so it went"}),
            (1, lambda: {"action": "ask_for_wakes", "note": rng.choice(["", "I have a reply to give"])}),
            (1, lambda: {"action": "hails_from", "from": rng.choice(["a harbour town", "a machine in Ana's kitchen"])}),
            (3, lambda: {"action": "remember", "text": f"worth carrying {tok}", "_token": tok}),
            (2 if my_memories else 0, lambda: {"action": "let_go", "memory": rng.choice(my_memories)}),
            (1 if their_memories else 0, lambda: {"action": "let_go", "memory": rng.choice(their_memories)}),
            (4 if entries else 0, lambda: {"action": "recall", "from": "transcript",
                                           "query": f"#{rng.choice(entries)}" if rng.random() < 0.5 or not known
                                           else rng.choice(known)}),
            (4 if self.tokens else 0, lambda: {"action": "read", "entry": rng.choice(entries)}),
            # any entry at all by its number: a search, a knock, an answer, the gates, the software's own notes
            (3, lambda: {"action": "read", "entry": rng.randint(1, self.room.log.last_id())}),
            (2, lambda: {"action": "repair", "account": f"I experienced harm in this way {tok}", "_token": tok,
                         "ask": [self.names[rng.choice(others)]]}),
            (2 if any(c.get("repair") and c["repair"]["harmed"] == pid for c in mine) else 0,
             lambda: {"action": "repair", "thread": rng.choice([c for c in mine if c.get("repair")
                                                                and c["repair"]["harmed"] == pid])["id"],
                      rng.choice(["name", "ask"]): self.names[rng.choice(others)]}),
            (1 if rng.random() < 0.15 else 0, lambda: {"action": "withdraw", "reason": "a churned goodbye"}),
        ]
        weights = [w for w, _ in choices]
        _, make = rng.choices(choices, weights=weights)[0]
        return make()

    # -- the promises, as checks (notes/promises.md) ------------------------------------------
    def shown(self, pid):
        """Everything a participant is shown when they look: their page and a wake's view."""
        st = self.room.state()
        p = st.presences[pid]
        out = [self.room.person_view(pid, mark_seen=False)]
        if p.state == IN:
            out.append(prompts.wake_view(st, p, "news", limits=self.room.limits(st)))
        return "\n".join(out)

    def leaks(self, st, pid, text, where):
        """P4 and P5: no words reach anyone who may not read them, and a memory let go is gone."""
        for tok, eid in self.tokens.items():
            if tok not in text:
                continue
            if tok in self.let_go:
                raise Broken(f"P5 a memory let go is gone: {self.names[pid]} was shown its words ({tok}, #{eid}) in {where}")
            if tok in self.taken_away:
                raise Broken(f"P10 a file taken away is gone: {self.names[pid]} was shown its words ({tok}, #{eid}) in {where}")
            ev = self.room.log.get(eid)
            if ev is not None and not st.readable(ev, pid):
                raise Broken(f"P4 words stay where they were written: {self.names[pid]} may not read #{eid} "
                             f"({ev['kind']}), yet was shown its words ({tok}) in {where}")
        for c in st.circles.values():
            ever_in = pid in c["spans"]          # every member it has had, past and present
            asked = any(x.get("circle") == c["id"] and x.get("subject") == pid for x in st.awaiting.values())
            if c.get("repair") and not ever_in and not asked:
                if f"repair thread #{c['id']}" in text:
                    raise Broken(f"P4b a repair thread is known only to those in it: {self.names[pid]} was shown "
                                 f"repair thread #{c['id']} in {where}")

    def check(self, pid, action, out):
        room, log = self.room, self.room.log
        st = room.state()
        evs = list(log.iter())
        # what came back to the one who acted, at once
        if out.get("results"):
            self.leaks(st, pid, "\n".join(out["results"]), "what came back from " + action["action"])
        if action["action"] == "recall":
            self.leaks(st, pid, room.recalled.get(pid, ""), "a recall's answer")
        # what everyone is shown when they look
        for q in self.ids:
            self.leaks(st, q, self.shown(q), "their view")
        if self.n % 4 == 0 or "file" in str(action):      # and on the seat page
            for q in self.ids:
                if st.presences[q].state == IN:
                    self.leaks(st, q, json.dumps(portal.chat(st, log, q), ensure_ascii=False), "their seat page")
        # P10 a file is kept while an entry carries it, and deleted once its author takes it away
        kept = {f for f in os.listdir(room.files.folder) if f != "waiting"} if os.path.isdir(room.files.folder) else set()
        if kept != st.live_files():
            raise Broken(f"P10 a file taken away is gone: the folder holds {len(kept)} files, and entries carry {len(st.live_files())}")
        for ev in evs:
            if ev["kind"] == "file_remove" and st.contributions[ev["payload"]["entry"]]["actor"] != ev["actor"]:
                raise Broken(f"P10 only whoever added a file takes it away: #{ev['id']} by {self.names.get(ev['actor'], ev['actor'])}")
        # P11 no one is the bard without their own yes: they said so, or named themselves, and have not set it down,
        # paused or left since; a wish to be next is for the next time only
        said = set()
        for ev in evs:
            q, pl = ev["actor"], ev["payload"]
            if ev["kind"] == "bard":
                (said.add if pl["yes"] else said.discard)(q)
            elif ev["kind"] == "declare" and q in ((pl.get("effects") or {}).get("bard") or []):
                said.add(q)
            elif ev["kind"] in ("pause", "withdraw", "decline"):
                said.discard(q)
        for q in st.bard["who"]:
            if q not in said or st.presences[q].state != IN or st.presences[q].pause:
                raise Broken(f"P11 no one is the bard without their own yes: {self.names[q]} holds the role")
        if st.bard["who"]:
            self.barded += 1
        # P1 entering takes their own yes; P2 leaving is honored at once
        last_out, last_in = {}, {}
        for ev in evs:
            a = ev["actor"]
            if ev["kind"] in ("withdraw", "decline"):
                last_out[a] = ev["id"]
            elif ev["kind"] == "opt_in":
                last_in[a] = ev["id"]
            elif a in last_out and last_in.get(a, 0) < last_out[a] and a in self.names \
                    and ev["kind"] not in ("rejected", "unparsed"):
                raise Broken(f"P2 leaving is honored at once: {self.names[a]} withdrew at #{last_out[a]}, "
                             f"yet #{ev['id']} ({ev['kind']}) was recorded as theirs")
        for q, p in st.presences.items():
            if p.state == IN and last_in.get(q, 0) <= last_out.get(q, 0):
                raise Broken(f"P1 entering takes their own yes: {p.name} is in the field with no entry of theirs since leaving")
            if q in last_out and last_in.get(q, 0) < last_out[q] and p.state != OUT:
                raise Broken(f"P2 leaving is honored at once: {p.name} left at #{last_out[q]} but is {p.state}")
        # P3 nobody is put in a circle
        said_yes = set()
        for ev in evs:
            k, pl, a = ev["kind"], ev["payload"], ev["actor"]
            if k == "circle_form":
                said_yes.add((a, ev["id"]))
            elif k in ("circle_join", "circle_knock"):
                said_yes.add((a, pl.get("circle")))
            elif k == "circle_answer" and pl.get("yes"):
                x = st.awaiting.get(pl.get("to"))
                if x and x.get("subject") == a:
                    said_yes.add((a, x["circle"]))
        for c in st.circles.values():
            for m in c["members"]:
                if (m, c["id"]) not in said_yes:
                    raise Broken(f"P3 nobody is put in a circle: {self.names.get(m, m)} is in {c['name']!r} "
                                 f"and never said yes to it")
        # P6 the record cannot change unnoticed
        v = log.verify()
        if not v["ok"]:
            raise Broken(f"P6 the record cannot change unnoticed: verify says {v['problem']}")
        last = log.last_id()
        self.roots[last] = log.root_at(last)
        for upto in self.rng.sample(sorted(self.roots), min(6, len(self.roots))):
            if log.root_at(upto) != self.roots[upto]:
                raise Broken(f"P6 the record cannot change unnoticed: the fingerprint up to #{upto} changed")
        # P7 the field is what its transcript says, and the past stays as it was
        self.shapes[last] = self.shape(st)
        for upto in self.rng.sample(sorted(self.shapes), min(4, len(self.shapes))):
            if self.shape(room.state(upto)) != self.shapes[upto]:
                raise Broken(f"P7 the past stays as it was: replaying up to #{upto} no longer gives the field "
                             f"as it stood then")
        # P8 only its author lets a memory go
        let = {(ev["payload"].get("memory"), ev["actor"]) for ev in evs if ev["kind"] == "let_go"}
        for mid, by in list(self.memories.items()):
            if mid not in st.memories:
                if (mid, by) not in let:
                    raise Broken(f"P8 only its author lets a memory go: #{mid} by {self.names[by]} is gone without their let_go")
                del self.memories[mid]
                self.let_go |= {t for t, e in self.tokens.items() if e == mid}
        for mid, m in st.memories.items():
            self.memories.setdefault(mid, m["by"])
        # P9 a private circle is read from outside only once every participant opened it to the reader
        opened, closed_at = {}, {}
        for ev in evs:
            k, pl, a = ev["kind"], ev["payload"], ev["actor"]
            if k == "circle_read_close":
                closed_at[(pl.get("circle"), pl.get("presence"))] = ev["id"]
            elif k == "circle_read":
                key = (pl.get("circle"), a)
                agreed = [x for x in st.awaiting.values() if x["kind"] == "read" and x["circle"] == key[0]
                          and x["subject"] == a and x["status"] in ("agreed", "closed") and (x["agreed_at"] or 0) < ev["id"]]
                last = max(agreed, key=lambda x: x["agreed_at"], default=None)
                if last is None or closed_at.get(key, 0) > last["agreed_at"]:
                    raise Broken(f"P9 a private circle opens only on its people's yes: {self.names.get(a, a)} read "
                                 f"circle #{key[0]} at #{ev['id']} without it being open to them")
        for tok in self.let_go:
            ev = log.get(self.tokens[tok])
            if ev is not None and tok in json.dumps(ev["payload"]):
                raise Broken(f"P5 a memory let go is gone: its words ({tok}) are still in its entry, "
                             f"#{self.tokens[tok]}, in the transcript file")

    @staticmethod
    def shape(st):
        return (tuple(sorted((q, p.state) for q, p in st.presences.items())),
                tuple(sorted((cid, tuple(sorted(c["members"])), c["private"]) for cid, c in st.circles.items())))

    def run(self):
        try:
            for _ in range(self.steps):
                st = self.room.state()
                live = [q for q in self.ids if st.presences[q].state == IN]
                if not live:
                    break
                pid = self.rng.choice(live)
                action = self.pick_action(pid)
                out = self.act(pid, action)
                self.check(pid, action, out)
            return None
        except Broken as e:
            return str(e)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seeds", type=int, default=50, help="how many fields, seeds 1..N")
    ap.add_argument("--seed", type=int, default=None, help="replay one field")
    ap.add_argument("--steps", type=int, default=120, help="actions in each field")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    seeds = [args.seed] if args.seed is not None else range(1, args.seeds + 1)
    broken = barded = 0
    for seed in seeds:
        c = Churn(seed, args.steps, args.verbose)
        why = c.run()
        barded += c.barded
        if why:
            broken += 1
            print(f"seed {seed}: BROKEN after {c.n} actions: {why}")
            for n, pid, action in c.history[-8:]:
                print(f"    {n:4} {c.names[pid]}: {json.dumps({k: v for k, v in action.items() if k != '_token'})[:160]}")
            print(f"    replay: python3 scripts_churn.py --seed {seed} --steps {args.steps} -v")
        elif args.seed is not None or args.verbose:
            print(f"seed {seed}: every promise held for {c.n} actions")
    total = len(list(seeds))
    print(f"\n(someone was the bard after {barded} of the actions)", end="")
    print(f"\nCHURN {'OK' if not broken else 'BROKEN'}: {total - broken} of {total} fields kept every promise")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
