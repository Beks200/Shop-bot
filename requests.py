"""
database/requests.py
----------------------
Здесь собраны все функции для общения с БД. Хендлеры не работают с моделями
напрямую — они вызывают функции отсюда. Это упрощает поддержку и тестирование.
"""

import secrets
from datetime import datetime

from sqlalchemy import select, func, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.database.models import (
    User, Category, Product, ProductPhoto, CartItem, Order, OrderItem, AdminLog
)


# ---------- Пользователи ----------

async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    full_name: str | None,
    referred_by: int | None = None,
) -> User:
    """Возвращает пользователя, либо создаёт нового (при первом /start)."""
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user:
        return user

    # Генерируем уникальный реферальный код
    ref_code = secrets.token_hex(4)

    # Не даём пользователю стать рефералом самого себя
    if referred_by == telegram_id:
        referred_by = None

    user = User(
        telegram_id=telegram_id,
        username=username,
        full_name=full_name,
        referral_code=ref_code,
        referred_by=referred_by,
    )
    session.add(user)
    await session.commit()
    return user


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def update_user_contact(session: AsyncSession, telegram_id: int, phone: str | None = None,
                               address: str | None = None) -> None:
    values = {}
    if phone is not None:
        values["phone"] = phone
    if address is not None:
        values["address"] = address
    if values:
        await session.execute(update(User).where(User.telegram_id == telegram_id).values(**values))
        await session.commit()


async def count_users(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(User.id)))
    return result.scalar_one()


async def get_all_user_ids(session: AsyncSession) -> list[int]:
    """Для рассылки — все telegram_id небаненых пользователей."""
    result = await session.execute(select(User.telegram_id).where(User.is_banned == False))  # noqa: E712
    return [row[0] for row in result.all()]


async def add_referral_bonus(session: AsyncSession, referrer_telegram_id: int, bonus: float) -> None:
    await session.execute(
        update(User).where(User.telegram_id == referrer_telegram_id)
        .values(bonus_balance=User.bonus_balance + bonus)
    )
    await session.commit()


# ---------- Категории ----------

async def get_categories(session: AsyncSession) -> list[Category]:
    result = await session.execute(select(Category).order_by(Category.name))
    return list(result.scalars().all())


async def get_category(session: AsyncSession, category_id: int) -> Category | None:
    return await session.get(Category, category_id)


async def create_category(session: AsyncSession, name: str) -> Category:
    category = Category(name=name)
    session.add(category)
    await session.commit()
    return category


async def delete_category(session: AsyncSession, category_id: int) -> None:
    await session.execute(delete(Category).where(Category.id == category_id))
    await session.commit()


# ---------- Товары ----------

async def get_products_by_category(session: AsyncSession, category_id: int) -> list[Product]:
    result = await session.execute(
        select(Product)
        .where(Product.category_id == category_id, Product.is_active == True)  # noqa: E712
        .options(selectinload(Product.photos))
        .order_by(Product.name)
    )
    return list(result.scalars().all())


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    result = await session.execute(
        select(Product).where(Product.id == product_id).options(selectinload(Product.photos))
    )
    return result.scalar_one_or_none()


async def search_products(session: AsyncSession, query: str) -> list[Product]:
    """Простой поиск по названию и описанию (без учёта регистра)."""
    like = f"%{query.lower()}%"
    result = await session.execute(
        select(Product)
        .where(
            Product.is_active == True,  # noqa: E712
            (func.lower(Product.name).like(like)) | (func.lower(Product.description).like(like)),
        )
        .options(selectinload(Product.photos))
    )
    return list(result.scalars().all())


async def get_all_products(session: AsyncSession) -> list[Product]:
    """Для админ-панели — включая неактивные товары."""
    result = await session.execute(select(Product).options(selectinload(Product.photos)).order_by(Product.id.desc()))
    return list(result.scalars().all())


async def create_product(session: AsyncSession, category_id: int, name: str, description: str,
                          price: float, stock: int) -> Product:
    product = Product(category_id=category_id, name=name, description=description, price=price, stock=stock)
    session.add(product)
    await session.commit()
    return product


async def add_product_photo(session: AsyncSession, product_id: int, file_id: str) -> None:
    session.add(ProductPhoto(product_id=product_id, file_id=file_id))
    await session.commit()


async def update_product_field(session: AsyncSession, product_id: int, **fields) -> None:
    """Универсальное обновление полей товара: price, stock, name, description, is_active."""
    if fields:
        await session.execute(update(Product).where(Product.id == product_id).values(**fields))
        await session.commit()


async def delete_product(session: AsyncSession, product_id: int) -> None:
    await session.execute(delete(Product).where(Product.id == product_id))
    await session.commit()


