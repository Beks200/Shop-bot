"""
states/admin_states.py
------------------------
Состояния FSM для админ-панели: добавление/редактирование товаров,
управление категориями, рассылка.
"""

from aiogram.fsm.state import State, StatesGroup


class AddProductStates(StatesGroup):
    waiting_category = State()
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_stock = State()
    waiting_photos = State()  # можно загрузить несколько фото подряд, затем нажать "Готово"
    confirm = State()


class EditProductStates(StatesGroup):
    waiting_value = State()  # ждём новое значение выбранного поля (цена/остаток/название/описание)


class AddCategoryStates(StatesGroup):
    waiting_name = State()


class BroadcastStates(StatesGroup):
    waiting_content = State()  # ждём текст/фото для рассылки
    confirm = State()
