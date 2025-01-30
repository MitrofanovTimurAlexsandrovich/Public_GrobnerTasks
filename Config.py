import os
from ginv.monom import *

# Путь к корневой папке проекта (где находится скрипт main.py)
project_root = os.path.dirname(os.path.abspath(__file__))


json_list_folder = os.path.join(project_root, 'input')
json_list_output_folder = os.path.join(project_root, 'output')
files_list_folder = os.path.join(project_root, "/site")
poly_file_path = os.path.join(project_root, "poly_exmpl.json")
excel_file = os.path.join(project_root, "JSON.xlsx")


orders = [['G.algorithm2(eqs, Monom.TOPdeglex)', 'Monom.TOPdeglex'] , ['G.algorithm2(eqs, Monom.TOPlex)', 'Monom.TOPlex']]



credentials_path = 'credentials.json'  # Учетные данные Google API
google_sheet_name = 'https://docs.google.com/spreadsheets/d/1iOvPkp32V7UNtiSTlWDYqpjRRc14G6GOnf1eYWzxDmA/edit?gid=0#gid=0'  # Имя таблицы на Google Диске
