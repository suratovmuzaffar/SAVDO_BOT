import asyncio
import html
import json
import logging
import os
import re
import secrets
import time
from urllib.parse import urlencode
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timedelta, timezone
from pathlib import Path
from aiogram import BaseMiddleware, Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
    KeyboardButtonRequestChat, ReplyKeyboardMarkup,
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import F
from dotenv import load_dotenv
from aiogram.client.default import DefaultBotProperties
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")
BOT_TOKEN = os.getenv("BOT_TOKEN")
raw_admins = os.getenv("ADMINS")
try:
    ADMINS = [int(admin_id.strip()) for admin_id in raw_admins.split(",") if admin_id.strip()] if raw_admins else []
except ValueError as exc:
    raise RuntimeError("ADMINS qiymati vergul bilan ajratilgan Telegram ID raqamlari bo‘lishi kerak.") from exc
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN sozlanmagan. .env yoki hosting Environment Variables bo‘limiga token kiriting.")
def clean_card_name(value: str) -> str:
    return value.strip().strip("\"'* ").strip()


async def redact_payment_message(chat_id: int, deal: dict, trade_number: int) -> None:
    payment_message_id = deal.get("payment_message_id")
    if not payment_message_id:
        return
    cards_text = "\n".join(
        f"\U0001f4b3 <b>{html.escape(label)}:</b> \U0001f4b3 - \U0001f4de - \U0001f3f7\ufe0f"
        for label, _, _, _ in PAYMENT_CARDS
    )
    try:
        await bot.edit_message_text(
            chat_id=chat_id,
            message_id=payment_message_id,
            text=(
                f"\u2728 <b>SAVDO #{trade_number} \U0001f7e2 TO\u2018LOVDA</b>\n\n"
                "\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\n\n"
                f"\U0001f6d2 Oluvchi: {await get_user_info(deal['oluvchi_id'])}\n\n"
                f"{cards_text}\n\n"
                "\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\u2796\n\n"
                f"\U0001f4e8 Tepadagi kartalardan biriga {format_amount(deal['total'])} so\u2018m o\u2018tkazing "
                "va to\u2018lov chekini ushbu guruhga yuborib @sayyax_garant ni belgilang."
            ),
        )
    except Exception as exc:
        logging.warning("Savdo #%s to‘lov xabarini maxfiylashtirib bo‘lmadi: %s", trade_number, exc)

PAYMENT_CARDS = [
    (label, number, clean_card_name(os.getenv(name_env, "")), os.getenv(phone_env, "").strip())
    for label, number_env, name_env, phone_env in (
        ("Humo", "HUMO", "HUMO_NAME", "HUMO_PAYMENT_PHONE"),
        ("Uzcard", "UZCARD", "UZCARD_NAME", "UZCARD_PAYMENT_PHONE"),
        ("Visa", "VISA", "VISA_NAME", "VISA_PAYMENT_PHONE"),
    )
    if (number := os.getenv(number_env, "").strip())
]
try:
    SERVICE_FEE_PERCENT = Decimal(os.getenv("SERVICE_FEE_PERCENT", "10").strip().rstrip("%"))
    if not SERVICE_FEE_PERCENT.is_finite() or SERVICE_FEE_PERCENT < 0:
        raise InvalidOperation
except InvalidOperation:
    SERVICE_FEE_PERCENT = Decimal("10")
try:
    SERVICE_FEE_MIN = int(os.getenv("SERVICE_FEE_MIN", "10000").strip())
    if SERVICE_FEE_MIN < 0:
        raise ValueError
except ValueError:
    raise RuntimeError("SERVICE_FEE_MIN manfiy bo‘lmagan butun son bo‘lishi kerak.") from None


def parse_price(value: str) -> int:
    value = re.sub(r"\s+", " ", value).strip()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?P<sep>[., ])[0-9]{3}(?:(?P=sep)[0-9]{3})*)", value):
        raise ValueError("Faqat son kiriting: 100000, 100.000 yoki 100 000. Harf va boshqa matn qabul qilinmaydi.")
    amount = int(re.sub(r"[., ]", "", value))
    if amount <= 0:
        raise ValueError("Narx noldan katta bo‘lishi kerak.")
    return amount


