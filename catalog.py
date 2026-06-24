"""
handlers/user/catalog.py
---------------------------
Просмотр каталога: список категорий -> список товаров в категории ->
карточка товара (фото, название, описание, цена, остаток).
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, InputMediaPhoto
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.keyboards.user_kb import categories_kb, products_list_kb, product_card_kb

router = Router(name="user_catalog")


@router.callback_query(F.data == "catalog")
async def show_categories(callback: CallbackQuery, session: AsyncSession) -> None:
    categories = await db.get_categories(session)
    if not categories:
        await callback.message.edit_text(
            "😔 Каталог пока пуст. Загляните позже!",
            reply_markup=categories_kb([]),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "🛍 Выберите категорию товаров:",
        reply_markup=categories_kb(categories),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cat_"))
async def show_products(callback: CallbackQuery, session: AsyncSession) -> None:
    category_id = int(callback.data.split("_")[1])
    products = await db.get_products_by_category(session, category_id)

    if not products:
        await callback.message.edit_text(
            "😔 В этой категории пока нет товаров.",
            reply_markup=products_list_kb([], category_id),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "Выберите товар, чтобы посмотреть подробности:",
        reply_markup=products_list_kb(products, category_id),
    )
    await callback.answer()


def _format_product_card(product) -> str:
    """Формирует текст карточки товара."""
    stock_text = f"✅ В наличии: {product.stock} шт." if product.stock > 0 else "❌ Нет в наличии"
    return (
        f"<b>{product.name}</b>\n\n"
        f"{product.description}\n\n"
        f"💰 Цена: <b>{product.price} ₸</b>\n"
        f"{stock_text}"
    )


@router.callback_query(F.data.startswith("product_"))
async def show_product_card(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split("_")[1])
    product = await db.get_product(session, product_id)
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return

    text = _format_product_card(product)
    kb = product_card_kb(product)

    # Удаляем предыдущее сообщение и отправляем новое (с фото, если есть)
    await callback.message.delete()
    if product.photos:
        if len(product.photos) == 1:
            await callback.message.answer_photo(
                photo=product.photos[0].file_id, caption=text, reply_markup=kb,
            )
        else:
            media = [InputMediaPhoto(media=ph.file_id) for ph in product.photos]
            media[0].caption = text
            await callback.message.answer_media_group(media=media)
            await callback.message.answer("👆 Фото товара выше", reply_markup=kb)
    else:
        await callback.message.answer(text, reply_markup=kb)

    await callback.answer()


@router.callback_query(F.data.startswith("add_to_cart_"))
async def add_to_cart(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split("_")[-1])
    product = await db.get_product(session, product_id)

    if not product or product.stock <= 0:
        await callback.answer("Товара нет в наличии 😔", show_alert=True)
        return

    await db.add_to_cart(session, callback.from_user.id, product_id, quantity=1)
    await callback.answer("✅ Товар добавлен в корзину!", show_alert=False)
