"""Telegramga ulanmasdan: uv run --with-requirements requirements.txt python -m unittest discover -s tests -v"""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from aiogram.client.session.base import BaseSession
from aiogram.types import (
    CallbackQuery, Chat, ChatMemberMember, ChatMemberUpdated, ChatShared,
    Message, MessageEntity, ReplyKeyboardMarkup, Update, User,
)


class TelegramSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.promotion_rights = True
        self.group = Chat(id=-1001234567890, type="supergroup", title="Sinov guruhi")

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):
        if False:
            yield b""

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        name = method.__class__.__name__
        if name == "GetMe":
            return User(id=123456789, is_bot=True, first_name="Test bot", username="test_bot")
        if name == "GetChat":
            return self.group
        if name == "GetChatMember":
            return SimpleNamespace(status="administrator", can_promote_members=self.promotion_rights)
        if name == "SendMessage":
            return Message(
                message_id=len(self.calls), date=datetime.now(timezone.utc),
                chat=Chat(id=method.chat_id, type="private" if method.chat_id > 0 else "supergroup"),
                text=method.text,
            )
        return True


class AdminAccessTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        module_path = Path(self.temp.name) / "main.py"
        shutil.copyfile(Path(__file__).resolve().parents[1] / "main.py", module_path)
        spec = importlib.util.spec_from_file_location("savdo_test_app", module_path)
        self.app = importlib.util.module_from_spec(spec)
        # Real .env/state are never loaded: copied module has its own directory.
        with patch.dict(os.environ, {
            "BOT_TOKEN": "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijk", "ADMINS": "1,2",
        }):
            spec.loader.exec_module(self.app)
        await self.app.bot.session.close()
        self.session = TelegramSession()
        self.app.bot.session = self.session
        self.update_id = 0

    async def asyncTearDown(self):
        await self.app.bot.session.close()
        self.temp.cleanup()

    def message(self, text=None, chat_id=1, user_id=1, shared=None):
        return Message(
            message_id=1, date=datetime.now(timezone.utc),
            chat=Chat(id=chat_id, type="private" if chat_id > 0 else "supergroup", title="Sinov" if chat_id < 0 else None),
            from_user=User(id=user_id, is_bot=False, first_name="Admin"),
            text=text, chat_shared=shared,
            entities=[MessageEntity(type="bot_command", offset=0, length=len(text.split()[0]))]
            if text and text.startswith("/") else None,
        )

    async def feed(self, **event):
        self.update_id += 1
        await self.app.dp.feed_update(self.app.bot, Update(update_id=self.update_id, **event))

    async def send(self, text=None, **kwargs):
        await self.feed(message=self.message(text, **kwargs))

    def replies(self):
        return [method for method in self.session.calls if method.__class__.__name__ == "SendMessage"]

    async def add_group(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        await self.send(str(self.session.group.id))

    async def test_start_uses_persistent_reply_keyboard_for_env_admin(self):
        await self.send("/start")
        keyboard = self.replies()[-1].reply_markup
        self.assertIsInstance(keyboard, ReplyKeyboardMarkup)
        self.assertTrue(keyboard.is_persistent)
        self.assertEqual(keyboard.keyboard[0][0].text, self.app.ADMIN_SETTINGS)

    async def test_non_admin_cannot_open_menu_or_add_group(self):
        await self.send(self.app.ADMIN_ADD_GROUP, user_id=77, chat_id=77)
        await self.send(str(self.session.group.id), user_id=77, chat_id=77)
        self.assertEqual(self.session.calls, [])
        self.assertEqual(self.app.allowed_groups, set())
        await self.send("/start", user_id=77, chat_id=77)
        self.assertIsNone(self.replies()[-1].reply_markup)

    async def test_unapproved_group_commands_and_messages_are_completely_silent(self):
        for command in ("/start", "/id", "/help", "/status", "/confirm", "/end", "/cancel", "salom"):
            await self.send(command, chat_id=self.session.group.id)
        self.assertEqual(self.session.calls, [])
        self.assertEqual(self.app.known_groups, {})
        self.assertEqual(self.app.known_users, {})

    async def test_unapproved_group_callbacks_are_silent(self):
        for data in ("savdo_start:1", "savdo_rate:1:5", "admin:home"):
            await self.feed(callback_query=CallbackQuery(
                id=data, from_user=self.message().from_user, chat_instance="test",
                message=self.message("old", chat_id=self.session.group.id), data=data,
            ))
        self.assertEqual(self.session.calls, [])

    async def test_membership_does_not_auto_authorize(self):
        user = User(id=123456789, first_name="Bot", is_bot=True)
        member = ChatMemberMember(user=user, status="member")
        await self.feed(my_chat_member=ChatMemberUpdated(
            chat=self.session.group, from_user=self.message().from_user,
            date=datetime.now(timezone.utc), old_chat_member=member, new_chat_member=member,
        ))
        self.assertEqual(self.app.allowed_groups, set())
        self.assertEqual(self.app.known_groups, {})
        self.assertEqual(self.session.calls, [])

    async def test_discovered_groups_are_not_implicitly_allowed(self):
        self.app.known_groups[str(self.session.group.id)] = {"title": "Eski guruh"}
        await self.send(self.app.ADMIN_GROUPS)
        labels = [button.text for row in self.replies()[-1].reply_markup.keyboard for button in row]
        self.assertEqual(labels, [self.app.ADMIN_ADD_GROUP, self.app.ADMIN_BACK])
        await self.send("/id", chat_id=self.session.group.id)
        self.assertEqual(len(self.replies()), 1)

    async def test_manual_add_persists_and_enables_group_commands(self):
        await self.add_group()
        group_id = self.session.group.id
        self.assertIn(group_id, self.app.allowed_groups)
        state = json.loads(self.app.state_path.read_text(encoding="utf-8"))
        self.assertEqual(state["allowed_groups"], [group_id])
        labels = [button.text for row in self.replies()[-1].reply_markup.keyboard for button in row]
        self.assertEqual(labels[-2:], [self.app.ADMIN_ADD_GROUP, self.app.ADMIN_BACK])
        await self.send("/id", chat_id=group_id)
        self.assertIn("Telegram ID", self.replies()[-1].text)
        self.app.allowed_groups.clear()
        self.app.load_state()
        self.assertIn(group_id, self.app.allowed_groups)

    async def test_chat_picker_adds_group(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        picker = self.replies()[-1].reply_markup.keyboard[0][0].request_chat
        self.assertEqual(picker.request_id, self.app.GROUP_REQUEST_ID)
        self.assertTrue(picker.bot_is_member)
        await self.send(shared=ChatShared(request_id=picker.request_id, chat_id=self.session.group.id))
        self.assertIn(self.session.group.id, self.app.allowed_groups)

    async def test_bottom_menu_navigation_and_block_controls(self):
        await self.send("/start")
        await self.send(self.app.ADMIN_SETTINGS)
        self.assertEqual(self.replies()[-1].reply_markup.keyboard[0][0].text, self.app.ADMIN_GROUPS)
        await self.add_group()
        await self.send(self.app.group_button_text(self.session.group.id))
        await self.send("🚫 Yangi savdoni bloklash")
        self.assertIn(self.session.group.id, self.app.blocked_groups)
        await self.send("🚫 Yangi savdoni bloklash")
        self.assertIn(self.session.group.id, self.app.blocked_groups)
        await self.send("✅ Blokdan ochish")
        self.assertNotIn(self.session.group.id, self.app.blocked_groups)
        await self.send(self.app.ADMIN_BACK)
        self.assertNotIn(1, self.app.admin_selected_group)
        self.assertEqual(self.replies()[-1].reply_markup.keyboard[-2][0].text, self.app.ADMIN_ADD_GROUP)

    async def test_failed_save_does_not_grant_permission(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        with patch.object(self.app, "save_state", return_value=False):
            await self.send(str(self.session.group.id))
        self.assertNotIn(self.session.group.id, self.app.allowed_groups)
        self.assertNotIn(str(self.session.group.id), self.app.known_groups)

    async def test_failed_revoke_save_keeps_previous_permission(self):
        await self.add_group()
        await self.send(self.app.group_button_text(self.session.group.id))
        with patch.object(self.app, "save_state", return_value=False):
            await self.send(self.app.ADMIN_LEAVE_GROUP)
        self.assertIn(self.session.group.id, self.app.allowed_groups)
        self.assertFalse(any(m.__class__.__name__ == "LeaveChat" for m in self.session.calls))

    async def test_username_and_public_link_are_accepted(self):
        for value in ("@example_group", "https://t.me/example_group"):
            await self.send(self.app.ADMIN_ADD_GROUP)
            await self.send(value)
        targets = [m.chat_id for m in self.session.calls if m.__class__.__name__ == "GetChat"]
        self.assertEqual(targets, ["@example_group", "@example_group"])
        self.assertEqual(self.app.allowed_groups, {self.session.group.id})

    async def test_group_without_bot_promotion_rights_is_rejected(self):
        self.session.promotion_rights = False
        await self.add_group()
        self.assertEqual(self.app.allowed_groups, set())
        self.assertIn(1, self.app.admin_waiting_group)

    async def test_channel_and_invalid_input_are_rejected(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        await self.send("https://t.me/+privateinvite")
        self.assertFalse(any(m.__class__.__name__ == "GetChat" for m in self.session.calls))
        self.session.group = Chat(id=-1005555555555, type="channel", title="Channel")
        await self.send("@channel")
        self.assertEqual(self.app.allowed_groups, set())

    async def test_only_selected_admin_can_finish_own_add_flow(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        await self.send(str(self.session.group.id), chat_id=2, user_id=2)
        self.assertEqual(self.app.allowed_groups, set())
        await self.send(str(self.session.group.id))
        self.assertIn(self.session.group.id, self.app.allowed_groups)

    async def test_remove_permission_silences_group_and_survives_restart(self):
        await self.add_group()
        await self.send(self.app.group_button_text(self.session.group.id))
        await self.send(self.app.ADMIN_REMOVE_GROUP)
        self.assertNotIn(self.session.group.id, self.app.allowed_groups)
        self.session.calls.clear()
        await self.send("/id", chat_id=self.session.group.id)
        self.assertEqual(self.session.calls, [])
        self.app.load_state()
        self.assertNotIn(self.session.group.id, self.app.allowed_groups)

    async def test_active_deals_prevent_removal_and_leave(self):
        await self.add_group()
        await self.send(self.app.group_button_text(self.session.group.id))
        self.app.savdo_ma_lumotlari[(self.session.group.id, 1)] = {"status": self.app.STATUS_PENDING}
        await self.send(self.app.ADMIN_REMOVE_GROUP)
        await self.send(self.app.ADMIN_LEAVE_GROUP)
        self.assertIn(self.session.group.id, self.app.allowed_groups)
        self.assertFalse(any(m.__class__.__name__ == "LeaveChat" for m in self.session.calls))

    async def test_legacy_callback_opens_reply_menu_without_authorizing_group(self):
        self.app.known_groups[str(self.session.group.id)] = {"title": "Eski"}
        await self.feed(callback_query=CallbackQuery(
            id="old", from_user=self.message().from_user, chat_instance="test",
            message=self.message("old"), data=f"admin:toggle:{self.session.group.id}",
        ))
        self.assertEqual(self.app.allowed_groups, set())
        self.assertEqual(self.app.blocked_groups, set())
        self.assertIsInstance(self.replies()[-1].reply_markup, ReplyKeyboardMarkup)

    async def test_timeout_does_not_touch_unapproved_group(self):
        key = (self.session.group.id, 1)
        self.app.pending_deals[key] = set()
        self.app.savdo_ma_lumotlari[key] = {"status": self.app.STATUS_PENDING}
        await self.app.timeout_cancel(*key, wait_seconds=0)
        self.assertEqual(self.session.calls, [])
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PENDING)


if __name__ == "__main__":
    unittest.main()