def calculate_service_fee(price: int) -> int:
    fee = Decimal(price) * SERVICE_FEE_PERCENT / Decimal(100)
    return max(SERVICE_FEE_MIN, int(fee.quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def format_amount(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


FEE_PERCENT_TEXT = format(SERVICE_FEE_PERCENT.normalize(), "f")


STATUS_PENDING = "Tasdiqlanmoqda"
STATUS_STARTING = "Boshlanmoqda"
STATUS_PAYING = "To\u2018lanmoqda"
STATUS_TRADING = "Savdoda"
TERMINAL_TRADE_STATUSES = {"Bekor qilindi", "Yakunlandi", "To‘liq yakunlandi"}
TASHKENT_TZ = timezone(timedelta(hours=5))
TRADE_ADMIN_FLAGS = (
    "is_anonymous", "can_manage_chat", "can_delete_messages", "can_manage_video_chats",
    "can_restrict_members", "can_promote_members", "can_change_info", "can_invite_users",
    "can_post_stories", "can_edit_stories", "can_delete_stories", "can_post_messages",
    "can_edit_messages", "can_pin_messages", "can_manage_topics", "can_manage_direct_messages",
    "can_manage_tags", "can_send_welcome_messages",
)
bot = Bot(token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
pending_deals = {}
ended_deals = {}
trade_ratings = {}
faol_savdolar = set()
savdo_ma_lumotlari = {}
next_trade_number = 1
known_users = {}
known_groups = {}
allowed_groups = set()
blocked_groups = set()
admin_waiting_group = set()
admin_selected_group = {}
admin_history_inputs = {}
admin_history_reports = {}
group_locks = {}
private_locks = {}
trade_drafts = {}
invite_role_choices = {}
trade_invites = {}
group_warnings = {}
invite_locks = {}
INVITE_TTL_SECONDS = 1800
TRADE_START = "🛍 Savdo boshlash"
ADMIN_TRADE_START = "🛍 Savdo boshlash (Admin)"
TRADE_CANCEL = "❌ Bekor qilish"
TRADE_SELLER = "🧑‍💼 Men sotuvchiman"
TRADE_BUYER = "🛒 Men oluvchiman"
GROUP_REQUEST_ID = 1741
ADMIN_SETTINGS = "⚙️ Admin sozlamalari"
ADMIN_GROUPS = "👥 Ruxsat berilgan guruhlar"
ADMIN_HISTORY = "📜 Savdolar tarixi"
ADMIN_ADD_GROUP = "+ Guruh qo‘shish"
ADMIN_BACK = "⬅️ Orqaga"
ADMIN_REMOVE_GROUP = "🗑 Ruxsatni olib tashlash"
ADMIN_LEAVE_GROUP = "🚪 Guruhdan chiqish"
state_path = Path(__file__).resolve().parent / ".savdo_state.json"


class AllowedGroupsMiddleware(BaseMiddleware):
    """Ruxsat berilmagan guruh yangilanishlarini handlerlardan oldin tashlaydi."""

    async def __call__(self, handler, event, data):
        update = event.event if isinstance(event, types.Update) else event
        chat = getattr(update, "chat", None)
        if chat is None:
            chat = getattr(getattr(update, "message", None), "chat", None)
        if chat is not None and chat.type != "private":
            if chat.id not in allowed_groups:
                return None
            async with group_locks.setdefault(chat.id, asyncio.Lock()):
                if chat.id not in allowed_groups:
                    return None
                return await handler(event, data)
        if chat is not None and chat.type == "private":
            async with private_locks.setdefault(chat.id, asyncio.Lock()):
                return await handler(event, data)
        return await handler(event, data)


dp.update.outer_middleware(AllowedGroupsMiddleware())


class EnvAdminCommandsMiddleware(BaseMiddleware):
    """Slash buyruqlarni handler tanlanishidan oldin yagona joyda himoya qiladi."""

    async def __call__(self, handler, event: types.Message, data):
        text = event.text or event.caption or ""
        first = text.split(maxsplit=1)[0] if text else ""
        if first.startswith("/"):
            command = first.split("@", 1)[0]
            private_start = command == "/start" and event.chat.type == "private"
            if not private_start and not await require_bot_admin(event):
                return None
            if private_start and (event.sender_chat or not event.from_user or event.from_user.is_bot):
                return None
        return await handler(event, data)


dp.message.outer_middleware(EnvAdminCommandsMiddleware())


def load_state():
    global next_trade_number
    try:
        if not state_path.exists():
            return
        data = json.loads(state_path.read_text(encoding="utf-8"))
        next_trade_number = int(data.get("next_trade_number", 1))
        known_users.update(data.get("known_users", {}))
        known_groups.update({str(k): v for k, v in data.get("known_groups", {}).items()})
        # Eski known_groups avtomatik topilgan guruhlar; ularga ruxsat bermaymiz.
        allowed_groups.update(map(int, data.get("allowed_groups", [])))
        blocked_groups.update(map(int, data.get("blocked_groups", [])))
        trade_invites.update(data.get("trade_invites", {}))
        group_warnings.update(data.get("group_warnings", {}))
        for item in data.get("deals", []):
            deal_key = (int(item["chat_id"]), int(item["trade_number"]))
            saved_status = item.get("status", STATUS_PENDING)
            status = {
                "Rozilik kutilmoqda": STATUS_PENDING,
                "Faol": STATUS_PAYING,
                STATUS_STARTING: "Adminlikni olishda xatolik",
            }.get(saved_status, saved_status)
            deal = {
                "sotuvchi_id": int(item["sotuvchi_id"]),
                "oluvchi_id": int(item["oluvchi_id"]),
                "status": status,
                "created_at": float(item.get("created_at", 0)),
                "ended_at": item.get("ended_at"),
                "ended_by": item.get("ended_by"),
                "message_id": item.get("message_id"),
                "payment_message_id": item.get("payment_message_id"),
                "price": item.get("price"),
                "service_fee": item.get("service_fee"),
                "total": item.get("total"),
                "ratings": {str(k): int(v) for k, v in item.get("ratings", {}).items()},
                "created_by": item.get("created_by"),
                "requires_consent": item.get("requires_consent", True),
                "invite_token": item.get("invite_token"),
                "admin_tracking": bool(item.get("admin_tracking", False)),
                "temporary_admins": list(map(int, item.get("temporary_admins", []))),
                "preserved_admins": list(map(int, item.get("preserved_admins", []))),
                "confirmed_receipt_message_id": item.get("confirmed_receipt_message_id"),
                "confirmed_by": item.get("confirmed_by"),
                "confirmed_at": item.get("confirmed_at"),
            }
            savdo_ma_lumotlari[deal_key] = deal
            if deal["status"] == STATUS_PENDING:
                pending_deals[deal_key] = set(map(int, item.get("consented", [])))
            if deal["status"] == STATUS_PAYING:
                faol_savdolar.add(deal_key)
            if item.get("ended"):
                ended_deals[deal_key] = set(map(int, item.get("ended", [])))
            if deal["ratings"]:
                trade_ratings[deal_key] = deal["ratings"]
        if savdo_ma_lumotlari:
            next_trade_number = max(next_trade_number, max(key[1] for key in savdo_ma_lumotlari) + 1)
        for invite in trade_invites.values():
            if invite.get("trade_number") is not None:
                next_trade_number = max(next_trade_number, int(invite["trade_number"]) + 1)
        migrated = False
        for invite in trade_invites.values():
            if invite.get("trade_number") is None:
                invite["trade_number"] = next_trade_number
                next_trade_number += 1
                migrated = True
        if migrated and not save_state():
            raise RuntimeError("Taklif raqamlarini saqlab bo‘lmadi.")
        logging.info("Savdo holati diskdan yuklandi: %s ta savdo", len(savdo_ma_lumotlari))
    except Exception as e:
        logging.error("SAVDO HOLATINI YUKLASH XATOSI: %s", e)

def save_state():
    try:
        deals = []
        for (chat_id, trade_number), deal in savdo_ma_lumotlari.items():
            deals.append({
                "chat_id": chat_id,
                "trade_number": trade_number,
                "sotuvchi_id": deal["sotuvchi_id"],
                "oluvchi_id": deal["oluvchi_id"],
                "status": deal["status"],
                "created_at": deal.get("created_at", 0),
                "ended_at": deal.get("ended_at"),
                "ended_by": deal.get("ended_by"),
                "message_id": deal.get("message_id"),
                "payment_message_id": deal.get("payment_message_id"),
                "price": deal.get("price"),
                "service_fee": deal.get("service_fee"),
                "total": deal.get("total"),
                "ratings": deal.get("ratings", {}),
                "created_by": deal.get("created_by"),
                "requires_consent": deal.get("requires_consent", True),
                "invite_token": deal.get("invite_token"),
                "admin_tracking": deal.get("admin_tracking", False),
                "temporary_admins": deal.get("temporary_admins", []),
                "preserved_admins": deal.get("preserved_admins", []),
                "confirmed_receipt_message_id": deal.get("confirmed_receipt_message_id"),
                "confirmed_by": deal.get("confirmed_by"),
                "confirmed_at": deal.get("confirmed_at"),
                "consented": list(pending_deals.get((chat_id, trade_number), set())),
                "ended": list(ended_deals.get((chat_id, trade_number), set())),
            })
        data = {
            "next_trade_number": next_trade_number,
            "deals": deals,
            "known_users": known_users,
            "known_groups": known_groups,
            "allowed_groups": sorted(allowed_groups),
            "blocked_groups": list(blocked_groups),
            "trade_invites": trade_invites,
            "group_warnings": group_warnings,
        }
        temp_path = state_path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temp_path.replace(state_path)
        return True
    except Exception as e:
        logging.error("SAVDO HOLATINI SAQLASH XATOSI: %s", e)
        return False

def remember_user(chat_id: int, user: types.User):
    prefix = "private:" if chat_id > 0 else f"{chat_id}:"
    stale_keys = [key for key, value in known_users.items() if key.startswith(prefix) and value == user.id]
    for key in stale_keys:
        known_users.pop(key, None)
    changed = bool(stale_keys)
    if user.username:
        key = f"{prefix}{user.username.lower()}"
        if known_users.get(key) != user.id:
            known_users[key] = user.id
            changed = True
    name_key = f"{prefix}name:{user.id}"
    first_name = (user.first_name or "").strip()
    if first_name and known_users.get(name_key) != first_name:
        known_users[name_key] = first_name
        changed = True
    if changed:
        save_state()


def remember_group(chat: types.Chat):
    if chat.type not in ("group", "supergroup") or chat.id not in allowed_groups:
        return
    key = str(chat.id)
    info = dict(known_groups.get(key, {}))
    info.update(title=chat.title or str(chat.id), username=chat.username)
    if known_groups.get(key) != info:
        known_groups[key] = info
        save_state()

def command_parts(message: types.Message) -> list[str]:
    """Buyruq ichidagi bosiladigan foydalanuvchi havolalarini ID/username tokeniga aylantiradi."""
    text = message.text or ""
    replacements = []
    for entity in message.entities or []:
        if entity.type not in ("text_mention", "text_link"):
            continue
        start_units = entity.offset
        end_units = entity.offset + entity.length
        start = end = 0
        units = 0
        for index, char in enumerate(text):
            if units == start_units:
                start = index
            if units >= end_units:
                end = index
                break
            units += len(char.encode("utf-16-le")) // 2
        else:
            end = len(text)
        replacement = None
        if entity.user:
            replacement = str(entity.user.id)
        elif entity.url:
            linked_id = re.search(r"tg://user\?id=(\d+)", entity.url)
            linked_username = re.search(r"(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z0-9_]{5,})", entity.url, re.IGNORECASE)
            if linked_id:
                replacement = linked_id.group(1)
            elif linked_username:
                replacement = "@" + linked_username.group(1)
        if replacement:
            replacements.append((start, end, replacement))
    for start, end, replacement in sorted(replacements, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text.split()

async def resolve_user_id(token: str, message: types.Message, mention_index: int = 0, chat_id: int | None = None) -> int:
    lookup_chat_id = chat_id if chat_id is not None else message.chat.id
    token = token.strip()
    if token.isdigit():
        return int(token)
    tg_link = re.search(r"tg://user\?id=(\d+)", token)
    if tg_link:
        return int(tg_link.group(1))

    username_match = re.search(r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/([A-Za-z0-9_]{5,})(?:/[^\s]*)?(?:\?.*)?/?$", token, re.IGNORECASE)
    username = username_match.group(1) if username_match else token.lstrip("@")
    username_key = f"{lookup_chat_id}:{username.lower()}"
    text = message.text or ""
    encoded_text = text.encode("utf-16-le")
    for entity in message.entities or []:
        start = entity.offset * 2
        end = (entity.offset + entity.length) * 2
        entity_text = encoded_text[start:end].decode("utf-16-le", errors="ignore")
        if entity_text == token and entity.url:
            linked_id = re.search(r"tg://user\?id=(\d+)", entity.url)
            if linked_id:
                return int(linked_id.group(1))
            linked_username = re.search(r"(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z0-9_]{5,})", entity.url, re.IGNORECASE)
            if linked_username:
                linked_key = f"{lookup_chat_id}:{linked_username.group(1).lower()}"
                if linked_key in known_users:
                    return int(known_users[linked_key])
    matching_users = []
    for entity in message.entities or []:
        if not entity.user:
            continue
        start = entity.offset * 2
        end = (entity.offset + entity.length) * 2
        entity_text = encoded_text[start:end].decode("utf-16-le", errors="ignore")
        if entity_text == token or (entity.user.username or "").lower() == username.lower():
            matching_users.append(entity.user)
    if matching_users:
        chosen = matching_users[min(mention_index, len(matching_users) - 1)]
        return chosen.id
    if username_key in known_users:
        return int(known_users[username_key])
    private_key = f"private:{username.lower()}"
    if private_key in known_users:
        return int(known_users[private_key])
    if username_match or token.startswith("@"):
        try:
            members = await bot.get_chat_administrators(lookup_chat_id)
            for member in members:
                if (member.user.username or "").lower() == username.lower():
                    return member.user.id
        except Exception as e:
            logging.debug("Admin username qidiruvi bajarilmadi: %s", e)
    display_name = html.escape(token)
    raise ValueError(
        "⚠️ OGOHLANTIRISH\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖\n\n"
        f"🧑‍💼 Foydalanuvchi: {display_name}\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖\n\n"
        "💫 Savdoda ishtirok etish uchun oldin bu bot orqali savdo qilgan bo‘lishingiz "
        "yoki ID’ingizni @sayyax_garant ga yuborishingiz lozim."
    )

async def is_group_member(chat_id: int, user_id: int) -> bool:
    """Check that the resolved participant is currently in this trade group."""
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        if member.status == "restricted":
            return bool(getattr(member, "is_member", False))
        return member.status not in ("left", "kicked")
    except Exception as e:
        logging.info("Guruh a'zoligi tekshirilmadi (chat=%s user=%s): %s", chat_id, user_id, e)
        return False

load_state()
# ^ --- BOT SOZLAMMALARI --- ^
async def is_trade_admin(chat_id: int, user_id: int) -> bool:
    """Telegram guruhidagi maqomdan mustaqil, faqat .env ruxsatini tekshiradi."""
    return user_id in ADMINS


async def bot_can_manage_trades(chat_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, (await bot.get_me()).id)
        return member.status == "administrator" and getattr(member, "can_promote_members", False)
    except Exception as exc:
        logging.warning("Botning guruhdagi huquqlari tekshirilmadi (chat=%s): %s", chat_id, exc)
        return False


async def require_bot_admin(message: types.Message) -> bool:
    return bool(not message.sender_chat and message.from_user and message.from_user.id in ADMINS)
async def promote_trade_user(chat_id: int, user_id: int, custom_title: str):
    """Savdo qatnashchisiga faqat adminlik maqomini beradi, qo‘shimcha huquqlarsiz."""
    promoted = False
    try:
        from aiogram.methods import PromoteChatMember
        await bot(PromoteChatMember(
            chat_id=chat_id,
            user_id=user_id,
            **{flag: flag == "can_manage_chat" for flag in TRADE_ADMIN_FLAGS},
        ))
        promoted = True
        await bot.set_chat_administrator_custom_title(
            chat_id=chat_id,
            user_id=user_id,
            custom_title=custom_title,
        )
        return True, None
    except Exception as e:
        # Unvon berilmasa, savdo uchun vaqtincha berilgan adminlikni qoldirmaymiz.
        if promoted:
            await demote_trade_user(chat_id, user_id)
        logging.error(f"ADMIN QILISH XATOLIGI: {e}")
        return False, str(e)

async def demote_trade_user(chat_id: int, user_id: int):
    """Bot bergan adminlik huquqlarini olib tashlaydi."""
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        if member.status not in ("administrator", "creator"):
            return True
        if member.status == "creator" or not getattr(member, "can_be_edited", False):
            logging.warning("Bot bu qatnashchining adminligini o‘zgartira olmaydi (chat=%s user=%s)", chat_id, user_id)
            return False
        try:
            await bot.set_chat_administrator_custom_title(chat_id, user_id, custom_title="")
        except Exception as exc:
            # Unvonni tahrirlash xatosi adminlikni olishga to‘sqinlik qilmasin.
            logging.warning("Savdo unvonini oldindan tozalab bo‘lmadi (chat=%s user=%s): %s", chat_id, user_id, exc)
        from aiogram.methods import PromoteChatMember
        await bot(PromoteChatMember(
            chat_id=chat_id,
            user_id=user_id,
            **dict.fromkeys(TRADE_ADMIN_FLAGS, False),
        ))
        for attempt in range(3):
            current = await bot.get_chat_member(chat_id, user_id)
            if current.status not in ("administrator", "creator"):
                return True
            if attempt < 2:
                await asyncio.sleep(0.15)
        logging.error("Telegram so‘rovidan keyin ham adminlik qolgan (chat=%s user=%s)", chat_id, user_id)
        return False
    except Exception as e:
        logging.error(f"ADMINLIKDAN OLISH XATOLIGI: {e}")
        return False
async def get_user_info(user_id: int) -> str:
    """Ismni Telegram profiliga bosiladigan havola qilib qaytaradi."""
    prefix = f"name:{user_id}"
    name = next((value for key, value in known_users.items() if key.endswith(prefix)), None)
    if not name:
        try:
            user = await bot.get_chat(user_id)
            name = (user.first_name or "").strip()
        except Exception:
            name = None
    label = html.escape(name or "Foydalanuvchi")
    return f"<a href='tg://user?id={user_id}'>{label}</a>"
async def grant_permissions(chat_id: int, oluvchi_id: int, sotuvchi_id: int, trade_number: int, message: types.Message):
    """Savdo roziligi tasdiqlangach sotuvchi va oluvchiga adminlik beradi."""
    if oluvchi_id == sotuvchi_id:
        return False
    deal = savdo_ma_lumotlari.get((chat_id, trade_number))
    if deal is None:
        return False
    planned = []
    preserved = set(deal.get("preserved_admins", []))
    for user_id, title in ((oluvchi_id, f"OLUVCHI #{trade_number}"), (sotuvchi_id, f"SOTUVCHI #{trade_number}")):
        member = await bot.get_chat_member(chat_id, user_id)
        if member.status in ("creator", "administrator"):
            # Doimiy administratorning huquqlari va unvoniga tegmaymiz.
            if user_id not in deal.get("temporary_admins", []):
                preserved.add(user_id)
            continue
        if member.status in ("left", "kicked") or (member.status == "restricted" and not getattr(member, "is_member", False)):
            return False
        planned.append((user_id, title))
    managed = set(deal.get("temporary_admins", []))
    managed.update(user_id for user_id, _ in planned)
    deal.update(admin_tracking=True, temporary_admins=sorted(managed), preserved_admins=sorted(preserved))
    if not save_state():
        return False
    for user_id, title in planned:
        ok, error = await promote_trade_user(chat_id, user_id, title)
        if not ok:
            logging.error("Qatnashchiga vaqtinchalik adminlik berilmadi (user=%s): %s", user_id, error)
            for managed_id in list(managed):
                if await demote_trade_user(chat_id, managed_id):
                    managed.discard(managed_id)
            deal["temporary_admins"] = sorted(managed)
            save_state()
            return False
    return True
async def collect_trade_admins(chat_id: int, trade_number: int, deal: dict) -> set[int]:
    """Yozuvdagi yoki aynan shu savdo unvoni bilan qolgan vaqtinchalik adminlarni topadi."""
    managed = set(map(int, deal.get("temporary_admins", [])))
    preserved = set(map(int, deal.get("preserved_admins", [])))
    for user_id, title in (
        (deal["oluvchi_id"], f"OLUVCHI #{trade_number}"),
        (deal["sotuvchi_id"], f"SOTUVCHI #{trade_number}"),
    ):
        if user_id in preserved:
            managed.discard(user_id)
            continue
        other_active = any(
            key[0] == chat_id and key[1] != trade_number
            and other.get("status") not in TERMINAL_TRADE_STATUSES
            and user_id in (other.get("oluvchi_id"), other.get("sotuvchi_id"))
            for key, other in savdo_ma_lumotlari.items()
        )
        if other_active:
            managed.discard(user_id)
            continue
        member = await bot.get_chat_member(chat_id, user_id)
        if member.status == "creator":
            managed.discard(user_id)
            continue
        if (member.status == "administrator" and getattr(member, "can_be_edited", False)
                and getattr(member, "custom_title", None) == title
                and not getattr(member, "can_promote_members", False)):
            managed.add(user_id)
    return managed


async def revoke_permissions(chat_id: int, oluvchi_id: int, sotuvchi_id: int, trade_number: int, message: types.Message | None):
    """OLUVCHI VA SOTUVCHIDAN ADMINLIK OLINDI VA ADMINLARGA XABAR YUBORILDI"""
    oluvchi_info = await get_user_info(oluvchi_id)
    sotuvchi_info = await get_user_info(sotuvchi_id)
    deal = savdo_ma_lumotlari[(chat_id, trade_number)]
    try:
        managed = await collect_trade_admins(chat_id, trade_number, deal)
    except Exception as exc:
        logging.warning("Savdo adminligi tekshirilmadi (chat=%s trade=%s): %s", chat_id, trade_number, exc)
        return False
    # Unvonni tozalashdan oldin topilgan huquqlar saqlansin: uzilishdan keyin ham qayta olinadi.
    deal.update(admin_tracking=True, temporary_admins=sorted(managed))
    if not save_state():
        return False
    owned = set(managed)
    oluvchi_success = oluvchi_id not in managed or await demote_trade_user(chat_id, oluvchi_id)
    sotuvchi_success = sotuvchi_id not in managed or await demote_trade_user(chat_id, sotuvchi_id)
    if oluvchi_success:
        managed.discard(oluvchi_id)
    if sotuvchi_success:
        managed.discard(sotuvchi_id)
    deal.update(admin_tracking=True, temporary_admins=sorted(managed))
    saved = save_state()
    text = f"⬇️ <b>SAVDO #{trade_number}: ADMINLIK HOLATI</b>\n\n"
    if oluvchi_success:
        text += (
            f"✅ <b>OLUVCHI</b> {oluvchi_info}: vaqtinchalik adminlik olindi.\n" if oluvchi_id in owned else
            f"⚪️ <b>OLUVCHI</b> {oluvchi_info}: mavjud huquqlari o‘zgartirilmadi.\n"
        )
    else:
        text += f"⚠️ OLUVCHIDAN ADMINLIK OLISHDA XATOLIK!\n"
    if sotuvchi_success:
        text += (
            f"✅ <b>SOTUVCHI</b> {sotuvchi_info}: vaqtinchalik adminlik olindi.\n" if sotuvchi_id in owned else
            f"⚪️ <b>SOTUVCHI</b> {sotuvchi_info}: mavjud huquqlari o‘zgartirilmadi.\n"
        )
    else:
        text += f"⚠️ SOTUVCHIDAN ADMINLIK OLISHDA XATOLIK!\n"
    for admin_id in ADMINS:
        try:
            await bot.send_message(admin_id, text)
        except Exception as e:
            logging.warning(f"Admin ID {admin_id} ga xabar yuborilmadi: {e}")
    return oluvchi_success and sotuvchi_success and saved


async def repair_finished_trade_admins():
    """Restartda oldingi yakunlangan savdolardan qolgan vaqtinchalik huquqlarni tekshiradi."""
    for (chat_id, trade_number), deal in list(savdo_ma_lumotlari.items()):
        if chat_id not in allowed_groups or deal.get("status") not in TERMINAL_TRADE_STATUSES:
            continue
        async with group_locks.setdefault(chat_id, asyncio.Lock()):
            try:
                managed = await collect_trade_admins(chat_id, trade_number, deal)
                if managed:
                    await revoke_permissions(chat_id, deal["oluvchi_id"], deal["sotuvchi_id"], trade_number, None)
            except Exception as exc:
                logging.warning("Eski savdo huquqlarini tozalash bajarilmadi (chat=%s trade=%s): %s", chat_id, trade_number, exc)
# --- SAVDONI BEKOR QILISH ---
async def timeout_cancel(chat_id: int, trade_number: int, wait_seconds: float = 600):
    """10 daqiqa ichida rozilik bermasa savdoni bekor qiladi"""
    await asyncio.sleep(wait_seconds)
    async with group_locks.setdefault(chat_id, asyncio.Lock()):
        if chat_id not in allowed_groups:
            return
        deal_key = (chat_id, trade_number)
        deal = savdo_ma_lumotlari.get(deal_key)
        if deal_key in pending_deals and deal and deal.get("status") == STATUS_PENDING:
            del pending_deals[deal_key]
            deal["status"] = "Bekor qilindi"
            deal["ended_at"] = time.time()
            save_state()
            await bot.send_message(
                chat_id,
                f"⏳ <b>SAVDO #{trade_number} BEKOR QILINDI</b>\n❌ 10 daqiqada ikkala tomon rozilik bermadi.")


async def activate_trade(message: types.Message, deal_key: tuple[int, int], edit_consent: bool = False):
    """Admin ochgan va ikki tomon tasdiqlagan savdolar uchun yagona boshlash yo‘li.

    Guruh yangilanishlari middleware qulfi ichida ketma-ket bajariladi.
    """
    chat_id, trade_number = deal_key
    deal = savdo_ma_lumotlari[deal_key]
    if deal["status"] not in (STATUS_PENDING, STATUS_STARTING):
        return
    previous_status = deal["status"]
    consented = pending_deals.pop(deal_key, None)
    deal["status"] = STATUS_STARTING
    if not save_state():
        deal["status"] = previous_status
        if consented is not None:
            pending_deals[deal_key] = consented
        raise RuntimeError("Savdoni boshlash holatini saqlab bo‘lmadi.")
    try:
        promoted = await grant_permissions(
            chat_id, deal["oluvchi_id"], deal["sotuvchi_id"], trade_number, message,
        )
    except Exception:
        deal["status"] = "Adminlikni olishda xatolik"
        save_state()
        raise
    deal["status"] = STATUS_PAYING if promoted else "Adminlikda xatolik"
    if promoted:
        faol_savdolar.add(deal_key)
    if not save_state():
        raise RuntimeError("Savdo holatini saqlab bo‘lmadi. Admin /holat orqali holatni tekshirsin.")
    if not promoted:
        await bot.send_message(chat_id, "⚠️ Savdo boshlanmadi. Bot huquqlarini tekshiring; admin /tugatish orqali xatoli savdoni yopishi mumkin.")
        return
    text = (
        f"✨ <b>SAVDO #{trade_number} 🔵 BOSHLASHDA</b>\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
        f"🧑‍💼 Sotuvchi: {await get_user_info(deal['sotuvchi_id'])}\n"
        f"🛒 Oluvchi: {await get_user_info(deal['oluvchi_id'])}\n"
        f"💵 Narx: {format_amount(deal['price'])} so‘m\n"
        f"💼 Xizmat haqi: {format_amount(deal['service_fee'])} so‘m\n"
        f"💳 To‘lanishi kerak: {format_amount(deal['total'])} so‘m\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
        "🎉 Savdo muvaffaqiyatli boshlandi!\n"
        "📌 Har ikki tomon <a href='https://t.me/sayyax_support/49'>qoidalariga</a> rioya qiling."
    )
    if edit_consent:
        try:
            await message.edit_text(text, reply_markup=None)
        except Exception as exc:
            logging.warning("Rozilik xabari yangilanmadi: %s", exc)
            announcement = await bot.send_message(chat_id, text)
            deal["message_id"] = announcement.message_id
            save_state()
    else:
        announcement = await bot.send_message(chat_id, text)
        deal["message_id"] = announcement.message_id
        save_state()
    if PAYMENT_CARDS:
        cards_text = "\n".join(
            f"💳 <b>{html.escape(label)}:</b> <code>{html.escape(number)}</code>"
            + (f" - <i>{html.escape(name)}</i>" if name else "")
            + (f" - {html.escape(phone)}" if phone else "")
            for label, number, name, phone in PAYMENT_CARDS
        )
        payment_message = await bot.send_message(
            chat_id,
            f"✨ <b>SAVDO #{trade_number} 🟢 TO‘LOVDA</b>\n\n"
            "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
            f"🛒 Oluvchi: {await get_user_info(deal['oluvchi_id'])}\n\n"
            f"{cards_text}\n\n"
            "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
            f"📨 Tepadagi kartalardan biriga {format_amount(deal['total'])} so‘m o‘tkazing "
            "va to‘lov chekini ushbu guruhga yuborib @sayyax_garant ni belgilang."
        )
        deal["payment_message_id"] = payment_message.message_id
        save_state()
# --- SAVDO BOSHLANDI ROZIMISIZ TUGMASI ---
@dp.callback_query(F.data.startswith("savdo_start:"))
async def on_savdo_start_clicked(call: types.CallbackQuery):
    """ROZIMAN TUGMASI BOSILGANDA"""
    try:
        if not call.message or not call.message.chat or not call.from_user:
            await call.answer("Savdo xabari topilmadi.", show_alert=True)
            return
        parts = (call.data or "").split(":")
        if len(parts) != 2 or not parts[1].isdigit():
            await call.answer("Noto‘g‘ri tugma.", show_alert=True)
            return
        trade_number = int(parts[1])
        user_id = call.from_user.id
        deal_key = (call.message.chat.id, trade_number)
        deal = savdo_ma_lumotlari.get(deal_key)
        if deal_key not in pending_deals:
            await call.answer("⚠️ BU SAVDO TOPILMADI!", show_alert=True)
            return
        if not deal or deal.get("status") != STATUS_PENDING:
            await call.answer("Bu savdo endi tasdiqlanmaydi.", show_alert=True)
            return
        oluvchi_id = deal["oluvchi_id"]
        sotuvchi_id = deal["sotuvchi_id"]
        if user_id not in [oluvchi_id, sotuvchi_id]:
            await call.answer("⚠️ SIZ BU SAVDOGA TEGISHLI EMASSIZ!", show_alert=True)
            return
        remember_user(call.message.chat.id, call.from_user)
        if user_id in pending_deals[deal_key]:
            await call.answer("⏳ Siz allaqachon rozilik bildirgansiz.", show_alert=True)
            return
        pending_deals[deal_key].add(user_id)
        if not save_state():
            pending_deals[deal_key].discard(user_id)
            return await call.answer("Rozilikni saqlab bo‘lmadi. Qayta urinib ko‘ring.", show_alert=True)
        try:
            await call.answer("Rozilik qabul qilindi.")
        except Exception as exc:
            logging.warning("Rozilik callback javobi yuborilmadi: %s", exc)
        if len(pending_deals[deal_key]) == 2:
            try:
                await activate_trade(call.message, deal_key, edit_consent=True)
            except Exception as exc:
                if deal["status"] == STATUS_PENDING and deal_key in pending_deals:
                    pending_deals[deal_key].discard(user_id)
                    save_state()
                logging.exception("Savdo #%s boshlanmadi", trade_number)
                await call.message.answer(f"⚠️ Savdo #{trade_number}: {html.escape(str(exc))}")
            return
        if pending_deals[deal_key] == {oluvchi_id}:
            text = "🫱 OLUCHI ROZI"
        elif pending_deals[deal_key] == {sotuvchi_id}:
            text = "🫲 SOTUVCHI ROZI"
        new_markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=f"savdo_start:{trade_number}")]])
        await call.message.edit_reply_markup(reply_markup=new_markup)
    except Exception as e:
        await call.answer(f"⚠️ XATOLIK: {str(e)}", show_alert=True)
# --- SAVDONI BAHOLASH TUGMALARI ---
@dp.callback_query(F.data.startswith("savdo_rate:"))
async def on_trade_rating_clicked(call: types.CallbackQuery):
    try:
        if not call.message or not call.message.chat or not call.from_user:
            await call.answer("Savdo xabari topilmadi.", show_alert=True)
            return
        parts = (call.data or "").split(":")
        if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
            await call.answer("Noto‘g‘ri tugma.", show_alert=True)
            return
        trade_number = int(parts[1])
        rating = int(parts[2])
        if not 1 <= rating <= 5:
            await call.answer("Bahoni 1 dan 5 gacha tanlang.", show_alert=True)
            return
        user_id = call.from_user.id
        deal_key = (call.message.chat.id, trade_number)
        deal = savdo_ma_lumotlari.get(deal_key)
        if not deal:
            await call.answer("⚠️ SAVDO TOPILMADI!", show_alert=True)
            return
        oluvchi_id = deal["oluvchi_id"]
        sotuvchi_id = deal["sotuvchi_id"]
        if deal.get("status") not in TERMINAL_TRADE_STATUSES or deal.get("status") == "Bekor qilindi":
            await call.answer("Bu savdo hali yakunlanmagan.", show_alert=True)
            return
        if user_id not in [oluvchi_id, sotuvchi_id]:
            await call.answer("⚠️ SIZ BU SAVDOGA TEGISHLI EMASSIZ!", show_alert=True)
            return
        ratings = deal.setdefault("ratings", {})
        if str(user_id) in ratings:
            await call.answer("Siz bu savdoni allaqachon baholagansiz.", show_alert=True)
            return
        ratings[str(user_id)] = rating
        save_state()
        await call.answer(f"✅ {rating} yulduz bilan baholandi")
        if len(ratings) == 2:
            await call.message.edit_reply_markup(reply_markup=None)
    except Exception as e:
        await call.answer(f"⚠️ XATOLIK: {str(e)}", show_alert=True)


def admin_keyboard(rows: list[list[str | KeyboardButton]]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [item if isinstance(item, KeyboardButton) else KeyboardButton(text=item) for item in row]
            for row in rows
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def admin_home_keyboard() -> ReplyKeyboardMarkup:
    return admin_keyboard([[TRADE_START], [ADMIN_SETTINGS]])


def home_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    rows = [[TRADE_START]]
    if user_id in ADMINS:
        rows.append([ADMIN_SETTINGS])
    return admin_keyboard(rows)


def group_button_text(chat_id: int) -> str:
    info = known_groups.get(str(chat_id), {})
    title = info.get("title") or str(chat_id)
    marker = "🚫" if chat_id in blocked_groups else "👥"
    return f"{marker} {title[:45]} · {chat_id}"


async def create_trade(
    message: types.Message, chat_id: int, seller_id: int, buyer_id: int, price: int,
    *, created_by: int | None = None, trade_number: int | None = None, invite_token: str | None = None,
    service_fee: int | None = None,
    invite_participants: dict | None = None,
):
    """Guruh qulfi ichida, buyruq va shaxsiy suhbat uchun umumiy savdo yaratish."""
    global next_trade_number
    if chat_id not in allowed_groups or chat_id in blocked_groups:
        raise ValueError("Bu guruhda yangi savdo ochishga ruxsat yo‘q. Boshqa guruh tanlang.")
    if seller_id == buyer_id:
        raise ValueError("Ikki xil qatnashchi kiriting.")
    actor_id = created_by if created_by is not None else message.from_user.id
    started_by_admin = await is_trade_admin(chat_id, actor_id)
    invitation = trade_invites.get(invite_token) if invite_token else None
    invited_by_creator = bool(invitation and invitation.get("created_by") == actor_id
                              and invitation.get("chat_id") == chat_id
                              and invitation.get("status") == "waiting")
    if not started_by_admin and actor_id not in (seller_id, buyer_id) and not invited_by_creator:
        raise ValueError("Faqat o‘zingiz qatnashadigan savdoni ochishingiz mumkin.")
    if not await bot_can_manage_trades(chat_id):
        raise ValueError("Bot guruhda admin bo‘lishi va admin qo‘shish huquqiga ega bo‘lishi kerak.")
    for participant_id in (seller_id, buyer_id):
        if not await is_group_member(chat_id, participant_id):
            raise ValueError(f"ID {participant_id} tanlangan guruhda yo‘q. Ikkala qatnashchi ham guruhga qo‘shilishi kerak.")
    if chat_id not in allowed_groups or chat_id in blocked_groups:
        raise ValueError("Bu guruhda yangi savdo ochishga ruxsat yo‘q. Boshqa guruh tanlang.")
    for (_, existing_number), deal in savdo_ma_lumotlari.items():
        if deal.get("status") not in TERMINAL_TRADE_STATUSES and (
            seller_id in (deal["sotuvchi_id"], deal["oluvchi_id"])
            or buyer_id in (deal["sotuvchi_id"], deal["oluvchi_id"])
        ):
            raise ValueError(f"Qatnashchilardan biri allaqachon SAVDO #{existing_number} da qatnashmoqda.")
    # Yuqoridagi awaitlardan so‘ng bandlik tekshiruvi va yozuv ajratish oralig‘ida await yo‘q.
    if invitation and (invitation.get("status") != "waiting" or invitation["expires_at"] <= time.time()):
        raise ValueError("Taklif bekor qilingan yoki muddati tugagan.")
    if trade_number is None:
        trade_number = next_trade_number
        next_trade_number += 1
    deal_key = (chat_id, trade_number)
    if deal_key in savdo_ma_lumotlari:
        raise ValueError("Bu savdo allaqachon ochilgan.")
    if service_fee is None:
        service_fee = calculate_service_fee(price)
    deal = {
        "sotuvchi_id": seller_id, "oluvchi_id": buyer_id,
        "status": STATUS_STARTING,
        "created_at": time.time(), "price": price,
        "service_fee": service_fee, "total": price + service_fee,
        "created_by": actor_id, "requires_consent": False,
        "invite_token": invite_token,
        "admin_tracking": True, "temporary_admins": [],
        "preserved_admins": [],
    }
    previous_invite = None
    if invite_token:
        previous_invite = dict(trade_invites[invite_token])
        trade_invites[invite_token].update(
            status="joined", joined_by=buyer_id if seller_id == actor_id else seller_id,
            trade_number=trade_number,
        )
        if invite_participants is not None:
            trade_invites[invite_token]["participants"] = invite_participants
    savdo_ma_lumotlari[deal_key] = deal
    if not save_state():
        savdo_ma_lumotlari.pop(deal_key, None)
        pending_deals.pop(deal_key, None)
        if previous_invite is not None:
            trade_invites[invite_token] = previous_invite
        raise ValueError("Savdoni saqlab bo‘lmadi. Qayta urinib ko‘ring.")
    if invite_token:
        await disable_invite_buttons(invite_token)
    await activate_trade(message, deal_key)
    return deal_key


def trade_group_ids() -> list[int]:
    return sorted(
        allowed_groups - blocked_groups,
        key=lambda cid: known_groups.get(str(cid), {}).get("title", "").lower(),
    )


def wizard_keyboard(rows=None):
    return admin_keyboard((rows or []) + [[ADMIN_BACK, TRADE_CANCEL]])


def active_invite(user_id: int):
    return next((
        (token, invite) for token, invite in trade_invites.items()
        if invite["created_by"] == user_id and invite["status"] == "waiting"
        and invite["expires_at"] > time.time()
    ), None)


def find_trade_invite(token: str):
    if token in trade_invites:
        return token, None
    for root, invite in trade_invites.items():
        for role, role_token in invite.get("role_tokens", {}).items():
            if token == role_token:
                return root, role
    return None, None


def new_invite_token() -> str:
    while True:
        token = secrets.token_urlsafe(18)
        if find_trade_invite(token)[0] is None:
            return token


async def show_invite_link(message: types.Message, token: str, user_id: int):
    invite = trade_invites[token]
    username = (await bot.get_me()).username
    if not username:
        raise RuntimeError("Bot username aniqlanmadi.")
    title = known_groups.get(str(invite["chat_id"]), {}).get("title") or str(invite["chat_id"])
    group_url = await get_trade_group_url(invite["chat_id"])
    fee = invite.get("service_fee")
    if fee is None:
        fee = calculate_service_fee(invite["price"])
    header = f"✨ SAVDO #{invite['trade_number']} ⚪️ CHAQIRUVDA"
    link = f"https://t.me/{username}?start=join_{token}"
    def body(formatted=False):
        label = html.escape(title) if formatted else title
        if group_url:
            label = f'<a href="{html.escape(group_url, quote=True)}">{label}</a>' if formatted else f"{title} ({group_url})"
        return (
            "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
            f"💵 Narx: {format_amount(invite['price'])} so‘m\n"
            f"💼 Xizmat haqi: {format_amount(fee)} so‘m\n"
            f"💳 To‘lanishi kerak: {format_amount(invite['price'] + fee)} so‘m\n"
            f"👥 Savdo guruh: {label}\n\n"
            "➖➖➖➖➖➖➖➖➖➖➖➖\n\n"
            "🕰 Havola 30 daqiqa amal qiladi. 🤝 Havolani savdo uchun foydalanuvchilarga yuboring.\n\n"
            f"{link}"
        )
    shared_text = f"{header}\n\n{body()}"
    share_url = "https://t.me/share/url?" + urlencode({"url": "", "text": shared_text})
    sent = await message.answer(
        f"<b>{header}</b>\n\n{body(True)}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="📤 Sherikka yuborish", url=share_url),
        ], [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"invite_cancel:{token}")]]),
        disable_web_page_preview=True,
    )
    invite.setdefault("cards", []).append({"chat_id": sent.chat.id, "message_id": sent.message_id})
    if not save_state():
        logging.warning("Taklif xabari manzili saqlanmadi (trade=%s)", invite["trade_number"])
    if invite["status"] != "waiting" or invite["expires_at"] <= time.time():
        await disable_invite_buttons(token)


