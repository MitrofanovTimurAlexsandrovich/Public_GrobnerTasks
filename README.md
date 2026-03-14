# Groebner Tasks — вычисление базисов Грёбнера

Проект автоматически обрабатывает набор полиномиальных систем,
вычисляет базисы Грёбнера и сохраняет структурированные метрики
в JSON, Excel и Google Sheets.

---

## Структура проекта

```
groebner/
│
├── main.py               # Точка входа (два режима: расчёт / только переменные)
│
├── config.py             # Все пути, константы, параметры
├── calc.py               # Аналитические функции (степени, симметрия, классификация)
├── groebner_runner.py    # Запуск алгоритма в отдельном процессе с таймаутом
├── output_builder.py     # Сборка итогового JSON и строки Excel
├── excel_writer.py       # Запись / обновление строк в Excel
├── google_sheets.py      # Интеграция с Google Sheets
│
├── delete_processed.py   # Утилита: удалить из input/ уже обработанные задачи
├── sort_metrics.py       # Утилита: отсортировать задачи из MasterMetrics.xlsx по времени
│
├── input/                # JSON-файлы входных задач  (equations + variables)
├── output/               # JSON-файлы результатов
├── site/                 # (не используется в расчётах)
│
├── poly_exmpl.json       # Описания задач (TITLE, ключи, авторы…)
├── created_date.json     # Даты первой обработки каждой задачи
├── JSON.xlsx             # Сводная таблица метрик
├── credentials.json      # Сервисный аккаунт Google (не коммитить!)
└── MasterMetrics.xlsx    # Внешняя таблица с корреляциями
```

---

## Зависимости

| Пакет             | Версия   |
|-------------------|----------|
| Python            | 3.12     |
| sympy             | 1.13.3   |
| google-auth       | 2.37.0   |
| oauth2client      | 4.1.3    |
| gspread           | 6.1.4    |
| ginvdist          | 0.1.13   |
| memory_profiler   | 0.61.0   |
| pandas            | 2.3.3    |
| openpyxl          | 3.1.5    |

Установка:
```bash
pip install sympy google-auth oauth2client gspread ginvdist memory_profiler pandas openpyxl
```

---

## Запуск

### Режим 1 — полный расчёт базиса Грёбнера
```bash
python main.py
# > 1
# > 300   (таймаут в секундах)
```

### Режим 2 — только подсчёт переменных (быстро)
```bash
python main.py
# > 2
```

### Утилиты
```bash
# Удалить из input/ файлы уже обработанных задач
python delete_processed.py

# Вывести список задач из MasterMetrics.xlsx, отсортированных по времени
python sort_metrics.py
```

---

## Безопасность

`credentials.json` содержит закрытый ключ сервисного аккаунта Google.
Добавьте его в `.gitignore` и **никогда не публикуйте в репозитории**.
