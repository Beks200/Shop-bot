"""
config.py
---------
Центральный модуль конфигурации. Все настройки берутся из .env файла,
чтобы не хранить секреты (токены, пароли) прямо в коде.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

# Загружаем переменные из файла .env в окружение процесса
load_dotenv()


def _get_admin_ids() -> list[int]:
    """Парсим список ID администраторов из строки "123,456,789" в список int."""
    raw = os.getenv("ADMIN_IDS", "")
    result = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            result.append(int(part))
    return result


@dataclass
class Config:
    # Токен бота, выданный @BotFather
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

    # Список Telegram ID администраторов бота
    ADMIN_IDS: list[int] = field(default_factory=_get_admin_ids)

    # ID или username чата/группы поддержки, куда будут падать обращения юзеров
    SUPPORT_CHAT_ID: int = int(os.getenv("SUPPORT_CHAT_ID", "0") or 0)

    # Строка подключения к БД.
    # Для SQLite (по умолчанию):  sqlite+aiosqlite:///shop.db
    # Для PostgreSQL:             postgresql+asyncpg://user:pass@host:5432/dbname
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///shop.db")

    # Токен платежного провайдера Telegram Payments (получается у @BotFather)
    PAYMENT_PROVIDER_TOKEN: str = os.getenv("PAYMENT_PROVIDER_TOKEN", "")

    # Валюта для Telegram Payments (ISO 4217), например RUB, USD, KZT (не во всех платежках доступна KZT)
    PAYMENT_CURRENCY: str = os.getenv("PAYMENT_CURRENCY", "RUB")

    # Реквизиты для оплаты криптовалютой (выводятся пользователю при выборе крипто-оплаты)
    CRYPTO_WALLET_USDT_TRC20: str = os.getenv("CRYPTO_WALLET_USDT_TRC20", "TXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX")
    CRYPTO_WALLET_BTC: str = os.getenv("CRYPTO_WALLET_BTC", "bc1qxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")

    # Реферальный бонус (в условных единицах валюты магазина), начисляется пригласившему
    # после первого оплаченного заказа приглашённого
    REFERRAL_BONUS: float = float(os.getenv("REFERRAL_BONUS", "100"))

    # Настройки антиспам-троттлинга: не более N сообщений за период (секунды)
    THROTTLE_RATE_LIMIT: float = float(os.getenv("THROTTLE_RATE_LIMIT", "0.7"))

    # Папка для резервных копий БД
    BACKUP_DIR: str = os.getenv("BACKUP_DIR", "backups")

    # Интервал автоматического бэкапа БД в часах
    BACKUP_INTERVAL_HOURS: int = int(os.getenv("BACKUP_INTERVAL_HOURS", "24"))

    # Путь к файлу логов
    LOG_FILE: str = os.getenv("LOG_FILE", "bot.log")


config = Config()