async def disable_invite_buttons(token: str):
    """Barcha yuborilgan asl taklif kartalaridan ikkala tugmani olib tashlaydi."""
    for card in trade_invites[token].get("cards", []):
        try:
            await bot.edit_message_reply_markup(chat_id=card["chat_id"], message_id=card["message_id"],
                                                reply_markup=InlineKeyboardMarkup(inline_keyboard=[]))
        except Exception as exc:
            logging.warning("Taklif tugmalarini o‘chirib bo‘lmadi: %s", exc)


async def cancel_invite(token: str, user_id: int) -> str:
    async with invite_locks.setdefault(token, asyncio.Lock()):
        invite = trade_invites.get(token)
        if not invite or invite["created_by"] != user_id:
            return "Bu taklifni faqat uni yaratgan foydalanuvchi bekor qila oladi."
        if invite["status"] != "waiting" or invite["expires_at"] <= time.time():
            await disable_invite_buttons(token)
            return "Bu taklif allaqachon yopilgan."
        invite["status"] = "cancelled"
        if not save_state():
            invite["status"] = "waiting"
            return "Taklifni bekor qilishni saqlab bo‘lmadi. Qayta urinib ko‘ring."
        await disable_invite_buttons(token)
        return "Taklif havolasi bekor qilindi."


