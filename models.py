"""
database/models.py
-------------------
ORM-модели на SQLAlchemy 2.0 (async). Работают как с SQLite, так и с PostgreSQL —
достаточно поменять DATABASE_URL в .env, код моделей не меняется.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger, String, Text, Integer, Float, Boolean, DateTime,
    ForeignKey
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    """Пользователь бота (покупатель)."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    address: Mapped[str | None] = mapped_column(String(256), nullable=True)

    # Реферальная система
    referral_code: Mapped[str] = mapped_column(String(32), unique=True)
    referred_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # telegram_id того, кто пригласил
    bonus_balance: Mapped[float] = mapped_column(Float, default=0.0)

    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)  # для защиты от спама/абьюза
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    cart_items: Mapped[list["CartItem"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    orders: Mapped[list["Order"]] = relationship(back_populates="user")


class Category(Base):
    """Категория товаров."""
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    """Товар."""
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[float] = mapped_column(Float)
    stock: Mapped[int] = mapped_column(Integer, default=0)  # остаток на складе
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # видимость в каталоге
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    category: Mapped["Category"] = relationship(back_populates="products")
    photos: Mapped[list["ProductPhoto"]] = relationship(back_populates="product", cascade="all, delete-orphan")


class ProductPhoto(Base):
    """Фотография товара. У одного товара может быть несколько фото."""
    __tablename__ = "product_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    file_id: Mapped[str] = mapped_column(String(256))  # file_id фото в Telegram

    product: Mapped["Product"] = relationship(back_populates="photos")


class CartItem(Base):
    """Позиция в корзине пользователя."""
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)

    user: Mapped["User"] = relationship(back_populates="cart_items")
    product: Mapped["Product"] = relationship()


# Возможные статусы заказа
ORDER_STATUSES = ["new", "paid", "processing", "shipped", "completed", "cancelled"]

ORDER_STATUS_LABELS = {
    "new": "🆕 Новый",
    "paid": "💰 Оплачен",
    "processing": "⚙️ В обработке",
    "shipped": "🚚 Отправлен",
    "completed": "✅ Выполнен",
    "cancelled": "❌ Отменён",
}


class Order(Base):
    """Заказ."""
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(32), default="new")
    total_price: Mapped[float] = mapped_column(Float)
    payment_method: Mapped[str] = mapped_column(String(32))  # "telegram" / "crypto"
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    address: Mapped[str | None] = mapped_column(String(256), nullable=True)
    comment: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    """Позиция заказа (товар + количество + цена на момент покупки)."""
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(256))  # фиксируем название на момент покупки
    price: Mapped[float] = mapped_column(Float)  # цена за единицу на момент покупки
    quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped["Order"] = relationship(back_populates="items")


class AdminLog(Base):
    """Лог действий администраторов (для аудита)."""
    __tablename__ = "admin_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    admin_id: Mapped[int] = mapped_column(BigInteger)
    action: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
