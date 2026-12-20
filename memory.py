"""Per-user conversation memory with a bounded window."""

from __future__ import annotations

from collections import defaultdict, deque

MAX_TURNS = 20  # one turn == one user message + the assistant reply


class ConversationStore:
    """Keeps the last N user/assistant pairs per chat id, in RAM."""

    def __init__(self, max_turns: int = MAX_TURNS) -> None:
        self._max_messages = max_turns * 2
        self._chats: dict[int, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=self._max_messages)
        )

    def history(self, chat_id: int) -> list[dict[str, str]]:
        """Return a plain list the API accepts, oldest message first."""
        return list(self._chats[chat_id])

    def add_user(self, chat_id: int, text: str) -> None:
        self._chats[chat_id].append({"role": "user", "content": text})

    def add_assistant(self, chat_id: int, text: str) -> None:
        if text:
            self._chats[chat_id].append({"role": "assistant", "content": text})

    def reset(self, chat_id: int) -> None:
        self._chats.pop(chat_id, None)

    def turn_count(self, chat_id: int) -> int:
        return len(self._chats[chat_id]) // 2
