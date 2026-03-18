"""
Конфигурация проекта: пути, параметры, порядки мономов.
"""
import os
from ginv.monom import Monom

# Корень проекта — папка, где лежит этот файл
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Папки ввода/вывода
INPUT_DIR        = os.path.join(PROJECT_ROOT, "input")
INPUT2_DIR       = os.path.join(PROJECT_ROOT, "input2")
OUTPUT_DIR       = os.path.join(PROJECT_ROOT, "output")
SITE_DIR         = os.path.join(PROJECT_ROOT, "site")

# Файл с порядком обработки задач из input2 (одно имя задачи на строку, без расширения)
ORDER_FILE       = os.path.join(INPUT2_DIR, "order.txt")

# Файлы данных
POLY_EXAMPLES_FILE = os.path.join(PROJECT_ROOT, "poly_exmpl.json")
EXCEL_FILE         = os.path.join(PROJECT_ROOT, "JSON.xlsx")
DATES_FILE         = os.path.join(PROJECT_ROOT, "created_date.json")

# Учётные данные и Google Sheets
CREDENTIALS_FILE  = os.path.join(PROJECT_ROOT, "credentials.json")
GOOGLE_SHEET_URL  = (
    "https://docs.google.com/spreadsheets/d/"
    "1iOvPkp32V7UNtiSTlWDYqpjRRc14G6GOnf1eYWzxDmA/edit?gid=0#gid=0"
)

# Порядки мономов, которые используются при вычислении
MONOMIAL_ORDERS = [
    ("G.algorithm2(eqs, Monom.TOPdeglex)", Monom.TOPdeglex),
    ("G.algorithm2(eqs, Monom.TOPlex)",    Monom.TOPlex),
]

# Название устройства для описания времени вычислений
DEVICE_LABEL = "MSI"

# Название листа Excel для результатов
EXCEL_SHEET_NAME = "From JSON"

# Столбцы результирующей таблицы Excel
EXCEL_COLUMNS = [
    "Task ID",
    "Сложность по переменным",
    "Количество переменных",
    "Сложность по степени полиномов",
    "Сложность по требованию к памяти",
    "Сложность по времени вычислений",
    "Время вычислений",
    "Объем вычислений",
]
