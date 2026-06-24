"""
handlers/user/order.py
---------------------------
Главный сценарий покупки, реализованный через FSM (Finite State Machine):

  Корзина -> Телефон -> Адрес -> Способ оплаты -> [Telegram Payments | Крипта] -> Заказ создан

Также здесь обрабатываются pre_checkout_query и successful_payment
(Telegram Payments), и сценарий "ручного" подтверждения крипто-оплаты.
"""

from aiogram import Router, F, Bot
from aiogram.types import (
    CallbackQuery, Message, ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove, PreCheckoutQuery,
)
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import config
from bot.database import requests as db
from bot.database.models import ORDER_STATUS_LABELS
from bot.states.order_states import CheckoutStates
from bot.keyboards.user_kb import (
    payment_method_kb, crypto_payment_kb, back_to_menu_kb, main_menu_kb,
)
from bot.keyboards.admin_kb import admin_order_detail_kb
from bot.utils.payments import send_invoice_for_order
from bot.utils.logger import logger

router = Router(name="user_order")


def _contact_kb() -> ReplyKeyboardMarkup:
    """Reply-клавиатура с кнопкой отправки контакта (для удобства — но можно и ввести вручную)."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Отправить номер телефона", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# ---------- Шаг 1: старт оформления заказа ----------

@router.callback_query(F.data == "checkout")
async def start_checkout(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    if not cart_items:
        await callback.answer("Ваша корзина пуста 😔", show_alert=True)
        return

    # Проверяем, что товаров достаточно на складе перед оформлением
    for item in cart_items:
        if item.quantity > item.product.stock:
            await callback.answer(
                f"Недостаточно товара «{item.product.name}» на складе!", show_alert=True
            )
            return

    await state.set_state(CheckoutStates.waiting_phone)
    await callback.message.delete()
    await callback.message.answer(
        "📞 Введите номер телефона для связи по заказу (или нажмите кнопку ниже):",
        reply_markup=_contact_kb(),
    )
    await callback.answer()


@router.message(CheckoutStates.waiting_phone, F.contact)
async def get_phone_from_contact(message: Message, state: FSMContext) -> None:
    await state.update_data(phone=message.contact.phone_number)
    await state.set_state(CheckoutStates.waiting_address)
    await message.answer("🏠 Теперь введите адрес доставки:", reply_markup=ReplyKeyboardRemove())


@router.message(CheckoutStates.waiting_phone, F.text)
async def get_phone_from_text(message: Message, state: FSMContext) -> None:
    phone = message.text.strip()
    await state.update_data(phone=phone)
    await state.set_state(CheckoutStates.waiting_address)
    await message.answer("🏠 Теперь введите адрес доставки:", reply_markup=ReplyKeyboardRemove())


# ---------- Шаг 2: адрес ----------

@router.message(CheckoutStates.waiting_address, F.text)
async def get_address(message: Message, session: AsyncSession, state: FSMContext) -> None:
    address = message.text.strip()
    await state.update_data(address=address)

    # Сохраняем телефон/адрес в профиль пользователя для будущих заказов
    data = await state.get_data()
    await db.update_user_contact(session, message.from_user.id, phone=data.get("phone"), address=address)

    await state.set_state(CheckoutStates.waiting_payment_method)
    await message.answer("💳 Выберите способ оплаты:", reply_markup=payment_method_kb())


# ---------- Шаг 3: способ оплаты ----------

@router.callback_query(CheckoutStates.waiting_payment_method, F.data == "pay_telegram")
async def pay_with_telegram(callback: CallbackQuery, session: AsyncSession, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    if not cart_items:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    order = await db.create_order(
        session,
        telegram_id=callback.from_user.id,
        cart_items=cart_items,
        payment_method="telegram",
        phone=data.get("phone"),
        address=data.get("address"),
    )
    await state.clear()
    await callback.message.delete()

    if not config.PAYMENT_PROVIDER_TOKEN:
        # Платёжный провайдер не настроен — сообщаем и оставляем заказ в статусе "new"
        await callback.message.answer(
            "⚠️ Оплата через Telegram временно недоступна (не настроен провайдер).\n"
            "Администратор свяжется с вами для уточнения деталей оплаты.",
            reply_markup=main_menu_kb(),
        )
        await _notify_admins_new_order(bot, session, order.id)
        return

    await send_invoice_for_order(bot, callback.from_user.id, order.id, order.total_price)
    await callback.answer()


@router.callback_query(CheckoutStates.waiting_payment_method, F.data == "pay_crypto")
async def pay_with_crypto(callback: CallbackQuery, session: AsyncSession, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    cart_items = await db.get_cart_items(session, callback.from_user.id)
    if not cart_items:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    order = await db.create_order(
        session,
        telegram_id=callback.from_user.id,
        cart_items=cart_items,
        payment_method="crypto",
        phone=data.get("phone"),
        address=data.get("address"),
    )
    await state.update_data(order_id=order.id)
    await state.set_state(CheckoutStates.waiting_crypto_proof)

    text = (
        f"₮ <b>Оплата заказа №{order.id} криптовалютой</b>\n\n"
        f"Сумма к оплате: <b>{order.total_price}₸</b> (эквивалент в крипте уточните у администратора)\n\n"
        f"💎 USDT (TRC-20): <code>{config.CRYPTO_WALLET_USDT_TRC20}</code>\n"
        f"₿ BTC: <code>{config.CRYPTO_WALLET_BTC}</code>\n\n"
        "После перевода нажмите кнопку ниже и пришлите скрин или хеш транзакции."
    )
    await callback.message.delete()
    await callback.message.answer(text, reply_markup=crypto_payment_kb())
    await _notify_admins_new_order(bot, session, order.id)
    await callback.answer()


@router.callback_query(CheckoutStates.waiting_crypto_proof, F.data == "crypto_paid")
async def ask_crypto_proof(callback: CallbackQuery) -> None:
    await callback.message.answer("📎 Пришлите, пожалуйста, скрин чека или хеш транзакции:")
    await callback.answer()


@router.message(CheckoutStates.waiting_crypto_proof)
async def receive_crypto_proof(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    order_id = data.get("order_id")

    caption = f"₮ Подтверждение оплаты по заказу №{order_id} от пользователя @{message.from_user.username or message.from_user.id}"

    # Пересылаем доказательство оплаты администраторам
    for admin_id in config.ADMIN_IDS:
        try:
            if message.photo:
                await bot.send_photo(admin_id, message.photo[-1].file_id, caption=caption)
            else:
                await bot.send_message(admin_id, f"{caption}\n\n{message.text or ''}")
        except Exception as e:
            logger.warning(f"Не удалось отправить подтверждение оплаты админу {admin_id}: {e}")

    await state.clear()
    await message.answer(
        "✅ Спасибо! Ваше подтверждение отправлено администратору. "
        "Статус заказа обновится после проверки оплаты.",
        reply_markup=main_menu_kb(),
    )


# ---------- Telegram Payments: pre_checkout и successful_payment ----------

@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery, bot: Bot) -> None:
    # Здесь можно дополнительно проверить наличие товара на складе перед подтверждением оплаты
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@router.message(F.successful_payment)
async def process_successful_payment(message: Message, session: AsyncSession, bot: Bot) -> None:
    payload = message.successful_payment.invoice_payload  # формат "order_<id>"
    try:
        order_id = int(payload.split("_")[1])
    except (IndexError, ValueError):
        logger.error(f"Некорректный payload платежа: {payload}")
        return

    await db.update_order_status(session, order_id, "paid")
    await message.answer(
        f"✅ Оплата заказа №{order_id} прошла успешно! Спасибо за покупку 🎉",
        reply_markup=main_menu_kb(),
    )

    await _process_referral_bonus(session, message.from_user.id)
    await _notify_admins_paid_order(bot, session, order_id)


# ---------- Вспомогательные функции ----------

async def _notify_admins_new_order(bot: Bot, session: AsyncSession, order_id: int) -> None:
    order = await db.get_order(session, order_id)
    if not order:
        return
    items_text = "\n".join(f"  • {i.product_name} x{i.quantity}" for i in order.items)
    text = (
        f"🆕 <b>Новый заказ №{order.id}</b>\n"
        f"Покупатель: {order.user.full_name} (@{order.user.username or '—'})\n"
        f"Телефон: {order.phone}\nАдрес: {order.address}\n"
        f"Способ оплаты: {order.payment_method}\n\n"
        f"{items_text}\n\n"
        f"Сумма: <b>{order.total_price}₸</b>"
    )
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, reply_markup=admin_order_detail_kb(order))
        except Exception as e:
            logger.warning(f"Не удалось уведомить админа {admin_id} о новом заказе: {e}")


async def _notify_admins_paid_order(bot: Bot, session: AsyncSession, order_id: int) -> None:
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, f"💰 Заказ №{order_id} оплачен через Telegram Payments!")
        except Exception as e:
            logger.warning(f"Не удалось уведомить админа {admin_id} об оплате: {e}")


async def _process_referral_bonus(session: AsyncSession, telegram_id: int) -> None:
    """Начисляет бонус пригласившему за первый оплаченный заказ приглашённого."""
    user = await db.get_user_by_telegram_id(session, telegram_id)
    if not user or not user.referred_by:
        return
    orders = await db.get_user_orders(session, telegram_id)
    paid_orders = [o for o in orders if o.status in ("paid", "processing", "shipped", "completed")]
    if len(paid_orders) == 1:  # это первый оплаченный заказ
        await db.add_referral_bonus(session, user.referred_by, config.REFERRAL_BONUS)
