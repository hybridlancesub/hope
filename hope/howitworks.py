"""How hope works: DESIGN, GUIDE, README and REFERENCE as the field reads them (the seat page's How hope works
page, and a model's {"action":"read","doc":...}). They describe the software this field runs, so they
are read from the copy of hope that is running, with its version, and never written to by the field:
changing what they say means changing the code with them. Nothing here is secret; all four are
public in hope's repository."""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/hybridlancesub/hope"
DOCS = {
    "design": ("DESIGN", "What hope promises, and why"),
    "guide": ("GUIDE", "How it works, step by step, for whoever runs or changes it"),
    "readme": ("README.md", "What hope is, and how to start a field"),
    "reference": ("REFERENCE", "Every command, option and part, for looking things up"),
}
PART = 8000              # characters a model reads at a time
_cache: Dict[str, Any] = {}


def doc_key(name: Any) -> Optional[str]:
    k = str(name or "").strip().lower().replace(".md", "")
    return k if k in DOCS else None


def text(key: str) -> str:
    path = os.path.join(ROOT, DOCS[key][0])
    try:
        m = os.path.getmtime(path)
    except OSError:
        return ""
    hit = _cache.get(key)
    if not hit or hit[0] != m:
        with open(path, encoding="utf-8") as f:
            hit = (m, f.read().replace("\r\n", "\n"))
        _cache[key] = hit
    return hit[1]


def sections(body: str) -> List[Dict[str, Any]]:
    """Headings in the order they appear: an underlined title (==== or ----, as in DESIGN and GUIDE)
    or a markdown heading (as in README), outside code blocks. Each with the line it starts on, its
    place in order ("i", from 1) and its own number if its title has one ("n": "5" for "5. What is
    kept"), which is what "DESIGN §5" means."""
    lines, out, code = body.split("\n"), [], False
    for i, line in enumerate(lines):
        t = line.strip()
        if t.startswith("```"):
            code = not code
            continue
        if code or line[:1] in (" ", "\t"):
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        before = lines[i - 1].strip() if i else ""
        if (t and re.fullmatch(r"[=-]{3,}", nxt) and not re.fullmatch(r"[=-]{3,}", t)
                and abs(len(nxt) - len(t)) <= 3 and not before):
            out.append({"line": i, "title": t})
        elif re.match(r"#{1,3}\s+\S", t):
            out.append({"line": i, "title": t.lstrip("#").strip()})
    for i, sec in enumerate(out, 1):
        m = re.match(r"(\d{1,2})\.\s", sec["title"])
        sec["i"], sec["n"] = i, (m.group(1) if m else None)
    return out


def _git_head() -> Optional[str]:
    """The commit this copy of hope is at, read from its .git without running anything."""
    g = os.path.join(ROOT, ".git")
    try:
        if os.path.isfile(g):
            with open(g, encoding="utf-8") as f:
                g = os.path.normpath(os.path.join(ROOT, f.read().split("gitdir:", 1)[1].strip()))
        with open(os.path.join(g, "HEAD"), encoding="utf-8") as f:
            head = f.read().strip()
        if not head.startswith("ref:"):
            return head[:40]
        ref = head[4:].strip()
        common = g
        if os.path.isfile(os.path.join(g, "commondir")):
            with open(os.path.join(g, "commondir"), encoding="utf-8") as f:
                common = os.path.normpath(os.path.join(g, f.read().strip()))
        for base in (g, common):
            p = os.path.join(base, *ref.split("/"))
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    return f.read().strip()[:40]
        packed = os.path.join(common, "packed-refs")
        if os.path.isfile(packed):
            with open(packed, encoding="utf-8") as f:
                for line in f:
                    if line.strip().endswith(" " + ref):
                        return line.split()[0][:40]
    except (OSError, IndexError):
        return None
    return None


VERSION = _git_head()


def page() -> Dict[str, Any]:
    """Everything the seat page's How hope works page shows."""
    docs = []
    for key, (fname, about) in DOCS.items():
        body = text(key)
        if body:
            docs.append({"key": key, "file": fname, "about": about, "text": body, "sections": sections(body)})
    return {"docs": docs, "version": VERSION[:7] if VERSION else None,
            "url": f"{REPO}/tree/{VERSION}" if VERSION else REPO}


def read(key: str, section: Any = None, part: int = 1) -> str:
    """What a model reads: a document's contents, or one section of it, in parts of PART characters."""
    fname, about = DOCS[key]
    body = text(key)
    if not body:
        return f"{fname} is not with this copy of hope."
    secs = sections(body)
    ver = f" (hope {VERSION[:7]})" if VERSION else ""
    if section in (None, ""):
        rows = "\n".join(f"  {s['title'] if s['n'] else '- ' + s['title']}" for s in secs)
        return (f"{fname}{ver}: {about}. {len(body)} characters, in {len(secs)} sections. Read one with "
                f"{{\"action\":\"read\",\"doc\":\"{key}\",\"section\":<a number or words from its title>}}.\n{rows}")
    q = str(section).strip().lower()
    pick = next((s for s in secs if s["n"] and s["n"] == q.lstrip("§").strip()), None) or \
        next((s for s in secs if q and q in s["title"].lower()), None)
    if pick is None:
        return f"{fname} has no section {str(section)[:60]!r}; read it with no section for the list."
    lines = body.split("\n")
    end = next((s["line"] for s in secs if s["line"] > pick["line"]), len(lines))
    chunk = "\n".join(lines[pick["line"]:end]).strip()
    parts = max(1, -(-len(chunk) // PART))
    part = min(max(1, part), parts)
    piece = chunk[(part - 1) * PART: part * PART]
    more = f"\n(part {part} of {parts}; read on with \"part\":{part + 1})" if part < parts else ""
    return f"{fname}: {pick['title']}{ver}" + (f", part {part} of {parts}" if parts > 1 else "") + f":\n{piece}{more}"
