<img src="image/profile/avatar.gif" alt="Logo" title="Logo" align="right" width="72" height="72" />

# AI Sponge Lite

## About

AI Sponge Lite is a Discord bot that generates parody, audio-only SpongeBob episodes, TTS, and chats inspired by
[AI Sponge Rehydrated](https://aisponge.net/).

*The episode and TTS features use the private, closed-source text-to-speech server used by AI Sponge Rehydrated. The
standalone chat bot described below can be run without that service.*

### Characters

SpongeBob, Patrick, Squidward, Sandy, Mr. Krabs, Plankton, Gary, Mrs. Puff, Larry, Squilliam, Karen, Narrator,
Bubble Buddy, Bubble Bass, Perch Perkins, Pearl, DoodleBob, Mr. Fish, Flying Dutchman, King Neptune, Man Ray, and Dirty 
Bubble.

## Usage

There are three types of commands available: standard, news, and og. Each type has the following three commands:

- `/<type> episode`: Generate an audio-only episode. This will create a full episode with multiple characters, sound
  effects, and background music.
- `/<type> tts`: Make a character speak text. You can also apply various audio effects to the generated speech based on
  the effects available in episodes.
- `/<type> chat`: Chat with a character. History is not remembered, so each message is independent. Your display name is
  inserted into the prompt so the character can address you.

Each command has some required and some optional options, which vary depending on the command type.

## Standalone Discord chat bot

The chat-only entry point uses the existing OpenRouter integration and does not load the private TTS service, Patreon
integration, or the full bot's guild-specific configuration. It supports DMs, `/chat`, and the `!chat <message>` text
command. Conversation history is kept in memory per Discord user and channel, with a bounded history and per-user
cooldown; restarting the process clears that history.

1. Create a Discord application and bot, invite it with the `bot` and `applications.commands` scopes, and enable the
   **Message Content Intent** in the Discord Developer Portal for `!chat` and DM replies.
2. Install Python 3.10+ and the project dependencies with `pip install -r requirements.txt`.
3. Set the following variables in your environment (or in a local `.env` file):

   ```dotenv
   DISCORD_BOT_TOKEN=your-discord-bot-token
   OPENROUTER_API_KEY=your-openrouter-api-key
   OPENROUTER_MODEL=google/gemini-2.5-flash-lite
   ```

   `OPENROUTER_MODEL` is optional and defaults to `google/gemini-2.5-flash-lite`. Optional tuning variables are
   `DISCORD_CHAT_COOLDOWN_SECONDS` (default `5`), `DISCORD_CHAT_HISTORY_TURNS` (default `12`), and
   `DISCORD_CHAT_MAX_SESSIONS` (default `500`).
4. Start the chat-only bot with `python chat_bot.py`. Slash commands are synced on startup. If using the repository
   Docker image, build it as usual and override its default full-bot command with
   `docker run --env-file .env --restart unless-stopped <image-name> python chat_bot.py`.

Keep tokens out of source control and logs. The bot does not send provider errors or credentials to Discord.

## Demonstration

![Episode](image/demonstration/episode.png)
![TTS](image/demonstration/tts.png)
![Chat](image/demonstration/chat.png)

## Wall of Fame

The following Patreon supporters are subscribed to the "Wall of Fame" tier, pledging the highest tier of support to
this project:

- Explode
- lulu ♡
- ImpendingSunlit BellRelocated
- JonyGX
- Lastorder

Thank you to all my supporters for helping to keep this project alive, and thank you especially to everyone listed
above for your generous support!