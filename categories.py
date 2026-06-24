"""
handlers/admin/categories.py
---------------------------------
Добавление и удаление категорий товаров.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.middlewares.admin_filter import IsAdmin
from bot.states.admin_states import AddCategoryStates
from bot.keyboards.admin_kb import admin_categories_kb

router = Router(name="admin_categories")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "adm_categories")
async def show_categories(callback: CallbackQuery, session: AsyncSession) -> None:
    categories = await db.get_categories(session)
    await callback.message.edit_text(
        "🗂 <b>Управление категориями</b>\n\nНажмите на категорию, чтобы удалить её:",
        reply_markup=admin_categories_kb(categories),
    )
    await callback.answer()


@router.callback_query(F.data == "adm_add_category")
async def ask_category_name(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddCategoryStates.waiting_name)
    await callback.message.edit_text("✏️ Введите название новой категории:")
    await callback.answer()


@router.message(AddCategoryStates.waiting_name)
async def save_category(message: Message, session: AsyncSession, state: FSMContext) -> None:
    name = message.text.strip()
    await db.create_category(session, name)
    await db.log_admin_action(session, message.from_user.id, f"Добавлена категория: {name}")
    await state.clear()

    categories = await db.get_categories(session)
    await message.answer(
        f"✅ Категория «{name}» добавлена.",
        reply_markup=admin_categories_kb(categories),
    )


@router.callback_query(F.data.startswith("adm_delete_category_"))
async def delete_category(callback: CallbackQuery, session: AsyncSession) -> None:
    category_id = int(callback.data.split("_")[-1])
    category = await db.get_category(session, category_id)
    name = category.name if category else "?"

    await db.delete_category(session, category_id)
    await db.log_admin_action(session, callback.from_user.id, f"Удалена категория: {name}")

    categories = await db.get_categories(session)
    await callback.message.edit_text(
        f"🗑 Категория «{name}» удалена.\n\n🗂 Список категорий:",
        reply_markup=admin_categories_kb(categories),
    )
    await callback.answer()
