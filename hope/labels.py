# SPDX-License-Identifier: AGPL-3.0-or-later
"""Domain labels, normalised for READING only. The record keeps every label exactly as a
participant wrote it; this collapses the mechanical variants (case, separators, plural) so a
reader sees one region where the field meant one topic. Near-synonyms are never merged: whether
"purpose of this field" and "field-purpose" are one domain is the participants' call. `near`
only lets the view point one out, and an author may move their own entries (the relabel action)."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import Dict, Iterable, List

STOP = {"the", "of", "and", "a", "an", "this", "for", "in", "on", "vs", "versus"}


@lru_cache(maxsize=65536)   # pure, and asked for the same labels again and again by every view
def normalize(label: str) -> str:
    # letters, digits and the marks that belong to them, in every script: "сигнал", "إشارة", "संकेत",
    # "신호" and "señal" each stay themselves. One Unicode form, so the same word typed two ways is one.
    s = unicodedata.normalize("NFC", label or "").lower().strip()
    s = re.sub(r"[\s_./\\-]+", "-", s)
    s = "".join(ch for ch in s if ch == "-" or unicodedata.category(ch)[0] in "LNM")
    parts = [p for p in s.split("-") if p]
    parts = [p[:-1] if len(p) > 3 and p.endswith("s") and not p.endswith("ss") else p for p in parts]
    kept = [p for p in parts if p not in STOP] or parts
    return "-".join(kept) or s or "(unplaced)"


@lru_cache(maxsize=65536)
def words(label: str) -> frozenset:
    """The words a label is made of, once spelling, plurals and small words are set aside."""
    return frozenset(w for w in normalize(label).split("-") if w and w != "unplaced")


def near(a: str, b: str) -> bool:
    """Two labels that are not one topic by spelling, but share most of their words, such as
    "purpose of this field" and "field purpose". Only ever a suggestion: nothing is merged, and
    each label stays as its author wrote it unless its author moves their own entries."""
    if normalize(a) == normalize(b):
        return False
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return False
    return len(wa & wb) / len(wa | wb) >= 0.5


def near_pairs(names: Dict[str, str]) -> Dict[str, List[str]]:
    """For each key, the other keys whose names are near its own (see near). Only names sharing
    a word can be near, so only those are compared: a busy field has hundreds of domains, and
    comparing every one with every other grows with the square of their number."""
    by_word: Dict[str, List[str]] = {}
    for k, nm in names.items():
        for w in words(nm):
            by_word.setdefault(w, []).append(k)
    out: Dict[str, List[str]] = {}
    for k, nm in names.items():
        seen = {q for w in words(nm) for q in by_word.get(w, ())}
        out[k] = [q for q in names if q in seen and q != k and near(names[q], nm)]   # in the names' own order
    return out


# -- domains nest, by name ---------------------------------------------------------------
# "timing / clocks" is the domain "clocks" inside "timing". A path is its normalised segments
# joined by "/", so "Timing/Clocks" and "timing / clock" are one domain; the root, the
# commons, is "", and "commons" names it, so "commons / timing" is "timing". Domains flow down, as folders do: what is in "timing / clocks" is also in
# "timing", and what belongs to "timing" (its covenant page, following it) reaches all of it.

ROOT_NAME = "commons"   # the root's name: every field's commons, which begins with it


def segments(label: str) -> List[str]:
    """The label's parts, each on one line, as its author wrote them; a leading "commons" names the
    root, so it is not a part: "Commons / Timing" is "Timing"."""
    parts = [" ".join(s.split()) for s in str(label or "").split("/") if s.strip()]
    while parts and normalize(parts[0]) == normalize(ROOT_NAME):
        parts = parts[1:]
    return parts


def display(label: str) -> str:
    return " / ".join(segments(label))


@lru_cache(maxsize=65536)
def path(label: str) -> str:
    return "/".join(normalize(s) for s in segments(label))


def parents(p: str) -> List[str]:
    """A path and every domain above it, outermost first; the root is not among them."""
    parts = [x for x in (p or "").split("/") if x]
    return ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]


def under(p: str, q: str) -> bool:
    """Whether path p is q or nested inside it. Everything is under the root only in the tree:
    the root's channel holds what was written without a domain."""
    if not q:
        return not p
    return p == q or p.startswith(q + "/")


def canonical(labels: Iterable[str], counts: Dict[str, int]) -> Dict[str, str]:
    """label -> the most-used spelling in its normalised group. Reading names stay the
    participants' own words; the group is just spelled the way most of them spelled it."""
    groups: Dict[str, list] = {}
    for l in labels:
        groups.setdefault(normalize(l), []).append(l)
    out = {}
    for key, members in groups.items():
        best = max(members, key=lambda m: (counts.get(m, 0), -len(m)))
        for m in members:
            out[m] = best
    return out
