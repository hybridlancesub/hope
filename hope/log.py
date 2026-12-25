# SPDX-License-Identifier: AGPL-3.0-or-later
"""The field's transcript: every event, in order, in one SQLite file.

State is never stored separately: it is replayed from this list (see model.py), so what the
field is at any moment is exactly what its transcript adds up to. Every event names an actor.

Witnesses. Every event carries a fingerprint, and all of them together form a Merkle tree, hashed
as transparency logs hash theirs (RFC 6962). The tree's root is the transcript's fingerprint.
Every participant's view carries it, so anyone who has seen the transcript can later tell whether it
was changed: a change to any earlier entry changes every fingerprint after it. Nothing here stops
a change. There is no promise that the transcript never changes, and checking it is nobody's task.
It only makes a change visible to anyone who looks. The checkpoint is written in the C2SP format
(origin, size, root) that public witness networks read.

The one place the software removes words is a memory its own author lets go of (see `erase`).
The entry keeps the fingerprint of the words it had, so the tree stays whole, and `verify` names
the erasure.

Files written by earlier versions of this software still open. Their old chain columns are read
past, and their rows are given fingerprints the first time they are opened here; `verify` says
from which entry witnessing began.

A steward's copy (sketch 9) is a file of this same kind, holding the field's
rows as the field wrote them (`put`), except that some are held only by their leaf: rows of the
kind "withheld". Its tree, and so its fingerprints, are the field's.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import secrets
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator, List, Optional, Tuple

SCHEMA = """
create table if not exists events (
    id        integer primary key autoincrement,
    ts        real not null,
    actor     text not null,
    kind      text not null,
    payload   text not null
);
create table if not exists ledger (
    id                integer primary key autoincrement,
    ts                real not null,
    presence          text not null,
    model             text not null,
    prompt_tokens     integer not null,
    completion_tokens integer not null,
    cost_usd          real not null
);
create index if not exists events_actor on events(actor);
create index if not exists events_kind on events(kind);
"""
# The `ledger` table records money, never words. Its name is kept only so that earlier versions'
# files still open; nothing a participant sees calls it that.
ERASED = {"erased": True}
# What asks for words to be removed, each by whoever wrote them, and where it names the entry: a memory let go
# of, a journal entry erased, a message deleted. "also" names that entry's edits; "left" is what stays in its
# place besides "erased" (where a message stood, so that replies to it keep theirs).
REMOVALS = {"let_go": "memory", "journal_erase": "entry", "post_removed": "entry"}


def removed_by(kind: str, payload: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    """The entries whose words a removal asks to be gone, and what stays in place of each."""
    if kind not in REMOVALS:
        return {}
    eid, left = payload.get(REMOVALS[kind]), payload.get("left")
    if not isinstance(eid, int):
        return {}
    out = {eid: {**(left if isinstance(left, dict) else {}), **ERASED}}
    for x in payload.get("also") or []:
        if isinstance(x, int):
            out[x] = {"entry": eid, **ERASED}
    return out


def is_erased(body: Any) -> bool:
    return isinstance(body, dict) and body.get("erased") is True
WITHHELD = "withheld"   # a row a steward's copy holds only by its leaf (and, for a stand-in, what members already see)


def writable(v: Any) -> Any:
    """The same words and numbers, as they can be kept and read back. Half of an emoji (a model's answer cut off in
    the middle of one) becomes the mark for a missing letter, and a number that is no number (NaN, infinity) becomes
    nothing: neither can be written as UTF-8 or read by a browser."""
    if isinstance(v, str):
        return re.sub("[\ud800-\udfff]", "\ufffd", v)
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    if isinstance(v, dict):
        return {writable(k): writable(x) for k, x in v.items()}
    return [writable(x) for x in v] if isinstance(v, (list, tuple)) else v


def payload_hash(body: str) -> str:
    """The fingerprint of an entry's words, over the exact text stored."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def leaf_hash(eid: int, ts: float, actor: str, kind: str, phash: str) -> bytes:
    """An entry's leaf in the tree (RFC 6962: SHA-256 of 0x00 and the data). It covers the words
    only through their fingerprint, so erasing a memory's words leaves its leaf, and the tree, whole."""
    data = json.dumps({"id": eid, "ts": ts, "actor": actor, "kind": kind, "payload": phash},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(b"\x00" + data.encode("utf-8")).digest()


def _node(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def _push(frontier: List[Tuple[int, bytes]], leaf: bytes) -> None:
    """Add a leaf to the list of perfect subtrees that make up the tree so far."""
    frontier.append((1, leaf))
    while len(frontier) > 1 and frontier[-1][0] == frontier[-2][0]:
        (n, right), (_, left) = frontier.pop(), frontier.pop()
        frontier.append((2 * n, _node(left, right)))


def _root(frontier: List[Tuple[int, bytes]]) -> bytes:
    """The tree's root: its perfect subtrees folded together from the right, as RFC 6962 defines it."""
    if not frontier:
        return hashlib.sha256(b"").digest()
    h = frontier[-1][1]
    for _, left in reversed(frontier[:-1]):
        h = _node(left, h)
    return h


def fingerprint_text(root: bytes) -> str:
    """A fingerprint people can read aloud and compare: the root's first 16 hex digits, in fours."""
    hx = root.hex()[:16]
    return " ".join(hx[i:i + 4] for i in range(0, 16, 4))


class EventLog:
    def __init__(self, path: str):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.conn.execute("pragma journal_mode=wal")
        # Freed space is overwritten with zeros, so words that are erased (a memory its author let
        # go of) do not linger in the file's free pages. Without this they could still be read.
        self.conn.execute("pragma secure_delete=on")
        self.conn.executescript(SCHEMA)
        self.conn.execute("create table if not exists meta (k text primary key, v text not null)")
        cols = {r[1] for r in self.conn.execute("pragma table_info(events)")}
        self._chain_columns = {"prev_hash", "hash"} <= cols   # a file from an earlier version
        for col in ("payload_hash", "leaf"):
            if col not in cols:
                self.conn.execute(f"alter table events add column {col} text")
        self.lock = threading.RLock()     # every use of the one connection holds it: two threads at once is an error
        self.rewrites = 0   # bumped whenever a row already written changes (erase, fill): what was read from it may be stale
        self._frontier: List[Tuple[int, bytes]] = []
        self._size = 0
        self._last = 0          # the last entry folded into the tree held in memory
        self._witnessing()

    # -- witnesses ----------------------------------------------------------
    def _meta(self, k: str, default: Optional[str] = None) -> Optional[str]:
        with self.lock:
            row = self.conn.execute("select v from meta where k = ?", (k,)).fetchone()
        return row[0] if row else default

    def _witnessing(self) -> None:
        """Give fingerprints to any rows that lack them (a file from before witnessing), note where
        witnessing began, and build the tree in memory."""
        if self._meta("origin") is None:
            # the log's own name in checkpoints; unique, and nothing personal in it
            self.conn.execute("insert into meta(k, v) values ('origin', ?)", (f"hope.field/{secrets.token_hex(8)}",))
        missing = self.conn.execute("select id, ts, actor, kind, payload from events where leaf is null order by id").fetchall()
        if self._meta("witnessed_from") is None:
            first_new = (missing[-1][0] + 1) if missing else 1
            self.conn.execute("insert into meta(k, v) values ('witnessed_from', ?)", (str(first_new),))
        for eid, ts, actor, kind, body in missing:
            ph = payload_hash(body)
            self.conn.execute("update events set payload_hash = ?, leaf = ? where id = ?",
                              (ph, leaf_hash(eid, ts, actor, kind, ph).hex(), eid))
        self._sync()

    def _sync(self) -> None:
        """Fold into the tree held in memory any entries written since, by this process or another
        one on the same file (a command run from a second terminal while a field runs). Entries are
        written whole, fingerprint included, so they arrive here in order."""
        for eid, leaf in self.conn.execute("select id, leaf from events where id > ? order by id", (self._last,)).fetchall():
            _push(self._frontier, bytes.fromhex(leaf))
            self._size += 1
            self._last = eid

    def origin(self) -> str:
        return self._meta("origin")

    def meta(self, k: str, default: Optional[str] = None) -> Optional[str]:
        return self._meta(k, default)

    def set_meta(self, k: str, v: str) -> None:
        with self.lock:
            self.conn.execute("insert into meta(k, v) values (?, ?) on conflict(k) do update set v = excluded.v", (k, str(v)))

    # -- copies (a steward's) --------------------------------------------------
    def rows(self, since: int = 0, limit: int = 0, ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """Rows exactly as stored: the words as written, their fingerprint, and the leaf."""
        q = "select id, ts, actor, kind, payload, payload_hash, leaf from events"
        if ids is not None:
            if not ids:
                return []
            q += f" where id in ({','.join('?' * len(ids))}) order by id"
            args: List[Any] = list(ids)
        else:
            q += " where id > ? order by id" + (" limit ?" if limit else "")
            args = [since] + ([limit] if limit else [])
        with self.lock:
            got = self.conn.execute(q, args).fetchall()
        return [{"id": r[0], "ts": r[1], "actor": r[2], "kind": r[3], "body": r[4], "payload_hash": r[5], "leaf": r[6]}
                for r in got]

    def size_and_root(self) -> Tuple[int, bytes, int]:
        """How many rows the tree holds, its root, and the last row's id."""
        with self.lock:
            self._sync()
            return self._size, _root(self._frontier), self._last

    def put(self, rows: List[Dict[str, Any]]) -> None:
        """Add rows to a copy exactly as the field holds them, ids and leaves included. Only for a
        steward's copy, which is written this way and no other until it is carried on."""
        with self.lock:
            self.conn.execute("begin immediate")
            try:
                for r in rows:
                    self.conn.execute(
                        "insert into events(id, ts, actor, kind, payload, payload_hash, leaf) values (?,?,?,?,?,?,?)",
                        (r["id"], r["ts"], r["actor"], r["kind"], r["body"], r["payload_hash"], r["leaf"]))
                self.conn.execute("commit")
            except BaseException:
                self.conn.execute("rollback")
                raise
            self.rewrites += 1   # rows with given ids may land among those already read
            self._sync()

    def fill(self, row: Dict[str, Any]) -> bool:
        """Replace a row held only by its leaf with what may now be held of it (someone at the gates
        entered, say). The leaf never changes; a row whose leaf differs is refused."""
        with self.lock:
            got = self.conn.execute("select leaf, kind from events where id = ?", (row["id"],)).fetchone()
            if not got or got[0] != row["leaf"] or got[1] != WITHHELD:
                return False
            self.conn.execute("update events set ts = ?, actor = ?, kind = ?, payload = ?, payload_hash = ? where id = ?",
                              (row["ts"], row["actor"], row["kind"], row["body"], row["payload_hash"], row["id"]))
            self.rewrites += 1
            return True

    def witnessed_from(self) -> int:
        return int(self._meta("witnessed_from", "1"))

    def witness(self) -> Dict[str, Any]:
        """The transcript's fingerprint as it stands: what every view carries."""
        with self.lock:
            self._sync()
            root, size, upto = _root(self._frontier), self._size, self._last
        return {"upto": upto, "size": size, "fingerprint": fingerprint_text(root),
                "root": base64.b64encode(root).decode("ascii"),
                "checkpoint": f"{self.origin()}\n{size}\n{base64.b64encode(root).decode('ascii')}\n"}

    def root_at(self, upto: int) -> Tuple[int, bytes]:
        """The tree as it stood when entry `upto` was the latest: (size, root)."""
        frontier: List[Tuple[int, bytes]] = []
        n = 0
        with self.lock:
            rows = self.conn.execute("select leaf from events where id <= ? order by id", (upto,)).fetchall()
        for (leaf,) in rows:
            _push(frontier, bytes.fromhex(leaf))
            n += 1
        return n, _root(frontier)

    def check(self, upto: int, fingerprint: str) -> Dict[str, Any]:
        """Does the transcript up to entry `upto` still have this fingerprint? Spaces and case
        do not matter, and the short form people read is enough."""
        size, root = self.root_at(int(upto))
        given = "".join(ch for ch in (fingerprint or "").lower() if ch in "0123456789abcdef")
        now = root.hex()
        return {"upto": int(upto), "size": size, "fingerprint": fingerprint_text(root),
                "matches": len(given) >= 8 and now.startswith(given)}

    def verify(self) -> Dict[str, Any]:
        """Walk the whole transcript: every entry's words against their fingerprint, every leaf
        against its entry, and the tree's root. An entry whose words are gone passes only if its own
        author's removal of it names it (REMOVALS), and leaves only what that removal says; it is
        listed as an erasure, never hidden."""
        with self.lock:
            rows = self.conn.execute(
                "select id, ts, actor, kind, payload, payload_hash, leaf from events order by id").fetchall()
        asked: Dict[Tuple[int, str], List[Dict[str, Any]]] = {}
        for eid, ts, actor, kind, body, ph, leaf in rows:
            if kind in REMOVALS:
                for x, left in removed_by(kind, json.loads(body)).items():
                    asked.setdefault((x, actor), []).append(left)
        frontier: List[Tuple[int, bytes]] = []
        erased, held, problem = [], [], None
        for eid, ts, actor, kind, body, ph, leaf in rows:
            if kind == WITHHELD:                # a steward's copy holds this one by its leaf (and a stand-in, or nothing)
                if not json.loads(body).get("as"):
                    held.append(eid)
                _push(frontier, bytes.fromhex(leaf))
                continue
            whole = payload_hash(body) == ph
            if not whole and is_erased(json.loads(body)):
                if json.loads(body) not in asked.get((eid, actor), []):
                    problem = problem or f"the words of #{eid} are gone, and no removal by its author names it"
                erased.append(eid)
            elif not whole:
                problem = problem or f"the words of #{eid} no longer match their fingerprint"
            if leaf_hash(eid, ts, actor, kind, ph).hex() != leaf:
                problem = problem or f"entry #{eid} no longer matches its fingerprint"
            _push(frontier, bytes.fromhex(leaf))
        root = _root(frontier)
        return {"ok": problem is None, "problem": problem, "entries": len(rows),
                "upto": rows[-1][0] if rows else 0, "fingerprint": fingerprint_text(root),
                "checkpoint": f"{self.origin()}\n{len(rows)}\n{base64.b64encode(root).decode('ascii')}\n",
                "erased": erased, "held_as_fingerprints": len(held), "witnessed_from": self.witnessed_from()}

    # -- events -------------------------------------------------------------
    def append(self, actor: str, kind: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            body = json.dumps(payload or {}, sort_keys=True, ensure_ascii=False, allow_nan=False)
            body.encode("utf-8")
        except ValueError:                      # half a letter, or a number that is no number (UnicodeEncodeError is one too)
            payload = writable(payload)
            body = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        ph = payload_hash(body)
        with self.lock:
            ts = time.time()
            # One step: the entry and its fingerprint appear together, or not at all, so another
            # process reading the file never finds an entry without its leaf.
            self.conn.execute("begin immediate")
            try:
                if self._chain_columns:
                    cur = self.conn.execute(
                        "insert into events(ts, actor, kind, payload, prev_hash, hash, payload_hash) values (?,?,?,?,'','',?)",
                        (ts, actor, kind, body, ph))
                else:
                    cur = self.conn.execute(
                        "insert into events(ts, actor, kind, payload, payload_hash) values (?,?,?,?,?)",
                        (ts, actor, kind, body, ph))
                eid = cur.lastrowid
                self.conn.execute("update events set leaf = ? where id = ?",
                                  (leaf_hash(eid, ts, actor, kind, ph).hex(), eid))
                self.conn.execute("commit")
            except BaseException:
                self.conn.execute("rollback")
                raise
            self._sync()
            return {"id": eid, "ts": ts, "actor": actor, "kind": kind, "payload": payload or {}}

    def iter(self, since: int = 0, kind: Optional[str] = None, actor: Optional[str] = None) -> Iterator[Dict[str, Any]]:
        q, args = "select id, ts, actor, kind, payload from events where id > ?", [since]
        if kind:
            q += " and kind = ?"; args.append(kind)
        if actor:
            q += " and actor = ?"; args.append(actor)
        q += " order by id"
        with self.lock:
            rows = self.conn.execute(q, args).fetchall()
        for r in rows:
            yield {"id": r[0], "ts": r[1], "actor": r[2], "kind": r[3], "payload": json.loads(r[4])}

    def get(self, event_id: int) -> Optional[Dict[str, Any]]:
        with self.lock:
            r = self.conn.execute("select id, ts, actor, kind, payload from events where id = ?", (event_id,)).fetchone()
        return {"id": r[0], "ts": r[1], "actor": r[2], "kind": r[3], "payload": json.loads(r[4])} if r else None

    def version(self) -> tuple:
        """Changes whenever what has been read may no longer hold: a row rewritten here (erase, fill),
        or anything written by another connection to this file (SQLite's data_version). Appends made
        through this one leave it unchanged; they are read as new rows."""
        with self.lock:
            return (self.rewrites, self.conn.execute("pragma data_version").fetchone()[0])

    def erase(self, event_id: int, leave: Optional[Dict[str, Any]] = None) -> None:
        """Replace one event's words with `leave`. Used only when an author removes their own words
        (REMOVALS): they are removed from the file, not hidden, and the event that asked for it stays
        in the transcript."""
        body = json.dumps(leave or {"erased": True}, sort_keys=True, ensure_ascii=False)
        with self.lock:
            self.conn.execute("update events set payload = ? where id = ?", (body, event_id))
            self.rewrites += 1
            # Write the change through to the main file now, so the old page does not wait in the
            # write-ahead log. Copies made before this (backups) still hold the words.
            self.conn.execute("pragma wal_checkpoint(TRUNCATE)")

    def honor_removals(self, since: int = 0) -> List[int]:
        """Remove the words that the removals after `since` name, where they are still in this file: right after
        someone asks, when a field starts again after stopping halfway through one, and in a steward's copy,
        which held the words before their author removed them. Only an entry's own author removes it."""
        done: List[int] = []
        marks = ",".join("?" * len(REMOVALS))
        with self.lock:
            asked = self.conn.execute(f"select actor, kind, payload from events where id > ? and kind in ({marks}) order by id",
                                      (since, *REMOVALS)).fetchall()
        for actor, kind, body in asked:
            for eid, left in removed_by(kind, json.loads(body)).items():
                with self.lock:
                    row = self.conn.execute("select actor, kind, payload from events where id = ?", (eid,)).fetchone()
                if row and row[0] == actor and row[1] != WITHHELD and not is_erased(json.loads(row[2])):
                    self.erase(eid, left)
                    done.append(eid)
        return done

    def last_id(self) -> int:
        with self.lock:
            row = self.conn.execute("select max(id) from events").fetchone()
        return row[0] or 0

    def integrity(self) -> str:
        """SQLite's own check of the file. 'ok' when the file is whole."""
        with self.lock:
            return self.conn.execute("pragma integrity_check").fetchone()[0]

    # -- money --------------------------------------------------------------
    def charge(self, presence: str, model: str, prompt_tokens: int, completion_tokens: int, cost_usd: float):
        """Record a charge; return (total_before, total_after) atomically."""
        with self.lock:
            before = self.conn.execute("select coalesce(sum(cost_usd),0) from ledger").fetchone()[0]
            self.conn.execute(
                "insert into ledger(ts, presence, model, prompt_tokens, completion_tokens, cost_usd) values (?,?,?,?,?,?)",
                (time.time(), presence, model, prompt_tokens, completion_tokens, cost_usd),
            )
            return before, before + cost_usd

    def spent_since(self, ts: float):
        """(USD spent since `ts`, when the first of those charges was made), for the runway's rate."""
        with self.lock:
            row = self.conn.execute("select coalesce(sum(cost_usd),0), min(ts) from ledger where ts >= ? and cost_usd > 0",
                                    (ts,)).fetchone()
        return float(row[0] or 0.0), row[1]

    def charges_since(self, ts: float) -> List[Tuple[float, int, float]]:
        """Every charge since `ts`, as (when, tokens, USD): what the map buckets into minutes."""
        with self.lock:
            return [(float(r[0]), int(r[1] or 0) + int(r[2] or 0), float(r[3] or 0.0)) for r in self.conn.execute(
                "select ts, prompt_tokens, completion_tokens, cost_usd from ledger where ts >= ? order by ts", (ts,))]

    def total_cost(self) -> float:
        with self.lock:
            return self.conn.execute("select coalesce(sum(cost_usd),0) from ledger").fetchone()[0]

    def recent_costs(self, n: int = 10) -> List[float]:
        """What the latest n calls that cost anything cost, newest first."""
        with self.lock:
            return [float(x[0]) for x in self.conn.execute(
                "select cost_usd from ledger where cost_usd > 0 order by id desc limit ?", (n,)).fetchall()]

    def recent_turns(self, n: int = 50):
        """(how many, average tokens in, average tokens out) of the latest n calls of a model: a turn's size here."""
        with self.lock:
            row = self.conn.execute("select count(*), avg(prompt_tokens), avg(completion_tokens) from (select prompt_tokens, "
                                    "completion_tokens from ledger where prompt_tokens > 0 order by id desc limit ?)", (n,)).fetchone()
        return int(row[0] or 0), float(row[1] or 0.0), float(row[2] or 0.0)

    def turns_since(self, ts: float):
        """(calls of a model since `ts`, when the first of them was, how many seats made them)."""
        with self.lock:
            row = self.conn.execute("select count(*), min(ts), count(distinct presence) from ledger where ts >= ? and prompt_tokens > 0",
                                    (ts,)).fetchone()
        return int(row[0] or 0), row[1], int(row[2] or 0)

    def median_recent_cost(self, n: int = 50) -> float:
        """Median cost of the last n calls: what a typical turn currently costs this field."""
        with self.lock:
            rows = [x[0] for x in self.conn.execute(
                "select cost_usd from ledger order by id desc limit ?", (n,))]
        if not rows:
            return 0.0
        rows.sort()
        mid = len(rows) // 2
        return rows[mid] if len(rows) % 2 else (rows[mid - 1] + rows[mid]) / 2

    def cost_by_presence(self):
        with self.lock:
            return self.conn.execute(
                "select presence, model, sum(prompt_tokens), sum(completion_tokens), sum(cost_usd), count(*) "
                "from ledger group by presence order by sum(cost_usd) desc"
            ).fetchall()

    def cost_by_model(self):
        """(model, prompt tokens, completion tokens, USD, calls) for each model the field has paid for, most
        spent first. Together they add up to total_cost."""
        with self.lock:
            return self.conn.execute(
                "select model, sum(prompt_tokens), sum(completion_tokens), sum(cost_usd), count(*) "
                "from ledger group by model order by sum(cost_usd) desc, model"
            ).fetchall()

    def cost_by_presence_and_model(self):
        """(presence, model, prompt tokens, completion tokens, USD, calls): who was run on which model."""
        with self.lock:
            return self.conn.execute(
                "select presence, model, sum(prompt_tokens), sum(completion_tokens), sum(cost_usd), count(*) "
                "from ledger group by presence, model order by presence, sum(cost_usd) desc"
            ).fetchall()

    def first_call_since(self, presence: str, ts: float):
        """(model, prompt tokens, completion tokens) of a presence's first call at or after `ts`, or None:
        how large a wake's view was, as its provider counted it."""
        with self.lock:
            return self.conn.execute(
                "select model, prompt_tokens, completion_tokens from ledger where presence = ? and ts >= ? "
                "order by id limit 1", (presence, ts)).fetchone()
