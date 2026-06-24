"""
handlers/user/profile.py
----------------------------
Личный кабинет: контактные данные, реферальная ссылка, баланс бонусов,
история заказов с деталями каждого заказа.
"""

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.database.models import ORDER_STATUS_LABELS
from bot.keyboards.user_kb import profile_kb, orders_history_kb, back_to_menu_kb

router = Router(name="user_profile")


class EditProfileStates(StatesGroup):
    waiting_phone = State()
    waiting_address = State()


@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await db.get_user_by_telegram_id(session, callback.from_user.id)
    text = (
        f"👤 <b>Личный кабинет</b>\n\n"
        f"Имя: {user.full_name or '—'}\n"
        f"Телефон: {user.phone or 'не указан'}\n"
        f"Адрес: {user.address or 'не указан'}\n"
        f"💰 Бонусный баланс: {user.bonus_balance}₸\n"
        f"🔗 Реферальный код: <code>{user.referral_code}</code>"
    )
    await callback.message.edit_text(text, reply_markup=profile_kb())
    await callback.answer()


@router.callback_query(F.data == "my_referral")
async def show_referral_link(callback: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    user = await db.get_user_by_telegram_id(session, callback.from_user.id)
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start={user.referral_code}"
    text = (
        f"🔗 <b>Ваша реферальная ссылка:</b>\n{link}\n\n"
        f"Приглашайте друзей! За первый оплаченный заказ друга вы получите бонус "
        f"на баланс.\n\n💰 Текущий баланс бонусов: {user.bonus_balance}₸"
    )
    await callback.message.edit_text(text, reply_markup=back_to_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "edit_phone")
async def ask_phone(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(EditProfileStates.waiting_phone)
    await callback.message.edit_text("📞 Введите новый номер телефона:")
    await callback.answer()


@router.message(EditProfileStates.waiting_phone)
async def save_phone(message: Message, session: AsyncSession, state: FSMContext) -> None:
    await db.update_user_contact(session, message.from_user.id, phone=message.text.strip())
    await state.clear()
    await message.answer("✅ Телефон обновлён.", reply_markup=profile_kb())


@router.callback_query(F.data == "edit_address")
async def ask_address(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(EditProfileStates.waiting_address)
    await callback.message.edit_text("🏠 Введите новый адрес:")
    await callback.answer()


@router.message(EditProfileStates.waiting_address)
async def save_address(message: Message, session: AsyncSession, state: FSMContext) -> None:
    await db.update_user_contact(session, message.from_user.id, address=message.text.strip())
    await state.clear()
    await message.answer("✅ Адрес обновлён.", reply_markup=profile_kb())


@router.callback_query(F.data == "orders_history")
async def show_orders_history(callback: CallbackQuery, session: AsyncSession) -> None:
    orders = await db.get_user_orders(session, callback.from_user.id)
    if not orders:
        await callback.message.edit_text("📦 У вас пока нет заказов.", reply_markup=back_to_menu_kb())
        await callback.answer()
        return
    await callback.message.edit_text("📦 <b>Ваши заказы:</b>", reply_markup=orders_history_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("order_detail_"))
async def show_order_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split("_")[-1])
    order = await db.get_order(session, order_id)
    if not order or order.user.telegram_id != callback.from_user.id:
        await callback.answer("Заказ не найден", show_alert=True)
        return

    items_text = "\n".join(f"• {i.product_name} x{i.quantity} = {i.price * i.quantity}₸" for i in order.items)
    text = (
        f"📦 <b>Заказ №{order.id}</b>\n"
        f"Статус: {ORDER_STATUS_LABELS.get(order.status, order.status)}\n"
        f"Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"{items_text}\n\n"
        f"💰 Итого: <b>{order.total_price}₸</b>\n"
        f"Способ оплаты: {order.payment_method}"
    )
    await callback.message.edit_text(text, reply_markup=back_to_menu_kb())
    await callback.answer()
