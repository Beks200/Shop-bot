"""
utils/backup.py
------------------
Резервное копирование базы данных.

- Для SQLite: просто копируем файл .db в папку backups/ с таймштампом.
- Для PostgreSQL: вызываем pg_dump (должен быть установлен в системе) и
  сохраняем .sql дамп в ту же папку.

Функция backup_database() вызывается:
1) автоматически по расписанию (см. main.py, APScheduler);
2) вручную из админ-панели (кнопка "Бэкап БД").
"""

import os
import shutil
import subprocess
from datetime import datetime
from urllib.parse import urlparse

from bot.config import config
from bot.utils.logger import logger


def backup_database() -> str:
    """Создаёт резервную копию БД и возвращает путь к файлу бэкапа."""
    os.makedirs(config.BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    db_url = config.DATABASE_URL

    if db_url.startswith("sqlite"):
        # Пример DATABASE_URL: sqlite+aiosqlite:///shop.db -> файл "shop.db"
        db_path = db_url.split("///")[-1]
        backup_path = os.path.join(config.BACKUP_DIR, f"backup_{timestamp}.db")
        shutil.copy(db_path, backup_path)
        logger.info(f"Создан бэкап SQLite: {backup_path}")
        return backup_path

    elif db_url.startswith("postgresql"):
        # Парсим строку подключения для pg_dump
        parsed = urlparse(db_url.replace("+asyncpg", ""))
        backup_path = os.path.join(config.BACKUP_DIR, f"backup_{timestamp}.sql")
        env = os.environ.copy()
        if parsed.password:
            env["PGPASSWORD"] = parsed.password

        cmd = [
            "pg_dump",
            "-h", parsed.hostname or "localhost",
            "-p", str(parsed.port or 5432),
            "-U", parsed.username or "postgres",
            "-d", parsed.path.lstrip("/"),
            "-f", backup_path,
        ]
        subprocess.run(cmd, check=True, env=env)
        logger.info(f"Создан бэкап PostgreSQL: {backup_path}")
        return backup_path

    else:
        raise ValueError(f"Неизвестный тип БД в DATABASE_URL: {db_url}")
