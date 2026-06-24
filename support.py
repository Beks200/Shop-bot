"""
handlers/user/support.py
----------------------------
Кнопка "Связаться с администратором": пользователь пишет сообщение,
бот пересылает его всем администраторам с указанием, от кого оно.
"""

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from bot.config import config
from bot.states.order_states import SupportStates
from bot.keyboards.user_kb import back_to_menu_kb, main_menu_kb
from bot.utils.logger import logger

router = Router(name="user_support")


@router.callback_query(F.data == "support")
async def start_support(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SupportStates.waiting_message)
    await callback.message.edit_text(
        "💬 Напишите ваше сообщение администратору (можно с фото). "
        "Мы ответим вам как можно скорее.",
        reply_markup=back_to_menu_kb(),
    )
    await callback.answer()


@router.message(SupportStates.waiting_message)
async def forward_to_admins(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    user = message.from_user
    header = f"📨 <b>Обращение в поддержку</b>\nОт: {user.full_name} (@{user.username or '—'}, id: {user.id})\n\n"

    for admin_id in config.ADMIN_IDS:
        try:
            if message.photo:
                await bot.send_photo(
                    admin_id, message.photo[-1].file_id,
                    caption=header + (message.caption or ""),
                )
            else:
                await bot.send_message(admin_id, header + (message.text or ""))
        except Exception as e:
            logger.warning(f"Не удалось переслать обращение админу {admin_id}: {e}")

    await message.answer(
        "✅ Ваше сообщение отправлено администратору. Спасибо за обращение!",
        reply_markup=main_menu_kb(),
    )
