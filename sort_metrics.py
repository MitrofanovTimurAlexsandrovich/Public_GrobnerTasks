"""
Утилита: читает лист «КорреляцииВСЁ» из MasterMetrics.xlsx,
берёт первые 135 строк, сортирует по столбцу 'time'
и выводит упорядоченный список имён задач.

Запуск:
    python sort_metrics.py
"""
import pandas as pd

METRICS_FILE = "MasterMetrics.xlsx"
SHEET_NAME   = "КорреляцииВСЁ"
ROWS_LIMIT   = 135


def main() -> None:
    df = pd.read_excel(METRICS_FILE, sheet_name=SHEET_NAME, engine="openpyxl")
    sorted_names = (
        df.iloc[:ROWS_LIMIT]
          .sort_values(by="time", ascending=True)["Имя"]
          .tolist()
    )
    print(sorted_names)


if __name__ == "__main__":
    main()
