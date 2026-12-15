import csv
import io
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


class TableReadError(Exception):
    """Raised when an uploaded spreadsheet cannot be read."""


def _is_empty(value):
    return value is None or (isinstance(value, str) and not value.strip())


def read_table(filename, content):
    extension = Path(filename).suffix.lower()
    if extension == ".csv":
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise TableReadError("فایل CSV باید با کدگذاری UTF-8 باشد.") from exc
        rows = [list(row) for row in csv.reader(io.StringIO(text))]
    elif extension == ".xlsx":
        try:
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise TableReadError("فایل اکسل نامعتبر یا خراب است.") from exc
        try:
            sheet = workbook.active
            rows = [list(row) for row in sheet.iter_rows(values_only=True)]
        finally:
            workbook.close()
    else:
        raise TableReadError("فرمت فایل پشتیبانی نمی‌شود؛ فقط xlsx یا csv مجاز است.")

    while rows and all(_is_empty(cell) for cell in rows[-1]):
        rows.pop()
    if not rows:
        raise TableReadError("فایل خالی است.")

    headers = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    if not any(headers):
        raise TableReadError("ردیف عنوان ستون‌ها خالی است.")

    data_rows = []
    for row_number, row in enumerate(rows[1:], start=2):
        if all(_is_empty(cell) for cell in row):
            continue
        padded = list(row) + [None] * max(0, len(headers) - len(row))
        data_rows.append((row_number, padded))
    return headers, data_rows


def write_workbook(headers, rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append([str(header) for header in headers])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append(row)
    for index, header in enumerate(headers, start=1):
        width = max(len(str(header)) + 2, 14)
        sheet.column_dimensions[get_column_letter(index)].width = min(width, 40)
    sheet.freeze_panes = "A2"

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