@dp.callback_query(F.data.startswith("invite_cancel:"))
async def cancel_invite_callback(call: types.CallbackQuery):
    if not call.message or call.message.chat.type != "private":
        return
    token = (call.data or "").split(":", 1)[1]
    text = await cancel_invite(token, call.from_user.id)
    await call.answer(text, show_alert=True)


async def get_trade_group_url(chat_id: int) -> str | None:
    info = known_groups.get(str(chat_id), {})
    if info.get("username"):
        return f"https://t.me/{info['username']}"
    if info.get("invite_link"):
        return info["invite_link"]
    try:
        chat = await bot.get_chat(chat_id)
        url = f"https://t.me/{chat.username}" if chat.username else getattr(chat, "invite_link", None)
        if not url:
            created = await bot.create_chat_invite_link(chat_id, name="Savdo bot")
            url = created.invite_link
        updated = dict(info)
        updated.update(title=chat.title or str(chat_id), username=chat.username, invite_link=url)
        known_groups[str(chat_id)] = updated
        save_state()
        return url
    except Exception as exc:
        logging.warning("Savdo guruhi havolasini olish imkoni bo‘lmadi (chat=%s): %s", chat_id, exc)
        return None


async def create_invite(message: types.Message, draft: dict):
    global next_trade_number
    user_id = message.from_user.id
    chat_id = draft["chat_id"]
    is_admin_invite = user_id in ADMINS
    if is_admin_invite and user_id not in ADMINS:
        raise ValueError("Admin savdosini faqat bot adminlari ochishi mumkin.")
    if chat_id not in allowed_groups or chat_id in blocked_groups:
        raise ValueError("Bu guruhda yangi savdo ochishga ruxsat yo‘q.")
    if not await bot_can_manage_trades(chat_id):
        raise ValueError("Bot guruhda admin bo‘lishi va admin qo‘shish huquqiga ega bo‘lishi kerak.")
    if not is_admin_invite and not await is_group_member(chat_id, user_id):
        raise ValueError("Avval tanlangan guruhga qo‘shiling, so‘ng qayta urinib ko‘ring.")
    if chat_id not in allowed_groups or chat_id in blocked_groups:
        raise ValueError("Bu guruhda yangi savdo ochishga ruxsat yo‘q.")
    existing = active_invite(user_id)
    if existing:
        return existing[0]
    if not is_admin_invite and any(
        deal["status"] not in TERMINAL_TRADE_STATUSES and user_id in (deal["sotuvchi_id"], deal["oluvchi_id"])
        for deal in savdo_ma_lumotlari.values()
    ):
        raise ValueError("Sizda yopilmagan savdo bor. Avval uni yakunlang yoki admin orqali bekor qiling.")
    service_fee = calculate_service_fee(draft["price"])
    token = new_invite_token()
    now = time.time()
    trade_number = next_trade_number
    next_trade_number += 1
    trade_invites[token] = {
        "trade_number": trade_number,
        "chat_id": chat_id, "created_by": user_id,
        "mode": "open", "participants": {},
        "creator_role": None, "price": draft["price"],
        "service_fee": service_fee,
        "created_at": now, "expires_at": now + INVITE_TTL_SECONDS, "status": "waiting",
    }
    if not save_state():
        trade_invites.pop(token, None)
        raise ValueError("Taklif havolasini saqlab bo‘lmadi. Qayta urinib ko‘ring.")
    return token


