"""
handlers/user/search.py
---------------------------
Поиск товаров по названию/описанию через FSM: бот просит ввести запрос,
пользователь пишет текст, бот ищет совпадения в БД.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.states.order_states import SearchStates
from bot.keyboards.user_kb import products_list_kb, back_to_menu_kb

router = Router(name="user_search")


@router.callback_query(F.data == "search")
async def start_search(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_query)
    await callback.message.edit_text(
        "🔎 Введите название или часть названия товара для поиска:",
        reply_markup=back_to_menu_kb(),
    )
    await callback.answer()


@router.message(SearchStates.waiting_query)
async def process_search(message: Message, session: AsyncSession, state: FSMContext) -> None:
    query = message.text.strip()
    if len(query) < 2:
        await message.answer("Запрос слишком короткий, введите минимум 2 символа.")
        return

    products = await db.search_products(session, query)
    await state.clear()

    if not products:
        await message.answer(
            f"😔 По запросу «{query}» ничего не найдено.",
            reply_markup=back_to_menu_kb(),
        )
        return

    await message.answer(
        f"🔎 Результаты поиска по запросу «{query}»:",
        reply_markup=products_list_kb(products, category_id=0),
    )
