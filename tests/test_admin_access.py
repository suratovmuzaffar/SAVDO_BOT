"""Telegramga ulanmasdan: uv run --with-requirements requirements.txt python -m unittest discover -s tests -v"""

import importlib.util
import asyncio
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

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
        self.restriction_rights = True
        self.member_roles = {}
        self.no_promotion_users = set()
        self.titles = {}
        self.group = Chat(id=-1001234567890, type="supergroup", title="Sinov guruhi", username="savdo_test_group")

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
            role = self.member_roles.get(method.user_id, "administrator")
            return SimpleNamespace(
                status=role,
                can_promote_members=self.promotion_rights and method.user_id not in self.no_promotion_users,
                can_restrict_members=self.restriction_rights,
                can_be_edited=True,
                custom_title=self.titles.get(method.user_id),
                user=User(id=method.user_id, is_bot=False, first_name=f"User {method.user_id}"),
            )
        if name == "CreateChatInviteLink":
            return SimpleNamespace(invite_link="https://t.me/+test_created_invite")
        if name == "BanChatMember":
            self.member_roles[method.user_id] = "kicked"
            self.titles.pop(method.user_id, None)
            return True
        if name == "PromoteChatMember":
            self.member_roles[method.user_id] = "administrator" if method.can_manage_chat else "member"
            if method.can_promote_members:
                self.no_promotion_users.discard(method.user_id)
            else:
                self.no_promotion_users.add(method.user_id)
            return True
        if name == "SetChatAdministratorCustomTitle":
            self.titles[method.user_id] = method.custom_title
            return True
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
            "BOT_TOKEN": "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijk", "ADMINS": "1,2", "SERVICE_FEE_MIN": "10000",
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
        self.reply_count_before_last_event = len(self.replies())
        self.update_id += 1
        await self.app.dp.feed_update(self.app.bot, Update(update_id=self.update_id, **event))

    async def send(self, text=None, **kwargs):
        await self.feed(message=self.message(text, **kwargs))

    def replies(self):
        return [method for method in self.session.calls if method.__class__.__name__ == "SendMessage"]

    async def add_group(self):
        await self.send(self.app.ADMIN_ADD_GROUP)
        await self.send(str(self.session.group.id))

    def history_deal(self, number, local_time, **overrides):
        stamp = datetime.strptime(local_time, "%d.%m.%Y %H:%M").replace(tzinfo=self.app.TASHKENT_TZ).timestamp()
        deal = {"oluvchi_id": 11, "sotuvchi_id": 22, "created_at": stamp, "ended_at": stamp + 600,
                "status": "Yakunlandi", "price": 50000, "service_fee": 10000, "total": 60000,
                "ratings": {"11": 5, "22": 4}}
        deal.update(overrides)
        self.app.savdo_ma_lumotlari[(self.session.group.id, number)] = deal
        return deal

    async def request_history(self, start="25.12.2026", end="25.12.2026"):
        await self.send(self.app.ADMIN_HISTORY)
        await self.send(start)
        await self.send(end)
        return self.replies()[-1]

    async def test_history_menu_and_date_validation_back_and_nonadmin_access(self):
        await self.send(self.app.ADMIN_SETTINGS)
        labels = [row[0].text for row in self.replies()[-1].reply_markup.keyboard]
        self.assertEqual(labels, [self.app.ADMIN_GROUPS, self.app.ADMIN_HISTORY, self.app.ADMIN_BACK])
        count = len(self.replies())
        await self.send(self.app.ADMIN_HISTORY, chat_id=77, user_id=77)
        await self.send("25.12.2026", chat_id=77, user_id=77)
        self.assertEqual(len(self.replies()), count)
        await self.send(self.app.ADMIN_HISTORY)
        await self.send("31.02.2026")
        self.assertEqual(self.app.admin_history_inputs[1], {})
        await self.send("25.12.2026")
        await self.send("24.12.2026")
        self.assertIn("oldin", self.replies()[-1].text)
        self.assertIn("start", self.app.admin_history_inputs[1])
        await self.send(self.app.ADMIN_BACK)
        self.assertNotIn(1, self.app.admin_history_inputs)
        self.assertIn(self.app.ADMIN_HISTORY, [row[0].text for row in self.replies()[-1].reply_markup.keyboard])

    async def test_history_date_range_is_inclusive_in_tashkent_and_shows_financials_and_ratings(self):
        self.setup_trade_group()
        self.history_deal(1, "24.12.2026 23:59")
        self.history_deal(2, "25.12.2026 00:00")
        self.history_deal(3, "25.12.2026 23:59", status="Bekor qilindi")
        self.history_deal(4, "26.12.2026 00:00")
        report = await self.request_history()
        self.assertIn("SAVDO #2", report.text)
        self.assertIn("SAVDO #3", report.text)
        self.assertNotIn("SAVDO #1", report.text)
        self.assertNotIn("SAVDO #4", report.text)
        self.assertIn("tg://user?id=11", report.text)
        self.assertIn("tg://user?id=22", report.text)
        self.assertIn("5/5", report.text)
        self.assertIn("4/5", report.text)
        self.assertIn("25.12.2026 00:00", report.text)
        self.assertIn("25.12.2026 00:10", report.text)
        self.assertIn("Yakunlanganlar xizmat haqi: 10 000", report.text)
        self.assertIn("Umumiy summa: 60 000", report.text)
        self.assertLess(len(report.text), 4096)
        await self.send(self.app.ADMIN_BACK)
        self.assertIn(self.app.ADMIN_HISTORY, [row[0].text for row in self.replies()[-1].reply_markup.keyboard])

    async def test_history_empty_range_and_legacy_missing_values(self):
        self.setup_trade_group()
        report = await self.request_history()
        self.assertIn("topilmadi", report.text)
        self.history_deal(1, "25.12.2026 12:00", ended_at=None, ratings={}, price=None, service_fee=None, total=None)
        report = await self.request_history()
        self.assertIn("Tugagan: Saqlanmagan", report.text)
        self.assertIn("Baholanmagan", report.text)
        self.assertIn("Savdo summasi: Saqlanmagan", report.text)

    async def test_history_pagination_is_owner_scoped_and_limits_message_size(self):
        self.setup_trade_group()
        for number in range(1, 8):
            self.history_deal(number, f"25.12.2026 12:0{number}")
        report = await self.request_history()
        self.assertIn("Sahifa 1/3", report.text)
        data = report.reply_markup.inline_keyboard[0][0].callback_data
        async def click(user_id=1):
            await self.feed(callback_query=CallbackQuery(
                id=f"history-{user_id}-{self.update_id}", from_user=self.message(user_id=user_id).from_user,
                chat_instance="private", message=self.message("report", user_id=user_id, chat_id=user_id), data=data,
            ))
        before = len([m for m in self.session.calls if m.__class__.__name__ == "EditMessageText"])
        await click(77)
        await click(2)
        self.assertEqual(len([m for m in self.session.calls if m.__class__.__name__ == "EditMessageText"]), before)
        await click()
        edited = [m for m in self.session.calls if m.__class__.__name__ == "EditMessageText"][-1]
        self.assertIn("Sahifa 2/3", edited.text)
        self.assertIn("SAVDO #4", edited.text)
        self.assertNotIn("SAVDO #7", edited.text)
        self.assertLess(len(edited.text), 4096)
        for query in self.app.admin_history_reports.values():
            query["expires_at"] = 0
        await click()
        self.assertEqual(len([m for m in self.session.calls if m.__class__.__name__ == "EditMessageText"]), before + 1)

    async def test_trade_finish_and_cancel_timestamps_persist_without_rewriting_history(self):
        self.setup_trade_group()
        key = await self.open_trade()
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        finished = self.app.savdo_ma_lumotlari[key]["ended_at"]
        self.assertGreaterEqual(finished, self.app.savdo_ma_lumotlari[key]["created_at"])
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["ended_at"], finished)
        await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id)
        await self.send("/tushmadi 2", chat_id=self.session.group.id)
        second = (self.session.group.id, 2)
        self.assertTrue(self.app.savdo_ma_lumotlari[second]["ended_at"])
        self.app.savdo_ma_lumotlari.clear()
        self.app.load_state()
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["ended_at"], finished)
        self.assertEqual(self.app.savdo_ma_lumotlari[second]["ended_by"], 1)

    async def test_every_non_start_command_is_denied_to_non_env_users_in_all_chats(self):
        import copy
        self.setup_trade_group()
        await self.open_trade()
        token = await self.make_open_invite(creator=33)
        snapshot = copy.deepcopy((self.app.savdo_ma_lumotlari, self.app.trade_invites, self.app.allowed_groups))
        commands = ("boshlash 11 22 50000", "end 1", "tugatish 1", "cancel 1", "tushmadi 1",
                    "confirm 1", "tushdi 1", "status", "holat", "help", "yordam", "bekor", "id", "unknown",
                    "warn 11", "ogohlantirish 11", "ban 11", "cheklash 11")
        for role in ("member", "administrator", "creator"):
            self.session.member_roles[44] = role
            for chat_id in (44, self.session.group.id):
                for command in commands:
                    for suffix in ("", "@test_bot"):
                        head, *args = command.split(maxsplit=1)
                        text = f"/{head}{suffix}" + (" " + args[0] if args else "")
                        with self.subTest(role=role, chat=chat_id, command=text):
                            count = len(self.replies())
                            calls = len(self.session.calls)
                            await self.send(text, chat_id=chat_id, user_id=44)
                            self.assertEqual(len(self.replies()), count)
                            self.assertEqual(len(self.session.calls), calls)
                            self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
                            self.assertEqual((self.app.savdo_ma_lumotlari, self.app.trade_invites, self.app.allowed_groups), snapshot)
        self.assertEqual(self.app.trade_invites[token]["participants"], {})

    async def test_anonymous_commands_and_forwarded_admin_identity_do_not_bypass_access(self):
        self.setup_trade_group()
        for command in ("/start", "/boshlash", "/yordam", "/bekor", "/end 1", "/confirm 1", "/cancel 1", "/status"):
            for sender in (None, self.message().from_user):
                message = self.message(command, chat_id=self.session.group.id).model_copy(update={"from_user": sender, "sender_chat": self.session.group})
                await self.feed(message=message)
                self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        forged = self.message("/holat", user_id=44, chat_id=44).model_copy(update={"forward_from": self.message().from_user})
        await self.feed(message=forged)
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        caption = self.message(None, user_id=44, chat_id=44).model_copy(update={"caption": "/tushdi 1"})
        await self.feed(message=caption)
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)

    async def test_private_boshlash_and_bekor_cannot_change_regular_user_draft(self):
        self.setup_trade_group()
        await self.send(self.app.TRADE_START, user_id=11, chat_id=11)
        before = dict(self.app.trade_drafts[11])
        for command in ("/boshlash", "/bekor", "/help", "/yordam"):
            await self.send(command, user_id=11, chat_id=11)
            self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
            self.assertEqual(self.app.trade_drafts[11], before)
        await self.send(self.app.TRADE_CANCEL, user_id=11, chat_id=11)
        self.assertNotIn(11, self.app.trade_drafts)

    async def test_warn_reply_persists_and_second_warning_bans(self):
        self.setup_trade_group()
        reply = self.message("salom", chat_id=self.session.group.id, user_id=11)
        command = self.message("/warn <spam>", chat_id=self.session.group.id).model_copy(update={"reply_to_message": reply})
        await self.feed(message=command)
        self.assertEqual(self.app.group_warnings[str(self.session.group.id)]["11"]["count"], 1)
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertIn("&lt;spam&gt;", self.replies()[-1].text)
        self.app.group_warnings.clear()
        self.app.load_state()
        await self.send("/ogohlantirish 11", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "kicked")
        record = self.app.group_warnings[str(self.session.group.id)]["11"]
        self.assertEqual(record["count"], 2)
        self.assertTrue(record["banned"])
        self.assertFalse(record["pending_ban"])
        self.assertIn("2/2", self.replies()[-1].text)

    async def test_ban_and_cheklash_immediately_block_and_private_command_does_not(self):
        self.setup_trade_group()
        await self.send("/ban 11")
        self.assertEqual(self.session.member_roles[11], "member")
        for command, user_id in (("/ban 11", 11), ("/cheklash 22", 22)):
            await self.send(command, chat_id=self.session.group.id)
            self.assertEqual(self.session.member_roles[user_id], "kicked")
            self.assertTrue(self.app.group_warnings[str(self.session.group.id)][str(user_id)]["banned"])

    async def test_warning_counts_are_separate_per_group(self):
        self.setup_trade_group()
        other = -1004444444444
        self.app.allowed_groups.add(other)
        await self.send("/warn 11", chat_id=self.session.group.id)
        await self.send("/warn 11", chat_id=other)
        self.assertEqual(self.app.group_warnings[str(self.session.group.id)]["11"]["count"], 1)
        self.assertEqual(self.app.group_warnings[str(other)]["11"]["count"], 1)
        self.assertEqual(self.session.member_roles[11], "member")

    async def test_moderation_requires_bot_rights_and_protects_permanent_admins(self):
        self.setup_trade_group()
        self.session.restriction_rights = False
        await self.send("/warn 11", chat_id=self.session.group.id)
        self.assertFalse(self.app.group_warnings)
        self.assertIn("huquq", self.replies()[-1].text)
        self.session.restriction_rights = True
        self.session.member_roles.update({33: "creator", 44: "administrator"})
        for user_id in (1, 2, 123456789, 33, 44):
            await self.send(f"/ban {user_id}", chat_id=self.session.group.id)
        self.assertFalse(any(m.__class__.__name__ == "BanChatMember" for m in self.session.calls))

    async def test_failed_ban_preserves_two_warnings_and_can_be_retried(self):
        self.setup_trade_group()
        await self.send("/warn 11", chat_id=self.session.group.id)
        original = self.session.make_request
        async def fail_ban(bot, method, timeout=None):
            if method.__class__.__name__ == "BanChatMember":
                raise OSError("simulated ban failure")
            return await original(bot, method, timeout)
        self.session.make_request = fail_ban
        await self.send("/warn 11", chat_id=self.session.group.id)
        record = self.app.group_warnings[str(self.session.group.id)]["11"]
        self.assertEqual(record["count"], 2)
        self.assertFalse(record["banned"])
        self.assertTrue(record["pending_ban"])
        self.assertIn("bajarilmadi", self.replies()[-1].text)
        self.session.make_request = original
        await self.send("/ban 11", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "kicked")
        self.assertTrue(self.app.group_warnings[str(self.session.group.id)]["11"]["banned"])

    async def test_moderation_save_failure_does_not_ban_or_add_warning(self):
        self.setup_trade_group()
        with patch.object(self.app, "save_state", return_value=False):
            await self.send("/ban 11", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertNotIn("11", self.app.group_warnings[str(self.session.group.id)])
        self.assertFalse(any(m.__class__.__name__ == "BanChatMember" for m in self.session.calls))

    async def test_trade_temporary_admin_can_be_banned_without_closing_trade(self):
        self.setup_trade_group()
        key = await self.open_trade()
        await self.send("/warn 11", chat_id=self.session.group.id)
        await self.send("/warn 11", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "kicked")
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)
        self.assertIn("Faol savdosi bor", self.replies()[-1].text)

    async def test_start_uses_persistent_reply_keyboard_for_env_admin(self):
        await self.send("/start")
        keyboard = self.replies()[-1].reply_markup
        self.assertIsInstance(keyboard, ReplyKeyboardMarkup)
        self.assertTrue(keyboard.is_persistent)
        self.assertEqual([row[0].text for row in keyboard.keyboard], [
            self.app.TRADE_START, self.app.ADMIN_SETTINGS,
        ])

    async def test_non_admin_cannot_open_menu_or_add_group(self):
        await self.send(self.app.ADMIN_ADD_GROUP, user_id=77, chat_id=77)
        await self.send(str(self.session.group.id), user_id=77, chat_id=77)
        self.assertEqual(self.session.calls, [])
        self.assertEqual(self.app.allowed_groups, set())
        await self.send("/start", user_id=77, chat_id=77)
        self.assertEqual([row[0].text for row in self.replies()[-1].reply_markup.keyboard], [self.app.TRADE_START])

    async def test_unapproved_group_commands_and_messages_are_completely_silent(self):
        for command in ("/start", "/yordam", "/holat", "/tushdi", "/tugatish", "/tushmadi", "salom"):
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
        await self.send("/holat", chat_id=self.session.group.id)
        self.assertEqual(len(self.replies()), 1)

    async def test_manual_add_persists_and_enables_group_commands(self):
        await self.add_group()
        group_id = self.session.group.id
        self.assertIn(group_id, self.app.allowed_groups)
        state = json.loads(self.app.state_path.read_text(encoding="utf-8"))
        self.assertEqual(state["allowed_groups"], [group_id])
        labels = [button.text for row in self.replies()[-1].reply_markup.keyboard for button in row]
        self.assertEqual(labels[-2:], [self.app.ADMIN_ADD_GROUP, self.app.ADMIN_BACK])
        await self.send("/holat", chat_id=group_id)
        self.assertIn("savdo", self.replies()[-1].text)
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
        await self.send("/holat", chat_id=self.session.group.id)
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

    def setup_trade_group(self):
        self.app.allowed_groups.add(self.session.group.id)
        self.session.member_roles.update({11: "member", 22: "member", 33: "member"})
        for user_id in (11, 22, 33):
            self.app.known_users[f"{self.session.group.id}:name:{user_id}"] = f"User {user_id}"
        self.app.PAYMENT_CARDS = [("Humo", "0000", "Sinov", "")]

    async def open_trade(self, user_id=11):
        if user_id in (11,) or user_id in self.session.no_promotion_users:
            await self.open_private_trade(user_id=user_id)
        else:
            await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id, user_id=user_id)
        return (self.session.group.id, 1)

    async def open_private_trade(self, user_id=11, role=None, partner_id=22):
        token = await self.make_invite(user_id=user_id, role=role)
        if token:
            await self.send(f"/start join_{token}", chat_id=partner_id, user_id=partner_id)

    async def make_invite(self, user_id=11, role=None):
        # Persisted invitations from the previous release must remain joinable.
        await self.send(self.app.TRADE_START, chat_id=user_id, user_id=user_id)
        if user_id not in self.app.trade_drafts:
            return
        await self.send("100000", chat_id=user_id, user_id=user_id)
        existing = self.app.active_invite(user_id)
        if existing:
            existing[1].update(mode="normal", creator_role="buyer" if role == self.app.TRADE_BUYER else "seller")
            self.app.save_state()
        return existing[0] if existing else None

    async def make_admin_invite(self, user_id=1):
        await self.send(self.app.ADMIN_TRADE_START, chat_id=user_id, user_id=user_id)
        await self.send("100000", chat_id=user_id, user_id=user_id)
        existing = self.app.active_invite(user_id)
        if existing:
            existing[1].update(mode="admin", role_tokens={"buyer": self.app.new_invite_token(), "seller": self.app.new_invite_token()})
            self.app.save_state()
        return existing[0] if existing else None

    async def consent(self, user_id, trade_number=1):
        await self.feed(callback_query=CallbackQuery(
            id=f"consent-{user_id}-{self.update_id}",
            from_user=self.message(user_id=user_id).from_user,
            chat_instance="trade", message=self.message("savdo", chat_id=self.session.group.id),
            data=f"savdo_start:{trade_number}",
        ))

    def promotions(self):
        return [m for m in self.session.calls if m.__class__.__name__ == "PromoteChatMember" and m.can_manage_chat]

    def legacy_pending_trade(self):
        """Eski versiyadan saqlangan pending savdolar uchun moslik fixture."""
        key = (self.session.group.id, 1)
        self.app.savdo_ma_lumotlari[key] = {
            "sotuvchi_id": 11, "oluvchi_id": 22, "status": self.app.STATUS_PENDING,
            "created_by": 11, "requires_consent": True, "price": 100000,
            "service_fee": 10000, "total": 110000,
        }
        self.app.pending_deals[key] = set()
        self.app.save_state()
        return key

    async def test_ordinary_invite_join_immediately_promotes_both_without_consent_block(self):
        self.setup_trade_group()
        key = await self.open_trade()
        deal = self.app.savdo_ma_lumotlari[key]
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertFalse(deal["requires_consent"])
        self.assertEqual(deal["created_by"], 11)
        self.assertNotIn(key, self.app.pending_deals)
        self.assertEqual(len(self.promotions()), 2)
        self.assertIn("payment_message_id", deal)
        group_replies = [m for m in self.replies() if m.chat_id == self.session.group.id]
        self.assertTrue(all(m.reply_markup is None for m in group_replies))
        self.assertIn("🔵 BOSHLASHDA", group_replies[0].text)
        self.assertIn("🟢 TO‘LOVDA", group_replies[1].text)
        self.assertFalse(any("Roziman" in m.text for m in group_replies))
        self.assertIn("tg://user?id=11", group_replies[0].text)
        self.assertIn("tg://user?id=22", group_replies[0].text)
        titles = [m.custom_title for m in self.session.calls if m.__class__.__name__ == "SetChatAdministratorCustomTitle"]
        self.assertCountEqual(titles, ["OLUVCHI #1", "SOTUVCHI #1"])

    async def test_env_admin_trade_bypasses_consent_and_persists_payment(self):
        self.setup_trade_group()
        key = await self.open_trade(user_id=1)
        deal = self.app.savdo_ma_lumotlari[key]
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertFalse(deal["requires_consent"])
        self.assertNotIn(key, self.app.pending_deals)
        self.assertEqual(len(self.promotions()), 2)
        self.assertTrue(all(m.reply_markup is None for m in self.replies()))
        self.assertTrue(any("🔵 BOSHLASHDA" in m.text for m in self.replies()))
        saved = json.loads(self.app.state_path.read_text(encoding="utf-8"))["deals"][0]
        self.assertEqual(saved["status"], self.app.STATUS_PAYING)
        self.assertFalse(saved["requires_consent"])
        self.assertEqual(saved["created_by"], 1)
        await self.app.timeout_cancel(*key, wait_seconds=0)
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)

    async def test_group_admin_with_promotion_rights_cannot_use_admin_commands(self):
        self.setup_trade_group()
        self.session.member_roles[44] = "administrator"
        await self.open_trade(user_id=44)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)

    async def test_group_owner_cannot_use_admin_commands_without_env_access(self):
        self.setup_trade_group()
        self.session.member_roles[44] = "creator"
        await self.open_trade(user_id=44)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)

    async def test_invite_creator_without_admin_rights_still_starts_after_partner_join(self):
        self.setup_trade_group()
        self.session.member_roles[44] = "administrator"
        self.session.no_promotion_users.add(44)
        key = await self.open_trade(user_id=44)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)

    async def test_outsider_and_duplicate_consent_do_not_start_trade(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        await self.consent(33)
        self.assertEqual(self.app.pending_deals[key], set())
        await self.consent(11)
        await self.consent(11)
        self.assertEqual(self.app.pending_deals[key], {11})
        self.assertEqual(self.promotions(), [])

    async def test_parallel_consents_start_trade_only_once(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        await asyncio.gather(self.consent(11), self.consent(22), self.consent(22))
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)
        self.assertEqual(len(self.promotions()), 2)
        payment_replies = [m for m in self.replies() if "<code>0000</code>" in m.text]
        self.assertEqual(len(payment_replies), 1)

    async def test_blocked_group_rejects_new_trades_for_both_user_types(self):
        self.setup_trade_group()
        self.app.blocked_groups.add(self.session.group.id)
        await self.open_trade(user_id=11)
        await self.open_trade(user_id=1)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.promotions(), [])

    async def test_regular_user_still_cannot_manage_trade(self):
        self.setup_trade_group()
        key = await self.open_trade()
        for command in ("/tushdi 1", "/tugatish 1", "/tushmadi 1"):
            await self.send(command, chat_id=self.session.group.id, user_id=11)
            self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)

    async def test_missing_bot_rights_prevent_both_trade_flows(self):
        self.setup_trade_group()
        self.session.promotion_rights = False
        await self.open_trade(user_id=1)
        await self.open_trade(user_id=11)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.promotions(), [])

    async def test_failed_admin_promotion_can_be_cancelled(self):
        self.setup_trade_group()
        from unittest.mock import AsyncMock
        with patch.object(self.app, "grant_permissions", new=AsyncMock(return_value=False)):
            key = await self.open_trade(user_id=1)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], "Adminlikda xatolik")
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)


    async def test_pending_trade_survives_restart_and_still_requires_both(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        await self.consent(11)
        self.app.pending_deals.clear()
        self.app.savdo_ma_lumotlari.clear()
        self.app.load_state()
        self.assertEqual(self.app.pending_deals[key], {11})
        self.assertTrue(self.app.savdo_ma_lumotlari[key]["requires_consent"])
        await self.consent(22)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)

    async def test_help_is_restricted_to_env_admins(self):
        await self.send("/yordam", chat_id=11, user_id=11)
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)

    async def test_single_group_wizard_skips_group_picker(self):
        self.setup_trade_group()
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_drafts[11]["step"], "price")
        self.assertEqual(self.app.trade_drafts[11]["chat_id"], self.session.group.id)
        self.assertIn("taklif havolasi", self.replies()[-1].text)

    async def test_multiple_groups_require_selection_and_publish_to_selected_group(self):
        self.setup_trade_group()
        other = -1009999999999
        self.app.allowed_groups.add(other)
        self.app.known_groups[str(other)] = {"title": "Ikkinchi guruh"}
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_drafts[11]["step"], "group")
        labels = [button.text for row in self.replies()[-1].reply_markup.keyboard for button in row]
        self.assertIn(self.app.group_button_text(other), labels)
        await self.send(self.app.group_button_text(other), chat_id=11, user_id=11)
        for text in ("100.000",):
            await self.send(text, chat_id=11, user_id=11)
        token = self.app.active_invite(11)[0]
        await self.send(f"/start join_{token}", chat_id=11, user_id=11)
        await self.send(self.app.TRADE_BUYER, chat_id=11, user_id=11)
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        await self.send(self.app.TRADE_SELLER, chat_id=22, user_id=22)
        deal = self.app.savdo_ma_lumotlari[(other, 1)]
        self.assertEqual((deal["sotuvchi_id"], deal["oluvchi_id"]), (22, 11))
        group_posts = [m for m in self.replies() if m.chat_id < 0]
        self.assertEqual(len(group_posts), 2)
        self.assertEqual(group_posts[0].chat_id, other)
        self.assertIn("🔵 BOSHLASHDA", group_posts[0].text)
        self.assertTrue(all(m.reply_markup is None for m in group_posts))

    async def test_blocked_group_not_offered_in_private_picker(self):
        self.setup_trade_group()
        self.app.allowed_groups.add(-1008888888888)
        self.app.blocked_groups.add(-1008888888888)
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_drafts[11]["step"], "price")
        self.assertEqual(self.app.trade_drafts[11]["chat_id"], self.session.group.id)

    async def test_empty_allowlist_returns_home_without_draft(self):
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertNotIn(11, self.app.trade_drafts)
        self.assertIn("ochiq guruh yo‘q", self.replies()[-1].text)

    async def test_wizard_back_returns_home_and_cancel_leaves_group_untouched(self):
        self.setup_trade_group()
        for text in (self.app.TRADE_START, self.app.TRADE_SELLER, self.app.ADMIN_BACK):
            await self.send(text, chat_id=11, user_id=11)
        self.assertNotIn(11, self.app.trade_drafts)
        await self.send(self.app.TRADE_CANCEL, chat_id=11, user_id=11)
        self.assertNotIn(11, self.app.trade_drafts)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertFalse(any(m.chat_id < 0 for m in self.replies()))

    async def test_invalid_price_stays_in_price_step_without_posting(self):
        self.setup_trade_group()
        for text in (self.app.TRADE_START, self.app.TRADE_SELLER, "0", "noto‘g‘ri"):
            await self.send(text, chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_drafts[11]["step"], "price")
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertFalse(any(m.chat_id < 0 for m in self.replies()))

    async def test_first_price_creates_invite_without_review_and_duplicate_price_is_ignored(self):
        self.setup_trade_group()
        for text in (self.app.TRADE_START, self.app.TRADE_SELLER):
            await self.send(text, chat_id=11, user_id=11)
        await asyncio.gather(
            self.send("100000", chat_id=11, user_id=11),
            self.send("100000", chat_id=11, user_id=11),
        )
        self.assertEqual(len(self.app.trade_invites), 1)
        self.assertEqual(len(self.app.savdo_ma_lumotlari), 0)
        self.assertEqual(len([m for m in self.replies() if m.chat_id < 0]), 0)
        self.assertNotIn(11, self.app.trade_drafts)
        self.assertTrue(all("Savdo ma’lumotlarini tekshiring" not in m.text for m in self.replies()))
        for method in self.replies():
            keyboard = getattr(method.reply_markup, "keyboard", [])
            self.assertFalse(any(button.text == "✅ Savdoni boshlash" for row in keyboard for button in row))

    async def test_private_admin_wizard_bypasses_consent_and_shows_share_button(self):
        self.setup_trade_group()
        self.session.member_roles[1] = "member"
        await self.open_private_trade(user_id=1)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertFalse(deal["requires_consent"])
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertTrue(all(m.reply_markup is None for m in self.replies() if m.chat_id < 0))
        creator_reply = [method for method in self.replies() if method.chat_id == 1][-1]
        self.assertEqual(creator_reply.reply_markup.inline_keyboard[0][0].text, "📤 Sherikka yuborish")

    async def test_ordinary_group_command_no_longer_creates_trade(self):
        self.setup_trade_group()
        await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id, user_id=11)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)

    async def test_removed_group_is_rechecked_before_invite_creation(self):
        self.setup_trade_group()
        for text in (self.app.TRADE_START, self.app.TRADE_SELLER):
            await self.send(text, chat_id=11, user_id=11)
        self.app.allowed_groups.clear()
        await self.send("100000", chat_id=11, user_id=11)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.app.trade_invites, {})
        self.assertNotIn(11, self.app.trade_drafts)
        self.assertFalse(any(m.chat_id < 0 for m in self.replies()))

    async def test_partner_must_be_a_different_group_member(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await self.send(f"/start join_{token}", chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        self.session.member_roles[22] = "left"
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_partner_username_is_never_requested(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.assertIsNotNone(token)
        self.assertTrue(all("@username" not in method.text for method in self.replies()))

    async def test_private_drafts_are_isolated_and_start_or_cancel_clears_them(self):
        self.setup_trade_group()
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        await self.send(self.app.TRADE_START, chat_id=22, user_id=22)
        await self.send(self.app.TRADE_SELLER, chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_drafts[11]["step"], "price")
        self.assertEqual(self.app.trade_drafts[22]["step"], "price")
        await self.send("/start", chat_id=11, user_id=11)
        self.assertNotIn(11, self.app.trade_drafts)
        self.assertIn(22, self.app.trade_drafts)
        await self.send(self.app.TRADE_CANCEL, chat_id=22, user_id=22)
        self.assertNotIn(22, self.app.trade_drafts)

    async def test_admin_can_switch_between_trade_wizard_and_group_settings(self):
        self.setup_trade_group()
        await self.send(self.app.ADMIN_ADD_GROUP)
        await self.send(self.app.TRADE_START)
        self.assertNotIn(1, self.app.admin_waiting_group)
        self.assertIn(1, self.app.trade_drafts)
        await self.send(self.app.ADMIN_SETTINGS)
        self.assertNotIn(1, self.app.trade_drafts)
        self.assertEqual(self.replies()[-1].reply_markup.keyboard[0][0].text, self.app.ADMIN_GROUPS)

    async def test_invite_link_is_saved_and_no_group_message_is_sent_before_partner_joins(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.assertEqual(len(token), 24)
        invite = self.app.trade_invites[token]
        self.assertEqual(invite["status"], "waiting")
        self.assertEqual(invite["trade_number"], 1)
        self.assertEqual(self.app.next_trade_number, 2)
        self.assertNotIn("partner_id", invite)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertFalse(any(m.chat_id < 0 for m in self.replies()))
        card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
        self.assertIn(token, card.text)
        self.assertIn("SAVDO #1", card.text)
        self.assertNotIn("Rolingiz", card.text)
        button = card.reply_markup.inline_keyboard[0][0]
        self.assertEqual(button.text, "📤 Sherikka yuborish")
        shared_text = parse_qs(urlparse(button.url).query)["text"][0]
        self.assertTrue(shared_text.startswith("✨ SAVDO #1 ⚪️ CHAQIRUVDA"))
        self.assertNotIn("Rolingiz", shared_text)
        self.assertIn("Havolani savdo uchun foydalanuvchilarga yuboring.", card.text)
        self.assertIn("Havolani savdo uchun foydalanuvchilarga yuboring.", shared_text)
        self.assertIn("💳 To‘lanishi kerak: 110 000 so‘m", shared_text)
        self.assertIn("👥 Savdo guruh:", card.text)
        self.assertIn("👥 Savdo guruh:", shared_text)
        self.assertIn("https://t.me/savdo_test_group", shared_text)
        self.assertEqual(len(card.reply_markup.inline_keyboard), 2)
        self.assertTrue(shared_text.endswith(f"https://t.me/test_bot?start=join_{token}"))
        self.assertIn(token, json.loads(self.app.state_path.read_text(encoding="utf-8"))["trade_invites"])

    async def test_invite_join_is_one_time_and_parallel_partners_cannot_replace_each_other(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await asyncio.gather(
            self.send(f"/start join_{token}", chat_id=22, user_id=22),
            self.send(f"/start join_{token}", chat_id=33, user_id=33),
        )
        self.assertEqual(len(self.app.savdo_ma_lumotlari), 1)
        joined_by = self.app.trade_invites[token]["joined_by"]
        self.assertIn(joined_by, (22, 33))
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual(deal["oluvchi_id"], joined_by)
        self.assertEqual(len([m for m in self.replies() if m.chat_id < 0]), 2)
        await self.send(f"/start join_{token}", chat_id=joined_by, user_id=joined_by)
        self.assertEqual(len(self.app.savdo_ma_lumotlari), 1)

    async def test_invite_join_starts_without_consent_even_when_creator_is_not_admin(self):
        self.setup_trade_group()
        token = await self.make_invite(user_id=11)
        await self.send(f"/start join_{token}", chat_id=1, user_id=1)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual(deal["created_by"], 11)
        self.assertFalse(deal["requires_consent"])
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertNotIn(1, [m.user_id for m in self.promotions()])

    async def test_cancelled_invite_cannot_be_used_and_other_user_cannot_cancel_it(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await self.send("/bekor", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        await self.press_invite_cancel(self.app.active_invite(11)[0], user_id=11)
        self.assertEqual(self.app.trade_invites[token]["status"], "cancelled")
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_private_cancel_revokes_waiting_link(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await self.press_invite_cancel(self.app.active_invite(11)[0], user_id=11)
        self.assertEqual(self.app.trade_invites[token]["status"], "cancelled")

    async def test_expired_invite_is_rejected(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.app.trade_invites[token]["expires_at"] = 0
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertIn("muddati", self.replies()[-1].text)

    async def test_waiting_invite_and_used_invite_survive_state_reload(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.app.trade_invites.clear()
        self.app.load_state()
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.app.trade_invites.clear()
        self.app.savdo_ma_lumotlari.clear()
        self.app.pending_deals.clear()
        self.app.load_state()
        self.assertEqual(self.app.trade_invites[token]["joined_by"], 22)
        before = len([m for m in self.replies() if m.chat_id < 0])
        await self.send(f"/start join_{token}", chat_id=33, user_id=33)
        self.assertEqual(len([m for m in self.replies() if m.chat_id < 0]), before)

    async def test_non_member_can_join_after_membership_retry_without_consuming_link_early(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.session.member_roles[22] = "left"
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        retry = self.replies()[-1].reply_markup.inline_keyboard[-1][0].callback_data
        self.session.member_roles[22] = "member"
        await self.feed(callback_query=CallbackQuery(
            id="retry", from_user=self.message(user_id=22).from_user, chat_instance="invite",
            message=self.message("retry", chat_id=22, user_id=123456789), data=retry,
        ))
        self.assertEqual(self.app.trade_invites[token]["joined_by"], 22)

    async def test_disabled_group_cannot_be_joined_through_old_link(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.app.blocked_groups.add(self.session.group.id)
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")

    async def test_cancelled_invite_number_is_never_reused(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertEqual(len(self.app.trade_invites), 1)
        await self.press_invite_cancel(self.app.active_invite(11)[0], user_id=11)
        new_token = await self.make_invite()
        self.assertNotEqual(token, new_token)
        self.assertEqual(self.app.trade_invites[token]["trade_number"], 1)
        self.assertEqual(self.app.trade_invites[new_token]["trade_number"], 2)
        self.assertEqual(self.app.next_trade_number, 3)

    async def test_invalid_and_missing_tokens_do_not_create_trades(self):
        self.setup_trade_group()
        for token in ("bad", "A" * 24):
            await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites, {})
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_failed_join_save_restores_waiting_invite(self):
        self.setup_trade_group()
        token = await self.make_invite()
        with patch.object(self.app, "save_state", return_value=False):
            await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["status"], "joined")

    async def test_fee_in_invite_is_preserved_if_configuration_changes_before_join(self):
        self.setup_trade_group()
        token = await self.make_invite()
        original_fee = self.app.trade_invites[token]["service_fee"]
        from decimal import Decimal
        self.app.SERVICE_FEE_PERCENT = Decimal("25")
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.assertEqual(self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]["service_fee"], original_fee)

    async def test_callback_acknowledgement_failure_does_not_block_both_consents(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        await self.consent(11)
        original = self.session.make_request
        failed = False
        async def flaky(bot, method, timeout=None):
            nonlocal failed
            if method.__class__.__name__ == "AnswerCallbackQuery" and not failed:
                failed = True
                raise OSError("simulated acknowledgement error")
            return await original(bot, method, timeout)
        self.session.make_request = flaky
        await self.consent(22)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_PAYING)
        self.assertEqual(len(self.promotions()), 2)

    async def test_amount_formats_create_invite_on_first_message(self):
        self.setup_trade_group()
        formats = ("100000", "100.000", "100,000", "100 000", "100\u00a0000", "100\u202f000")
        for value in formats:
            with self.subTest(value=value):
                await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
                await self.send(self.app.TRADE_SELLER, chat_id=11, user_id=11)
                await self.send(value, chat_id=11, user_id=11)
                token, invite = self.app.active_invite(11)
                self.assertEqual(invite["price"], 100000)
                card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
                self.assertIn("100 000 so‘m", card.text)
                self.assertIn(token, card.reply_markup.inline_keyboard[0][0].url)
                self.assertNotIn(11, self.app.trade_drafts)
                await self.press_invite_cancel(self.app.active_invite(11)[0], user_id=11)

    async def test_one_som_is_accepted_on_first_message(self):
        self.setup_trade_group()
        for value in (self.app.TRADE_START, self.app.TRADE_BUYER, "1"):
            await self.send(value, chat_id=11, user_id=11)
        self.assertEqual(self.app.active_invite(11)[1]["price"], 1)

    async def test_fee_percentage_warning_is_shown_before_price_entry(self):
        from decimal import Decimal
        self.setup_trade_group()
        self.app.SERVICE_FEE_PERCENT = Decimal("12.5")
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        warning = self.replies()[-1].text
        self.assertIn("12.5%", warning)
        self.assertIn("Minimal xizmat haqi", warning)
        self.assertIn("10 000", warning)
        self.assertIn("ustiga qo‘shiladi", warning)
        self.assertEqual(self.app.trade_invites, {})

    async def test_minimum_service_fee_and_custom_configuration(self):
        from decimal import Decimal
        self.app.SERVICE_FEE_PERCENT = Decimal("10")
        for price, expected in ((1, 10000), (50000, 10000), (99999, 10000), (100000, 10000), (200000, 20000)):
            self.assertEqual(self.app.calculate_service_fee(price), expected)
        self.app.SERVICE_FEE_MIN = 15000
        self.assertEqual(self.app.calculate_service_fee(50000), 15000)
        self.app.SERVICE_FEE_MIN = 0
        self.assertEqual(self.app.calculate_service_fee(50000), 5000)

    async def test_minimum_fee_is_saved_in_invite_and_trade_total(self):
        self.setup_trade_group()
        for value in (self.app.TRADE_START, self.app.TRADE_BUYER, "50000"):
            await self.send(value, chat_id=11, user_id=11)
        token, invite = self.app.active_invite(11)
        self.assertEqual(invite["service_fee"], 10000)
        self.app.SERVICE_FEE_MIN = 25000
        await self.send(f"/start join_{token}", chat_id=11, user_id=11)
        await self.send(self.app.TRADE_BUYER, chat_id=11, user_id=11)
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        await self.send(self.app.TRADE_SELLER, chat_id=22, user_id=22)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, invite["trade_number"])]
        self.assertEqual(deal["service_fee"], 10000)
        self.assertEqual(deal["total"], 60000)

    async def test_invalid_or_too_large_amount_can_be_corrected_once(self):
        self.setup_trade_group()
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        await self.send(self.app.TRADE_SELLER, chat_id=11, user_id=11)
        for value in ("0", "-1", "100.00", "10,5", "1 00 000", "100 000 so‘m", "100000 so'm", "100000 UZS", "abc", "1e5", "100💵", "9" * 40):
            with self.subTest(value=value):
                await self.send(value, chat_id=11, user_id=11)
                self.assertEqual(self.app.trade_drafts[11]["step"], "price")
                self.assertEqual(self.app.trade_invites, {})
        await self.send("100 000", chat_id=11, user_id=11)
        self.assertEqual(self.app.active_invite(11)[1]["price"], 100000)

    async def test_public_group_title_is_clickable_in_invite_card(self):
        self.setup_trade_group()
        await self.make_invite()
        card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
        self.assertIn('href="https://t.me/savdo_test_group"', card.text)
        self.assertTrue(card.disable_web_page_preview)

    async def test_private_group_uses_its_invite_link(self):
        self.setup_trade_group()
        self.session.group = self.session.group.model_copy(update={
            "username": None, "invite_link": "https://t.me/+existing_group_invite",
        })
        await self.make_invite()
        card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
        self.assertIn('href="https://t.me/+existing_group_invite"', card.text)

    async def test_private_group_link_is_created_and_cached_if_missing(self):
        self.setup_trade_group()
        self.session.group = self.session.group.model_copy(update={"username": None})
        await self.make_invite()
        card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
        self.assertIn('href="https://t.me/+test_created_invite"', card.text)
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        calls = [m for m in self.session.calls if m.__class__.__name__ == "CreateChatInviteLink"]
        self.assertEqual(len(calls), 1)

    async def test_reserved_numbers_survive_restart_and_reverse_join_order(self):
        self.setup_trade_group()
        self.session.member_roles[44] = "member"
        first_token = await self.make_invite(user_id=11)
        second_token = await self.make_invite(user_id=33)
        self.assertEqual(self.app.next_trade_number, 3)
        self.app.trade_invites.clear()
        self.app.load_state()
        self.assertEqual(self.app.next_trade_number, 3)
        await self.send(f"/start join_{second_token}", chat_id=22, user_id=22)
        await self.send(f"/start join_{first_token}", chat_id=44, user_id=44)
        self.assertEqual(self.app.trade_invites[second_token]["trade_number"], 2)
        self.assertEqual(self.app.trade_invites[first_token]["trade_number"], 1)
        self.assertEqual(self.app.savdo_ma_lumotlari[(self.session.group.id, 2)]["sotuvchi_id"], 33)
        self.assertEqual(self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]["sotuvchi_id"], 11)

    async def test_expired_invite_and_direct_command_use_distinct_numbers(self):
        self.setup_trade_group()
        token = await self.make_invite()
        self.app.trade_invites[token]["expires_at"] = 0
        second = await self.make_admin_invite()
        self.assertEqual(self.app.trade_invites[second]["trade_number"], 2)
        await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id)
        self.assertIn((self.session.group.id, 3), self.app.savdo_ma_lumotlari)
        self.assertEqual(self.app.next_trade_number, 4)

    async def test_old_unnumbered_invites_are_migrated_and_counter_uses_reservations(self):
        self.setup_trade_group()
        first = await self.make_invite()
        second = await self.make_admin_invite()
        self.app.trade_invites[first].pop("trade_number")
        self.app.trade_invites[second]["trade_number"] = 50
        self.app.next_trade_number = 1
        self.app.save_state()
        self.app.trade_invites.clear()
        self.app.load_state()
        self.assertEqual(self.app.trade_invites[first]["trade_number"], 51)
        self.assertEqual(self.app.next_trade_number, 52)
        self.app.trade_invites.clear()
        self.app.load_state()
        self.assertEqual(self.app.trade_invites[first]["trade_number"], 51)
        self.assertEqual(self.app.next_trade_number, 52)

    async def make_open_invite(self, creator=11):
        await self.send(self.app.TRADE_START, chat_id=creator, user_id=creator)
        self.assertEqual(self.app.trade_drafts[creator]["step"], "price")
        await self.send("50000", chat_id=creator, user_id=creator)
        return self.app.active_invite(creator)[0]

    async def select_open_role(self, token, user_id, role):
        await self.send(f"/start join_{token}", chat_id=user_id, user_id=user_id)
        await self.send(self.app.TRADE_BUYER if role == "buyer" else self.app.TRADE_SELLER, chat_id=user_id, user_id=user_id)

    async def press_invite_cancel(self, token, user_id=11):
        await self.feed(callback_query=CallbackQuery(
            id=f"cancel-{user_id}-{self.update_id}", from_user=self.message(user_id=user_id).from_user,
            chat_instance="private", message=self.message("card", chat_id=user_id),
            data=f"invite_cancel:{token}",
        ))

    async def test_cancel_button_invalidates_cards_and_links_and_rejects_other_users(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        invite = self.app.trade_invites[token]
        await self.send(self.app.TRADE_START, chat_id=11, user_id=11)
        self.assertEqual(len(invite["cards"]), 2)
        await self.send("/start", chat_id=11, user_id=11)
        labels = [b.text for row in self.replies()[-1].reply_markup.keyboard for b in row]
        self.assertEqual(labels, [self.app.TRADE_START])
        await self.press_invite_cancel(token, user_id=22)
        self.assertEqual(invite["status"], "waiting")
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.app.trade_invites.clear()
        self.app.load_state()
        invite = self.app.trade_invites[token]
        await self.press_invite_cancel(token)
        self.assertEqual(invite["status"], "cancelled")
        removed = [m for m in self.session.calls if m.__class__.__name__ == "EditMessageReplyMarkup"]
        self.assertEqual(len(removed), 2)
        self.assertTrue(all(not m.reply_markup.inline_keyboard for m in removed))
        await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        await self.select_open_role(token, 33, "seller")
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        await self.press_invite_cancel(token)
        self.assertEqual(invite["status"], "cancelled")

    async def test_started_trade_disables_invite_buttons_and_cannot_be_cancelled_by_them(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        await self.select_open_role(token, 11, "seller")
        await self.select_open_role(token, 22, "buyer")
        invite = self.app.trade_invites[token]
        self.assertEqual(invite["status"], "joined")
        removed = [m for m in self.session.calls if m.__class__.__name__ == "EditMessageReplyMarkup"]
        self.assertTrue(removed)
        self.assertEqual(removed[-1].message_id, invite["cards"][0]["message_id"])
        await self.press_invite_cancel(token)
        await self.select_open_role(token, 33, "buyer")
        self.assertEqual(invite["status"], "joined")
        self.assertEqual(invite["participants"], {"seller": 11, "buyer": 22})
        self.assertEqual(len(self.app.savdo_ma_lumotlari), 1)
        self.assertEqual(self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]["status"], self.app.STATUS_PAYING)

    async def test_shared_link_defers_claim_and_shows_only_available_reply_roles(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        invite = self.app.trade_invites[token]
        card = self.replies()[-1]
        self.assertIn("✨ SAVDO #1 ⚪️ CHAQIRUVDA", card.text)
        self.assertNotIn("Rolingiz", card.text)
        self.assertTrue(card.text.endswith(f"https://t.me/test_bot?start=join_{token}"))
        self.assertEqual(len(card.reply_markup.inline_keyboard), 2)
        await self.send(f"/start join_{token}", chat_id=11, user_id=11)
        self.assertIsInstance(self.replies()[-1].reply_markup, ReplyKeyboardMarkup)
        labels = [b.text for row in self.replies()[-1].reply_markup.keyboard for b in row]
        self.assertIn(self.app.TRADE_BUYER, labels)
        self.assertIn(self.app.TRADE_SELLER, labels)
        self.assertEqual(invite["participants"], {})
        await self.send(self.app.TRADE_SELLER, chat_id=11, user_id=11)
        self.assertEqual(invite["participants"], {"seller": 11})
        self.assertEqual(self.promotions(), [])
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        labels = [b.text for row in self.replies()[-1].reply_markup.keyboard for b in row]
        self.assertIn(self.app.TRADE_BUYER, labels)
        self.assertNotIn(self.app.TRADE_SELLER, labels)
        await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual((deal["oluvchi_id"], deal["sotuvchi_id"]), (22, 11))
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertEqual(deal["total"], 60000)
        self.assertEqual(len(self.promotions()), 2)

    async def test_ordinary_creator_can_invite_two_other_people(self):
        self.setup_trade_group()
        token = await self.make_open_invite(creator=33)
        await self.select_open_role(token, 11, "buyer")
        await self.select_open_role(token, 22, "seller")
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual(deal["created_by"], 33)
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertNotIn(33, [m.user_id for m in self.promotions()])

    async def test_stale_role_keyboards_cannot_replace_or_double_claim(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        for user_id in (11, 22):
            await self.send(f"/start join_{token}", chat_id=user_id, user_id=user_id)
        await asyncio.gather(
            self.send(self.app.TRADE_SELLER, chat_id=11, user_id=11),
            self.send(self.app.TRADE_SELLER, chat_id=22, user_id=22),
        )
        invite = self.app.trade_invites[token]
        self.assertEqual(len(invite["participants"]), 1)
        seller = invite["participants"]["seller"]
        other = 22 if seller == 11 else 11
        await self.select_open_role(token, seller, "buyer")
        self.assertEqual(len(invite["participants"]), 1)
        await self.send(self.app.TRADE_BUYER, chat_id=other, user_id=other)
        self.assertEqual(invite["participants"], {"seller": seller, "buyer": other})
        self.assertEqual(len(self.promotions()), 2)

    async def test_open_invite_roles_persist_and_expired_role_clicks_fail(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        await self.select_open_role(token, 11, "seller")
        self.app.trade_invites.clear()
        self.app.load_state()
        self.assertEqual(self.app.trade_invites[token]["participants"], {"seller": 11})
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        self.app.trade_invites[token]["expires_at"] = 0
        await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertNotIn(22, self.app.invite_role_choices)

    async def test_open_role_save_failure_can_be_retried_and_nonmembers_cannot_claim(self):
        self.setup_trade_group()
        token = await self.make_open_invite()
        await self.send(f"/start join_{token}", chat_id=22, user_id=22)
        with patch.object(self.app, "save_state", return_value=False):
            await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["participants"], {})
        self.session.member_roles[22] = "left"
        await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["participants"], {})
        self.session.member_roles[22] = "member"
        await self.send(self.app.TRADE_BUYER, chat_id=22, user_id=22)
        self.assertEqual(self.app.trade_invites[token]["participants"], {"buyer": 22})

    async def test_admin_uses_same_creation_flow_and_single_shared_link(self):
        self.setup_trade_group()
        await self.send(self.app.TRADE_START)
        self.assertEqual(self.app.trade_drafts[1]["step"], "price")
        self.assertEqual(self.app.trade_drafts[1]["mode"], "open")
        await self.send("100 000")
        root, invite = self.app.active_invite(1)
        self.assertEqual(invite["mode"], "open")
        self.assertIsNone(invite["creator_role"])
        self.assertEqual(invite["participants"], {})
        self.assertNotIn("role_tokens", invite)
        card = [m for m in self.replies() if "CHAQIRUVDA" in m.text][-1]
        buttons = [row[0] for row in card.reply_markup.inline_keyboard]
        self.assertEqual([b.text for b in buttons], ["📤 Sherikka yuborish", "❌ Bekor qilish"])
        for button in buttons[:1]:
            text = parse_qs(urlparse(button.url).query)["text"][0]
            self.assertTrue(text.startswith("✨ SAVDO #1 ⚪️ CHAQIRUVDA"))
            self.assertNotIn("Rolingiz", text)
            self.assertTrue(text.endswith("join_" + root))
        self.assertIn(root, card.text)
        self.assertEqual(self.app.next_trade_number, 2)

    async def test_ordinary_user_cannot_use_admin_mode_or_gain_admin_access(self):
        self.setup_trade_group()
        await self.send("/start", chat_id=11, user_id=11)
        labels = [row[0].text for row in self.replies()[-1].reply_markup.keyboard]
        self.assertNotIn(self.app.ADMIN_TRADE_START, labels)
        self.assertNotIn("👑 Guruhda admin olish", labels)
        await self.send(self.app.ADMIN_TRADE_START, chat_id=11, user_id=11)
        self.assertNotIn(11, self.app.trade_drafts)
        await self.send("👑 Guruhda admin olish", chat_id=11, user_id=11)
        self.assertEqual(self.promotions(), [])
        self.assertEqual(self.app.trade_invites, {})

    async def test_admin_mode_waits_for_both_participants_and_admin_is_not_participant(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {"buyer": 22})
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.promotions(), [])
        self.assertEqual(self.app.next_trade_number, 2)
        await self.send("/start join_" + invite["role_tokens"]["seller"], chat_id=11, user_id=11)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual((deal["sotuvchi_id"], deal["oluvchi_id"]), (11, 22))
        self.assertEqual(deal["created_by"], 1)
        self.assertEqual(deal["status"], self.app.STATUS_PAYING)
        self.assertEqual(len(self.promotions()), 2)
        self.assertNotIn(1, [m.user_id for m in self.promotions()])
        self.assertEqual(invite["participants"], {"buyer": 22, "seller": 11})

    async def test_admin_invite_roles_cannot_be_stolen_or_filled_by_one_user(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        buyer_link = "/start join_" + invite["role_tokens"]["buyer"]
        seller_link = "/start join_" + invite["role_tokens"]["seller"]
        await self.send(buyer_link, chat_id=22, user_id=22)
        await self.send(buyer_link, chat_id=33, user_id=33)
        await self.send(seller_link, chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {"buyer": 22})
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_admin_dual_role_links_are_serialized_during_parallel_joins(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        await asyncio.gather(
            self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22),
            self.send("/start join_" + invite["role_tokens"]["seller"], chat_id=11, user_id=11),
        )
        self.assertEqual(len(self.app.savdo_ma_lumotlari), 1)
        self.assertEqual(len(self.promotions()), 2)

    async def test_partial_admin_invite_survives_restart_and_reopening_used_role_is_safe(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        await self.send("/start join_" + invite["role_tokens"]["seller"], chat_id=11, user_id=11)
        self.app.trade_invites.clear()
        self.app.load_state()
        invite = self.app.trade_invites[root]
        self.assertEqual(invite["participants"], {"seller": 11})
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        before = len(self.promotions())
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(len(self.promotions()), before)
        self.assertIn("qatnashchisisiz", self.replies()[-1].text)

    async def test_cancel_admin_invite_invalidates_both_role_links(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        await self.send("/bekor")
        for role, user_id in (("buyer", 22), ("seller", 11)):
            await self.send("/start join_" + invite["role_tokens"][role], chat_id=user_id, user_id=user_id)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertEqual(self.promotions(), [])

    async def test_non_member_cannot_claim_admin_invite_role(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        self.session.member_roles[22] = "left"
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {})

    async def test_admin_mode_with_multiple_groups_asks_group_then_price(self):
        self.setup_trade_group()
        other = -1004444444444
        self.app.allowed_groups.add(other)
        await self.send(self.app.ADMIN_TRADE_START)
        self.assertEqual(self.app.trade_drafts[1]["step"], "group")
        await self.send(self.app.group_button_text(other))
        self.assertEqual(self.app.trade_drafts[1]["step"], "price")
        self.assertEqual(self.app.trade_drafts[1]["chat_id"], other)
        await self.send(self.app.ADMIN_BACK)
        self.assertEqual(self.app.trade_drafts[1]["step"], "group")
        self.assertEqual(self.app.trade_drafts[1]["mode"], "open")




    async def test_failed_partial_admin_join_save_does_not_reserve_role(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        with patch.object(self.app, "save_state", return_value=False):
            await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {})

    async def test_failed_second_admin_join_save_keeps_first_participant_only(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        with patch.object(self.app, "save_state", return_value=False):
            await self.send("/start join_" + invite["role_tokens"]["seller"], chat_id=11, user_id=11)
        restored = self.app.trade_invites[root]
        self.assertEqual(restored["status"], "waiting")
        self.assertEqual(restored["participants"], {"buyer": 22})
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_expired_admin_role_link_and_revoked_creator_are_rejected(self):
        self.setup_trade_group()
        root = await self.make_admin_invite()
        invite = self.app.trade_invites[root]
        expires = invite["expires_at"]
        invite["expires_at"] = 0
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {})

        invite["expires_at"] = expires
        self.app.ADMINS.remove(1)
        await self.send("/start join_" + invite["role_tokens"]["buyer"], chat_id=22, user_id=22)
        self.assertEqual(invite["participants"], {})

    async def test_every_management_command_denies_non_env_group_admins_and_owner(self):
        self.setup_trade_group()
        for role in ("member", "administrator", "creator"):
            self.session.member_roles[44] = role
            for command in ("/boshlash 22 11 100000", "/tushdi 1", "/tugatish 1", "/tushmadi 1", "/holat", "/yordam"):
                with self.subTest(role=role, command=command):
                    await self.send(command, chat_id=self.session.group.id, user_id=44)
                    self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})
        self.assertFalse(any(m.__class__.__name__ == "GetChatMember" for m in self.session.calls))

    async def test_env_admin_can_manage_while_being_only_a_group_member(self):
        self.setup_trade_group()
        self.session.member_roles[1] = "member"
        key = await self.open_trade(user_id=1)
        await self.send("/holat", chat_id=self.session.group.id)
        self.assertIn("Savdo #1", self.replies()[-1].text)
        await self.send("/tushdi 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_TRADING)
        await self.send("/tushmadi 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_TRADING)
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)
        await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id)
        await self.send("/tugatish 2", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[(self.session.group.id, 2)]["status"], self.app.TERMINAL_TRADE_STATUSES)
        self.assertFalse(any(m.__class__.__name__ == "GetChatMember" and m.user_id == 1 for m in self.session.calls))


    async def test_bot_rights_error_is_not_reported_as_env_admin_permission_error(self):
        self.setup_trade_group()
        self.session.member_roles[1] = "member"
        self.session.promotion_rights = False
        await self.send("/holat", chat_id=self.session.group.id)
        self.assertIn("savdo yo‘q", self.replies()[-1].text)
        await self.send("/boshlash 22 11 100000", chat_id=self.session.group.id)
        self.assertIn("Bot admin", self.replies()[-1].text)
        self.assertNotIn("ADMINS", self.replies()[-1].text)

    async def test_removed_gain_admin_button_has_no_executable_action(self):
        self.setup_trade_group()
        await self.send("/start")
        labels = [button.text for row in self.replies()[-1].reply_markup.keyboard for button in row]
        self.assertNotIn("👑 Guruhda admin olish", labels)
        self.assertFalse(hasattr(self.app, "grant_global_admin_access"))
        await self.send("👑 Guruhda admin olish")
        self.assertEqual(self.promotions(), [])

    async def test_preexisting_admin_permissions_and_title_are_preserved_on_cancel(self):
        self.setup_trade_group()
        self.session.member_roles[22] = "administrator"
        self.session.titles[22] = "Doimiy admin"
        key = await self.open_trade()
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [11])
        await self.send("/tushmadi 1", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[22], "administrator")
        self.assertEqual(self.session.titles[22], "Doimiy admin")
        self.assertFalse(any(m.__class__.__name__ == "PromoteChatMember" and m.user_id == 22 for m in self.session.calls))
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [])

    async def test_group_owner_as_participant_is_preserved_on_end(self):
        self.setup_trade_group()
        self.session.member_roles[22] = "creator"
        key = await self.open_trade()
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)
        self.assertEqual(self.session.member_roles[22], "creator")

    async def test_title_failure_rolls_back_only_temporary_admins(self):
        self.setup_trade_group()
        original = self.session.make_request
        async def fail_title(bot, method, timeout=None):
            if method.__class__.__name__ == "SetChatAdministratorCustomTitle":
                raise OSError("simulated title failure")
            return await original(bot, method, timeout)
        self.session.make_request = fail_title
        key = await self.open_trade(user_id=1)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], "Adminlikda xatolik")
        self.assertEqual(self.session.member_roles[22], "member")
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [])
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)


    async def test_failed_demotion_can_be_retried_without_losing_tracking(self):
        self.setup_trade_group()
        key = await self.open_trade()
        original = self.session.make_request
        async def fail_demotion(bot, method, timeout=None):
            if method.__class__.__name__ == "PromoteChatMember" and method.user_id == 22 and not method.can_manage_chat:
                raise OSError("simulated demotion failure")
            return await original(bot, method, timeout)
        self.session.make_request = fail_demotion
        await self.send("/tushmadi 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], "Adminlikni olishda xatolik")
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [22])
        self.session.make_request = original
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [])


    async def test_temporary_admin_tracking_survives_restart(self):
        self.setup_trade_group()
        key = await self.open_trade()
        self.app.savdo_ma_lumotlari.clear()
        self.app.load_state()
        self.assertCountEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [11, 22])
        await self.send("/tushmadi 1", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertEqual(self.session.member_roles[22], "member")

    async def test_end_clears_titles_and_every_admin_permission(self):
        self.setup_trade_group()
        key = await self.open_trade()
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)
        for user_id in (11, 22):
            self.assertEqual(self.session.member_roles[user_id], "member")
            self.assertFalse(self.session.titles.get(user_id))
        demotions = [m for m in self.session.calls if m.__class__.__name__ == "PromoteChatMember" and not m.can_manage_chat]
        self.assertEqual(len(demotions), 2)
        for method in demotions:
            values = method.model_dump()
            for flag in self.app.TRADE_ADMIN_FLAGS:
                self.assertIs(values[flag], False, flag)

    async def test_success_response_without_demotion_keeps_retry_tracking(self):
        self.setup_trade_group()
        key = await self.open_trade()
        original = self.session.make_request
        async def ignored_demotion(bot, method, timeout=None):
            if method.__class__.__name__ == "PromoteChatMember" and not method.can_manage_chat:
                return True
            return await original(bot, method, timeout)
        self.session.make_request = ignored_demotion
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], "Adminlikni olishda xatolik")
        self.assertCountEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [11, 22])
        self.session.make_request = original
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["temporary_admins"], [])

    async def test_finished_legacy_trade_can_be_cleaned_again_without_losing_ratings(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        deal = self.app.savdo_ma_lumotlari[key]
        deal.update(status="Yakunlandi", ratings={"11": 5}, admin_tracking=True, temporary_admins=[])
        self.session.member_roles.update({11: "administrator", 22: "administrator"})
        self.session.titles.update({11: "SOTUVCHI #1", 22: "Doimiy admin"})
        self.session.no_promotion_users.add(11)
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertFalse(self.session.titles[11])
        self.assertEqual(self.session.titles[22], "Doimiy admin")
        self.assertEqual(deal["ratings"], {"11": 5})
        self.assertEqual(deal["status"], "Yakunlandi")
        await self.send("/tugatish 1", chat_id=self.session.group.id)
        self.assertEqual(deal["ratings"], {"11": 5})

    async def test_startup_cleanup_only_touches_finished_authorized_trades(self):
        self.setup_trade_group()
        key = await self.open_trade()
        await self.app.repair_finished_trade_admins()
        self.assertEqual(self.session.member_roles[11], "administrator")
        self.app.savdo_ma_lumotlari[key]["status"] = "Yakunlandi"
        self.app.allowed_groups.clear()
        await self.app.repair_finished_trade_admins()
        self.assertEqual(self.session.member_roles[11], "administrator")
        self.app.allowed_groups.add(key[0])
        await self.app.repair_finished_trade_admins()
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertEqual(self.session.member_roles[22], "member")
        self.assertFalse(self.session.titles[11])

    async def test_legacy_cleanup_demotes_only_editable_trade_titled_admins(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        self.app.savdo_ma_lumotlari[key]["status"] = self.app.STATUS_PAYING
        self.session.member_roles.update({11: "administrator", 22: "administrator"})
        self.session.titles.update({11: "SOTUVCHI #1", 22: "Doimiy admin"})
        self.session.no_promotion_users.add(11)
        await self.send("/tushmadi 1", chat_id=self.session.group.id)
        self.assertEqual(self.session.member_roles[11], "member")
        self.assertEqual(self.session.member_roles[22], "administrator")



    async def test_anonymous_or_missing_sender_cannot_run_management_commands(self):
        self.setup_trade_group()
        anonymous = self.message("/holat", chat_id=self.session.group.id).model_copy(update={"sender_chat": self.session.group})
        await self.feed(message=anonymous)
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        no_sender = self.message("/tugatish 1", chat_id=self.session.group.id).model_copy(update={"from_user": None})
        await self.feed(message=no_sender)
        self.assertEqual(len(self.replies()), self.reply_count_before_last_event)
        self.assertEqual(self.promotions(), [])

    async def test_non_env_group_owner_cannot_use_admin_panel_callback(self):
        self.setup_trade_group()
        self.session.member_roles[44] = "creator"
        await self.feed(callback_query=CallbackQuery(
            id="non-env-panel", from_user=self.message(user_id=44).from_user,
            chat_instance="private", message=self.message("old panel", chat_id=44, user_id=123456789),
            data=f"admin:toggle:{self.session.group.id}",
        ))
        self.assertEqual(self.app.blocked_groups, set())
        self.assertFalse(any(m.__class__.__name__ == "GetChatMember" for m in self.session.calls))


    async def test_boshlash_always_treats_first_id_as_buyer_without_role_markers(self):
        self.setup_trade_group()
        await self.send("/boshlash 22 11 100 000", chat_id=self.session.group.id)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual((deal["oluvchi_id"], deal["sotuvchi_id"], deal["price"]), (22, 11, 100000))

    async def test_numeric_ids_one_and_two_are_not_interpreted_as_roles(self):
        self.setup_trade_group()
        await self.send("/boshlash 1 2 1", chat_id=self.session.group.id)
        deal = self.app.savdo_ma_lumotlari[(self.session.group.id, 1)]
        self.assertEqual((deal["oluvchi_id"], deal["sotuvchi_id"], deal["price"]), (1, 2, 1))

    async def test_boshlash_rejects_old_o_s_role_arguments(self):
        self.setup_trade_group()
        await self.send("/boshlash 22 o 11 s 100000", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari, {})

    async def test_localized_private_home_and_help_work_without_changing_join_links(self):
        await self.send("/start", chat_id=11, user_id=11)
        self.assertEqual(self.replies()[-1].reply_markup.keyboard[0][0].text, self.app.TRADE_START)
        await self.send("/yordam")
        for command in ("/boshlash", "/tugatish", "/tushdi", "/tushmadi", "/holat"):
            self.assertIn(command, self.replies()[-1].text)

    async def test_tushdi_and_tushmadi_reject_every_non_payment_stage(self):
        self.setup_trade_group()
        key = self.legacy_pending_trade()
        stages = (
            self.app.STATUS_PENDING, self.app.STATUS_STARTING, self.app.STATUS_TRADING,
            "Bekor qilindi", "To‘liq yakunlandi", "Adminlikda xatolik", "Adminlikni olishda xatolik",
        )
        for stage in stages:
            for command in ("/tushdi 1", "/tushmadi 1"):
                with self.subTest(stage=stage, command=command):
                    self.app.savdo_ma_lumotlari[key]["status"] = stage
                    await self.send(command, chat_id=self.session.group.id)
                    self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], stage)
                    self.assertIn("faqat to‘lov", self.replies()[-1].text)
        self.assertEqual(self.promotions(), [])

    async def test_participant_id_can_select_trade_and_history_does_not_hide_current_trade(self):
        self.setup_trade_group()
        key = await self.open_trade(user_id=1)
        await self.send("/tushdi 22", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], self.app.STATUS_TRADING)
        await self.send("/tugatish 11", chat_id=self.session.group.id)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)
        await self.send("/boshlash 22 11 200000", chat_id=self.session.group.id)
        await self.send("/tushmadi 22", chat_id=self.session.group.id)
        self.assertEqual(self.app.savdo_ma_lumotlari[(self.session.group.id, 2)]["status"], "Bekor qilindi")

    async def test_tushdi_by_reply_persists_receipt_admin_and_time(self):
        self.setup_trade_group()
        key = await self.open_trade(user_id=1)
        receipt = self.message("chek", chat_id=self.session.group.id, user_id=22).model_copy(update={"message_id": 501})
        command = self.message("/tushdi", chat_id=self.session.group.id).model_copy(update={"reply_to_message": receipt})
        await self.feed(message=command)
        self.app.savdo_ma_lumotlari.clear()
        self.app.load_state()
        deal = self.app.savdo_ma_lumotlari[key]
        self.assertEqual(deal["status"], self.app.STATUS_TRADING)
        self.assertEqual(deal["confirmed_receipt_message_id"], 501)
        self.assertEqual(deal["confirmed_by"], 1)
        self.assertGreater(deal["confirmed_at"], 0)

    async def test_tushmadi_can_reply_to_payment_message(self):
        self.setup_trade_group()
        key = await self.open_trade(user_id=1)
        payment = self.message("payment", chat_id=self.session.group.id, user_id=123456789).model_copy(update={
            "message_id": self.app.savdo_ma_lumotlari[key]["payment_message_id"],
        })
        command = self.message("/tushmadi", chat_id=self.session.group.id).model_copy(update={"reply_to_message": payment})
        await self.feed(message=command)
        self.assertEqual(self.app.savdo_ma_lumotlari[key]["status"], "Bekor qilindi")

    async def test_tugatish_can_reply_to_seller_message(self):
        self.setup_trade_group()
        key = await self.open_trade(user_id=1)
        seller_message = self.message("tayyor", chat_id=self.session.group.id, user_id=11)
        command = self.message("/tugatish", chat_id=self.session.group.id).model_copy(update={"reply_to_message": seller_message})
        await self.feed(message=command)
        self.assertIn(self.app.savdo_ma_lumotlari[key]["status"], self.app.TERMINAL_TRADE_STATUSES)

    async def test_payment_command_without_id_requires_disambiguation_for_two_payments(self):
        self.setup_trade_group()
        await self.open_trade(user_id=1)
        await self.send("/boshlash 44 33 200000", chat_id=self.session.group.id)
        await self.send("/tushdi", chat_id=self.session.group.id)
        self.assertIn("Bir nechta", self.replies()[-1].text)
        self.assertTrue(all(deal["status"] == self.app.STATUS_PAYING for deal in self.app.savdo_ma_lumotlari.values()))

    async def test_tushmadi_in_private_does_not_cancel_waiting_invite(self):
        self.setup_trade_group()
        token = await self.make_invite()
        await self.send("/tushmadi", chat_id=11, user_id=11)
        self.assertEqual(self.app.trade_invites[token]["status"], "waiting")
        await self.press_invite_cancel(self.app.active_invite(11)[0], user_id=11)
        self.assertEqual(self.app.trade_invites[token]["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