async def join_open_invite(message: types.Message, user: types.User, token: str, role: str | None = None):
    """Havola faqat menyuni ochadi; rol tugmasi bosilganda qatnashchi saqlanadi."""
    async with invite_locks.setdefault(token, asyncio.Lock()):
        invite = trade_invites[token]
        if invite["status"] == "joined":
            invite_role_choices.pop(user.id, None)
            text = (f"✅ SAVDO #{invite['trade_number']} ga qo‘shilgansiz. Savdo guruhda."
                    if user.id in invite.get("participants", {}).values() else "Bu savdoda ikkala rol band.")
            return await message.answer(text, reply_markup=home_keyboard(user.id))
        if invite["status"] != "waiting" or invite["expires_at"] <= time.time():
            invite_role_choices.pop(user.id, None)
            return await message.answer("Taklif bekor qilingan yoki muddati tugagan.", reply_markup=home_keyboard(user.id))
        chat_id = invite["chat_id"]
        if user.is_bot or chat_id not in allowed_groups or chat_id in blocked_groups:
            invite_role_choices.pop(user.id, None)
            return await message.answer("Bu savdoga hozir qo‘shilib bo‘lmaydi.", reply_markup=home_keyboard(user.id))
        participants = invite.get("participants", {})
        if user.id in participants.values():
            invite_role_choices.pop(user.id, None)
            return await message.answer("✅ Rolingiz saqlangan. Ikkinchi qatnashchi kutilmoqda.", reply_markup=home_keyboard(user.id))
        trade_drafts.pop(user.id, None)
        admin_history_inputs.pop(user.id, None)
        admin_waiting_group.discard(user.id)
        admin_selected_group.pop(user.id, None)
        invite_role_choices[user.id] = token
        available = [r for r in ("buyer", "seller") if r not in participants]
        keyboard = admin_keyboard([[TRADE_BUYER if r == "buyer" else TRADE_SELLER] for r in available] + [[ADMIN_BACK]])
        keyboard.one_time_keyboard = False
        keyboard.input_field_placeholder = "Pastdagi tugmadan rolingizni tanlang"
        if role is None or role not in available:
            notice = "⚠️ Siz tanlagan rolni boshqa qatnashchi egalladi.\n\n" if role is not None else ""
            if len(available) == 2:
                description = (
                    "Savdoda kim sifatida qatnashasiz?\n\n"
                    "🛒 <b>Oluvchi</b> — mahsulot yoki xizmatni sotib olasiz.\n"
                    "🧑‍💼 <b>Sotuvchi</b> — mahsulot yoki xizmatni sotasiz."
                )
            else:
                remaining = "🛒 Oluvchi" if available[0] == "buyer" else "🧑‍💼 Sotuvchi"
                occupied = "Sotuvchi" if available[0] == "buyer" else "Oluvchi"
                description = f"{occupied} roli band.\nSiz uchun bo‘sh rol: <b>{remaining}</b>."
            return await message.answer(
                f"🤝 <b>SAVDO #{invite['trade_number']} · ROL TANLASH</b>\n\n{notice}{description}\n\n"
                "👇 Pastdagi tugmani bosib qo‘shiling.\nIkkala tomon rolini tanlagach, savdo guruhda boshlanadi.",
                reply_markup=keyboard,
            )
        async with group_locks.setdefault(chat_id, asyncio.Lock()):
            if not await is_group_member(chat_id, user.id):
                url = await get_trade_group_url(chat_id)
                rows = [[InlineKeyboardButton(text="👥 Guruhga qo‘shilish", url=url)]] if url else []
                rows.append([InlineKeyboardButton(text="🔄 A’zolikni qayta tekshirish", callback_data=f"invite_join:{token}")])
                return await message.answer("Avval savdo guruhiga qo‘shiling, so‘ng qayta tekshirib rolni tanlang.", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
            if any(deal["status"] not in TERMINAL_TRADE_STATUSES
                   and user.id in (deal["sotuvchi_id"], deal["oluvchi_id"])
                   for deal in savdo_ma_lumotlari.values()):
                return await message.answer("Sizda yopilmagan savdo bor. Avval uni yakunlang.", reply_markup=keyboard)
            if invite["expires_at"] <= time.time() or chat_id not in allowed_groups or chat_id in blocked_groups:
                invite_role_choices.pop(user.id, None)
                return await message.answer("Taklif muddati tugagan yoki guruh yopilgan.", reply_markup=home_keyboard(user.id))
            candidates = {**participants, role: user.id}
            if len(candidates) == 1:
                invite["participants"] = candidates
                if not save_state():
                    invite["participants"] = participants
                    return await message.answer("Rolni saqlab bo‘lmadi. Qayta urinib ko‘ring.", reply_markup=keyboard)
                invite_role_choices.pop(user.id, None)
                return await message.answer("✅ Rolingiz saqlandi. Ikkinchi qatnashchi kutilmoqda.", reply_markup=home_keyboard(user.id))
            try:
                key = await create_trade(
                    message, chat_id, candidates["seller"], candidates["buyer"], invite["price"],
                    created_by=invite["created_by"], invite_token=token,
                    trade_number=invite["trade_number"], service_fee=invite.get("service_fee"),
                    invite_participants=candidates,
                )
            except ValueError as exc:
                return await message.answer(html.escape(str(exc)), reply_markup=keyboard)
            except Exception:
                logging.exception("Tanlangan rollar bilan savdo ochilmadi")
                return await message.answer("Savdo holatini admin bilan tekshiring yoki havolani qayta oching.", reply_markup=home_keyboard(user.id))
        invite_role_choices.pop(user.id, None)
        text = f"✅ SAVDO #{key[1]} ga qo‘shildingiz."
        if savdo_ma_lumotlari[key]["status"] == "Adminlikda xatolik":
            text += " Adminlik berilmadi. Bot huquqlarini admin tekshirsin."
        await message.answer(text, reply_markup=home_keyboard(user.id))


@dp.message(F.chat.type == "private", F.text.in_({TRADE_BUYER, TRADE_SELLER, ADMIN_BACK}),
            lambda message: bool(message.from_user and message.from_user.id in invite_role_choices))
async def choose_invite_role(message: types.Message):
    user_id = message.from_user.id
    token = invite_role_choices[user_id]
    if message.text == ADMIN_BACK:
        invite_role_choices.pop(user_id, None)
        return await message.answer("Asosiy menyu:", reply_markup=home_keyboard(user_id))
    role = "buyer" if message.text == TRADE_BUYER else "seller"
    await join_open_invite(message, message.from_user, token, role)


async def join_trade_invite(message: types.Message, user: types.User, token: str):
    root_token, assigned_role = find_trade_invite(token)
    if root_token and trade_invites[root_token].get("mode") == "open":
        return await join_open_invite(message, user, root_token)
    if root_token is None:
        return await message.answer("Taklif havolasi topilmadi yoki noto‘g‘ri.", reply_markup=home_keyboard(user.id))
    async with invite_locks.setdefault(root_token, asyncio.Lock()):
        invite = trade_invites[root_token]
        is_admin_invite = invite.get("mode") == "admin"
        if invite["status"] == "joined":
            text = (
                f"Siz SAVDO #{invite['trade_number']} qatnashchisisiz. Savdo tanlangan guruhda."
                if user.id in (invite["created_by"], invite.get("joined_by"), *invite.get("participants", {}).values())
                else "Bu taklif havolasidan boshqa sherik foydalanib bo‘lgan."
            )
            return await message.answer(text, reply_markup=home_keyboard(user.id))
        if invite["status"] != "waiting" or invite["expires_at"] <= time.time():
            return await message.answer("Taklif havolasi bekor qilingan yoki muddati tugagan. Yangi havola so‘rang.", reply_markup=home_keyboard(user.id))
        if user.id == invite["created_by"]:
            return await show_invite_link(message, root_token, user.id)
        if is_admin_invite:
            if invite["created_by"] not in ADMINS:
                return await message.answer("Bu taklifni yaratgan adminning ruxsati bekor qilingan.")
            if assigned_role not in ("seller", "buyer"):
                return await message.answer("Sotuvchi yoki oluvchi uchun yuborilgan alohida havoladan foydalaning.")
        if user.is_bot:
            return await message.answer("Taklif havolasi faqat foydalanuvchilar uchun.")
        chat_id = invite["chat_id"]
        if chat_id not in allowed_groups or chat_id in blocked_groups:
            return await message.answer("Tanlangan guruhda hozir yangi savdo ochib bo‘lmaydi.", reply_markup=home_keyboard(user.id))
        async with group_locks.setdefault(chat_id, asyncio.Lock()):
            if invite["expires_at"] <= time.time():
                return await message.answer("Taklif havolasining muddati tugagan. Yangi havola so‘rang.")
            if not await is_group_member(chat_id, user.id):
                rows = []
                username = known_groups.get(str(chat_id), {}).get("username")
                if username:
                    rows.append([InlineKeyboardButton(text="👥 Guruhga qo‘shilish", url=f"https://t.me/{username}")])
                rows.append([InlineKeyboardButton(text="🔄 A’zolikni qayta tekshirish", callback_data=f"invite_join:{token}")])
                return await message.answer(
                    "Avval savdo guruhiga qo‘shiling. Yopiq guruh bo‘lsa, taklif yuborgan sherigingizdan guruh havolasini oling.",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
                )
            candidates = None
            if is_admin_invite:
                participants = invite.get("participants", {})
                occupied_by = participants.get(assigned_role)
                if occupied_by is not None:
                    text = "Siz bu rol bilan allaqachon qo‘shilgansiz. Ikkinchi qatnashchi kutilmoqda." if occupied_by == user.id else "Bu rolga boshqa qatnashchi qo‘shilib bo‘lgan."
                    return await message.answer(text, reply_markup=home_keyboard(user.id))
                if user.id in participants.values():
                    return await message.answer("Bitta odam ikkala rolni egallay olmaydi.")
                if any(
                    deal["status"] not in TERMINAL_TRADE_STATUSES and user.id in (deal["sotuvchi_id"], deal["oluvchi_id"])
                    for deal in savdo_ma_lumotlari.values()
                ):
                    return await message.answer("Sizda yopilmagan savdo bor. Avval uni yakunlang.")
                candidates = {**participants, assigned_role: user.id}
                if len(candidates) < 2:
                    invite["participants"] = candidates
                    if not save_state():
                        invite["participants"] = participants
                        return await message.answer("Qo‘shilishni saqlab bo‘lmadi. Qayta urinib ko‘ring.")
                    role_name = "Sotuvchi" if assigned_role == "seller" else "Oluvchi"
                    return await message.answer(f"✅ {role_name} sifatida qo‘shildingiz. Ikkinchi qatnashchi kutilmoqda.", reply_markup=home_keyboard(user.id))
                seller_id, buyer_id = candidates["seller"], candidates["buyer"]
            else:
                seller_id = invite["created_by"] if invite["creator_role"] == "seller" else user.id
                buyer_id = user.id if invite["creator_role"] == "seller" else invite["created_by"]
            try:
                key = await create_trade(
                    message, chat_id, seller_id, buyer_id, invite["price"],
                    created_by=invite["created_by"], invite_token=root_token,
                    trade_number=invite["trade_number"],
                    service_fee=invite.get("service_fee"),
                    invite_participants=candidates,
                )
            except ValueError as exc:
                return await message.answer(html.escape(str(exc)), reply_markup=home_keyboard(user.id))
            except Exception:
                logging.exception("Taklif orqali savdo ochishda xato")
                return await message.answer("Savdoni ochishda xato yuz berdi. Holatni admin bilan tekshiring; havolani qayta ochishingiz mumkin.", reply_markup=home_keyboard(user.id))
        deal = savdo_ma_lumotlari[key]
        text = f"✅ SAVDO #{key[1]} ga qo‘shildingiz."
        if deal["status"] == "Adminlikda xatolik":
            text += "\nAdminlik berishda xato yuz berdi. Guruh admini bot huquqlarini tekshirsin."
        await message.answer(text, reply_markup=home_keyboard(user.id))


@dp.callback_query(F.data.startswith("invite_join:"))
async def retry_invite_join(call: types.CallbackQuery):
    if not call.message or call.message.chat.type != "private":
        return
    try:
        await call.answer()
    except Exception:
        pass
    await join_trade_invite(call.message, call.from_user, (call.data or "").split(":", 1)[1])


async def show_trade_step(message: types.Message, draft: dict):
    step = draft["step"]
    if step == "group":
        groups = trade_group_ids()
        return await message.answer("Savdo uchun guruhni tanlang:", reply_markup=wizard_keyboard([[group_button_text(cid)] for cid in groups]))
    if step == "price":
        percent = format(SERVICE_FEE_PERCENT.normalize(), "f")
        link_notice = "Summani yuborishingiz bilan ikkala qatnashchi uchun bitta taklif havolasi yaratiladi."
        return await message.answer(
            f"⚠️ <b>Xizmat haqi: savdo summasining {percent}%i.</b>\n"
            f"Minimal xizmat haqi: <b>{format_amount(SERVICE_FEE_MIN)} so‘m</b>. Hisoblangan foiz bundan kam bo‘lsa, minimal xizmat haqi olinadi.\n"
            "Xizmat haqi kiritgan summangiz ustiga qo‘shiladi va jami to‘lovni oluvchi to‘laydi.\n\n"
            "💵 Savdo summasini so‘mda yuboring.\n"
            "100000, 100.000 yoki 100 000 — barchasi 100 000 so‘m deb olinadi.\n\n"
            f"{link_notice}",
            reply_markup=wizard_keyboard(),
        )


async def begin_private_trade(message: types.Message, admin_mode=False):
    user_id = message.from_user.id
    admin_history_inputs.pop(user_id, None)
    if admin_mode and user_id not in ADMINS:
        return await message.answer("Bu bo‘lim faqat .env dagi bot adminlari uchun.")
    invite_role_choices.pop(user_id, None)
    admin_waiting_group.discard(user_id)
    admin_selected_group.pop(user_id, None)
    trade_drafts.pop(user_id, None)
    existing = active_invite(user_id)
    if existing:
        return await show_invite_link(message, existing[0], user_id)
    groups = trade_group_ids()
    if not groups:
        return await message.answer("Hozir savdo uchun ochiq guruh yo‘q. Keyinroq qayta urinib ko‘ring.", reply_markup=home_keyboard(user_id))
    draft = {"step": "group", "mode": "open"}
    trade_drafts[user_id] = draft
    if len(groups) == 1:
        draft.update(chat_id=groups[0], step="price")
    await show_trade_step(message, draft)


async def cancel_private_trade(message: types.Message):
    if message.from_user.id in admin_history_inputs:
        return await admin_menu_message(message.model_copy(update={"text": ADMIN_SETTINGS}))
    if message.from_user.id in invite_role_choices:
        invite_role_choices.pop(message.from_user.id, None)
        return await message.answer("Asosiy menyu:", reply_markup=home_keyboard(message.from_user.id))
    if message.from_user.id not in trade_drafts and active_invite(message.from_user.id):
        token = active_invite(message.from_user.id)[0]
        text = await cancel_invite(token, message.from_user.id)
        return await message.answer(text, reply_markup=home_keyboard(message.from_user.id))
    trade_drafts.pop(message.from_user.id, None)
    await message.answer("Savdo ochish bekor qilindi.", reply_markup=home_keyboard(message.from_user.id))


async def is_private_trade_input(message: types.Message):
    return bool(
        message.chat.type == "private" and message.from_user
        and not (message.text or "").startswith("/")
        and (message.text in (TRADE_START, ADMIN_TRADE_START) or message.from_user.id in trade_drafts)
    )


@dp.message(F.chat.type == "private", Command("bekor"))
async def cancel_private_trade_command(message: types.Message):
    if not await require_bot_admin(message):
        return
    await cancel_private_trade(message)


@dp.message(is_private_trade_input)
async def private_trade_message(message: types.Message):
    user_id = message.from_user.id
    text = (message.text or "").strip()
    remember_user(message.chat.id, message.from_user)
    if text == TRADE_START:
        return await begin_private_trade(message)
    if text == ADMIN_TRADE_START:
        return await begin_private_trade(message, admin_mode=True)
    if text == TRADE_CANCEL:
        return await cancel_private_trade(message)
    if text in (ADMIN_SETTINGS, ADMIN_HISTORY) and user_id in ADMINS:
        trade_drafts.pop(user_id, None)
        return await admin_menu_message(message)
    draft = trade_drafts[user_id]
    step = draft["step"]
    if text == ADMIN_BACK:
        if step == "group":
            return await cancel_private_trade(message)
        if step == "price":
            if len(trade_group_ids()) < 2:
                return await cancel_private_trade(message)
            draft["step"] = "group"
        else:
            draft["step"] = "price"
        return await show_trade_step(message, draft)
    if step == "group":
        selected = next((cid for cid in trade_group_ids() if text == group_button_text(cid)), None)
        if selected is None:
            return await show_trade_step(message, draft)
        draft.update(chat_id=selected, step="price")
        return await show_trade_step(message, draft)
    if draft["chat_id"] not in trade_group_ids():
        await message.answer("Tanlangan guruhda hozir yangi savdo ochib bo‘lmaydi. Guruhni qayta tanlang.")
        return await begin_private_trade(message, admin_mode=draft.get("mode") == "admin")
    if step == "price":
        try:
            price = parse_price(text)
            calculate_service_fee(price)
        except ValueError as exc:
            return await message.answer(html.escape(str(exc)))
        except InvalidOperation:
            return await message.answer("Summa juda katta. Kichikroq summani kiriting.")
        draft["price"] = price
        try:
            async with group_locks.setdefault(draft["chat_id"], asyncio.Lock()):
                token = await create_invite(message, draft)
        except ValueError as exc:
            return await message.answer(html.escape(str(exc)), reply_markup=wizard_keyboard())
        except Exception:
            logging.exception("Shaxsiy chatdan savdo ochishda xato")
            return await message.answer("Taklifni yaratishda xato yuz berdi. Qayta urinib ko‘ring.", reply_markup=home_keyboard(user_id))
        trade_drafts.pop(user_id, None)
        menu_message = await message.answer("\u2063", reply_markup=home_keyboard(user_id), disable_notification=True)
        try:
            await bot.delete_message(menu_message.chat.id, menu_message.message_id)
        except Exception as exc:
            logging.warning("Vaqtinchalik menyu xabari o‘chirilmadi: %s", exc)
        await show_invite_link(message, token, user_id)
        return
    await show_trade_step(message, draft)


async def send_admin_groups(message: types.Message):
    admin_history_inputs.pop(message.from_user.id, None)
    trade_drafts.pop(message.from_user.id, None)
    admin_waiting_group.discard(message.from_user.id)
    admin_selected_group.pop(message.from_user.id, None)
    ordered = sorted(allowed_groups, key=lambda cid: known_groups.get(str(cid), {}).get("title", "").lower())
    rows = [[group_button_text(chat_id)] for chat_id in ordered]
    rows.extend([[ADMIN_ADD_GROUP], [ADMIN_BACK]])
    await message.answer(
        "Savdoga ruxsat berilgan guruhlar:" if ordered else "Hozircha savdoga ruxsat berilgan guruh yo‘q. Guruh qo‘shing.",
        reply_markup=admin_keyboard(rows),
    )


async def request_admin_group(message: types.Message):
    trade_drafts.pop(message.from_user.id, None)
    admin_waiting_group.add(message.from_user.id)
    admin_selected_group.pop(message.from_user.id, None)
    picker = KeyboardButton(
        text="📂 Guruhni tanlash",
        request_chat=KeyboardButtonRequestChat(
            request_id=GROUP_REQUEST_ID, chat_is_channel=False, bot_is_member=True,
        ),
    )
    await message.answer(
        "Avval botni guruhga admin qilib qo‘shing va admin qo‘shish huquqini bering.\n\n"
        "Pastdagi tugmadan guruhni tanlang yoki guruh IDsi (-100...) / @username / ochiq t.me havolasini yuboring.",
        reply_markup=admin_keyboard([[picker], [ADMIN_BACK]]),
    )


async def add_allowed_group(message: types.Message):
    shared = message.chat_shared
    if shared:
        if shared.request_id != GROUP_REQUEST_ID:
            return await message.answer("Guruhni menyudagi tugma orqali qayta tanlang.")
        target = shared.chat_id
    else:
        value = (message.text or "").strip()
        if re.fullmatch(r"-\d+", value):
            target = int(value)
        elif re.fullmatch(r"@[A-Za-z0-9_]{5,}", value):
            target = value
        else:
            match = re.fullmatch(r"https?://(?:www\.)?t\.me/([A-Za-z0-9_]{5,})/?", value)
            if not match:
                return await message.answer("Guruh IDsi (-100...), @username yoki ochiq t.me havolasini yuboring.")
            target = "@" + match.group(1)
    try:
        chat = await bot.get_chat(target)
        if chat.type not in ("group", "supergroup"):
            return await message.answer("Faqat guruh yoki superguruh qo‘shish mumkin.")
        member = await bot.get_chat_member(chat.id, (await bot.get_me()).id)
        if member.status != "administrator" or not getattr(member, "can_promote_members", False):
            return await message.answer("Bot guruhda admin bo‘lishi va admin qo‘shish huquqiga ega bo‘lishi kerak. So‘ng qayta qo‘shing.")
    except Exception as exc:
        logging.warning("Guruh qo‘shish tekshiruvi bajarilmadi: %s", exc)
        return await message.answer("Guruh topilmadi yoki bot unga kira olmaydi. Botni guruhga admin qilib qo‘shing va qayta urinib ko‘ring.")
    already_allowed = chat.id in allowed_groups
    previous_info = known_groups.get(str(chat.id))
    allowed_groups.add(chat.id)
    known_groups[str(chat.id)] = {"title": chat.title or str(chat.id), "username": chat.username}
    if not save_state():
        if not already_allowed:
            allowed_groups.discard(chat.id)
        if previous_info is None:
            known_groups.pop(str(chat.id), None)
        else:
            known_groups[str(chat.id)] = previous_info
        return await message.answer("Guruh ruxsatini saqlab bo‘lmadi. Qayta urinib ko‘ring.")
    if not already_allowed:
        for (deal_chat_id, trade_number), deal in list(savdo_ma_lumotlari.items()):
            if deal_chat_id == chat.id and deal.get("status") == STATUS_PENDING:
                elapsed = time.time() - deal.get("created_at", time.time())
                asyncio.create_task(timeout_cancel(chat.id, trade_number, max(0, 600 - elapsed)))
    await message.answer(
        f"{'ℹ️ Guruh allaqachon ro‘yxatda' if already_allowed else '✅ Guruhga savdo uchun ruxsat berildi'}: {html.escape(chat.title or str(chat.id))}"
    )
    await send_admin_groups(message)


async def send_admin_group(message: types.Message, chat_id: int):
    if chat_id not in allowed_groups:
        return await send_admin_groups(message)
    admin_selected_group[message.from_user.id] = chat_id
    admin_waiting_group.discard(message.from_user.id)
    info = known_groups.get(str(chat_id), {})
    try:
        member = await bot.get_chat_member(chat_id, (await bot.get_me()).id)
        role = "✅ Admin" if member.status == "administrator" else "⚠️ Admin emas yoki guruhda yo‘q"
        promotion = "✅ Bor" if getattr(member, "can_promote_members", False) else "❌ Yo‘q"
    except Exception:
        role, promotion = "⚠️ Tekshirib bo‘lmadi", "Noma’lum"
    toggle = "✅ Blokdan ochish" if chat_id in blocked_groups else "🚫 Yangi savdoni bloklash"
    await message.answer(
        f"<b>{html.escape(info.get('title') or str(chat_id))}</b>\n"
        f"ID: <code>{chat_id}</code>\nBot holati: {role}\nAdmin qo‘shish huquqi: {promotion}\n"
        f"Yangi savdolar: {'🚫 Bloklangan' if chat_id in blocked_groups else '✅ Ochiq'}",
        reply_markup=admin_keyboard([[toggle], [ADMIN_REMOVE_GROUP], [ADMIN_LEAVE_GROUP], [ADMIN_BACK]]),
    )


def group_has_open_deals(chat_id: int) -> bool:
    return any(
        key[0] == chat_id and deal.get("status") not in TERMINAL_TRADE_STATUSES
        for key, deal in savdo_ma_lumotlari.items()
    )


async def remove_allowed_group(message: types.Message, chat_id: int, leave: bool = False):
    if chat_id not in allowed_groups:
        return await send_admin_groups(message)
    if group_has_open_deals(chat_id):
        return await message.answer("Bu guruhda yopilmagan savdolar bor. Avval ularni yakunlang yoki bekor qiling.")
    previous_info = known_groups.get(str(chat_id))
    was_blocked = chat_id in blocked_groups
    allowed_groups.discard(chat_id)
    blocked_groups.discard(chat_id)
    known_groups.pop(str(chat_id), None)
    if not save_state():
        allowed_groups.add(chat_id)
        if was_blocked:
            blocked_groups.add(chat_id)
        if previous_info is not None:
            known_groups[str(chat_id)] = previous_info
        return await message.answer("Ruxsatni olib tashlashni saqlab bo‘lmadi. Qayta urinib ko‘ring.")
    if leave:
        try:
            await bot.leave_chat(chat_id)
        except Exception as exc:
            logging.warning("Guruhdan chiqib bo‘lmadi: %s", exc)
            await message.answer("Ruxsat olib tashlandi, bot bu guruhda javob bermaydi. Lekin guruhdan chiqib bo‘lmadi; botni guruhdan qo‘lda chiqarishingiz mumkin.")
            return await send_admin_groups(message)
    await message.answer("✅ Guruhdan chiqildi va ruxsat olib tashlandi." if leave else "✅ Guruh ruxsat ro‘yxatidan olib tashlandi. Bot endi u yerda javob bermaydi.")
    await send_admin_groups(message)


def parse_history_date(text: str) -> datetime:
    for pattern, date_format in ((r"\d{2}\.\d{2}\.\d{4}", "%d.%m.%Y"), (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d")):
        if re.fullmatch(pattern, text.strip()):
            return datetime.strptime(text.strip(), date_format).replace(tzinfo=TASHKENT_TZ)
    raise ValueError("Sanani DD.MM.YYYY shaklida kiriting. Masalan: 01.12.2026.")


async def receive_history_date(message: types.Message):
    user_id = message.from_user.id
    query = admin_history_inputs[user_id]
    try:
        selected = parse_history_date(message.text or "")
    except ValueError:
        return await message.answer("Sana noto‘g‘ri. DD.MM.YYYY shaklida haqiqiy sanani kiriting. Masalan: 25.12.2026.")
    if "start" not in query:
        query["start"] = selected
        return await message.answer("📅 Qaysi sanagacha?\nDD.MM.YYYY shaklida kiriting. Kiritilgan oxirgi kun ham hisobga olinadi.")
    if selected < query["start"]:
        return await message.answer("Oxirgi sana boshlanish sanasidan oldin bo‘lmasin. Qaysi sanagacha ko‘rsatilsin?")
    try:
        end = selected + timedelta(days=1)
    except OverflowError:
        return await message.answer("Sana juda katta. Boshqa sanani kiriting.")
    # Har bir admin uchun bittadan faol hisobot; eski tugmalar yangi qidiruvga aralashmaydi.
    for old_token, old in list(admin_history_reports.items()):
        if old["owner"] == user_id or old["expires_at"] <= time.time():
            admin_history_reports.pop(old_token, None)
    token = secrets.token_urlsafe(9)
    query = {"owner": user_id, "start": query["start"], "end": end, "expires_at": time.time() + 3600}
    admin_history_reports[token] = query
    admin_history_inputs[user_id] = {"viewing": True}
    await message.answer("📜 Savdolar tarixi tayyor.", reply_markup=admin_keyboard([[ADMIN_HISTORY], [ADMIN_BACK]]))
    text, keyboard = await render_trade_history(query, token, 0)
    await message.answer(text, reply_markup=keyboard, disable_web_page_preview=True)


def history_timestamp(value) -> str:
    if not value:
        return "Saqlanmagan"
    return datetime.fromtimestamp(float(value), TASHKENT_TZ).strftime("%d.%m.%Y %H:%M")


async def render_trade_history(query: dict, token: str, page: int):
    start, end = query["start"].timestamp(), query["end"].timestamp()
    records = sorted(
        ((key, deal) for key, deal in savdo_ma_lumotlari.items() if start <= float(deal.get("created_at") or 0) < end),
        key=lambda item: (item[1].get("created_at", 0), item[0][1]), reverse=True,
    )
    completed = [deal for _, deal in records if deal.get("status") in TERMINAL_TRADE_STATUSES and deal.get("status") != "Bekor qilindi"]
    cancelled = sum(deal.get("status") == "Bekor qilindi" for _, deal in records)
    pages = max(1, (len(records) + 2) // 3)
    page = min(max(page, 0), pages - 1)
    title = f"📜 <b>SAVDOLAR TARIXI</b>\n{query['start']:%d.%m.%Y} — {query['end'] - timedelta(days=1):%d.%m.%Y} (Toshkent)"
    summary = (
        f"\n\nSavdolar: <b>{len(records)}</b> · Yakunlangan: {len(completed)} · Bekor: {cancelled}"
        f"\nYakunlangan savdolar summasi: {format_amount(sum(d.get('price') or 0 for d in completed))} so‘m"
        f"\nYakunlanganlar xizmat haqi: {format_amount(sum(d.get('service_fee') or 0 for d in completed))} so‘m"
        f"\nYakunlanganlar jami: {format_amount(sum(d.get('total') or 0 for d in completed))} so‘m"
    )
    rows = [title + summary]
    if not records:
        rows.append("Bu davrda boshlangan savdo topilmadi.")
    def money(value):
        return f"{format_amount(value)} so‘m" if value is not None else "Saqlanmagan"
    def rating(deal, user_id):
        stars = deal.get("ratings", {}).get(str(user_id))
        return f"{stars}/5 ⭐" if stars else "Baholanmagan"
    for (chat_id, number), deal in records[page * 3:(page + 1) * 3]:
        buyer, seller = deal["oluvchi_id"], deal["sotuvchi_id"]
        group = known_groups.get(str(chat_id), {})
        label = html.escape((group.get("title") or str(chat_id))[:100])
        url = f"https://t.me/{group['username']}" if group.get("username") else group.get("invite_link")
        if url:
            label = f'<a href="{html.escape(url, quote=True)}">{label}</a>'
        rows.append(
            f"<b>SAVDO #{number}</b> · {html.escape(deal.get('status', 'Noma’lum'))}"
            f"\n👥 Guruh: {label}"
            f"\n🛒 Oluvchi: {await get_user_info(buyer)} · {rating(deal, buyer)}"
            f"\n🧑‍💼 Sotuvchi: {await get_user_info(seller)} · {rating(deal, seller)}"
            f"\n🕐 Boshlangan: {history_timestamp(deal.get('created_at'))}"
            f"\n🏁 Tugagan: {history_timestamp(deal.get('ended_at')) if deal.get('status') in TERMINAL_TRADE_STATUSES else 'Hali yakunlanmagan'}"
            f"\n💵 Savdo summasi: {money(deal.get('price'))}"
            f"\n💼 Xizmat haqi: {money(deal.get('service_fee'))}"
            f"\n💳 Umumiy summa: {money(deal.get('total'))}"
            + (f"\n✅ To‘lov tasdiqlangan: {history_timestamp(deal.get('confirmed_at'))}" if deal.get("confirmed_at") else "")
        )
    rows.append(f"Sahifa {page + 1}/{pages}\nSaralash: savdo boshlangan sana bo‘yicha. Eski yozuvlarda ayrim ma’lumotlar saqlanmagan bo‘lishi mumkin.")
    navigation = []
    if page:
        navigation.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"history:{token}:{page - 1}"))
    if page + 1 < pages:
        navigation.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"history:{token}:{page + 1}"))
    keyboard = InlineKeyboardMarkup(inline_keyboard=[navigation]) if navigation else None
    return "\n\n".join(rows), keyboard


