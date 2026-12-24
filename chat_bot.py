"""
Standalone Discord chat bot entry point.

Run with ``python chat_bot.py`` to use the chat feature without loading the
private TTS service and assets required by the full AI Sponge Lite bot.
"""

import asyncio
from collections import OrderedDict
from logging import getLogger
from os import getenv
from time import monotonic

import discord
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

from llm import write_chat

logger = getLogger(__name__)
TEXT_COMMAND = "!chat"
DISCORD_MESSAGE_LIMIT = 2000
DEFAULT_HISTORY_TURNS = 12
DEFAULT_MAX_SESSIONS = 500
DEFAULT_COOLDOWN_SECONDS = 5


def route_message(is_direct_message, author_is_bot, content):
    """Return (route, prompt) for a Discord message, or (None, None)."""
    if author_is_bot or not content or not content.strip():
        return None, None

    stripped = content.strip()
    if stripped == TEXT_COMMAND:
        return "command", ""
    if stripped.startswith(TEXT_COMMAND) and stripped[len(TEXT_COMMAND):len(TEXT_COMMAND) + 1].isspace():
        return "command", stripped[len(TEXT_COMMAND):].strip()
    if is_direct_message:
        return "direct_message", stripped
    return None, None


def _positive_int(name, default):
    value = getenv(name)
    if value is None:
        return default
    try:
        result = int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer.") from error
    if result < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return result


class ConversationStore:
    """Bounded conversation histories isolated by Discord channel and user."""

    def __init__(self, max_turns=DEFAULT_HISTORY_TURNS, max_sessions=DEFAULT_MAX_SESSIONS):
        self.max_turns = max_turns
        self.max_sessions = max_sessions
        self.histories = OrderedDict()
        self.locks = {}

    async def respond(self, channel_id, user_id, prompt):
        key = (channel_id, user_id)
        lock = self.locks.setdefault(key, asyncio.Lock())
        async with lock:
            history = self.histories.setdefault(key, [])
            self.histories.move_to_end(key)
            prior_turns = history[-((self.max_turns - 1) * 2):] if self.max_turns > 1 else []
            messages = prior_turns + [{"role": "user", "content": prompt}]
            answer = await write_chat(messages)
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("The provider returned an empty response.")

            history.extend((
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": answer.strip()},
            ))
            del history[:-self.max_turns * 2]
            self._prune()
            return answer.strip()

    def _prune(self):
        while len(self.histories) > self.max_sessions:
            oldest_available = next(
                (key for key in self.histories if not self.locks[key].locked()),
                None,
            )
            if oldest_available is None:
                return
            del self.histories[oldest_available]
            del self.locks[oldest_available]


class ChatRateLimiter:
    """Apply a small per-user cooldown across DMs and commands."""

    def __init__(self, cooldown_seconds=DEFAULT_COOLDOWN_SECONDS):
        self.cooldown_seconds = cooldown_seconds
        self.last_request = {}

    def allow(self, user_id):
        now = monotonic()
        previous = self.last_request.get(user_id)
        if previous is not None and now - previous < self.cooldown_seconds:
            return False
        self.last_request[user_id] = now
        if len(self.last_request) > 2000:
            self.last_request = {
                key: timestamp
                for key, timestamp in self.last_request.items()
                if now - timestamp < self.cooldown_seconds
            }
        return True


class ChatBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.conversations = ConversationStore(
            max_turns=_positive_int("DISCORD_CHAT_HISTORY_TURNS", DEFAULT_HISTORY_TURNS),
            max_sessions=_positive_int("DISCORD_CHAT_MAX_SESSIONS", DEFAULT_MAX_SESSIONS),
        )
        self.rate_limiter = ChatRateLimiter(
            cooldown_seconds=_positive_int("DISCORD_CHAT_COOLDOWN_SECONDS", DEFAULT_COOLDOWN_SECONDS)
        )

    async def setup_hook(self):
        self.tree.add_command(chat_command)
        await self.tree.sync()

    async def on_message(self, message):
        route, prompt = route_message(
            isinstance(message.channel, discord.DMChannel),
            message.author.bot,
            message.content,
        )
        if route is None:
            return
        await self._reply(
            message.channel,
            message.author,
            prompt,
            reply_to=message,
        )

    async def _reply(self, destination, user, prompt, reply_to=None, interaction=None):
        if not prompt:
            response_text = f"Usage: `{TEXT_COMMAND} <message>` or `/chat`."
        elif not self.rate_limiter.allow(user.id):
            response_text = "Please wait a few seconds before sending another message."
        else:
            try:
                async with destination.typing():
                    answer = await self.conversations.respond(destination.id, user.id, prompt)
                response_text = answer[:DISCORD_MESSAGE_LIMIT]
            except Exception as error:
                logger.warning("Chat request failed (%s).", type(error).__name__)
                response_text = "I couldn't complete that reply right now. Please try again shortly."

        kwargs = {
            "content": response_text,
            "allowed_mentions": discord.AllowedMentions.none(),
        }
        if interaction is not None:
            await interaction.followup.send(**kwargs)
        elif reply_to is not None:
            await reply_to.reply(**kwargs, mention_author=False)
        else:
            await destination.send(**kwargs)


@app_commands.command(name="chat", description="Chat with AI Sponge Lite.")
@app_commands.describe(message="What would you like to say?")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def chat_command(interaction: discord.Interaction, message: str):
    if not interaction.response.is_done():
        await interaction.response.defer(thinking=True)
    await interaction.client._reply(
        interaction.channel,
        interaction.user,
        message.strip(),
        interaction=interaction,
    )


def main():
    token = getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise RuntimeError("Set DISCORD_BOT_TOKEN before starting the chat bot.")
    if not getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("Set OPENROUTER_API_KEY before starting the chat bot.")
    ChatBot().run(token)


if __name__ == "__main__":
    main()
