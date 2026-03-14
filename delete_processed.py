"""
Утилита: удаляет из папки input/ JSON-файлы задач,
у которых в Excel уже заполнена «Сложность по степени полиномов» (не «Н/Д»).

Запуск:
    python delete_processed.py
"""
import os
import sys
import pandas as pd

from config import EXCEL_FILE, INPUT_DIR

COMPLEXITY_COL = "Сложность по степени полиномов"
TASK_ID_COL    = "Task ID"


def main() -> None:
    if not os.path.exists(EXCEL_FILE):
        print(f"Файл не найден: {EXCEL_FILE}")
        sys.exit(1)

    df = pd.read_excel(EXCEL_FILE)

    for col in (TASK_ID_COL, COMPLEXITY_COL):
        if col not in df.columns:
            print(f"В Excel нет столбца «{col}»")
            sys.exit(1)

    # Задачи, для которых сложность уже определена
    to_delete = df.loc[df[COMPLEXITY_COL] != "Н/Д", TASK_ID_COL].astype(str).tolist()

    deleted, missing = [], []
    for task_id in to_delete:
        path = os.path.join(INPUT_DIR, f"{task_id}.json")
        if os.path.isfile(path):
            os.remove(path)
            deleted.append(task_id)
        else:
            missing.append(task_id)

    print(f"Удалено файлов: {len(deleted)}")
    if deleted:
        print("  Удалённые:", deleted)
    if missing:
        print("  Файлы не найдены для Task ID:", missing)


if __name__ == "__main__":
    main()
