import asyncio
import os
import json
from pathlib import Path
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup,
                           FSInputFile, BotCommand, BotCommandScopeAllPrivateChats)

BOT_TOKEN = os.getenv("BOT_TOKEN", "8213678908:AAGOvmJSFN4da2NHde7tvupEhpukdflzRFk")
MEDIA_FOLDER = "image"
USERS_DB = Path("users.json")
ADMIN_ID = int(os.getenv("ADMIN_ID", "857110651"))  # твой user id

dp = Dispatcher()


# ========== Хелперы ==========
def load_users():
    if USERS_DB.exists():
        return json.loads(USERS_DB.read_text(encoding="utf-8"))
    return {}  # { "<chat_id>": {"menu_message_id": 123} }

def save_users(data: dict):
    USERS_DB.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def build_menu_kb() -> InlineKeyboardMarkup:
    # Обновляй кнопки здесь — /refresh_all подтянет их всем
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎁т", callback_data="file:cat.gif")],
            [InlineKeyboardButton(text="❤️", callback_data="file:kowalski-porno.gif")]
        ]
    )

async def send_or_edit_menu(bot: Bot, chat_id: int, message_id: int | None) -> int:
    """
    Переиспользует существующее меню (edit), если есть message_id, иначе шлёт новое.
    Возвращает актуальный message_id меню.
    """
    kb = build_menu_kb()
    if message_id:
        try:
            await bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=kb)
            return message_id
        except Exception:
            # сообщение могли удалить/очистить — отправим новое
            pass
    msg = await bot.send_message(chat_id, "Тицяй сюди:", reply_markup=kb)
    return msg.message_id


# ========== Команды/Хендлеры ==========
@dp.message(CommandStart())
async def cmd_start(message: types.Message, bot: Bot):
    users = load_users()
    # Отправляем новое меню (или правим старое, если уже есть запись)
    prev_id = users.get(str(message.chat.id), {}).get("menu_message_id")
    new_id = await send_or_edit_menu(bot, message.chat.id, prev_id)

    users[str(message.chat.id)] = {"menu_message_id": new_id}
    save_users(users)


@dp.message(Command("refresh_all"))
async def cmd_refresh_all(message: types.Message, bot: Bot):
    # Ограничим команду админом
    if message.from_user.id != ADMIN_ID:
        return

    users = load_users()
    updated = 0
    created = 0

    for chat_id_str, data in users.copy().items():
        chat_id = int(chat_id_str)
        prev_id = data.get("menu_message_id")

        try:
            new_id = await send_or_edit_menu(bot, chat_id, prev_id)
            if prev_id and new_id == prev_id:
                updated += 1
            else:
                created += 1
            users[chat_id_str]["menu_message_id"] = new_id
        except Exception:
            # Пользователь мог блокировать бота и т.п. — пропускаем
            continue

    save_users(users)
    await message.answer(f"Готово.")


@dp.callback_query(F.data.startswith("file:"))
async def send_specific_file(callback: types.CallbackQuery, bot: Bot):
    filename = callback.data.split("file:")[1]
    file_path = os.path.join(MEDIA_FOLDER, filename)

    if not os.path.exists(file_path):
        await callback.answer("❌ Файл не найден!", show_alert=True)
        return

    await callback.answer("Отправляю файл...")
    file = FSInputFile(file_path)

    if filename.lower().endswith((".gif", ".mp4")):
        await bot.send_animation(chat_id=callback.message.chat.id, animation=file)
    else:
        await bot.send_photo(chat_id=callback.message.chat.id, photo=file)


async def set_commands(bot: Bot):
    # Кнопка в системном меню Telegram (не требует /start)
    commands = [BotCommand(command="start", description="Старт")]
    # Лучше указать scope для приватных чатов — так обновляется быстрее и предсказуемее
    await bot.set_my_commands(commands, scope=BotCommandScopeAllPrivateChats())


async def main():
    if not BOT_TOKEN or BOT_TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
        raise RuntimeError("Укажи токен бота!")
    os.makedirs(MEDIA_FOLDER, exist_ok=True)

    bot = Bot(BOT_TOKEN)
    await set_commands(bot)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())