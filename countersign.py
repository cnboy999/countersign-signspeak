"""CounterSign — service-counter two-way sign/speech bridge (prototype skeleton).

Deaf customer signs -> Sign-Speak IRIS 5 translation -> large-text order card
-> confirm/correct loop -> queue number with visual alerts.
Hearing staff taps canned replies, shown to the customer as large text.

No API key required to run: MockTranslator returns canned phrases so the
full counter workflow can be demoed offline. Set SIGN_SPEAK_API_KEY to use
the real /v1/sign/translations endpoint (see SignSpeakTranslator).
Privacy: only the customer's own / synthetic clips are sent, with consent.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from enum import Enum


class OrderState(Enum):
    DRAFT = "draft"          # translation shown, awaiting customer confirm
    CONFIRMED = "confirmed"  # customer confirmed, in queue
    READY = "ready"          # staff marked ready, visual alert fires
    DONE = "done"


@dataclass
class OrderCard:
    number: int
    text: str
    confidence: float
    state: OrderState = OrderState.DRAFT
    corrections: list[str] = field(default_factory=list)

    def confirm(self) -> None:
        if self.state is not OrderState.DRAFT:
            raise ValueError(f"cannot confirm from {self.state.value}")
        self.state = OrderState.CONFIRMED

    def correct(self, new_text: str) -> None:
        if self.state is not OrderState.DRAFT:
            raise ValueError(f"cannot correct from {self.state.value}")
        if not new_text.strip():
            raise ValueError("correction must not be empty")
        self.corrections.append(self.text)
        self.text = new_text.strip()

    def mark_ready(self) -> None:
        if self.state is not OrderState.CONFIRMED:
            raise ValueError(f"cannot mark ready from {self.state.value}")
        self.state = OrderState.READY

    def complete(self) -> None:
        if self.state is not OrderState.READY:
            raise ValueError(f"cannot complete from {self.state.value}")
        self.state = OrderState.DONE

    def to_dict(self) -> dict:
        return {
            "number": self.number, "text": self.text,
            "confidence": self.confidence, "state": self.state.value,
            "corrections": self.corrections,
            "alert": self.state is OrderState.READY,
        }


# Staff one-tap replies, shown to the customer as large text + pictogram tag.
STAFF_REPLIES = [
    {"id": "total", "pictogram": "🧾", "text": "Your total is shown on the screen."},
    {"id": "wait", "pictogram": "⏳", "text": "Please wait, we are preparing your order."},
    {"id": "ready", "pictogram": "✅", "text": "Your order is ready at the counter."},
    {"id": "repeat", "pictogram": "🔁", "text": "Sorry, could you sign that once more?"},
    {"id": "thanks", "pictogram": "🙏", "text": "Thank you!"},
]


class MockTranslator:
    """Offline stand-in: cycles canned counter phrases (synthetic demo data)."""
    PHRASES = [
        ("One coffee, no sugar, please.", 0.94),
        ("Can I have the receipt?", 0.91),
        ("I am picking up order number twelve.", 0.88),
    ]

    def __init__(self) -> None:
        self._i = 0

    def translate_clip(self, clip: bytes) -> tuple[str, float]:
        text, conf = self.PHRASES[self._i % len(self.PHRASES)]
        self._i += 1
        return text, conf


class SignSpeakTranslator:
    """Real IRIS 5 client. Endpoint/shape from public docs (2026-12-21):
    POST https://api.sign-speak.com/v1/sign/translations
    Authorization: Bearer $SIGN_SPEAK_API_KEY
    Response carries translation + confidence + per-phrase timestamps.
    Exact request encoding to confirm once portal access is activated.
    """

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("SIGN_SPEAK_API_KEY", "")
        if not self.api_key:
            raise ValueError("SIGN_SPEAK_API_KEY not set")

    def translate_clip(self, clip: bytes) -> tuple[str, float]:
        req = urllib.request.Request(
            "https://api.sign-speak.com/v1/sign/translations",
            data=clip, method="POST",
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "video/mp4"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return payload["translation"], float(payload.get("confidence", 0.0))


def make_translator():
    return SignSpeakTranslator() if os.environ.get("SIGN_SPEAK_API_KEY") else MockTranslator()


class Counter:
    """One service counter: queue of order cards + staff reply log."""

    def __init__(self, translator=None) -> None:
        self.translator = translator or make_translator()
        self.orders: dict[int, OrderCard] = {}
        self._next = 1
        self.staff_log: list[dict] = []

    def new_order_from_clip(self, clip: bytes) -> OrderCard:
        text, conf = self.translator.translate_clip(clip)
        card = OrderCard(number=self._next, text=text, confidence=conf)
        self.orders[card.number] = card
        self._next += 1
        return card

    def staff_reply(self, reply_id: str) -> dict:
        for reply in STAFF_REPLIES:
            if reply["id"] == reply_id:
                self.staff_log.append(reply)
                return reply
        raise ValueError(f"unknown staff reply: {reply_id}")

    def board(self) -> dict:
        """What the customer-facing screen shows: big cards + ready alerts."""
        return {
            "orders": [c.to_dict() for c in self.orders.values()
                       if c.state is not OrderState.DONE],
            "staff_replies": STAFF_REPLIES,
            "last_staff_message": self.staff_log[-1] if self.staff_log else None,
        }
