"""
handlers/admin/main.py
--------------------------
Команда /admin — открывает админ-панель. Доступна только пользователям
из ADMIN_IDS (см. middlewares/admin_filter.py — фильтр накладывается на роутер).
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.middlewares.admin_filter import IsAdmin
from bot.keyboards.admin_kb import admin_main_kb

router = Router(name="admin_main")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("🛠 <b>Админ-панель</b>\n\nВыберите раздел:", reply_markup=admin_main_kb())


@router.callback_query(F.data == "adm_main")
async def cb_admin_main(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("🛠 <b>Админ-панель</b>\n\nВыберите раздел:", reply_markup=admin_main_kb())
    await callback.answer()
