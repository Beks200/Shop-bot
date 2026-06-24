"""
utils/payments.py
--------------------
Вспомогательные функции для оплаты через Telegram Payments.
Крипто-оплата реализована "вручную" (см. handlers/user/order.py):
бот показывает кошелёк, пользователь присылает скрин/хеш транзакции,
администратор подтверждает оплату и переводит статус заказа в "paid".
"""

from aiogram import Bot
from aiogram.types import LabeledPrice

from bot.config import config


async def send_invoice_for_order(bot: Bot, chat_id: int, order_id: int, total_price: float) -> None:
    """Отправляет пользователю инвойс Telegram Payments на сумму заказа."""
    # Telegram Payments требует сумму в минимальных единицах валюты (копейки/центы)
    amount = int(round(total_price * 100))

    await bot.send_invoice(
        chat_id=chat_id,
        title=f"Оплата заказа №{order_id}",
        description=f"Оплата заказа №{order_id} в интернет-магазине",
        payload=f"order_{order_id}",
        provider_token=config.PAYMENT_PROVIDER_TOKEN,
        currency=config.PAYMENT_CURRENCY,
        prices=[LabeledPrice(label=f"Заказ №{order_id}", amount=amount)],
        start_parameter=f"order-{order_id}",
        need_phone_number=False,
    )