@dp.callback_query(F.data.startswith("history:"))
async def trade_history_page(call: types.CallbackQuery):
    if not call.message or call.message.chat.type != "private" or call.from_user.id not in ADMINS:
        return await call.answer("Bu bo‘lim faqat bot adminlari uchun.", show_alert=True)
    try:
        _, token, page_text = call.data.split(":")
        page = int(page_text)
    except (ValueError, AttributeError):
        return await call.answer("Noto‘g‘ri sahifa.", show_alert=True)
    query = admin_history_reports.get(token)
    if not query or query["owner"] != call.from_user.id or query["expires_at"] <= time.time():
        return await call.answer("Hisobot eskirgan. Savdolar tarixidan sanalarni qayta tanlang.", show_alert=True)
    await call.answer()
    text, keyboard = await render_trade_history(query, token, page)
    try:
        await call.message.edit_text(text, reply_markup=keyboard, disable_web_page_preview=True)
    except Exception as exc:
        logging.warning("Tarix sahifasi yangilanmadi: %s", exc)


@dp.message(
    F.chat.type == "private", F.from_user.id.in_(ADMINS),
    F.chat_shared | (F.text & ~F.text.startswith("/")),
)
async def admin_menu_message(message: types.Message):
    user_id = message.from_user.id
    text = message.text or ""
    if text == ADMIN_SETTINGS:
        admin_history_inputs.pop(user_id, None)
        invite_role_choices.pop(user_id, None)
        admin_waiting_group.discard(user_id)
        admin_selected_group.pop(user_id, None)
        return await message.answer("⚙️ Admin sozlamalari", reply_markup=admin_keyboard([[ADMIN_GROUPS], [ADMIN_HISTORY], [ADMIN_BACK]]))
    if text == ADMIN_HISTORY:
        trade_drafts.pop(user_id, None)
        invite_role_choices.pop(user_id, None)
        admin_waiting_group.discard(user_id)
        admin_selected_group.pop(user_id, None)
        admin_history_inputs[user_id] = {}
        return await message.answer("📅 Qaysi sanadan boshlansin?\nSanani DD.MM.YYYY shaklida kiriting. Masalan: 01.12.2026.\nVaqtlar Toshkent vaqti bilan ko‘rsatiladi.", reply_markup=admin_keyboard([[ADMIN_BACK]]))
    if user_id in admin_history_inputs:
        if text == ADMIN_BACK:
            return await admin_menu_message(message.model_copy(update={"text": ADMIN_SETTINGS}))
        if admin_history_inputs[user_id].get("viewing"):
            return await message.answer("Yangi davr uchun «📜 Savdolar tarixi»ni bosing yoki orqaga qayting.")
        return await receive_history_date(message)
    if text in (ADMIN_GROUPS, "👥 Qo‘shilgan guruhlar"):
        return await send_admin_groups(message)
    if text == ADMIN_ADD_GROUP:
        return await request_admin_group(message)
    if text == ADMIN_BACK:
        if user_id in admin_waiting_group or user_id in admin_selected_group:
            return await send_admin_groups(message)
        return await message.answer("Bot boshqaruv paneli:", reply_markup=admin_home_keyboard())
    for chat_id in allowed_groups:
        if text == group_button_text(chat_id):
            return await send_admin_group(message, chat_id)
    if user_id in admin_waiting_group:
        return await add_allowed_group(message)
    selected = admin_selected_group.get(user_id)
    if selected in allowed_groups:
        if text in ("✅ Blokdan ochish", "🚫 Yangi savdoni bloklash"):
            if text == "🚫 Yangi savdoni bloklash":
                blocked_groups.add(selected)
            else:
                blocked_groups.discard(selected)
            save_state()
            return await send_admin_group(message, selected)
        if text in (ADMIN_REMOVE_GROUP, ADMIN_LEAVE_GROUP):
            return await remove_allowed_group(message, selected, leave=text == ADMIN_LEAVE_GROUP)
    await message.answer("Menyudan kerakli bo‘limni tanlang.", reply_markup=admin_home_keyboard())


