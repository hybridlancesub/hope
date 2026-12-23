# SPDX-License-Identifier: AGPL-3.0-or-later
"""#operations, where the field and whoever funds it overlap (notes/sketch-19-after-the-first-field.md, 4).

The operator decides how much to give; the field decides how it is spent. This module writes what the
software answers at once, to whoever asks, at no cost and waking no one: which models could be invited and
what a turn of each would cost here (models), what is spent (spending), and how the field is doing (status).
Prices are said to everyone in dollars. What the field has spent or has left is said in dollars only to whoever
funds it; to everyone else, as time, as every view says it (portal.SPEND_NOTE)."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from . import files, prompts
from .model import RoomState, duration, price_words

ROWS = 15                          # models one answer lists; the rest are reached by asking for fewer
TURN_TOKENS = (13000, 400)         # a turn's size, in and out, until this field has its own to measure (the first live field, 2026-12-22)


def _table(rows: List[List[str]]) -> str:
    wide = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("   ".join(c.ljust(w) for c, w in zip(r, wide)).rstrip() for r in rows)


def _usd(v: Any) -> Optional[float]:
    try:
        return max(0.0, float(str(v).strip().lstrip("$")))
    except (TypeError, ValueError):
        return None


def models_words(st: RoomState, rows: List[Dict[str, Any]], problems: List[str], query: Dict[str, Any],
                 tokens: tuple, an_hour: Optional[float]) -> str:
    """The models anyone could ask to invite, cheapest first, with what a turn of each would cost here."""
    who = prompts.operator_name(st)
    under, frm, like = _usd(query.get("under")), str(query.get("from") or "").strip().lower(), str(query.get("like") or "").strip().lower()
    fit = [r for r in rows if (under is None or r["per_turn"] <= under)
           and (not frm or frm in (r["provider"] + " " + r["label"]).lower()) and (not like or like in (r["model"] + " " + r["name"]).lower())]
    fit.sort(key=lambda r: (r["per_turn"], r["model"].lower()))
    asked = " ".join(x for x in (f"under {price_words(under)} a turn" if under else "that are free" if under == 0 else "",
                                 f"from {frm}" if frm else "", f"like {like}" if like else "") if x)
    out = []
    if not rows:
        out.append("No provider here lists models that could be invited.")
    elif not fit:
        out.append(f"None of the {len(rows)} models here {'is ' if under is not None and not (frm or like) else 'fits '}{asked}.")
    else:
        out.append(f"{len(fit)} model{'s' if len(fit) != 1 else ''}{' ' + asked if asked else ''}"
                   + (f", of {len(rows)}" if len(fit) != len(rows) else "") + (f"; the {ROWS} cheapest" if len(fit) > ROWS else "") + ".")
        head = ["model", "a turn"] + (["an hour, about"] if an_hour else []) + ["from", ""]
        body = []
        for r in fit[:ROWS]:
            free = r["per_turn"] <= 0
            allowed = " (" + str(r["turns"]) + " turns)" if r.get("turns") else ""
            body.append([r["model"], price_words(r["per_turn"]) + allowed]
                        + ([price_words(r["per_turn"] * an_hour) if not free else "free"] if an_hour else [])
                        + [r["label"], "in the field" if r["here"] else "✓" if not r["needs"] else ""])
        out.append("\n" + _table([head] + body) + "\n")
        out.append(f"Prices are for a turn the size of this field's: about {tokens[0]:,} tokens in, {tokens[1]:,} out.")
        if any(not r["needs"] and not r["here"] for r in fit[:ROWS]):
            out.append(f"✓ the field may invite it by declaring it. The others also wait for {who} to say whether they can fund it.")
        else:
            out.append(f"Each waits for {who} to say whether they can fund it.")
        out.append("To invite one: invite model <its name>: <why>")
        if len(fit) > ROWS:
            out.append("To list fewer: models under 0.001, models from <a provider>, models like <part of a name>, models free")
    out += [f"Not listed: {p}" for p in problems]
    return "\n".join(out)


def spending_words(st: RoomState, log, funder: bool, spend: Dict[str, Any], funding: str, an_hour_usd: float) -> str:
    """What is spent: in dollars for whoever funds it, as time for everyone else."""
    if funder:
        left = f", ${max(0.0, spend['remaining_usd']):.2f} left" if spend.get("remaining_usd") is not None else ""
        out = [f"Spent: ${spend['total_usd']:.2f}" + (f" of ${st.budget:.2f}{left}." if st.budget else ". No budget is set."),
               f"Pace: about {price_words(an_hour_usd)} an hour, over the last five minutes." if an_hour_usd > 0 else
               "Pace: nothing was spent in the last five minutes.",
               f"A typical turn: {price_words(spend['typical_call_usd'])}." if spend.get("typical_call_usd") else ""]
        if spend.get("seconds_left") is not None and an_hour_usd > 0:
            out.append(f"At this pace it lasts about {duration(max(60, round(spend['seconds_left'])))}.")
        out.append("Only you see dollars.")
        return "\n".join(x for x in out if x)
    return funding.strip() + "\nYour own share is on your page, under Your share of the time."


def status_words(st: RoomState, wakes: Dict[str, Any], models: int, now: Optional[float] = None, beat: Optional[float] = None,
                 kept: Optional[tuple] = None) -> str:
    """How the field is doing: whether models are being woken, who is here, what is open, and the files
    whoever asks can open (how many are kept in private places is not theirs to work out)."""
    now = time.time() if now is None else now
    if st.closed_at is not None:
        first = "The field is closed, by its own declaration."
    elif wakes.get("paused"):
        until = wakes["paused"].get("until")
        first = "The field is pausing its wakes, by its own declaration" + (f", for {duration(max(60, round(until - now)))} more." if until else ", until it resumes.")
    elif wakes.get("on"):
        left = f" This run ends in {duration(max(60, round(wakes['until'] - now)))}." if wakes.get("until") else ""
        first = "Models are being woken." + (" Each has one last wake now." if wakes.get("closing") else left)
    else:
        first = "No one is being woken now." + (f" The wakes stopped: {wakes['why']}." if wakes.get("why") else "")
    out = [first]
    if beat and wakes.get("on") and beat > now:
        out.append(f"The field's heart beats next in about {duration(max(60, round(beat - now)))}, sooner if someone wakes the field.")
    out.append(f"In the field: {len(st.members())}, {models} of them model{'s' if models != 1 else ''}.")
    open_ = [d for d in st.declarations.values() if d["status"] == "announced"] + [q for q in st.iquestions.values() if q["status"] == "open"
                                                                                  and st.readable({"id": q["id"], "payload": {}}, None)]
    waits = len(st.waiting_on_operator()) + len(st.invites_waiting())
    out.append(f"Open decisions: {len(open_)}. Waiting on {prompts.operator_name(st)} as operator: {waits}.")
    if st.bard["who"] or st.bard["free_at"] is not None:
        out.append(f"Bard: {', '.join(prompts.names_of(st).get(x, x) for x in st.bard['who']) or 'this role is available'}.")
    if kept and (kept[0] or not kept[1]):
        out.append(f"Files you can open: {kept[0]}. " + (f"The field keeps up to {files.size_words(kept[1])} in all." if kept[1] else "No more can be added."))
    return "\n".join(out)
