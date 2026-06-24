"""
handlers/admin/orders.py
-----------------------------
Просмотр всех заказов (с фильтром по статусу), изменение статуса заказа
(с автоматическим уведомлением покупателя) и выгрузка заказов в Excel.
"""

import os

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, FSInputFile
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.database.models import ORDER_STATUS_LABELS
from bot.middlewares.admin_filter import IsAdmin
from bot.keyboards.admin_kb import admin_orders_filter_kb, admin_orders_list_kb, admin_order_detail_kb
from bot.utils.excel_export import export_orders_to_excel
from bot.utils.notifications import notify_order_status_change

router = Router(name="admin_orders")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "adm_orders")
async def show_orders_filter(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🧾 <b>Заказы</b>\n\nВыберите статус для фильтрации или просмотрите все заказы:",
        reply_markup=admin_orders_filter_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "adm_orders_all")
async def show_all_orders(callback: CallbackQuery, session: AsyncSession) -> None:
    orders = await db.get_all_orders(session)
    await _render_orders_list(callback, orders, "Все заказы")


@router.callback_query(F.data.startswith("adm_orders_status_"))
async def show_orders_by_status(callback: CallbackQuery, session: AsyncSession) -> None:
    status = callback.data.split("adm_orders_status_")[1]
    orders = await db.get_all_orders(session, status=status)
    await _render_orders_list(callback, orders, ORDER_STATUS_LABELS.get(status, status))


async def _render_orders_list(callback: CallbackQuery, orders, title: str) -> None:
    if not orders:
        await callback.message.edit_text(f"📭 Заказов со статусом «{title}» нет.", reply_markup=admin_orders_filter_kb())
        await callback.answer()
        return
    await callback.message.edit_text(
        f"🧾 <b>{title}</b> ({len(orders)} шт.):",
        reply_markup=admin_orders_list_kb(orders),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_order_"))
async def show_order_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split("_")[-1])
    order = await db.get_order(session, order_id)
    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return

    items_text = "\n".join(f"• {i.product_name} x{i.quantity} = {i.price * i.quantity}₸" for i in order.items)
    text = (
        f"🧾 <b>Заказ №{order.id}</b>\n"
        f"Статус: {ORDER_STATUS_LABELS.get(order.status, order.status)}\n"
        f"Покупатель: {order.user.full_name} (@{order.user.username or '—'}, id: {order.user.telegram_id})\n"
        f"Телефон: {order.phone or '—'}\nАдрес: {order.address or '—'}\n"
        f"Способ оплаты: {order.payment_method}\n"
        f"Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"{items_text}\n\n"
        f"💰 Итого: <b>{order.total_price}₸</b>"
    )
    await callback.message.edit_text(text, reply_markup=admin_order_detail_kb(order))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_set_status_"))
async def set_order_status(callback: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    # callback_data вида adm_set_status_<order_id>_<status>
    parts = callback.data.split("_")
    order_id, status = int(parts[3]), parts[4]

    await db.update_order_status(session, order_id, status)
    await db.log_admin_action(session, callback.from_user.id, f"Статус заказа #{order_id} изменён на {status}")

    order = await db.get_order(session, order_id)
    await notify_order_status_change(bot, order, status)

    text = (
        f"🧾 <b>Заказ №{order.id}</b>\n"
        f"Статус: {ORDER_STATUS_LABELS.get(order.status, order.status)}\n"
        f"Покупатель: {order.user.full_name}\n"
        f"💰 Итого: <b>{order.total_price}₸</b>\n\n"
        f"✅ Статус обновлён, покупатель уведомлён."
    )
    await callback.message.edit_text(text, reply_markup=admin_order_detail_kb(order))
    await callback.answer()


@router.callback_query(F.data == "adm_orders_export")
async def export_orders(callback: CallbackQuery, session: AsyncSession) -> None:
    orders = await db.get_all_orders(session)
    if not orders:
        await callback.answer("Нет заказов для выгрузки", show_alert=True)
        return

    await callback.answer("⏳ Формирую файл...")
    filepath = export_orders_to_excel(orders)
    await callback.message.answer_document(
        FSInputFile(filepath, filename=os.path.basename(filepath)),
        caption=f"📊 Выгрузка заказов ({len(orders)} шт.)",
    )
    await db.log_admin_action(session, callback.from_user.id, "Выгрузка заказов в Excel")