@dp.message(Command("start", "boshlash"))
async def start_savdo(message: types.Message):
    """Shaxsiy menyuni ochadi; guruhdagi /boshlash faqat adminlar uchun."""
    if message.chat.type == "private":
        if not message.from_user:
            return
        if (message.text or "").split()[0].split("@", 1)[0] == "/boshlash" and not await require_bot_admin(message):
            return
        user_id = message.from_user.id
        remember_user(message.chat.id, message.from_user)
        parts = command_parts(message)
        if len(parts) > 1 and parts[1].startswith("join_"):
            token_match = re.fullmatch(r"join_([A-Za-z0-9_-]{24})", parts[1]) if len(parts) == 2 else None
            if not token_match:
                return await message.answer("Taklif havolasi noto‘g‘ri.", reply_markup=home_keyboard(user_id))
            return await join_trade_invite(message, message.from_user, token_match.group(1))
        trade_drafts.pop(user_id, None)
        invite_role_choices.pop(user_id, None)
        admin_history_inputs.pop(user_id, None)
        admin_waiting_group.discard(user_id)
        admin_selected_group.pop(user_id, None)
        return await message.answer("Savdo botiga xush kelibsiz. Pastdagi menyudan tanlang:", reply_markup=home_keyboard(user_id))
    if message.chat.type not in ("group", "supergroup"):
        return await message.answer("Buyruqni savdo guruhida yuboring.")
    if not await require_bot_admin(message):
        return
    remember_group(message.chat)
    if message.chat.id in blocked_groups:
        return await message.answer("⚠️ Bu guruhda yangi savdo boshlash vaqtincha o‘chirilgan.")
    if not message.from_user or message.sender_chat:
        return await message.answer("Savdoni shaxsiy profilingiz nomidan boshlang.")
    try:
        if not await bot_can_manage_trades(message.chat.id):
            return await message.answer("⚠️ Bot admin bo‘lishi va admin qo‘shish huquqiga ega bo‘lishi kerak.")
        parts = command_parts(message)
        args = parts[1:]
        if len(args) < 3:
            return await message.answer(
                "Foydalanish: /boshlash OLUVCHI_ID SOTUVCHI_ID NARX\n"
                "Misol: /boshlash 123456789 987654321 100000"
            )
        first_user, second_user = args[:2]
        price = parse_price(" ".join(args[2:]))

        resolved_users = []
        missing_members = []
        for token, mention_index in ((first_user, 0), (second_user, 1)):
            try:
                user_id = await resolve_user_id(token, message, mention_index)
            except ValueError:
                missing_members.append(html.escape(token))
                continue
            resolved_users.append(user_id)
            if not await is_group_member(message.chat.id, user_id):
                missing_members.append(await get_user_info(user_id))
        if missing_members:
            return await message.answer(
                "⚠️ <b>OGOHLANTIRISH</b>\n\n"
                "➖➖➖➖➖➖➖➖➖➖➖\n\n"
                + "\n".join(f"🧑‍💼 Foydalanuvchi: {member}" for member in missing_members)
                + "\n\n➖➖➖➖➖➖➖➖➖➖➖\n\n"
                "💫 Savdoda ishtirok etish uchun @savdochi_robot botga /boshlash yuborishingiz "
                "yoki ID’ingizni @sayyax_garant ga yuborishingiz lozim."
            )
        buyer_id, seller_id = resolved_users
        if buyer_id == seller_id:
            return await message.answer("Ikki xil qatnashchi kiriting.")
        await create_trade(message, message.chat.id, seller_id, buyer_id, price)
    except ValueError as e:
        await message.answer(html.escape(str(e)))
    except Exception as e:
        await message.answer(f"Xatolik: {html.escape(str(e))}")

def resolve_trade_command_target(message: types.Message, command: str, allowed_statuses: set[str] | None):
    """Buyruq raqami yoki reply qilingan qatnashchi bo‘yicha bitta savdoni aniqlaydi."""
    parts = command_parts(message)
    number = None
    if len(parts) == 2 and parts[1].lstrip("#").isdigit():
        number = int(parts[1].lstrip("#"))
    elif len(parts) != 1:
        raise ValueError(f"Format: /{command} [SAVDO_RAQAMI yoki QATNASHCHI_ID] yoki qatnashchining xabariga reply qiling.")

    replied_user = message.reply_to_message.from_user if message.reply_to_message else None
    replied_message_id = message.reply_to_message.message_id if message.reply_to_message else None
    group_deals = [(key, deal) for key, deal in savdo_ma_lumotlari.items() if key[0] == message.chat.id]
    exact = []
    if number is not None:
        exact = [(key, deal) for key, deal in group_deals if key[1] == number]
        group_deals = exact if exact or parts[1].startswith("#") else [
            (key, deal) for key, deal in group_deals
            if number in (deal.get("sotuvchi_id"), deal.get("oluvchi_id"))
        ]
    candidates = [
        (key, deal) for key, deal in group_deals
        if (allowed_statuses is None or deal.get("status") in allowed_statuses)
        and (
            replied_message_id is None
            or deal.get("message_id") == replied_message_id
            or deal.get("payment_message_id") == replied_message_id
            or deal.get("confirmed_receipt_message_id") == replied_message_id
            or (replied_user is not None and replied_user.id in (deal.get("sotuvchi_id"), deal.get("oluvchi_id")))
        )
    ]
    if allowed_statuses is None and (number is None or (not exact and not parts[1].startswith("#"))):
        paying = [(key, deal) for key, deal in candidates if deal.get("status") == STATUS_PAYING]
        active = [(key, deal) for key, deal in candidates if deal.get("status") not in TERMINAL_TRADE_STATUSES]
        candidates = paying or active or candidates
    if command == "tugatish" and not exact:
        active = [(key, deal) for key, deal in candidates if deal.get("status") not in TERMINAL_TRADE_STATUSES]
        if active or (number is None and replied_message_id is None):
            candidates = active
    if not candidates:
        return None
    if len(candidates) > 1:
        numbers = ", ".join(f"#{key[1]}" for key, _ in candidates)
        raise ValueError(f"Bir nechta mos savdo topildi: {numbers}. Buyruqqa savdo raqamini qo‘shing.")
    return candidates[0]

@dp.message(Command("tugatish", "end"))
async def end_savdo(message: types.Message):
    """Savdo raqami orqali savdoni yakunlaydi va adminlikni oladi."""
    if message.chat.type not in ("group", "supergroup"):
        return await message.answer("Bu buyruqni savdo guruhida yuboring.")
    if not await require_bot_admin(message):
        return
    try:
        match = resolve_trade_command_target(
            message, "tugatish", {STATUS_PENDING, STATUS_PAYING, STATUS_TRADING, "Adminlikda xatolik", "Adminlikni olishda xatolik"} | TERMINAL_TRADE_STATUSES
        )
        if not match:
            return await message.answer("Mos faol savdo topilmadi. Savdo raqamini kiriting yoki qatnashchining xabariga reply qiling.")
        deal_key, deal = match
        trade_number = deal_key[1]
        if not deal:
            return await message.answer(f"⚠️ SAVDO #{trade_number} TOPILMADI.")
        if deal["status"] == STATUS_PENDING:
            pending_deals.pop(deal_key, None)
            faol_savdolar.discard(deal_key)
            ended_deals.pop(deal_key, None)
            deal["status"] = "Bekor qilindi"
            deal.update(ended_at=time.time(), ended_by=message.from_user.id)
            save_state()
            await message.answer(
                f"\u2728 <b>Savdo #{trade_number} bekor qilindi</b>\n"
                "Rozilik so‘rovi yopildi.",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[]),
            )
            return
        if deal["status"] in TERMINAL_TRADE_STATUSES:
            cleaned = await revoke_permissions(message.chat.id, deal["oluvchi_id"], deal["sotuvchi_id"], trade_number, message)
            if not cleaned:
                return await message.answer(f"⚠️ SAVDO #{trade_number}: vaqtinchalik adminlikni olib bo‘lmadi. Bot huquqlarini tekshirib, /tugatish {trade_number} ni qayta yuboring.")
            return await message.answer(f"✅ SAVDO #{trade_number} yakunlangan. Vaqtinchalik adminlik va unvonlar tekshirilib, tozalandi.")
        if deal["status"] not in (STATUS_PAYING, STATUS_TRADING, "Adminlikda xatolik", "Adminlikni olishda xatolik"):
            return await message.answer(f"⚠️ SAVDO #{trade_number} faol emas (holati: {deal['status']}).")
        sotuvchi_id = deal["sotuvchi_id"]
        oluvchi_id = deal["oluvchi_id"]
        faol_savdolar.discard(deal_key)
        demoted = await revoke_permissions(message.chat.id, oluvchi_id, sotuvchi_id, trade_number, message)
        if not demoted:
            deal["status"] = "Adminlikni olishda xatolik"
            save_state()
            return await message.answer(f"⚠️ SAVDO #{trade_number}: kamida bitta qatnashchidan adminlik olinmadi. Bot huquqlarini tekshiring.")
        deal["status"] = "To‘liq yakunlandi"
        deal.update(ended_at=time.time(), ended_by=message.from_user.id)
        deal["ratings"] = {}
        ended_deals.pop(deal_key, None)
        await redact_payment_message(message.chat.id, deal, trade_number)
        save_state()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐ {stars}", callback_data=f"savdo_rate:{trade_number}:{stars}") for stars in range(1, 6)]
        ])
        await message.answer(
            f"✨ <b>SAVDO #{trade_number} 🔴 YAKUNLASHDA</b>\n\n"
            "➖➖➖➖➖➖➖➖➖➖➖\n\n"
            f"🧑‍💼 Sotuvchi: {await get_user_info(sotuvchi_id)}\n"
            f"🛒 Oluvchi: {await get_user_info(oluvchi_id)}\n\n"
            "➖➖➖➖➖➖➖➖➖➖➖\n\n"
            "💫 Savdoni baholang (1–5 yulduz). Har bir ishtirokchi bir marta baholaydi:",
            reply_markup=keyboard,
        )
    except ValueError as e:
        await message.answer(html.escape(str(e)))
    except Exception as e:
        await message.answer(f"⚠️ XATOLIK: {html.escape(str(e))}")

@dp.message(Command("tushdi", "confirm"))
async def confirm_payment(message: types.Message):
    """Tasdiqlangan chekga reply qilib, to‘lovdagi savdoni SAVDODA bosqichiga o‘tkazadi."""
    if message.chat.type not in ("group", "supergroup"):
        return await message.answer("Bu buyruqni savdo guruhida ishlating.")
    if not await require_bot_admin(message):
        return
    try:
        match = resolve_trade_command_target(message, "tushdi", None)
    except ValueError as e:
        return await message.answer(html.escape(str(e)))
    if not match:
        return await message.answer(
            "⚠️ To‘lovdagi mos savdo topilmadi. Savdo raqamini kiriting yoki savdo qatnashchisining chek/xabariga reply qiling."
        )
    (chat_id, trade_number), deal = match
    if deal["status"] != STATUS_PAYING:
        return await message.answer("⚠️ /tushdi faqat to‘lov bosqichidagi savdoda ishlaydi.")
    receipt = message.reply_to_message
    deal["status"] = STATUS_TRADING
    await redact_payment_message(chat_id, deal, trade_number)
    if receipt and receipt.from_user and receipt.from_user.id == deal["oluvchi_id"]:
        deal["confirmed_receipt_message_id"] = receipt.message_id
    deal["confirmed_by"] = message.from_user.id
    deal["confirmed_at"] = time.time()
    save_state()
    seller_id = deal["sotuvchi_id"]
    try:
        seller_user = await bot.get_chat_member(message.chat.id, seller_id)
        remember_user(message.chat.id, seller_user.user)
    except Exception:
        pass
    await message.answer(
        f"✨ <b>SAVDO #{trade_number} 🟡 SAVDODA</b>\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖\n\n"
        f"🧑‍💼 Sotuvchi: {await get_user_info(seller_id)}\n\n"
        "➖➖➖➖➖➖➖➖➖➖➖\n\n"
        f"🛍️ Mahsulotni oluvchiga o‘tkazib berishingiz mumkin va sizga {format_amount(deal['price'])} so‘m miqdorida pul o‘tkaziladi."
    )
