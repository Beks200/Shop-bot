"""
utils/excel_export.py
-------------------------
Выгрузка заказов в .xlsx файл с помощью openpyxl — для админ-панели.
"""

import os
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from bot.database.models import Order, ORDER_STATUS_LABELS


def export_orders_to_excel(orders: list[Order], out_dir: str = "exports") -> str:
    """Создаёт .xlsx файл со списком заказов и возвращает путь к нему."""
    os.makedirs(out_dir, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Заказы"

    headers = [
        "ID заказа", "Дата", "Пользователь", "Telegram ID", "Телефон", "Адрес",
        "Статус", "Способ оплаты", "Сумма", "Состав заказа",
    ]
    ws.append(headers)

    # Оформление заголовков
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_idx, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for order in orders:
        items_str = "; ".join(
            f"{item.product_name} x{item.quantity} ({item.price}₸)" for item in order.items
        )
        ws.append([
            order.id,
            order.created_at.strftime("%Y-%m-%d %H:%M"),
            order.user.full_name if order.user else "",
            order.user.telegram_id if order.user else "",
            order.phone or "",
            order.address or "",
            ORDER_STATUS_LABELS.get(order.status, order.status),
            order.payment_method,
            order.total_price,
            items_str,
        ])

    # Автоширина колонок (примерная)
    widths = [10, 16, 20, 14, 14, 24, 16, 14, 10, 50]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width

    filename = f"orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(out_dir, filename)
    wb.save(filepath)
    return filepath
