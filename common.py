"""
handlers/common.py
---------------------
Общие хендлеры: /start (включая обработку реферальных ссылок),
возврат в главное меню, обработка "пустых" callback'ов (noop).
"""

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.keyboards.user_kb import main_menu_kb

router = Router(name="common")

WELCOME_TEXT = (
    "👋 Здравствуйте, {name}!\n\n"
    "Добро пожаловать в наш интернет-магазин.\n"
    "Здесь вы можете просмотреть каталог товаров, оформить заказ и оплатить "
    "удобным способом.\n\n"
    "Выберите действие в меню ниже 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession, state: FSMContext) -> None:
    """
    Обработка команды /start.
    Если бот был открыт по реферальной ссылке вида https://t.me/bot?start=REFCODE,
    payload (REFCODE) придёт в message.text после /start.
    """
    await state.clear()

    referred_by_telegram_id = None
    args = message.text.split(maxsplit=1)
    if len(args) > 1:
        ref_code = args[1].strip()
        # Ищем пользователя — обладателя этого реферального кода
        referrer = await db.get_user_by_telegram_id(session, message.from_user.id)
        if referrer is None:  # пользователь точно новый, ищем по коду
            from sqlalchemy import select
            from bot.database.models import User
            result = await session.execute(select(User).where(User.referral_code == ref_code))
            found = result.scalar_one_or_none()
            if found:
                referred_by_telegram_id = found.telegram_id

    user = await db.get_or_create_user(
        session,
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
        referred_by=referred_by_telegram_id,
    )

    await message.answer(
        WELCOME_TEXT.format(name=user.full_name or "друг"),
        reply_markup=main_menu_kb(),
    )


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "🏠 Главное меню. Выберите действие:",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    """Кнопка-заглушка (например, отображение количества в корзине) — просто гасим часики."""
    await callback.answer()


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("🏠 Главное меню:", reply_markup=main_menu_kb())
