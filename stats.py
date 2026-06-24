"""
handlers/admin/stats.py
----------------------------
Статистика магазина (пользователи, заказы, выручка) и ручной запуск
резервного копирования базы данных.
"""

import os

from aiogram import Router, F
from aiogram.types import CallbackQuery, FSInputFile
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.middlewares.admin_filter import IsAdmin
from bot.keyboards.user_kb import back_to_menu_kb
from bot.utils.backup import backup_database
from bot.utils.logger import logger

router = Router(name="admin_stats")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "adm_stats")
async def show_stats(callback: CallbackQuery, session: AsyncSession) -> None:
    users_count = await db.count_users(session)
    orders_count = await db.count_orders(session)
    revenue = await db.get_total_revenue(session)

    text = (
        "📊 <b>Статистика магазина</b>\n\n"
        f"👥 Пользователей: {users_count}\n"
        f"🧾 Заказов всего: {orders_count}\n"
        f"💰 Выручка (оплаченные заказы): {revenue}₸"
    )
    await callback.message.edit_text(text, reply_markup=back_to_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "adm_backup")
async def make_backup(callback: CallbackQuery, session: AsyncSession) -> None:
    await callback.answer("⏳ Создаю резервную копию...")
    try:
        filepath = backup_database()
        await db.log_admin_action(session, callback.from_user.id, "Ручной бэкап БД")
        await callback.message.answer_document(
            FSInputFile(filepath, filename=os.path.basename(filepath)),
            caption="💾 Резервная копия базы данных готова.",
        )
    except Exception as e:
        logger.error(f"Ошибка резервного копирования: {e}")
        await callback.message.answer(f"❌ Ошибка при создании бэкапа: {e}")
