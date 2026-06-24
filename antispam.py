"""
middlewares/antispam.py
--------------------------
Простой троттлинг: если пользователь шлёт сообщения/нажимает кнопки чаще,
чем THROTTLE_RATE_LIMIT секунд — лишние события молча отбрасываются.
Это защищает бота от флуда и случайного дабл-клика по inline-кнопкам.

Реализовано на cachetools.TTLCache — без внешней БД, в памяти процесса.
Для продакшена с несколькими инстансами бота лучше заменить на Redis.
"""

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from cachetools import TTLCache

from bot.config import config


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate_limit: float = None):
        self.rate_limit = rate_limit or config.THROTTLE_RATE_LIMIT
        # ключ — telegram_id, значение хранится rate_limit секунд, потом само удаляется
        self.cache = TTLCache(maxsize=10_000, ttl=self.rate_limit)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is not None:
            if user.id in self.cache:
                # слишком частый запрос — просто игнорируем событие
                return
            self.cache[user.id] = True
        return await handler(event, data)