async def decrease_stock(session: AsyncSession, product_id: int, quantity: int) -> None:
    await session.execute(
        update(Product).where(Product.id == product_id).values(stock=Product.stock - quantity)
    )
    await session.commit()


# ---------- Корзина ----------

async def get_cart_items(session: AsyncSession, telegram_id: int) -> list[CartItem]:
    user = await get_user_by_telegram_id(session, telegram_id)
    if not user:
        return []
    result = await session.execute(
        select(CartItem)
        .where(CartItem.user_id == user.id)
        .options(selectinload(CartItem.product).selectinload(Product.photos))
    )
    return list(result.scalars().all())


async def add_to_cart(session: AsyncSession, telegram_id: int, product_id: int, quantity: int = 1) -> None:
    user = await get_user_by_telegram_id(session, telegram_id)
    result = await session.execute(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    item = result.scalar_one_or_none()
    if item:
        item.quantity += quantity
    else:
        item = CartItem(user_id=user.id, product_id=product_id, quantity=quantity)
        session.add(item)
    await session.commit()


async def set_cart_item_quantity(session: AsyncSession, cart_item_id: int, quantity: int) -> None:
    if quantity <= 0:
        await session.execute(delete(CartItem).where(CartItem.id == cart_item_id))
    else:
        await session.execute(update(CartItem).where(CartItem.id == cart_item_id).values(quantity=quantity))
    await session.commit()


async def remove_cart_item(session: AsyncSession, cart_item_id: int) -> None:
    await session.execute(delete(CartItem).where(CartItem.id == cart_item_id))
    await session.commit()


async def clear_cart(session: AsyncSession, telegram_id: int) -> None:
    user = await get_user_by_telegram_id(session, telegram_id)
    if user:
        await session.execute(delete(CartItem).where(CartItem.user_id == user.id))
        await session.commit()


# ---------- Заказы ----------

async def create_order(
    session: AsyncSession,
    telegram_id: int,
    cart_items: list[CartItem],
    payment_method: str,
    phone: str | None,
    address: str | None,
    comment: str | None = None,
) -> Order:
    """Создаёт заказ из позиций корзины, списывает остатки и очищает корзину."""
    user = await get_user_by_telegram_id(session, telegram_id)
    total = sum(item.product.price * item.quantity for item in cart_items)

    order = Order(
        user_id=user.id,
        status="new",
        total_price=total,
        payment_method=payment_method,
        phone=phone,
        address=address,
        comment=comment,
    )
    session.add(order)
    await session.flush()  # чтобы получить order.id до commit

    for item in cart_items:
        session.add(OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            product_name=item.product.name,
            price=item.product.price,
            quantity=item.quantity,
        ))
        # уменьшаем остаток на складе
        await session.execute(
            update(Product).where(Product.id == item.product_id).values(stock=Product.stock - item.quantity)
        )

    # очищаем корзину
    await session.execute(delete(CartItem).where(CartItem.user_id == user.id))

    await session.commit()
    await session.refresh(order)
    return order


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    result = await session.execute(
        select(Order).where(Order.id == order_id).options(selectinload(Order.items), selectinload(Order.user))
    )
    return result.scalar_one_or_none()


async def get_user_orders(session: AsyncSession, telegram_id: int) -> list[Order]:
    user = await get_user_by_telegram_id(session, telegram_id)
    if not user:
        return []
    result = await session.execute(
        select(Order).where(Order.user_id == user.id).options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
    )
    return list(result.scalars().all())


async def get_all_orders(session: AsyncSession, status: str | None = None) -> list[Order]:
    query = select(Order).options(selectinload(Order.items), selectinload(Order.user)).order_by(Order.created_at.desc())
    if status:
        query = query.where(Order.status == status)
    result = await session.execute(query)
    return list(result.scalars().all())


async def update_order_status(session: AsyncSession, order_id: int, status: str) -> None:
    await session.execute(update(Order).where(Order.id == order_id).values(status=status))
    await session.commit()


async def count_orders(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Order.id)))
    return result.scalar_one()


async def get_total_revenue(session: AsyncSession) -> float:
    """Сумма по заказам со статусом paid/processing/shipped/completed (т.е. оплаченным)."""
    result = await session.execute(
        select(func.coalesce(func.sum(Order.total_price), 0.0))
        .where(Order.status.in_(["paid", "processing", "shipped", "completed"]))
    )
    return float(result.scalar_one())


# ---------- Лог действий администраторов ----------

async def log_admin_action(session: AsyncSession, admin_id: int, action: str) -> None:
    session.add(AdminLog(admin_id=admin_id, action=action, created_at=datetime.utcnow()))
    await session.commit()