@dp.message(Command("tushmadi", "cancel"))
async def cancel_trade(message: types.Message):
    """Savdoni bekor qiladi va faol savdoda vaqtinchalik adminlikni olib tashlaydi."""
    if message.chat.type not in ("group", "supergroup"):
        return await message.answer("Bu buyruqni savdo guruhida yuboring.")
    if not await require_bot_admin(message):
        return
    try:
        match = resolve_trade_command_target(
            message, "tushmadi", None
        )
    except ValueError as e:
        return await message.answer(html.escape(str(e)))
    if not match:
        return await message.answer("Mos faol savdo topilmadi. Savdo raqamini kiriting yoki qatnashchining xabariga reply qiling.")
    deal_key, deal = match
    trade_number = deal_key[1]
    if deal["status"] != STATUS_PAYING:
        return await message.answer("⚠️ /tushmadi faqat to‘lov bosqichidagi savdoda ishlaydi. Boshqa faol yoki xatoli savdoni /tugatish bilan yoping.")

    if deal.get("status") in (STATUS_PAYING, STATUS_TRADING, "Adminlikda xatolik", "Adminlikni olishda xatolik"):
        demoted = await revoke_permissions(
            message.chat.id, deal["oluvchi_id"], deal["sotuvchi_id"], trade_number, message
        )
        if not demoted:
            deal["status"] = "Adminlikni olishda xatolik"
            save_state()
            return await message.answer(
                f"⚠️ Savdo #{trade_number} bekor qilinmadi: qatnashchilardan adminlikni olishda xatolik. Bot huquqlarini tekshiring."
            )

    pending_deals.pop(deal_key, None)
    faol_savdolar.discard(deal_key)
    ended_deals.pop(deal_key, None)
    deal["status"] = "Bekor qilindi"
    deal.update(ended_at=time.time(), ended_by=message.from_user.id)
    await redact_payment_message(message.chat.id, deal, trade_number)
    save_state()
    if deal.get("message_id"):
        try:
            await bot.edit_message_reply_markup(
                chat_id=message.chat.id,
                message_id=deal["message_id"],
                reply_markup=None,
            )
        except Exception:
            pass
    await message.answer(f"❌ <b>Savdo #{trade_number} bekor qilindi.</b>")

@dp.message(Command("ogohlantirish", "warn", "ban", "cheklash"))
async def moderate_group_user(message: types.Message):
    if not await require_bot_admin(message):
        return
    if message.chat.type not in ("group", "supergroup"):
        return await message.answer("Bu buyruqni foydalanuvchi bor savdo guruhida yuboring.")
    parts = command_parts(message)
    command = parts[0].split("@", 1)[0].lstrip("/")
    warning = command in ("ogohlantirish", "warn")
    try:
        reply = message.reply_to_message
        args = parts[1:]
        explicit = bool(args and (args[0].isdigit() or args[0].startswith(("@", "https://", "http://", "tg://"))))
        if explicit:
            target_id = await resolve_user_id(args[0], message)
            reason = " ".join(args[1:])
        elif reply and reply.from_user and not reply.sender_chat:
            target_id = reply.from_user.id
            reason = " ".join(args)
        else:
            raise ValueError(f"Foydalanuvchining xabariga reply qilib /{command} yuboring yoki /{command} USER_ID [sabab] yozing.")
        me = await bot.get_me()
        if target_id <= 0 or target_id in ADMINS or target_id == me.id:
            raise ValueError("Botni va .env dagi adminlarni bu buyruq bilan cheklab bo‘lmaydi.")
        bot_member = await bot.get_chat_member(message.chat.id, me.id)
        if bot_member.status != "administrator" or not getattr(bot_member, "can_restrict_members", False):
            raise ValueError("Botga guruhda administrator va «Foydalanuvchilarni bloklash» huquqini bering.")
        member = await bot.get_chat_member(message.chat.id, target_id)
        temporary = any(
            key[0] == message.chat.id and target_id in deal.get("temporary_admins", [])
            and target_id not in deal.get("preserved_admins", [])
            for key, deal in savdo_ma_lumotlari.items()
        )
        if member.status == "creator" or (member.status == "administrator" and not temporary):
            raise ValueError("Guruh egasi yoki doimiy adminni bot bloklay olmaydi. Avval uning adminligini guruh egasi olishi kerak.")
        records = group_warnings.setdefault(str(message.chat.id), {})
        previous = records.get(str(target_id))
        if member.status == "kicked":
            return await message.answer(f"🚫 {await get_user_info(target_id)} bu guruhda allaqachon bloklangan.")
        count = min(2, int((previous or {}).get("count", 0)) + (1 if warning else 0))
        should_ban = not warning or count >= 2
        record = {**(previous or {}), "count": count, "pending_ban": should_ban, "banned": False,
                  "updated_at": time.time(), "by": message.from_user.id, "reason": reason[:300]}
        records[str(target_id)] = record
        if not save_state():
            if previous is None:
                records.pop(str(target_id), None)
            else:
                records[str(target_id)] = previous
            return await message.answer("Ogohlantirish holatini saqlab bo‘lmadi. Hech kim bloklanmadi; qayta urinib ko‘ring.")
        if should_ban:
            try:
                if member.status == "administrator" and not await demote_trade_user(message.chat.id, target_id):
                    raise RuntimeError("Savdo uchun berilgan vaqtinchalik adminlikni olib bo‘lmadi.")
                if not await bot.ban_chat_member(chat_id=message.chat.id, user_id=target_id):
                    raise RuntimeError("Telegram bloklashni tasdiqlamadi.")
                current = await bot.get_chat_member(message.chat.id, target_id)
                if current.status != "kicked":
                    raise RuntimeError("Telegram tekshiruvida foydalanuvchi hali bloklanmagan.")
            except Exception as exc:
                logging.warning("Guruhda bloklash bajarilmadi: %s", exc)
                return await message.answer(
                    f"⚠️ Ogohlantirishlar: {count}/2. Bloklash bajarilmadi. Bot huquqlarini tekshirib, /ban {target_id} ni qayta yuboring."
                )
            record.update(banned=True, pending_ban=False, banned_at=time.time())
            saved = save_state()
            text = f"🚫 {await get_user_info(target_id)} guruhdan bloklandi."
            if warning:
                text += "\nSabab: 2 ta ogohlantirish yig‘ildi (2/2)."
            if not saved:
                text += "\n⚠️ Bloklandi, lekin natijani diskka saqlashda xatolik yuz berdi."
            active = [str(key[1]) for key, deal in savdo_ma_lumotlari.items()
                      if key[0] == message.chat.id and deal.get("status") not in TERMINAL_TRADE_STATUSES
                      and target_id in (deal.get("oluvchi_id"), deal.get("sotuvchi_id"))]
            if active:
                text += "\n⚠️ Faol savdosi bor: #" + ", #".join(active) + ". Savdo holatini tekshiring."
        else:
            text = (f"⚠️ {await get_user_info(target_id)} ga ogohlantirish berildi: <b>{count}/2</b>."
                    "\nKeyingi ogohlantirishda guruhdan bloklanadi.")
        if reason:
            text += f"\n📝 Sabab: {html.escape(reason[:300])}"
        await message.answer(text)
    except ValueError as exc:
        await message.answer(html.escape(str(exc)))
    except Exception as exc:
        logging.warning("Moderatsiya buyrug‘i bajarilmadi: %s", exc)
        await message.answer("Buyruq bajarilmadi. Foydalanuvchi IDsi va botning guruh huquqlarini tekshiring.")


# --- YORDAM KOMANDASI ---
@dp.message(Command("yordam", "help"))
async def help_command(message: types.Message):
    """Buyruqlar qo‘llanmasi faqat .env adminlari uchun."""
    if not await require_bot_admin(message):
        return
    help_text = """
\u2728 <b>SAVDO BOTI</b>

Botga shaxsiy chatda /boshlash yuboring va «🛍 Savdo boshlash» tugmasini bosing.
Guruh bitta bo‘lsa avtomatik tanlanadi; bir nechta bo‘lsa o‘zingiz tanlaysiz.
O‘z rolingiz va summani kiriting. Bot bergan taklif havolasini sherigingizga yuboring.
Sherigingiz havolani ochgach savdo tanlangan guruhda ochiladi. Username yoki ID kiritish shart emas.
Taklif havolasi bir martalik, 30 daqiqa amal qiladi va uni menyudan bekor qilish mumkin.
Sherigingiz havolani ochgach, ikkala qatnashchiga guruhda vaqtinchalik adminlik beriladi va savdo boshlanadi.
.env dagi adminlarda qo‘shimcha «Savdo boshlash (Admin)» va «Admin sozlamalari» bor.
Admin savdosida faqat summa kiritiladi va sotuvchi/oluvchi uchun ikkita havola beriladi.

Guruhda quyidagi buyruq bilan savdo ochish faqat adminlar uchun:
\U0001f6cd <code>/boshlash OLUVCHI_ID SOTUVCHI_ID NARX</code>
Birinchi ID — oluvchi, ikkinchi ID — sotuvchi.
Misol: <code>/boshlash 123456789 987654321 100000</code>
Narx: 100000, 100.000 yoki 100 000. o/s belgilari kerak emas.

\U0001f464 USER - ID, @username yoki profil havolasi

Yangi savdolarda alohida «Roziman» bosqichi yo‘q.

Quyidagi boshqaruv buyruqlari faqat adminlar uchun:
\U0001f3c1 <code>/tugatish [ID]</code> - faol yoki xatoli savdoni yakunlash
<code>/tushdi [ID]</code> - pul tushganini tasdiqlash; faqat to‘lov bosqichida
<code>/tushmadi [ID]</code> - to‘lovdagi savdoni bekor qilish; faqat to‘lov bosqichida
ID o‘rniga savdo raqami yoki qatnashchi Telegram IDsini yozing.
Yoki qatnashchi/chek/savdo xabariga reply qilib buyruq yuboring.
\U0001f4ca <code>/holat</code> - savdolar holati
<code>/yordam</code> - qo‘llanma
<code>/ogohlantirish USER_ID [sabab]</code> yoki <code>/warn</code> — ogohlantirish; 2 tasidan keyin guruhdan ban.
<code>/ban USER_ID [sabab]</code> yoki <code>/cheklash</code> — guruhdan darhol bloklash.
Bu buyruqlarni foydalanuvchining xabariga reply qilib ham yuborish mumkin.
Shaxsiy chatdagi <code>/bekor</code> faqat o‘z shaklingiz yoki hali boshlanmagan taklifingizni bekor qiladi.
"""
    if not message.from_user or message.from_user.id not in ADMINS:
        help_text = help_text.split("Guruhda quyidagi buyruq", 1)[0]
    await message.answer(help_text)

# --- HAMMA SAVDOLAR TOPLAMI ---
async def admin_panel_allowed(call: types.CallbackQuery) -> bool:
    if call.message and call.message.chat.type == "private" and call.from_user.id in ADMINS:
        return True
    await call.answer("Bu bo‘lim faqat bot adminlari uchun.", show_alert=True)
    return False


@dp.callback_query(F.data.startswith("admin:"))
async def admin_panel_callback(call: types.CallbackQuery):
    """Eski inline menyularni pastki klaviatura menyusiga almashtiradi."""
    if not await admin_panel_allowed(call):
        return
    await call.answer()
    try:
        await call.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    message = call.message.model_copy(update={"from_user": call.from_user}).as_(bot)
    await send_admin_groups(message)


@dp.message(Command("holat", "status"))
async def status_command(message: types.Message):
    """Joriy guruhdagi kutilayotgan va faol savdolarni raqamlari bilan ko‘rsatadi."""
    if not await require_bot_admin(message):
        return
    rows = []
    for (chat_id, trade_number), deal in sorted(savdo_ma_lumotlari.items(), key=lambda item: item[0][1]):
        if chat_id != message.chat.id or deal["status"] in TERMINAL_TRADE_STATUSES:
            continue
        seller = deal["sotuvchi_id"]
        buyer = deal["oluvchi_id"]
        status_label = {
            STATUS_PENDING: "Tasdiqlanmoqda \U0001f535",
            STATUS_PAYING: "To\u2018lanmoqda \U0001f7e2",
            STATUS_TRADING: "Savdoda \U0001f7e1",
            "Yakunlandi": "Yakunlash tasdig‘i kutilmoqda",
            "Adminlikda xatolik": "Adminlik berishda xatolik",
            "Adminlikni olishda xatolik": "Adminlikni olishda xatolik",
        }.get(deal["status"], deal["status"])
        created_at = float(deal.get("created_at", 0))
        started_at = (
            datetime.fromtimestamp(created_at, TASHKENT_TZ).strftime("%d.%m.%Y %H:%M")
            if created_at else "Vaqt noma\u2019lum"
        )
        rows.append(
            f"\u2728 <b>Savdo #{trade_number}</b> - {html.escape(status_label)}\n"
            f"\U0001f552 Boshlangan: <code>{started_at}</code>\n"
            f"\U0001f9d1\u200d\U0001f4bc Sotuvchi: {await get_user_info(seller)}\n"
            f"\U0001f6d2 Oluvchi: {await get_user_info(buyer)}"
        )
    if not rows:
        return await message.answer("📭 Bu guruhda kutilayotgan yoki faol savdo yo‘q.")
    await message.answer("📊 <b>SAVDOLAR HOLATI</b>\n\n" + "\n\n".join(rows))

@dp.message()
async def cache_group_usernames(message: types.Message):
    """Guruhda ko‘rilgan foydalanuvchilarning @username'larini keyingi buyruqlar uchun eslab qoladi."""
    if message.chat.type not in ("group", "supergroup"):
        return
    remember_group(message.chat)
    if message.from_user:
        remember_user(message.chat.id, message.from_user)
    for member in message.new_chat_members or []:
        remember_user(message.chat.id, member)


@dp.my_chat_member()
async def track_bot_group_membership(event: types.ChatMemberUpdated):
    if event.chat.type not in ("group", "supergroup"):
        return
    # Guruhdan chiqarilish qo‘lda berilgan ruxsatni o‘zgartirmaydi.
    # Ro‘yxatdagi guruhning holatini admin menyuda ko‘rish mumkin.
    remember_group(event.chat)

# --- BOTNI ISHGA TUSHIRISH ---
async def main():
    """BOTNI ISHGA TUSHURISH"""
    logging.basicConfig(level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logging.info("BOT ISHGA TUSHMOQDA...")
    await repair_finished_trade_admins()
    for (chat_id, trade_number), deal in list(savdo_ma_lumotlari.items()):
        if chat_id in allowed_groups and deal["status"] == STATUS_PENDING:
            elapsed = time.time() - deal.get("created_at", time.time())
            asyncio.create_task(timeout_cancel(chat_id, trade_number, max(0, 600 - elapsed)))
    try:
        for admin_id in ADMINS:
            await bot.send_message(admin_id, "🤖 <b>BOT ISHGA TUSHDI!</b>")
    except Exception as e:
        logging.warning(f"ADMINGA XABAR YUBORISHDA XATOLIK: {e}")
    await dp.start_polling(bot)
if __name__ == "__main__":
    asyncio.run(main())









