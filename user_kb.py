"""
keyboards/user_kb.py
-----------------------
Все inline-клавиатуры, которые видит обычный пользователь.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import Category, Product, CartItem, Order


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🛍 Каталог", callback_data="catalog")
    builder.button(text="🔎 Поиск", callback_data="search")
    builder.button(text="🛒 Корзина", callback_data="cart")
    builder.button(text="👤 Личный кабинет", callback_data="profile")
    builder.button(text="📦 История заказов", callback_data="orders_history")
    builder.button(text="💬 Связаться с администратором", callback_data="support")
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"cat_{cat.id}")
    builder.button(text="⬅️ Назад в меню", callback_data="main_menu")
    builder.adjust(2)
    return builder.as_markup()


def products_list_kb(products: list[Product], category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in products:
        title = p.name if p.stock > 0 else f"{p.name} (нет в наличии)"
        builder.button(text=title, callback_data=f"product_{p.id}")
    builder.button(text="⬅️ К категориям", callback_data="catalog")
    builder.adjust(1)
    return builder.as_markup()


def product_card_kb(product: Product) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if product.stock > 0:
        builder.button(text="🛒 В корзину", callback_data=f"add_to_cart_{product.id}")
    else:
        builder.button(text="❌ Нет в наличии", callback_data="noop")
    builder.button(text="⬅️ Назад", callback_data=f"cat_{product.category_id}")
    builder.adjust(1)
    return builder.as_markup()


def cart_kb(cart_items: list[CartItem]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in cart_items:
        builder.button(text="➖", callback_data=f"cart_dec_{item.id}")
        builder.button(text=f"{item.product.name} x{item.quantity}", callback_data="noop")
        builder.button(text="➕", callback_data=f"cart_inc_{item.id}")
        builder.button(text="🗑", callback_data=f"cart_del_{item.id}")
    builder.adjust(4)
    if cart_items:
        builder.row(InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout"))
        builder.row(InlineKeyboardButton(text="🗑 Очистить корзину", callback_data="cart_clear"))
    builder.row(InlineKeyboardButton(text="⬅️ В меню", callback_data="main_menu"))
    return builder.as_markup()


def confirm_kb(yes_cb: str, no_cb: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да", callback_data=yes_cb)
    builder.button(text="❌ Нет", callback_data=no_cb)
    builder.adjust(2)
    return builder.as_markup()


def payment_method_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Оплата через Telegram", callback_data="pay_telegram")
    builder.button(text="₮ Оплата криптовалютой", callback_data="pay_crypto")
    builder.adjust(1)
    return builder.as_markup()


def crypto_payment_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Я оплатил, отправить подтверждение", callback_data="crypto_paid")
    builder.adjust(1)
    return builder.as_markup()


def back_to_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ В главное меню", callback_data="main_menu")
    return builder.as_markup()


def orders_history_kb(orders: list[Order]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in orders:
        builder.button(text=f"Заказ №{o.id} — {o.total_price}₸", callback_data=f"order_detail_{o.id}")
    builder.button(text="⬅️ В меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()


def profile_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Изменить телефон", callback_data="edit_phone")
    builder.button(text="✏️ Изменить адрес", callback_data="edit_address")
    builder.button(text="🔗 Моя реферальная ссылка", callback_data="my_referral")
    builder.button(text="⬅️ В меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()
