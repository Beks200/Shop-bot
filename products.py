"""
handlers/admin/products.py
-------------------------------
Полное управление товарами:
- Добавление товара через FSM (категория -> название -> описание -> цена ->
  остаток -> загрузка нескольких фото -> подтверждение).
- Редактирование отдельных полей (название, описание, цена, остаток).
- Включение/выключение видимости товара в каталоге.
- Удаление товара.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.middlewares.admin_filter import IsAdmin
from bot.states.admin_states import AddProductStates, EditProductStates
from bot.keyboards.admin_kb import (
    admin_products_kb, admin_product_detail_kb, categories_select_kb, add_product_photos_kb,
)
from bot.keyboards.user_kb import confirm_kb

router = Router(name="admin_products")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ---------- Список товаров ----------

@router.callback_query(F.data == "adm_products")
async def show_products(callback: CallbackQuery, session: AsyncSession) -> None:
    products = await db.get_all_products(session)
    await callback.message.edit_text(
        "📦 <b>Управление товарами</b>\n\nВыберите товар для редактирования или добавьте новый:",
        reply_markup=admin_products_kb(products),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_product_"))
async def show_product_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split("_")[-1])
    product = await db.get_product(session, product_id)
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return

    text = (
        f"📦 <b>{product.name}</b>\n\n"
        f"{product.description}\n\n"
        f"💰 Цена: {product.price}₸\n"
        f"📦 Остаток: {product.stock} шт.\n"
        f"📸 Фото: {len(product.photos)} шт.\n"
        f"Статус: {'✅ Показан в каталоге' if product.is_active else '🚫 Скрыт'}"
    )
    await callback.message.edit_text(text, reply_markup=admin_product_detail_kb(product))
    await callback.answer()


# ---------- Добавление товара (FSM) ----------

@router.callback_query(F.data == "adm_add_product")
async def add_product_start(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    categories = await db.get_categories(session)
    if not categories:
        await callback.answer("Сначала создайте хотя бы одну категорию!", show_alert=True)
        return
    await state.set_state(AddProductStates.waiting_category)
    await callback.message.edit_text(
        "🗂 Выберите категорию для нового товара:",
        reply_markup=categories_select_kb(categories),
    )
    await callback.answer()


@router.callback_query(AddProductStates.waiting_category, F.data.startswith("adm_pick_cat_"))
async def add_product_category_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    category_id = int(callback.data.split("_")[-1])
    await state.update_data(category_id=category_id)
    await state.set_state(AddProductStates.waiting_name)
    await callback.message.edit_text("✏️ Введите название товара:")
    await callback.answer()


@router.message(AddProductStates.waiting_name)
async def add_product_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddProductStates.waiting_description)
    await message.answer("📝 Введите описание товара:")


@router.message(AddProductStates.waiting_description)
async def add_product_description(message: Message, state: FSMContext) -> None:
    await state.update_data(description=message.text.strip())
    await state.set_state(AddProductStates.waiting_price)
    await message.answer("💰 Введите цену товара (число, например 1500):")


@router.message(AddProductStates.waiting_price)
async def add_product_price(message: Message, state: FSMContext) -> None:
    try:
        price = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer("⚠️ Введите цену числом, например 1500 или 1500.50")
        return
    await state.update_data(price=price)
    await state.set_state(AddProductStates.waiting_stock)
    await message.answer("📦 Введите количество товара на складе (целое число):")


@router.message(AddProductStates.waiting_stock)
async def add_product_stock(message: Message, session: AsyncSession, state: FSMContext) -> None:
    try:
        stock = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Введите целое число, например 10")
        return

    data = await state.get_data()
    product = await db.create_product(
        session,
        category_id=data["category_id"],
        name=data["name"],
        description=data["description"],
        price=data["price"],
        stock=stock,
    )
    await state.update_data(product_id=product.id, photos_count=0)
    await state.set_state(AddProductStates.waiting_photos)
    await message.answer(
        "📸 Теперь отправьте одну или несколько фотографий товара.\n"
        "Когда закончите — нажмите «Готово».",
        reply_markup=add_product_photos_kb(),
    )


@router.message(AddProductStates.waiting_photos, F.photo)
async def add_product_photo(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    await db.add_product_photo(session, data["product_id"], message.photo[-1].file_id)
    count = data.get("photos_count", 0) + 1
    await state.update_data(photos_count=count)
    await message.answer(f"✅ Фото добавлено ({count}). Пришлите ещё или нажмите «Готово».", reply_markup=add_product_photos_kb())


@router.callback_query(AddProductStates.waiting_photos, F.data == "adm_photos_done")
async def add_product_finish(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    await db.log_admin_action(session, callback.from_user.id, f"Добавлен товар: {data['name']}")
    await state.clear()

    products = await db.get_all_products(session)
    await callback.message.delete()
    await callback.message.answer(
        f"✅ Товар «{data['name']}» успешно добавлен!",
        reply_markup=admin_products_kb(products),
    )
    await callback.answer()


# ---------- Редактирование полей товара ----------

EDIT_FIELD_PROMPTS = {
    "name": "✏️ Введите новое название товара:",
    "desc": "📝 Введите новое описание товара:",
    "price": "💰 Введите новую цену (число):",
    "stock": "📦 Введите новый остаток на складе (целое число):",
}
EDIT_FIELD_DB_NAMES = {"name": "name", "desc": "description", "price": "price", "stock": "stock"}


@router.callback_query(F.data.startswith("adm_edit_"))
async def edit_field_start(callback: CallbackQuery, state: FSMContext) -> None:
    # callback_data вида adm_edit_price_42
    _, _, field, product_id = callback.data.split("_")
    await state.update_data(edit_field=field, product_id=int(product_id))
    await state.set_state(EditProductStates.waiting_value)
    await callback.message.edit_text(EDIT_FIELD_PROMPTS[field])
    await callback.answer()


@router.message(EditProductStates.waiting_value)
async def edit_field_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    field = data["edit_field"]
    product_id = data["product_id"]
    raw_value = message.text.strip()

    try:
        if field == "price":
            value = float(raw_value.replace(",", "."))
        elif field == "stock":
            value = int(raw_value)
        else:
            value = raw_value
    except ValueError:
        await message.answer("⚠️ Неверный формат значения, попробуйте снова.")
        return

    db_field = EDIT_FIELD_DB_NAMES[field]
    await db.update_product_field(session, product_id, **{db_field: value})
    await db.log_admin_action(session, message.from_user.id, f"Изменено поле '{db_field}' товара #{product_id}: {value}")
    await state.clear()

    product = await db.get_product(session, product_id)
    await message.answer("✅ Изменения сохранены.", reply_markup=admin_product_detail_kb(product))


# ---------- Включение/выключение видимости товара ----------

@router.callback_query(F.data.startswith("adm_toggle_active_"))
async def toggle_active(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split("_")[-1])
    product = await db.get_product(session, product_id)
    await db.update_product_field(session, product_id, is_active=not product.is_active)
    product = await db.get_product(session, product_id)

    text = (
        f"📦 <b>{product.name}</b>\n\n"
        f"{product.description}\n\n"
        f"💰 Цена: {product.price}₸\n"
        f"📦 Остаток: {product.stock} шт.\n"
        f"Статус: {'✅ Показан в каталоге' if product.is_active else '🚫 Скрыт'}"
    )
    await callback.message.edit_text(text, reply_markup=admin_product_detail_kb(product))
    await callback.answer()


# ---------- Удаление товара ----------

@router.callback_query(F.data.startswith("adm_delete_product_"))
async def delete_product_confirm(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split("_")[-1])
    await callback.message.edit_text(
        "⚠️ Вы точно хотите удалить этот товар? Это действие необратимо.",
        reply_markup=confirm_kb(f"adm_delete_yes_{product_id}", f"adm_product_{product_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_delete_yes_"))
async def delete_product_execute(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split("_")[-1])
    await db.delete_product(session, product_id)
    await db.log_admin_action(session, callback.from_user.id, f"Удалён товар #{product_id}")

    products = await db.get_all_products(session)
    await callback.message.edit_text("🗑 Товар удалён.", reply_markup=admin_products_kb(products))
    await callback.answer()
