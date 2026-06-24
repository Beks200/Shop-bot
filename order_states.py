"""
states/order_states.py
------------------------
Состояния конечного автомата (FSM) для процесса оформления заказа.
"""

from aiogram.fsm.state import State, StatesGroup


class CheckoutStates(StatesGroup):
    waiting_phone = State()       # ждём номер телефона
    waiting_address = State()     # ждём адрес доставки
    waiting_payment_method = State()  # выбор способа оплаты
    waiting_crypto_proof = State()    # ждём подтверждение оплаты криптой (хеш транзакции/скрин)
    confirm = State()             # финальное подтверждение заказа


class SearchStates(StatesGroup):
    waiting_query = State()  # ждём текст поискового запроса


class SupportStates(StatesGroup):
    waiting_message = State()  # ждём текст обращения в поддержку
