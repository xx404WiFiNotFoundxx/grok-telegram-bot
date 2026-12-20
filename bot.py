"""Telegram bot backed by the xAI Grok API.

Commands:
  /start  - greeting + short help
  /reset  - clear this chat's conversation memory
  /model  - show the active model
Any other message is sent to Grok with this chat's stored history.
"""

from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from grok_client import DEFAULT_MODEL, MAX_TURNS, GrokError, build_client, complete
from memory import ConversationStore

load_dotenv()

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("grokbot")

TELEGRAM_MAX_LEN = 4096
store = ConversationStore()


def _split_message(text: str, limit: int = TELEGRAM_MAX_LEN) -> list[str]:
    """Split a long reply on line boundaries so nothing gets truncated."""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > limit:
            parts.append(current)
            current = ""
            # A single line longer than the limit: hard-split it.
            while len(line) > limit:
                parts.append(line[:limit])
                line = line[limit:]
        current += line
    if current:
        parts.append(current)
    return parts


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! Ich bin ein Telegram-Bot auf Basis der xAI-Grok-API.\n\n"
        "Schreib mir einfach eine Nachricht - ich merke mir den Verlauf dieses "
        f"Chats (max. {MAX_TURNS} Turns).\n\n"
        "/reset - Verlauf loeschen\n"
        "/model - aktives Modell anzeigen"
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    store.reset(update.effective_chat.id)
    await update.message.reply_text("Verlauf geloescht. Wir starten neu.")


async def model_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f"Aktives Modell: {DEFAULT_MODEL}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat_id = update.effective_chat.id
    text = (message.text or "").strip()
    if not text:
        return

    store.add_user(chat_id, text)
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

    try:
        reply = await context.application.bot_data["complete"](store.history(chat_id))
    except GrokError as exc:
        store.reset(chat_id)
        await message.reply_text(f"Fehler: {exc}")
        return

    store.add_assistant(chat_id, reply)
    for part in _split_message(reply):
        await message.reply_text(part)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.exception("Unbehandelter Fehler", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        await update.effective_message.reply_text(
            "Da ist etwas schiefgelaufen. Versuch es noch einmal."
        )


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN fehlt. Kopiere .env.example nach .env und trage "
            "Token sowie XAI_API_KEY ein."
        )

    client = build_client()

    async def _complete(history: list[dict[str, str]]) -> str:
        return await complete(client, history)

    app = Application.builder().token(token).build()
    app.bot_data["complete"] = _complete

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("model", model_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(on_error)

    log.info("Bot startet - Modell %s", DEFAULT_MODEL)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
