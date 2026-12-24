import unittest
from unittest.mock import patch

from chat_bot import ChatRateLimiter, ConversationStore, chat_command, route_message


class MessageRoutingTests(unittest.TestCase):
    def test_text_command_routes_and_strips_prompt(self):
        self.assertEqual(route_message(False, False, "!chat  hello there "), ("command", "hello there"))

    def test_command_prefix_must_be_a_whole_token(self):
        self.assertEqual(route_message(False, False, "!chatter hello"), (None, None))

    def test_direct_message_routes_but_guild_message_does_not(self):
        self.assertEqual(route_message(True, False, "hello"), ("direct_message", "hello"))
        self.assertEqual(route_message(False, False, "hello"), (None, None))

    def test_ignores_bot_and_empty_messages(self):
        self.assertEqual(route_message(True, True, "hello"), (None, None))
        self.assertEqual(route_message(True, False, "  "), (None, None))

    def test_slash_command_is_named_chat(self):
        self.assertEqual(chat_command.name, "chat")


class ConversationTests(unittest.IsolatedAsyncioTestCase):
    async def test_recent_turns_are_sent_to_the_provider(self):
        store = ConversationStore(max_turns=2)

        async def answer(messages):
            return f"reply-{len(messages)}"

        with patch("chat_bot.write_chat", side_effect=answer) as provider:
            await store.respond(10, 20, "first")
            await store.respond(10, 20, "second")
            await store.respond(10, 20, "third")

        self.assertEqual(provider.call_args_list[1].args[0], [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "reply-1"},
            {"role": "user", "content": "second"},
        ])
        self.assertEqual(provider.call_args_list[2].args[0], [
            {"role": "user", "content": "second"},
            {"role": "assistant", "content": "reply-3"},
            {"role": "user", "content": "third"},
        ])

    async def test_history_is_isolated_by_channel_and_user_and_trimmed(self):
        store = ConversationStore(max_turns=1)

        async def answer(messages):
            return f"reply-{len(messages)}"

        with patch("chat_bot.write_chat", side_effect=answer) as provider:
            await store.respond(10, 20, "first")
            await store.respond(10, 20, "second")
            await store.respond(11, 20, "separate channel")
            await store.respond(10, 21, "separate user")

        self.assertEqual(provider.call_args_list[1].args[0], [
            {"role": "user", "content": "second"},
        ])
        self.assertEqual(provider.call_args_list[2].args[0], [
            {"role": "user", "content": "separate channel"},
        ])
        self.assertEqual(provider.call_args_list[3].args[0], [
            {"role": "user", "content": "separate user"},
        ])

    async def test_failed_provider_request_does_not_commit_user_turn(self):
        store = ConversationStore()
        with patch("chat_bot.write_chat", side_effect=RuntimeError("provider error")):
            with self.assertRaises(RuntimeError):
                await store.respond(1, 2, "not retained")
        self.assertEqual(store.histories[(1, 2)], [])

    async def test_session_count_is_bounded(self):
        store = ConversationStore(max_sessions=1)
        with patch("chat_bot.write_chat", return_value="reply"):
            await store.respond(1, 1, "first")
            await store.respond(2, 2, "second")
        self.assertEqual(list(store.histories), [(2, 2)])


class RateLimiterTests(unittest.TestCase):
    def test_limits_users_independently(self):
        limiter = ChatRateLimiter(cooldown_seconds=30)
        with patch("chat_bot.monotonic", side_effect=[100, 101, 101]):
            self.assertTrue(limiter.allow(1))
            self.assertFalse(limiter.allow(1))
            self.assertTrue(limiter.allow(2))


if __name__ == "__main__":
    unittest.main()
