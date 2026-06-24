"""
keyboards/admin_kb.py
------------------------
Inline-клавиатуры админ-панели.
"""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import Product, Category, Order, ORDER_STATUSES, ORDER_STATUS_LABELS


def admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📦 Товары", callback_data="adm_products")
    builder.button(text="🗂 Категории", callback_data="adm_categories")
    builder.button(text="🧾 Заказы", callback_data="adm_orders")
    builder.button(text="📢 Рассылка", callback_data="adm_broadcast")
    builder.button(text="📊 Статистика", callback_data="adm_stats")
    builder.button(text="💾 Бэкап БД", callback_data="adm_backup")
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def admin_products_kb(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить товар", callback_data="adm_add_product")
    for p in products:
        status = "✅" if p.is_active else "🚫"
        builder.button(text=f"{status} {p.name} ({p.stock} шт)", callback_data=f"adm_product_{p.id}")
    builder.button(text="⬅️ Назад", callback_data="adm_main")
    builder.adjust(1)
    return builder.as_markup()


def admin_product_detail_kb(product: Product) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Название", callback_data=f"adm_edit_name_{product.id}")
    builder.button(text="✏️ Описание", callback_data=f"adm_edit_desc_{product.id}")
    builder.button(text="💰 Цена", callback_data=f"adm_edit_price_{product.id}")
    builder.button(text="📦 Остаток", callback_data=f"adm_edit_stock_{product.id}")
    toggle_text = "🚫 Скрыть из каталога" if product.is_active else "✅ Показать в каталоге"
    builder.button(text=toggle_text, callback_data=f"adm_toggle_active_{product.id}")
    builder.button(text="🗑 Удалить товар", callback_data=f"adm_delete_product_{product.id}")
    builder.button(text="⬅️ К списку товаров", callback_data="adm_products")
    builder.adjust(2, 2, 1, 1, 1)
    return builder.as_markup()


def admin_categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить категорию", callback_data="adm_add_category")
    for c in categories:
        builder.button(text=f"🗑 {c.name}", callback_data=f"adm_delete_category_{c.id}")
    builder.button(text="⬅️ Назад", callback_data="adm_main")
    builder.adjust(1)
    return builder.as_markup()


def categories_select_kb(categories: list[Category], prefix: str = "adm_pick_cat") -> InlineKeyboardMarkup:
    """Используется при создании товара — выбор категории для нового товара."""
    builder = InlineKeyboardBuilder()
    for c in categories:
        builder.button(text=c.name, callback_data=f"{prefix}_{c.id}")
    builder.adjust(2)
    return builder.as_markup()


def add_product_photos_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Готово (фото загружены)", callback_data="adm_photos_done")
    return builder.as_markup()


def admin_orders_filter_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Все заказы", callback_data="adm_orders_all")
    for status in ORDER_STATUSES:
        builder.button(text=ORDER_STATUS_LABELS[status], callback_data=f"adm_orders_status_{status}")
    builder.button(text="📊 Выгрузить в Excel", callback_data="adm_orders_export")
    builder.button(text="⬅️ Назад", callback_data="adm_main")
    builder.adjust(1, 2, 2, 2, 1)
    return builder.as_markup()


def admin_orders_list_kb(orders: list[Order]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in orders:
        builder.button(
            text=f"№{o.id} | {ORDER_STATUS_LABELS.get(o.status, o.status)} | {o.total_price}₸",
            callback_data=f"adm_order_{o.id}",
        )
    builder.button(text="⬅️ Назад", callback_data="adm_orders")
    builder.adjust(1)
    return builder.as_markup()


def admin_order_detail_kb(order: Order) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for status in ORDER_STATUSES:
        if status != order.status:
            builder.button(text=f"➡️ {ORDER_STATUS_LABELS[status]}", callback_data=f"adm_set_status_{order.id}_{status}")
    builder.button(text="⬅️ К заказам", callback_data="adm_orders")
    builder.adjust(2)
    return builder.as_markup()
