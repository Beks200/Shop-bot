"""
utils/notifications.py
--------------------------
Отправка уведомлений пользователю при изменении статуса заказа администратором.
Выделено в отдельный модуль, чтобы избежать циклических импортов между
handlers/user/order.py и handlers/admin/orders.py.
"""

from aiogram import Bot

from bot.database.models import Order, ORDER_STATUS_LABELS
from bot.utils.logger import logger


async def notify_order_status_change(bot: Bot, order: Order, new_status: str) -> None:
    label = ORDER_STATUS_LABELS.get(new_status, new_status)
    text = f"📦 Статус вашего заказа №{order.id} изменён: <b>{label}</b>"
    try:
        await bot.send_message(order.user.telegram_id, text)
    except Exception as e:
        logger.warning(f"Не удалось уведомить пользователя {order.user.telegram_id} о статусе заказа: {e}")
