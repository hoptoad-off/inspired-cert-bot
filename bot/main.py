import asyncio
import logging
import sys
import tempfile
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import BufferedInputFile, KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove

from bot import certificates, db, render
from bot.config import ADMIN_IDS, BOT_TOKEN
from bot.contacts import normalize_phone
from scripts import apply_cert_names, import_talks, import_xlsx

dp = Dispatcher()

SHARE_KB = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Поделиться номером", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True,
)


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Здравствуйте! Это бот сертификатов форума Inspired Tashkent 2026.\n"
        "Чтобы получить сертификат, отправьте номер телефона, указанный при регистрации, "
        "— нажмите кнопку ниже.",
        reply_markup=SHARE_KB,
    )


@dp.message(F.contact)
async def on_contact(message: Message) -> None:
    contact = message.contact
    if contact.user_id != message.from_user.id:
        return await message.answer("Пожалуйста, отправьте свой номер кнопкой ниже.", reply_markup=SHARE_KB)

    found = await db.find_participants(phone=normalize_phone(contact.phone_number))
    if not found and message.from_user.username:
        # some people registered with their @username instead of a phone
        found = await db.find_participants(username=message.from_user.username.lower())
    logging.info(
        "contact from %s: phone=%s -> %s",
        message.from_user.id, normalize_phone(contact.phone_number), [p["id"] for p in found] or "not found",
    )
    if not found:
        return await message.answer(
            "Не нашли этот номер в списке участников форума. "
            "Если вы регистрировались с другим номером — обратитесь к организаторам.",
            reply_markup=ReplyKeyboardRemove(),
        )

    await db.link_tg_user([p["id"] for p in found], message.from_user.id)
    await send_certificate(message, found)


async def send_certificate(message: Message, found: list[dict], preview: bool = False) -> None:
    participant = certificates.pick(found)
    talks = await db.find_talks(found)
    wait = await message.answer("Готовим ваш сертификат…", reply_markup=ReplyKeyboardRemove())
    await message.bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_DOCUMENT)
    try:
        certs = await certificates.build(participant, talks)
    except Exception:
        logging.exception("render failed for participant %s", participant["id"])
        await wait.edit_text("Не получилось сформировать сертификат. Попробуйте позже или напишите организаторам.")
        return
    await wait.delete()
    for stem, pdf, png, story in certs:
        await message.answer_photo(BufferedInputFile(png, f"{stem}.png"))
        await message.answer_document(
            BufferedInputFile(pdf, f"{stem}.pdf"),
            caption="Спасибо за участие в Inspired Tashkent 2026! Ваш сертификат 🎓",
        )
        await message.answer_photo(
            BufferedInputFile(story, f"{stem}_story.png"),
            caption="А это — для сторис в Instagram. Будем рады, если поделитесь! ✨",
        )
    if not preview:
        await db.mark_sent(participant["id"])


@dp.message(Command("id"))
async def my_id(message: Message) -> None:
    await message.answer(f"Ваш Telegram ID: <code>{message.from_user.id}</code>", parse_mode="HTML")


@dp.message(Command("check"))
async def check(message: Message, command: CommandObject) -> None:
    """Admin only: /check <phone or @username> — show what that person would receive."""
    if message.from_user.id not in ADMIN_IDS:
        return await fallback(message)
    query = (command.args or "").strip()
    if not query:
        return await message.answer("Использование: /check +998901234567 или /check @username")
    if query.startswith("@"):
        found = await db.find_participants(username=query[1:].lower())
    else:
        found = await db.find_participants(phone=normalize_phone(query))
    if not found:
        return await message.answer(f"«{query}» нет в списке.")
    participant = certificates.pick(found)
    talks = await db.find_talks(found)
    role = certificates.cert_role(participant, talks)
    talks_text = "".join(f"\n• {t['title']}" for t in talks)
    await message.answer(
        f"Найдено записей: {len(found)}. Сертификат для: {certificates.cert_name(participant)} "
        f"(сертификат: {role}, статус в таблице: {participant['status_raw']})."
        + (f"\nДоклады:{talks_text}" if talks else "")
    )
    await send_certificate(message, found, preview=True)


@dp.message(F.document)
async def upload(message: Message) -> None:
    """Admin only: send the registrations .xlsx, a day schedule .xlsx or cert_names .csv to load it."""
    if message.from_user.id not in ADMIN_IDS:
        return await fallback(message)
    name = message.document.file_name or ""
    suffix = Path(name).suffix.lower()
    if suffix not in (".xlsx", ".csv"):
        return await message.answer("Пришлите .xlsx (заявки или расписание дня) или .csv с именами.")
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / f"upload{suffix}")
        await message.bot.download(message.document, destination=path)
        try:
            if suffix == ".csv":
                kind, report = "имена для сертификатов", await asyncio.to_thread(apply_cert_names.main, path)
            elif await asyncio.to_thread(import_talks.sheet_day, path):
                kind, report = "расписание", await asyncio.to_thread(import_talks.main, [path])
            else:
                kind, report = "заявки", await asyncio.to_thread(import_xlsx.main, path)
        except Exception as e:
            logging.exception("import of %s failed", name)
            return await message.answer(f"Не получилось загрузить {name}: {e}")
    text = f"Загружено ({kind}): {name}\n" + "\n".join(report)
    await message.answer(text[:4000])


@dp.message()
async def fallback(message: Message) -> None:
    await message.answer("Чтобы получить сертификат, нажмите кнопку ниже.", reply_markup=SHARE_KB)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)  # Railway marks stderr as errors
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN is not set — put the token from @BotFather into .env")
    db.migrate_sync()
    await db.pool.open()
    try:
        await dp.start_polling(Bot(BOT_TOKEN))
    finally:
        await render.close()
        await db.pool.close()


if __name__ == "__main__":
    asyncio.run(main())
