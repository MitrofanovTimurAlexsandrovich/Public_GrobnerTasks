"""
Запись результатов вычислений в Excel-файл.
"""
import os
import pandas as pd

from config import EXCEL_COLUMNS, EXCEL_SHEET_NAME


def upsert_row(file_path: str, row: list, sheet_name: str = EXCEL_SHEET_NAME) -> None:
    """
    Добавляет или обновляет строку в Excel-файле.

    Если строка с данным Task ID уже существует — обновляются только
    те ячейки, значения которых отличны от «Н/Д».
    Если файл или лист отсутствуют — создаются автоматически.

    :param file_path:  путь к .xlsx файлу
    :param row:        список значений (порядок соответствует EXCEL_COLUMNS)
    :param sheet_name: имя листа
    """
    new_df = pd.DataFrame([row], columns=EXCEL_COLUMNS)

    try:
        if os.path.exists(file_path):
            with pd.ExcelWriter(file_path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                if sheet_name in writer.book.sheetnames:
                    existing = pd.read_excel(file_path, sheet_name=sheet_name)
                    task_id  = new_df["Task ID"].iloc[0]
                    mask     = existing["Task ID"] == task_id

                    if mask.any():
                        idx = existing.index[mask][0]
                        for col in EXCEL_COLUMNS:
                            if new_df.at[0, col] != "Н/Д":
                                existing.at[idx, col] = new_df.at[0, col]
                    else:
                        existing = pd.concat([existing, new_df], ignore_index=True)

                    existing.to_excel(writer, index=False, sheet_name=sheet_name)
                else:
                    new_df.to_excel(writer, index=False, sheet_name=sheet_name)
        else:
            with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
                new_df.to_excel(writer, index=False, sheet_name=sheet_name)

    except Exception as exc:
        print(f"[Excel] Ошибка при записи в файл «{file_path}»: {exc}")
