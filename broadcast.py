"""
handlers/admin/broadcast.py
--------------------------------
Рассылка сообщения (текст или фото с подписью) всем пользователям бота.
Реализована через FSM с шагом подтверждения перед отправкой, чтобы избежать
случайных рассылок.
"""

import asyncio

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramRetryAfter, TelegramForbiddenError
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database import requests as db
from bot.middlewares.admin_filter import IsAdmin
from bot.states.admin_states import BroadcastStates
from bot.keyboards.user_kb import confirm_kb
from bot.keyboards.admin_kb import admin_main_kb
from bot.utils.logger import logger

router = Router(name="admin_broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "adm_broadcast")
async def start_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BroadcastStates.waiting_content)
    await callback.message.edit_text(
        "📢 Отправьте сообщение (текст, или фото с подписью), которое нужно разослать всем пользователям:"
    )
    await callback.answer()


@router.message(BroadcastStates.waiting_content)
async def preview_broadcast(message: Message, state: FSMContext) -> None:
    # Сохраняем содержимое для последующей рассылки
    await state.update_data(
        text=message.text or message.caption,
        photo_id=message.photo[-1].file_id if message.photo else None,
    )
    await state.set_state(BroadcastStates.confirm)

    if message.photo:
        await message.answer_photo(message.photo[-1].file_id, caption=f"👆 Так будет выглядеть рассылка.\n\nОтправить всем?")
    else:
        await message.answer(f"👆 Так будет выглядеть рассылка:\n\n{message.text}\n\nОтправить всем?")
    await message.answer("Подтвердите отправку:", reply_markup=confirm_kb("adm_broadcast_send", "adm_main"))


@router.callback_query(BroadcastStates.confirm, F.data == "adm_broadcast_send")
async def send_broadcast(callback: CallbackQuery, session: AsyncSession, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()

    user_ids = await db.get_all_user_ids(session)
    await callback.message.edit_text(f"⏳ Рассылка запущена для {len(user_ids)} пользователей...")

    sent, failed = 0, 0
    for uid in user_ids:
        try:
            if data.get("photo_id"):
                await bot.send_photo(uid, data["photo_id"], caption=data.get("text"))
            else:
                await bot.send_message(uid, data.get("text") or "")
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after)
        except TelegramForbiddenError:
            failed += 1  # пользователь заблокировал бота
        except Exception as e:
            failed += 1
            logger.warning(f"Ошибка рассылки пользователю {uid}: {e}")
        await asyncio.sleep(0.05)  # лёгкая защита от лимитов Telegram (не более ~20 msg/sec)

    await db.log_admin_action(session, callback.from_user.id, f"Рассылка: отправлено {sent}, ошибок {failed}")
    await callback.message.answer(
        f"✅ Рассылка завершена.\nУспешно: {sent}\nНе удалось: {failed}",
        reply_markup=admin_main_kb(),
    )
