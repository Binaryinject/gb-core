"""Auto-prefill policy for bound Gemini Bridge conversations.

Implements the two recommended behaviors:
1. Only prefill conversations that have already been bound to Bridge (leaving
   unbound everyday chats untouched).
2. Prefill only the compact `@Gemini Bridge ` tag when the input box is empty,
   never overwriting user text and never fighting the user if they clear it
   before sending.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

DEFAULT_PREFILL_TEXT = "@Gemini Bridge "


@dataclass(frozen=True)
class PrefillDecision:
    """Decision returned by `AutoPrefillPolicy.observe()`."""

    should_prefill: bool
    text: str = ""
    reason: str = ""


class AutoPrefillPolicy:
    """Thread-safe state machine deciding when to auto-prefill `@Gemini Bridge `."""

    def __init__(
        self,
        *,
        enabled: bool = True,
        prefill_text: str = DEFAULT_PREFILL_TEXT,
    ) -> None:
        self._lock = threading.Lock()
        self._enabled = bool(enabled)
        self._prefill_text = prefill_text
        self._bound_sessions: dict[str, str | None] = {}
        self._suppressed: set[str] = set()
        self._prefilled_this_turn: set[str] = set()
        self._last_text: dict[str, str] = {}

    @property
    def enabled(self) -> bool:
        with self._lock:
            return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._enabled = bool(enabled)

    @property
    def prefill_text(self) -> str:
        with self._lock:
            return self._prefill_text

    def bind_chat(self, chat_id: str, session_id: str | None = None) -> None:
        """Mark `chat_id` as bound to Gemini Bridge (and clear suppression)."""
        cid = (chat_id or "").strip()
        if not cid:
            return
        with self._lock:
            self._bound_sessions[cid] = session_id
            self._suppressed.discard(cid)
            self._prefilled_this_turn.discard(cid)

    def unbind_chat(self, chat_id: str) -> None:
        """Remove binding and transient state for `chat_id`."""
        cid = (chat_id or "").strip()
        if not cid:
            return
        with self._lock:
            self._bound_sessions.pop(cid, None)
            self._suppressed.discard(cid)
            self._prefilled_this_turn.discard(cid)
            self._last_text.pop(cid, None)

    def is_bound(self, chat_id: str) -> bool:
        cid = (chat_id or "").strip()
        with self._lock:
            return cid in self._bound_sessions

    def mark_sent(self, chat_id: str) -> None:
        """Record that the user sent a message, re-arming auto-prefill for the next turn."""
        cid = (chat_id or "").strip()
        if not cid:
            return
        with self._lock:
            self._suppressed.discard(cid)
            self._prefilled_this_turn.discard(cid)
            self._last_text[cid] = ""

    def clear_suppression(self, chat_id: str) -> None:
        """Manually allow auto-prefill again for the current turn."""
        cid = (chat_id or "").strip()
        if not cid:
            return
        with self._lock:
            self._suppressed.discard(cid)

    def observe(self, chat_id: str, input_text: str) -> PrefillDecision:
        """Observe the current input box text for `chat_id` and decide whether to prefill."""
        cid = (chat_id or "").strip()
        text = input_text or ""
        stripped = text.strip()

        with self._lock:
            if not self._enabled:
                if cid:
                    self._last_text[cid] = text
                return PrefillDecision(False, reason="disabled")

            if not cid or cid not in self._bound_sessions:
                if cid:
                    self._last_text[cid] = text
                return PrefillDecision(False, reason="unbound")

            prev = self._last_text.get(cid, "")
            self._last_text[cid] = text

            if stripped:
                # Never overwrite text the user is typing or has already pasted.
                if stripped.startswith(self._prefill_text.strip()):
                    self._prefilled_this_turn.add(cid)
                return PrefillDecision(False, reason="non_empty")

            # Input is now empty.
            if prev.strip() and cid in self._prefilled_this_turn:
                # User manually deleted/cleared the prefilled tag without mark_sent().
                self._suppressed.add(cid)
                self._prefilled_this_turn.discard(cid)
                return PrefillDecision(False, reason="user_cleared")

            if cid in self._suppressed:
                return PrefillDecision(False, reason="suppressed")

            self._prefilled_this_turn.add(cid)
            self._last_text[cid] = self._prefill_text
            return PrefillDecision(True, text=self._prefill_text, reason="prefill")

    def snapshot(self) -> dict[str, object]:
        """Return a serializable diagnostic snapshot of policy state."""
        with self._lock:
            return {
                "enabled": self._enabled,
                "prefill_text": self._prefill_text,
                "bound_count": len(self._bound_sessions),
                "suppressed_count": len(self._suppressed),
            }


def format_initial_binding(session_id: str | None = None, *, tag: str = DEFAULT_PREFILL_TEXT) -> str:
    """Format the first-turn activation text (optionally including the session ID)."""
    clean_tag = tag.strip()
    sid = (session_id or "").strip()
    if sid:
        return f"{clean_tag} \n\n会话编号：{sid}"
    return f"{clean_tag} "
