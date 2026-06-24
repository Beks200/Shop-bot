"""
handlers/user/cart.py
-------------------------
Просмотр и управление корзиной: изменение количества, удаление позиций,
очистка корзины. Переход к оформлению заказа реализован в order.py.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.keyboards.user_kb import cart_kb

router = Router(name="user_cart")


def _cart_text(cart_items) -> str:
    if not cart_items:
        return "🛒 Ваша корзина пуста.\n\nЗайдите в каталог, чтобы выбрать товары!"
    total = sum(i.product.price * i.quantity for i in cart_items)
    lines = ["🛒 <b>Ваша корзина:</b>\n"]
    for item in cart_items:
        lines.append(f"• {item.product.name} — {item.quantity} шт. x {item.product.price}₸ = {item.product.price * item.quantity}₸")
    lines.append(f"\n💰 <b>Итого: {total}₸</b>")
    return "\n".join(lines)


@router.callback_query(F.data == "cart")
async def show_cart(callback: CallbackQuery, session: AsyncSession) -> None:
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    await callback.message.edit_text(_cart_text(cart_items), reply_markup=cart_kb(cart_items))
    await callback.answer()


@router.callback_query(F.data.startswith("cart_inc_"))
async def increase_qty(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split("_")[-1])
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    item = next((i for i in cart_items if i.id == item_id), None)
    if not item:
        await callback.answer("Позиция не найдена", show_alert=True)
        return
    if item.quantity + 1 > item.product.stock:
        await callback.answer("Превышен остаток на складе 😔", show_alert=True)
        return
    await db.set_cart_item_quantity(session, item_id, item.quantity + 1)
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    await callback.message.edit_text(_cart_text(cart_items), reply_markup=cart_kb(cart_items))
    await callback.answer()


@router.callback_query(F.data.startswith("cart_dec_"))
async def decrease_qty(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split("_")[-1])
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    item = next((i for i in cart_items if i.id == item_id), None)
    if not item:
        await callback.answer("Позиция не найдена", show_alert=True)
        return
    await db.set_cart_item_quantity(session, item_id, item.quantity - 1)
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    await callback.message.edit_text(_cart_text(cart_items), reply_markup=cart_kb(cart_items))
    await callback.answer()


@router.callback_query(F.data.startswith("cart_del_"))
async def delete_item(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split("_")[-1])
    await db.remove_cart_item(session, item_id)
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    await callback.message.edit_text(_cart_text(cart_items), reply_markup=cart_kb(cart_items))
    await callback.answer("Удалено из корзины")


@router.callback_query(F.data == "cart_clear")
async def clear_cart(callback: CallbackQuery, session: AsyncSession) -> None:
    await db.clear_cart(session, callback.from_user.id)
    await callback.message.edit_text(_cart_text([]), reply_markup=cart_kb([]))
    await callback.answer("Корзина очищена")
