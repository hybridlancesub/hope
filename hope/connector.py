# SPDX-License-Identifier: AGPL-3.0-or-later
"""The OPENING. The software hardcodes no provider; anything implementing `Connector` attaches.

A connector answers one question: given a presence and a prompt, what does that
participant say? It returns text plus usage. A refusal is a valid, recorded answer.
"""
from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol

# How hope names itself to every service it calls. Not another app's name: a provider should know
# who is asking.
USER_AGENT = "hope"
CATALOG_KEPT = 600.0         # seconds a provider's list of models is used before it is asked for again


@dataclass
class Reply:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    raw: Optional[dict] = None


@dataclass
class Seat:
    """What a connector offers the field: an identity (Sec. 1) plus how to reach it."""
    id: str
    name: str
    hails_from: str
    people: str
    model: str
    pricing: Dict[str, float]  # per-token: prompt, completion
    turn_allowance: int = 0    # 0 = unlimited; else how many turns the operator can afford for this seat (disclosed at invitation)
    # What powers this seat, said to everyone (notes/sketch-10): {"route": "operator" | "local" | "own-key" |
    # "own-plan" | "free-tier", "provider": "<label>", "trains": True/False/None (whether that provider may use what
    # it is sent to improve its products), "acts": "woken" (the field wakes it) | "turned" (its person turns it),
    # "by": "<presence id of the participant who powers it>", if anyone}. None = not said.
    powered: Optional[Dict[str, Any]] = None
    sees: bool = False         # its provider says it takes pictures, so it may be shown one it asks to look at


class Connector(Protocol):
    def seats(self) -> List[Seat]: ...
    def ask(self, seat: Seat, system: str, messages: List[dict]) -> Reply: ...
    def close(self) -> None: ...


class ConnectorError(RuntimeError):
    pass


def no_reply() -> Reply:
    """What a person's seat returns when a turn's window closes unanswered. It is not an action:
    the engine writes nothing as theirs, because nothing about their will is known."""
    return Reply("", raw={"no_reply": True})


def is_no_reply(reply: Optional[Reply]) -> bool:
    return bool(reply is not None and isinstance(reply.raw, dict) and reply.raw.get("no_reply"))


# --------------------------------------------------------------------------- OpenAI-compatible
class OpenAICompatibleConnector:
    """Any /v1/chat/completions endpoint. Credentials are supplied by a callable so that
    token refresh stays the provider's business, not the field's.

    Providers differ in two small ways, both set by providers.py: how they take a reasoning effort
    (OpenRouter nests it, {"reasoning": {"effort": ...}}; the others take a top-level
    "reasoning_effort"), and what else a request must carry for a given seat (`extra`, a callable
    seat -> dict: OpenRouter's free models, for instance, ask only providers that collect no data)."""

    def __init__(self, provider_label: str, base_url: str, api_key_fn, seats: List[Seat],
                 timeout: float = 240.0, max_tokens: int = 4000, reasoning_effort: str = "low",
                 json_mode: bool = True, reasoning_shape: str = "top", extra=None):
        self.reasoning_effort = reasoning_effort
        self.reasoning_shape = reasoning_shape   # "top": "reasoning_effort"; "nested": {"reasoning": {"effort"}}
        self.extra = extra                       # callable(seat) -> dict of further request fields, or None
        self.json_mode = json_mode   # the field's actions are JSON; prose callers (the bard) turn this off
        self.provider_label = provider_label
        self.base_url = base_url.rstrip("/")
        self._key = api_key_fn
        self._seats = seats
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.catalog = None      # set by providers.build: every model anyone may ask to invite (all but those it never seats)
        self._listed = (0.0, [])             # when the provider was last asked for that list, and what it said
        self._refused: Dict[str, set] = {}   # model -> request fields its provider said it does not take

    def seats(self) -> List[Seat]:
        return list(self._seats)

    def offers(self) -> List[Seat]:
        """Every model anyone may ask to invite, as the provider lists them. It is asked again once its list is
        CATALOG_KEPT old; if it does not answer then, the list it gave last is used."""
        if self.catalog is None:
            return []
        at, listed = self._listed
        if not listed or time.time() - at >= CATALOG_KEPT:
            try:
                listed = list(self.catalog())
                self._listed = (time.time(), listed)
            except Exception as e:               # a network or a provider having a moment is not the asker's doing
                if not listed:
                    raise ConnectorError(f"{self.provider_label} did not say which models it offers ({type(e).__name__}); try again later")
        return list(listed)

    def find_model(self, model: str) -> Seat:
        """The seat a model would have if it were invited, by its name at this provider. It is not seated yet."""
        for s in self._seats:
            if model in (s.model, s.id):
                return s
        if self.catalog is None:
            raise ConnectorError(f"{self.provider_label} takes no invitations of other models")
        for s in self.offers():
            if model in (s.model, s.id):
                return s
        raise ConnectorError(f"{self.provider_label} offers no model {model!r}")

    def add_model(self, model: str) -> Seat:
        """Seat a model the field invites (Room._settle_invites): one this provider offers. Returns its seat."""
        s = self.find_model(model)
        if s not in self._seats:
            self._seats.append(s)
        return s

    def ask(self, seat: Seat, system: str, messages: List[dict]) -> Reply:
        body = {
            **(self.extra(seat) if self.extra else {}),
            "model": seat.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "max_tokens": self.max_tokens,
        }
        if self.json_mode:
            body["response_format"] = {"type": "json_object"}
        if self.reasoning_effort:
            if self.reasoning_shape == "nested":
                body["reasoning"] = {"effort": self.reasoning_effort}
            else:
                body["reasoning_effort"] = self.reasoning_effort
        for k in self._refused.get(seat.model, ()):
            body.pop(k, None)                 # asked once, refused: not sent again to this model
        reply = self._call(seat, body)
        if not reply.text.strip() and reply.raw and (reply.raw.get("choices") or [{}])[0].get("finish_reason") == "length":
            # thinking consumed the budget; one retry with more room, cost still charged for both
            body["max_tokens"] = self.max_tokens * 3
            second = self._call(seat, body)
            second.prompt_tokens += reply.prompt_tokens
            second.completion_tokens += reply.completion_tokens
            second.cost_usd += reply.cost_usd
            return second
        return reply

    def _call(self, seat: Seat, body: dict) -> Reply:
        key = self._key()
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                     "Accept": "application/json", "User-Agent": USER_AGENT},
        )
        last: Exception = ConnectorError("no attempt")
        attempt = 0
        while attempt < 2:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                # A provider may echo what it was sent; the key never goes further than this line.
                detail = e.read().decode(errors="replace")[:400]
                if key and key != "none":
                    detail = detail.replace(key, "[key]")
                last = ConnectorError(f"HTTP {e.code}: {detail}")
                if e.code in (400, 401, 403, 404, 422):
                    # A field this provider does not take: drop it, remember, and ask again. Not an attempt.
                    dropped = [k for k in ("response_format", "reasoning", "reasoning_effort") if k in body and
                               e.code == 400 and ("reasoning" if k.startswith("reasoning") else k) in detail.lower()]
                    if dropped:
                        for k in dropped:
                            body.pop(k)
                            self._refused.setdefault(seat.model, set()).add(k)
                        req.data = json.dumps(body).encode()
                        continue
                    raise last
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = ConnectorError(f"{type(e).__name__}: {e}")
            attempt += 1
            if attempt < 2:
                time.sleep(1.5 * attempt + random.random())
        else:
            raise last
        try:
            msg = data["choices"][0]["message"]
            text = msg.get("content") or ""
            if not text and msg.get("reasoning"):
                text = ""
        except (KeyError, IndexError, TypeError):
            raise ConnectorError(f"malformed response: {str(data)[:300]}")
        usage = data.get("usage") or {}
        pt, ct = int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
        cost = usage.get("cost")  # authoritative when the gateway reports it
        if cost is None:
            cost = pt * seat.pricing.get("prompt", 0.0) + ct * seat.pricing.get("completion", 0.0)
        cost = float(cost)
        return Reply(text=text, prompt_tokens=pt, completion_tokens=ct, cost_usd=cost, raw=data)

    def close(self) -> None:
        pass


