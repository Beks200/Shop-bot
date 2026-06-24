"""
utils/logger.py
------------------
Настройка логирования в файл и консоль. Все важные события (старт бота,
ошибки, действия администраторов) пишутся в LOG_FILE из .env.
"""

import logging
import sys

from bot.config import config


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(config.LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    # Снижаем "шум" от сторонних библиотек
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


logger = logging.getLogger("shop_bot")
