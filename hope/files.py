# SPDX-License-Identifier: AGPL-3.0-or-later
"""Files people add to what they say (notes/sketch-19-after-the-first-field.md, item 7).

The bytes are kept in a folder beside the transcript (<transcript>.files), each under its own
fingerprint. The transcript holds only a file's name, size, fingerprint and what its author said is
in it, so the record stays small and its fingerprints still cover every file.

A photo often carries where it was taken. A picture hope shows (JPEG, PNG, GIF, WebP) is rebuilt
before it is written anywhere: only the parts that make the picture are copied, so its place, its
camera and its hidden notes are left behind. A photo or video of a kind hope cannot rebuild is kept
only if whoever adds it says to keep it as it is.

What a file is comes from its own first bytes, never from its name or from what the sender calls it.
Only those four kinds of picture are ever shown in a page; everything else is only downloaded, so
nothing added here can run in anyone's page.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import os
import re
import secrets
import shutil
import struct
import threading
import time
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Tuple

MB = 1024 * 1024
FILE_LIMIT = 10 * MB            # one file
TOTAL_DEFAULT = 1024 * MB       # every file the field keeps, until the operator says otherwise: it is their disk
FILES_EACH = 10                 # files on one message, and waiting to be sent by one participant
NAME_LIMIT = 120
ABOUT_LIMIT = 500               # characters: what its author says is in it
WAITING_KEPT = 3600.0           # seconds an added file waits for the message it goes with
DISK_KEPT_FREE = 200 * MB       # never fill the disk the field runs on
PIXELS = 50_000_000             # a small file can hold a picture too large to open; such a one is only downloaded
LOOK_LIMIT = 3_500_000          # bytes of a picture a model may be shown (services refuse larger ones)

PICTURES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/gif": "GIF", "image/webp": "WebP"}
# photos and videos that may say where they were taken, which hope cannot rebuild
_PLACE_NAMES = (".heic", ".heif", ".avif", ".tif", ".tiff", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".orf", ".rw2", ".raf",
                ".pef", ".srw", ".mp4", ".mov", ".m4v", ".3gp", ".3g2", ".mts", ".jpg", ".jpeg", ".jxl", ".insp", ".360")


class Unreadable(ValueError):
    """A picture that does not follow its own format, so it cannot be rebuilt."""


def size_words(n: int) -> str:
    if n < 1024:
        return f"{n} byte{'s' if n != 1 else ''}"
    if n < MB:
        return f"{max(1, round(n / 1024))} KB"
    if n < 1024 * MB:
        return f"{n / MB:.1f}".rstrip("0").rstrip(".") + " MB"
    return f"{n / (1024 * MB):.1f}".rstrip("0").rstrip(".") + " GB"


def clean_name(name: Any) -> str:
    """A file's name as it is shown and saved: no folders, no unseen characters (some reverse the
    direction of the letters after them, so "gpj.exe" can be made to read "exe.jpg")."""
    s = unicodedata.normalize("NFC", str(name or "")).replace("\\", "/").split("/")[-1]
    s = "".join(c for c in s if unicodedata.category(c)[0] != "C" and unicodedata.category(c) not in ("Zl", "Zp"))
    s = re.sub(r'[<>:"|?*]', "_", re.sub(r"\s+", " ", s)).strip(" .")
    if len(s) > NAME_LIMIT:
        stem, dot, ext = s.rpartition(".")
        s = (stem[:NAME_LIMIT - len(ext) - 1] + "." + ext) if dot and len(ext) <= 12 else s[:NAME_LIMIT]
    return s or "file"


# ------------------------------------------------------------------ rebuilding a picture
def _orientation(tiff: bytes) -> int:
    """Which way up a photo is held (1 to 8), from its Exif block; 1 when it does not say."""
    try:
        end = {b"II": "<", b"MM": ">"}[tiff[:2]]
        at = struct.unpack_from(end + "I", tiff, 4)[0]
        for i in range(min(struct.unpack_from(end + "H", tiff, at)[0], 200)):
            tag, kind, count = struct.unpack_from(end + "HHI", tiff, at + 2 + 12 * i)
            if tag == 0x0112 and kind == 3 and count == 1:
                v = struct.unpack_from(end + "H", tiff, at + 2 + 12 * i + 8)[0]
                return v if 1 <= v <= 8 else 1
    except (KeyError, struct.error):
        pass
    return 1


def _upright(orientation: int) -> bytes:
    """An Exif block that says only which way up the photo is."""
    body = b"Exif\0\0" + b"MM\0*" + struct.pack(">IHHHIHHI", 8, 1, 0x0112, 3, 1, orientation, 0, 0)
    return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body


def _jpeg(d: bytes) -> Tuple[bytes, int, int]:
    out: List[bytes] = [b"\xff\xd8"]
    i, w, h, turn, seen_scan = 2, 0, 0, 1, False
    while True:
        if i >= len(d):
            if not seen_scan:
                raise Unreadable("it ends before the picture")
            out.append(b"\xff\xd9")              # cut short, as a stopped download is: what there is still shows
            break
        if d[i] != 0xFF:
            raise Unreadable("a part does not begin where it should")
        while i < len(d) and d[i] == 0xFF:
            i += 1
        if i >= len(d):
            continue
        m = d[i]
        i += 1
        if m == 0xD9:
            out.append(b"\xff\xd9")              # the picture ends here; a phone may put a second photo or a video after it
            break
        if m == 0x01 or 0xD0 <= m <= 0xD7:
            continue
        if i + 2 > len(d):
            raise Unreadable("it ends inside a part")
        n = struct.unpack_from(">H", d, i)[0]
        seg = d[i:i + n]
        if n < 2 or len(seg) < n:
            raise Unreadable("it ends inside a part")
        i += n
        body = seg[2:]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            if len(body) < 5:
                raise Unreadable("its size is missing")
            h, w = struct.unpack_from(">HH", body, 1)
        if m == 0xE1 and body.startswith(b"Exif\0\0"):
            turn = _orientation(body[6:])
        keep = not (0xE0 <= m <= 0xEF or m == 0xFE) or (m == 0xE0 and body.startswith(b"JFIF\0")) or \
            (m == 0xE2 and body.startswith(b"ICC_PROFILE\0")) or (m == 0xEE and body.startswith(b"Adobe"))
        if keep:
            out.append(b"\xff" + bytes([m]) + seg)
        if m == 0xDA:                            # the picture itself, up to the next part
            seen_scan, j = True, i
            while True:
                j = d.find(b"\xff", j)
                if j < 0 or j + 1 >= len(d):
                    j = len(d)
                    break
                if d[j + 1] == 0 or 0xD0 <= d[j + 1] <= 0xD7:
                    j += 2
                    continue
                if d[j + 1] == 0xFF:
                    j += 1
                    continue
                break
            out.append(d[i:j])
            i = j
    if not seen_scan or not w or not h:
        raise Unreadable("there is no picture in it")
    if turn != 1:
        out.insert(2 if len(out) > 1 and out[1][1:2] == b"\xe0" else 1, _upright(turn))
        if turn >= 5:
            w, h = h, w                          # held sideways: this is the size it shows at
    return b"".join(out), w, h


# the parts of a PNG that make the picture: its colours, its transparency, its movement, its pixels
_PNG_KEEP = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"sBIT", b"bKGD", b"hIST",
             b"pHYs", b"sPLT", b"cICP", b"mDCV", b"cLLI", b"acTL", b"fcTL", b"fdAT"}


def _png(d: bytes) -> Tuple[bytes, int, int]:
    out, i, w, h, pixels = [d[:8]], 8, 0, 0, False
    while i + 12 <= len(d):
        n, kind = struct.unpack_from(">I", d, i)[0], d[i + 4:i + 8]
        if i + 12 + n > len(d):
            raise Unreadable("it ends inside a part")
        if len(out) == 1:
            if kind != b"IHDR" or n != 13:
                raise Unreadable("its size is missing")
            w, h = struct.unpack_from(">II", d, i + 8)
        if kind in _PNG_KEEP:
            out.append(d[i:i + 12 + n])
        pixels = pixels or kind == b"IDAT"
        i += 12 + n
        if kind == b"IEND":
            break
    else:
        raise Unreadable("it has no end")
    if not pixels or not w or not h:
        raise Unreadable("there is no picture in it")
    return b"".join(out), w, h


def _gif(d: bytes) -> Tuple[bytes, int, int]:
    def blocks(at: int) -> int:
        while True:
            if at >= len(d):
                raise Unreadable("it ends inside a part")
            if d[at] == 0:
                return at + 1
            at += 1 + d[at]

    if len(d) < 13:
        raise Unreadable("it ends before the picture")
    w, h = struct.unpack_from("<HH", d, 6)
    i = 13 + (3 * 2 ** ((d[10] & 7) + 1) if d[10] & 0x80 else 0)
    out, pixels = [d[:i]], False
    while True:
        if i >= len(d):
            if not pixels:
                raise Unreadable("there is no picture in it")
            break
        if d[i] == 0x3B:
            break
        if d[i] == 0x2C:
            if i + 10 > len(d):
                raise Unreadable("it ends inside a part")
            end = blocks(i + 10 + (3 * 2 ** ((d[i + 9] & 7) + 1) if d[i + 9] & 0x80 else 0) + 1)
            out.append(d[i:end])
            pixels = True
        elif d[i] == 0x21 and i + 2 < len(d):
            end = blocks(i + 2)
            if d[i + 1] == 0xF9 or (d[i + 1] == 0xFF and d[i + 3:i + 14] in (b"NETSCAPE2.0", b"ANIMEXTS1.0")):
                out.append(d[i:end])             # how it moves; comments and other programs' notes stay behind
        else:
            raise Unreadable("a part does not begin where it should")
        i = end
    if not pixels or not w or not h:
        raise Unreadable("there is no picture in it")
    return b"".join(out) + b";", w, h


def _webp(d: bytes) -> Tuple[bytes, int, int]:
    end = min(len(d), 8 + struct.unpack_from("<I", d, 4)[0])
    out, i, w, h, pixels = [], 12, 0, 0, False
    while i + 8 <= end:
        kind, n = d[i:i + 4], struct.unpack_from("<I", d, i + 4)[0]
        body = d[i + 8:i + 8 + n]
        if len(body) < n:
            raise Unreadable("it ends inside a part")
        if kind == b"VP8X" and n >= 10:
            w, h = 1 + int.from_bytes(body[4:7], "little"), 1 + int.from_bytes(body[7:10], "little")
            body = bytes([body[0] & ~0x0C]) + body[1:]          # it no longer carries Exif or XMP, and says so
        elif kind == b"VP8 " and body[3:6] == b"\x9d\x01\x2a" and n >= 10 and not w:
            w, h = (x & 0x3FFF for x in struct.unpack_from("<HH", body, 6))
        elif kind == b"VP8L" and body[:1] == b"\x2f" and n >= 5 and not w:
            bits = int.from_bytes(body[1:5], "little")
            w, h = 1 + (bits & 0x3FFF), 1 + (bits >> 14 & 0x3FFF)
        if kind in (b"VP8X", b"VP8 ", b"VP8L", b"ANIM", b"ANMF", b"ALPH", b"ICCP"):
            out.append(kind + struct.pack("<I", n) + body + (b"\0" if n % 2 else b""))
            pixels = pixels or kind in (b"VP8 ", b"VP8L", b"ANMF")
        i += 8 + n + n % 2
    if not pixels or not w or not h:
        raise Unreadable("there is no picture in it")
    whole = b"WEBP" + b"".join(out)
    return b"RIFF" + struct.pack("<I", len(whole)) + whole, w, h


_BUILDERS = {"image/jpeg": _jpeg, "image/png": _png, "image/gif": _gif, "image/webp": _webp}


def picture_type(d: bytes) -> Optional[str]:
    """Which of the four kinds of picture these bytes are, from the bytes themselves."""
    if d[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if d[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        return "image/webp"
    return None


def prepare(name: str, data: bytes) -> Dict[str, Any]:
    """A file as it will be kept: {"data", "type" (a picture's, or None), "w", "h", "place"}. "place" is
    True when it may say where it was taken and hope cannot take that out."""
    kind = picture_type(data)
    if kind:
        try:
            clean, w, h = _BUILDERS[kind](data)
            return {"data": clean, "type": kind if w * h <= PIXELS else None, "w": w, "h": h, "place": False}
        except (Unreadable, struct.error, IndexError):
            return {"data": data, "type": None, "w": None, "h": None, "place": True}
    place = data[4:8] == b"ftyp" or data[:4] in (b"II*\0", b"MM\0*", b"IIRO", b"IIU\0", b"FUJI") or \
        name.lower().endswith(_PLACE_NAMES)
    return {"data": data, "type": None, "w": None, "h": None, "place": place}


def as_text(data: bytes) -> Optional[str]:
    """A file's words, if it is plain text (notes, code, a table), or None."""
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


# ------------------------------------------------------------------ keeping them
def words(f: Dict[str, Any], n: int, width: Optional[int] = None) -> str:
    """One file on a message, as a model reads it: what it is, and what its author says is in it."""
    if f.get("gone"):
        return f"[file {n}: removed by whoever added it]"
    one = lambda s: re.sub(r"\s+", " ", str(s or "")).strip()
    about = one(f.get("about"))
    if width and len(about) > width:
        about = about[:width] + "..."
    return (f"[{'picture' if f.get('type') else 'file'} {n}: \"{one(f.get('name'))}\", {size_words(int(f.get('size') or 0))}; "
            + (f"described as: {about}" if about else "not described") + "]")


class Store:
    """The folder of files beside a transcript. Nothing is written until the first file is added."""

    def __init__(self, transcript: str):
        self.folder = transcript + ".files"
        self._waiting_dir = os.path.join(self.folder, "waiting")
        self._waiting: Dict[str, Dict[str, Any]] = {}       # a random name -> an added file no message carries yet
        self._lock = threading.RLock()

    def _path(self, sha: str) -> str:
        if not re.fullmatch(r"[0-9a-f]{64}", str(sha or "")):
            raise ValueError("not a fingerprint")
        return os.path.join(self.folder, sha)

    def _make(self) -> None:
        for d in (self.folder, self._waiting_dir):
            os.makedirs(d, exist_ok=True)
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass

    def _write(self, path: str, data: bytes) -> None:
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)

    def _tidy(self) -> None:
        """Let go of files added but never sent, those of an earlier run too."""
        old = time.time() - WAITING_KEPT
        for ref in [r for r, w in self._waiting.items() if w["at"] < old]:
            self._waiting.pop(ref)
        try:
            for e in os.scandir(self._waiting_dir):
                if e.name not in self._waiting and e.stat().st_mtime < old:
                    os.remove(e.path)
        except OSError:
            pass

    def used(self) -> Tuple[int, int]:
        """(how many files are kept, the bytes they take), those waiting to be sent included."""
        n = total = 0
        for d in (self.folder, self._waiting_dir):
            try:
                for e in os.scandir(d):
                    if e.is_file():
                        n, total = n + 1, total + e.stat().st_size
            except OSError:
                pass
        return n, total

    def add(self, pid: str, name: Any, data: bytes, total: int, keep_place: bool = False) -> Dict[str, Any]:
        """Take in one file. It waits under a random name, for `pid` alone, until a message carries it.
        Returns {"ok": True, "ref", ...}, or {"ok": False, "error"}; "place": True with an error means it
        may say where it was taken, and is kept only if added again with `keep_place`."""
        if not data:
            return {"ok": False, "error": "that file is empty"}
        if len(data) > FILE_LIMIT:
            return {"ok": False, "error": f"a file may be up to {size_words(FILE_LIMIT)}; this one is {size_words(len(data))}"}
        name = clean_name(name)
        got = prepare(name, data)
        if got["place"] and not keep_place:
            return {"ok": False, "place": True, "name": name,
                    "error": f"{name} may say where it was taken, and hope can't take that out of this kind of file"}
        data = got["data"]
        with self._lock:
            self._tidy()
            if sum(w["pid"] == pid for w in self._waiting.values()) >= FILES_EACH:
                return {"ok": False, "error": f"{FILES_EACH} files are already waiting to go with your next message"}
            kept = self.used()[1]
            if kept + len(data) > total:
                return {"ok": False, "error": (f"this field keeps up to {size_words(total)} of files, and there is no room for this one. "
                                               "Whoever runs the field can raise that") if total else
                        "this field keeps no files. Whoever runs the field can change that"}
            try:
                if shutil.disk_usage(os.path.dirname(os.path.abspath(self.folder))).free - len(data) < DISK_KEPT_FREE:
                    return {"ok": False, "error": "the disk the field runs on is almost full, so no file can be added"}
                self._make()
                ref = secrets.token_urlsafe(18)
                self._write(os.path.join(self._waiting_dir, ref), data)
            except OSError as e:
                return {"ok": False, "error": f"the file could not be kept ({type(e).__name__})"}
            self._waiting[ref] = {"pid": pid, "at": time.time(), "name": name, "size": len(data), "type": got["type"],
                                  "sha256": hashlib.sha256(data).hexdigest(), "w": got["w"], "h": got["h"]}
            return {"ok": True, "ref": ref, **{k: self._waiting[ref][k] for k in ("name", "size", "type", "w", "h")}}

    def write(self, pid: str, given: Any, total: int) -> Tuple[Any, List[str], Optional[str]]:
        """Files written in the message itself, as a model writes them: "text" (its words) or "data" (base64),
        with a "name". Each is taken in like any other. Returns what the message then carries, the names under
        which the written ones wait, and why one could not be taken in; then none of them is."""
        if not isinstance(given, list) or len(given) > FILES_EACH:
            return given, [], None                       # check() says what is wrong with it
        out, made = [], []
        for g in given:
            if not isinstance(g, dict) or g.get("ref") or not ("text" in g or "data" in g):
                out.append(g)
                continue
            why = None
            try:
                body = base64.b64decode("".join(str(g["data"]).split()), validate=True) if "data" in g else str(g["text"]).encode("utf-8", "replace")
            except (binascii.Error, ValueError):
                body, why = b"", "\"data\" is a file's bytes in base64; for words, use \"text\""
            got = {"ok": False, "error": why} if why else self.add(pid, g.get("name"), body, total, g.get("keep_place") is True)
            if not got["ok"]:
                for ref in made:
                    self.drop(pid, ref)
                return given, [], got["error"] + ('. To add it as it is, say "keep_place": true' if got.get("place") else "")
            made.append(got["ref"])
            out.append({"ref": got["ref"], "about": g.get("about")})
        return out, made, None

    def drop(self, pid: str, ref: str) -> bool:
        """Take back a file that was added and not sent."""
        with self._lock:
            if (self._waiting.get(ref) or {}).get("pid") != pid:
                return False
            self._waiting.pop(ref)
            try:
                os.remove(os.path.join(self._waiting_dir, ref))
            except OSError:
                pass
            return True

    def check(self, pid: str, given: Any) -> Tuple[List[Tuple[str, str]], Optional[str]]:
        """The files a message says it carries, as [(ref, description)], or why it cannot carry them."""
        if not isinstance(given, list) or len(given) > FILES_EACH:
            return [], f"\"files\" is a list of up to {FILES_EACH} files you added"
        out: List[Tuple[str, str]] = []
        with self._lock:
            for g in given:
                g = g if isinstance(g, dict) else {"ref": g}
                ref = str(g.get("ref") or "")
                w = self._waiting.get(ref)
                if not w or w["pid"] != pid or ref in (r for r, _ in out):
                    return [], "a file is not here any more (one that is added waits an hour for its message): add it again"
                out.append((ref, about_words(g.get("about"))))
        return out, None

    def keep(self, picked: Iterable[Tuple[str, str]]) -> List[Dict[str, Any]]:
        """The files a message carries, kept for good, as the transcript writes them down."""
        out = []
        with self._lock:
            for ref, about in picked:
                w = self._waiting.pop(ref)
                here, there = os.path.join(self._waiting_dir, ref), self._path(w["sha256"])
                if os.path.isfile(there):
                    os.remove(here)              # the same file twice is kept once
                else:
                    os.replace(here, there)
                out.append({k: v for k, v in (("name", w["name"]), ("size", w["size"]), ("sha256", w["sha256"]), ("type", w["type"]),
                                              ("w", w["w"]), ("h", w["h"]), ("about", about)) if v})
        return out

    def read(self, sha: str) -> Optional[bytes]:
        """A kept file, or None if it is not in the folder, or is not what the transcript says it is."""
        try:
            with self._lock, open(self._path(sha), "rb") as f:     # Windows deletes no file that is being read
                data = f.read()
        except (OSError, ValueError):
            return None
        return data if hashlib.sha256(data).hexdigest() == sha else None

    def has(self, sha: str) -> bool:
        try:
            return os.path.isfile(self._path(sha))
        except ValueError:
            return False

    def put(self, sha: str, data: bytes) -> bool:
        """A file sent to a steward's copy: kept only if it is the one its fingerprint names."""
        if len(data) > FILE_LIMIT or hashlib.sha256(data).hexdigest() != sha:
            return False
        with self._lock:
            self._make()
            self._write(self._path(sha), data)
        return True

    def forget(self, sha: str, live: Iterable[str] = ()) -> bool:
        """Delete a file its author removed; and any other that no message carries (`live` is what messages
        carry), such as one another program held open when it was removed. True once it is gone."""
        live = set(live)
        with self._lock:
            for go in range(5):
                try:
                    os.remove(self._path(sha))
                except FileNotFoundError:
                    break
                except (OSError, ValueError):
                    time.sleep(0.1 * go)         # another program (a virus scan, a backup) has it open for a moment
            try:
                old = time.time() - 2 * WAITING_KEPT
                for e in os.scandir(self.folder):
                    if e.is_file() and e.name not in live and e.stat().st_mtime < old:
                        os.remove(e.path)
            except OSError:
                pass
            return not self.has(sha)


def about_words(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()[:ABOUT_LIMIT]