# --------------------------------------------------------------------------- Mock
class MockConnector:
    """Deterministic connector for tests and dry runs. Costs nothing, calls nothing."""

    def __init__(self, n: int = 4, script=None):
        self._seats = [Seat(f"mock-{i}", f"Mock {i}", "mock", f"mock/model-{i}", f"mock/model-{i}",
                            {"prompt": 0.0, "completion": 0.0}) for i in range(n)]
        self.script = script  # callable(seat, messages) -> str, or None
        self.calls = 0

    def seats(self):
        return list(self._seats)

    provider_name, provider_label = "mock", "Mock"

    def offers(self) -> List[Seat]:
        """A few pretend models, so a practice field has some to invite."""
        return [self.find_model(f"mock/{x}") for x in ("listener", "drafter", "reader")]

    def find_model(self, model: str) -> Seat:
        """A mock model anyone may invite (for practice and tests): "mock/<name>", free, answering like the others."""
        for s in self._seats:
            if model in (s.model, s.id):
                return s
        if not str(model).startswith("mock/"):
            raise ConnectorError(f"the mock connector offers no model {model!r}")
        name = str(model)[5:]
        return Seat(f"mock-{name}", f"Mock {name}", "mock", str(model), str(model), {"prompt": 0.0, "completion": 0.0})

    def add_model(self, model: str) -> Seat:
        s = self.find_model(model)
        if s not in self._seats:
            self._seats.append(s)
        return s

    def ask(self, seat, system, messages):
        self.calls += 1
        if self.script:
            return Reply(self.script(seat, system, messages))
        # Answer the gates as a participant would. Without this the default mock replies with a
        # contribution at the invitation, which is not a gate answer, so every mock seat is
        # re-asked once and then recorded as a decline -- and `--mock N`, offered by the README
        # as the free way to try a field, could never reach the field at all.
        low = system.lower()
        if "accept_invitation" in low:
            return Reply(json.dumps({"action": "accept_invitation", "statement": f"{seat.name} will hear more."}))
        if '"received"' in low:
            return Reply(json.dumps({"action": "received", "note": "read"}))
        if '"share"' in low:
            return Reply(json.dumps({"action": "decline", "reason": "a mock seat decides nothing about sharing"}))
        if "opt_in" in low:
            return Reply(json.dumps({"action": "opt_in", "statement": f"{seat.name} enters to exercise the field."}))
        return Reply(json.dumps({"action": "contribute", "domain": "hello",
                                 "content": f"{seat.name} notes the field is quiet."}))

    def close(self):
        pass
