"""
Интеграция с Google Sheets через сервисный аккаунт.
"""
from oauth2client.service_account import ServiceAccountCredentials
import gspread


_SCOPE = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _authorize(credentials_file: str) -> gspread.Client:
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_file, _SCOPE)
    return gspread.authorize(creds)


def append_row(credentials_file: str, spreadsheet_url: str, row: list, sheet_name: str = "From JSON") -> None:
    """
    Добавляет одну строку данных в указанный лист Google Sheets.

    :param credentials_file: путь к JSON-файлу сервисного аккаунта
    :param spreadsheet_url:  URL таблицы Google Sheets
    :param row:              список значений для записи
    :param sheet_name:       имя листа
    """
    try:
        client      = _authorize(credentials_file)
        spreadsheet = client.open_by_url(spreadsheet_url)
        worksheet   = spreadsheet.worksheet(sheet_name)
        worksheet.append_row(row)
    except Exception as exc:
        print(f"[Google Sheets] Ошибка при записи строки: {exc}")
