import itertools

import sympy as sp
from sympy import *
from sympy.polys.polytools import LC
import time
import psutil
import os
from datetime import datetime
import json
import tracemalloc
import pandas as pd
from google.oauth2.service_account import Credentials
import os
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from openpyxl import Workbook, load_workbook



orders = ["lex", "grlex", "grevlex"]

# Пути к папкам и файлу
json_list_folder = "C:/Users/sadov/PycharmProjects/dinTest/first"
files_list_folder = "C:/Users/sadov/PycharmProjects/dinTest/site"
poly_file_path = "C:/Users/sadov/PycharmProjects/dinTest/poly_exmpl.json"
excel_file = "C:/Users/sadov/PycharmProjects/dinTest/JSON.xlsx"
credentials_path = 'credentials.json'  # Учетные данные Google API
google_sheet_name = 'https://docs.google.com/spreadsheets/d/1iOvPkp32V7UNtiSTlWDYqpjRRc14G6GOnf1eYWzxDmA/edit?gid=0#gid=0'  # Имя таблицы на Google Диске

# Функция для нахождения минимальной и максимальной степени у переменных
def get_min_max_degrees(polynomials):
    min_degrees = {}
    max_degrees = {}

    for poly in polynomials:
        for term in poly.as_poly().terms():
            exponents = term[0]
            for i, exp in enumerate(exponents):
                var = f'x{i+1}'
                if var not in min_degrees:
                    min_degrees[var] = float('inf')
                    max_degrees[var] = 0
                min_degrees[var] = min(min_degrees[var], exp)
                max_degrees[var] = max(max_degrees[var], exp)

    return max_degrees, min_degrees


def coefficient_type(poly, F1):
    for monomial in poly.as_ordered_terms():
        # Получаем коэффициент монома
        coeff = monomial.coeff(F1) # monomial.coeff(x**3 - 2*y) Нужно самостоятельно задавать
        if coeff.is_integer:
            continue
        elif coeff.is_rational:
            return 'fractional'
        else:
            return 'mixed'
    return 'integer'


# Функция для получения или создания даты
def get_or_create_date(file_name, date_storage_path):
    # Если файл существует, пытаемся загрузить данные
    if os.path.exists(date_storage_path):
        try:
            with open(date_storage_path, "r") as file:
                date_data = json.load(file)
        except (json.JSONDecodeError, FileNotFoundError):
            # Если файл пустой или некорректный, создаём пустую структуру
            date_data = {}
    else:
        # Если файл не существует, создаём пустую структуру
        date_data = {}

    # Проверяем, есть ли дата для данного файла
    if file_name in date_data:
        return date_data[file_name]

    # Если даты нет, создаём новую
    created_date = datetime.utcnow().isoformat() + "Z"
    date_data[file_name] = created_date

    # Сохраняем обновлённые данные в файл
    with open(date_storage_path, "w") as file:
        json.dump(date_data, file, indent=4)

    return created_date


def is_symmetric_ideal(groebner_basis, variables):
    """
    Проверяет, является ли базис Гребнера симметричным.

    :param groebner_basis: базис Гребнера
    :param variables: список переменных
    :return: True, если симметричен, иначе False
    """
    perms = list(itertools.permutations(variables))  # Все перестановки переменных
    for poly in groebner_basis:
        for perm in perms:
            # Подстановка перестановки переменных
            substituted_poly = poly.subs({variables[i]: perm[i] for i in range(len(variables))})
            if not any(substituted_poly.equals(p) for p in groebner_basis):
                return False
    return True

# Функция для записи данных в Excel в новый лист
def append_to_excel_new_sheet(file_path, data, sheet_name):
    try:
        # Преобразуем данные в DataFrame
        df = pd.DataFrame([data], columns=[
            "Task ID", "Variables", "Equations", "Groebner Basis"
        ])

        # Проверяем, существует ли файл
        if os.path.exists(file_path):
            # Открываем ExcelWriter в режиме добавления
            with pd.ExcelWriter(file_path, mode="a", if_sheet_exists="replace", engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name=sheet_name)
        else:
            # Создаем новый файл
            with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name=sheet_name)

        print(f"Данные успешно записаны в лист '{sheet_name}' файла: {file_path}")
    except Exception as e:
        print(f"Ошибка при записи данных в Excel: {e}")


# Функция для авторизации в Google API
def authorize_google_api(credentials_file):
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_file, scope)
    client = gspread.authorize(creds)
    return client


# Функция для добавления данных в Google Sheets
def append_to_google_sheets(credentials_file, spreadsheet_url, sheet_name, excel_file):
    try:
        # Авторизация
        client = authorize_google_api(credentials_file)

        # Открываем таблицу и лист
        spreadsheet = client.open_by_url(spreadsheet_url)
        worksheet = spreadsheet.worksheet(sheet_name)

        # Добавляем данные в новую строку
        worksheet.append_row(excel_file)
        print("Данные успешно добавлены в таблицу Google Sheets.")
    except Exception as e:
        print(f"Ошибка при записи данных: {e}")





# Загрузка большого JSON файла
with open(poly_file_path, 'r', encoding='utf-8') as poly_file:
    poly_data = json.load(poly_file)

# Перебор всех JSON файлов в папке first
for json_file in os.listdir(json_list_folder):
    equations = []
    vars_list = []
    min_degrees = '-'
    max_degrees = '-'
    vars = '-'
    taskID = '-'
    name = '-' # из poly
    description = '-' # из poly

    variableCount = '-'
    complexity = '-'
    structuralComplexity_description = '-'

    polynomialDegree_type = '-'
    polynomialDegree_maxDegree = '-'
    polynomialDegree_description = '-'

    equationSystem_equationCount = '-'
    equationSystem_description = '-'

    coefficients_type = '-'
    coefficients_rangeMin = '-'
    coefficients_rangeMax = '-'
    coefficients_description = '-'


    "из пооли файла"
    hasSymmetry_symmetric = False
    hasSymmetry_symmetryType = '-'
    hasSymmetry_description = '-'

    computationTime_value = '-'
    computationTime_unit = '-'
    computationTime_description = '-'

    intermediateCalculations_value = '-'
    intermediateCalculations_unit = '-'
    intermediateCalculations_description = 'Объем промежуточных вычислений при построении базиса'

    memoryRequirements_value = '-'
    memoryRequirements_unit = '-'
    memoryRequirements_description = 'Пиковое использование памяти во время вычислений'

    groebnerBasisReduction_complexity = '-'
    groebnerBasisReduction_description = '-'

    thematicClassification_mainCategory = '-'
    thematicClassification_subCategory = '-'
    thematicClassification_tags = []
    thematicClassification_description = '-'

    metadata_createdAt = '-'
    metadata_updatedAt = '-'
    metadata_author = '-'
    metadata_version = '?'


    if json_file.endswith('.json'):
        json_path = os.path.join(json_list_folder, json_file)
        base_name = os.path.splitext(json_file)[0]  # Имя без расширения
        taskID = base_name

        # Чтение и вывод содержимого JSON файла
        with open(json_path, 'r', encoding='utf-8') as file:
            json_data = json.load(file)
            equations = json_data.get("equations", [])
            vars_list = json_data.get("variables", [])
            vars = " ".join(vars_list)

            # print(f"\n--- Содержимое файла {json_file} ---")
            # print(json.dumps(json_data, indent=4, ensure_ascii=False))



        """РАБОТА С УРАВНЕНИЯМИ И ФАЙЛОМ НОМЕР 1"""

        Time_description = ' MSI' # Название и характеристики вашего устройства
        computationTime_description = 'Среднее время вычисления базиса Грёбнера на'+Time_description

        variableCount = len(vars_list)
        for i in range(variableCount):
            sp.var(vars_list[i])
        polynomials = [poly.replace('^', '**') for poly in equations]
        #polynomials = [symbols(poly) for poly in polynomials]

        print(equations)
        print(polynomials)
        print(eval(polynomials[0]))

        # Замер использования памяти до вычислений
        process = psutil.Process(os.getpid())
        memory_before = process.memory_info().rss / (1024 ** 2)  # память в MB

        start_time = time.time()

        # Начало мониторинга пикового использования памяти
        tracemalloc.start()

        # Вычисление базиса Гребнера с respect to x, y, z
        G = groebner(polynomials, symbols(vars_list), order='lex')

       # Завершение мониторинга пикового использования памяти
        current,peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memoryRequirements_value = peak/(1024 ** 2) # память в MB

        end_time = time.time()

        # Проверка на симметрию
        variables = symbols(vars_list)
        is_symmetric = is_symmetric_ideal(G, variables)

        hasSymmetry_symmetric = is_symmetric
        if (is_symmetric == False):
            hasSymmetry_description = 'Идеал не симметричен'
        else:
            hasSymmetry_description = '-'


        # Замер использования памяти после вычислений
        memory_after = process.memory_info().rss / (1024 ** 2)  # память в MB

        # Вычисление объема памяти, использованного при вычислениях
        memory_used = memory_after - memory_before

        # Определение единицы измерения
        if (current/(1024 ** 2)) < 1:
            intermediateCalculations_unit = "KB"
            #intermediateCalculations_value *= 1024  # преобразуем в KB
        elif (current/(1024 ** 2)) < 1024:
            intermediateCalculations_unit = "MB"
        else:
            intermediateCalculations_unit = "GB"
            #intermediateCalculations_value /= 1024  # преобразуем в GB

        memoryRequirements_unit = intermediateCalculations_unit

        computation_time_ms = end_time - start_time

        intermediateCalculations_value = sum(len(poly.as_ordered_terms()) for poly in G)



        # Определение единицы измерения (если время меньше 1 секунды, используем миллисекунды)
        if computation_time_ms < 1000:
            computationTime_unit = "ms"
            computationTime_value = computation_time_ms
        else:
            # Если время больше 1 секунды, переводим в секунды
            computation_time_s = computation_time_ms / 1000
            computationTime_unit = "s"
            computationTime_value = computation_time_s



        computation_time_ms = (end_time - start_time) * 1000



        # Путь к файлу, где будет сохранена дата
        date_file = "created_date.json"

        metadata_createdAt = get_or_create_date(taskID, date_file)



        # Вычисление максимальной степени полиномов
        max_degree = max(
            [
                poly.as_poly().total_degree()
                for poly in G
                if poly.is_polynomial  # Проверяем, является ли выражение полиномом
            ],
            default=0
        )

        print(max_degree)

        # Оценка сложности ?
        if len(G) <= 2 or max_degree <= 2:
            complexity = 'low'
            groebnerBasisReduction_description = 'Редукция требует малых вычислительных ресурсов, базис содержит ' + str(len(G)) + ' полиномов'
        elif len(G) <= 5 or max_degree <= 3:
            complexity = 'medium'
            groebnerBasisReduction_description = 'Редукция требует умеренных вычислительных ресурсов, базис содержит ' + str(len(G))+ ' полиномов'
        else:
            complexity = 'high'
            groebnerBasisReduction_description = 'Редукция требует больших вычислительных ресурсов, базис содержит ' + str(len(G)) + ' полиномов'

        # Определение типа полинома на основе максимальной степени
        if max_degree == 1:
            polynomialDegree_type = 'linear'
            polynomialDegree_description = 'Уравнения содержат члены'
        elif max_degree == 2:
            polynomialDegree_type = 'quadratic'
        elif max_degree == 3:
            polynomialDegree_type = 'cubic'
        else:
            polynomialDegree_type = 'higher'  # Для полиномов с высшей степенью, чем 3

        polynomialDegree_maxDegree = max_degree

        equationSystem_equationCount = len(G)

        # Определение типа коэффициентов в базисе
        coefficients_type = 'integer'
        for poly in G:
            poly_type = coefficient_type(poly, G[0])
            if poly_type == 'fractional':
                coefficients_type = 'fractional'
                break
            elif poly_type == 'mixed':
                coefficients_type = 'mixed'
                break

        MAXMAX = []
        for order in orders:
            # Вычисляем базис Грёбнера
            GB = sp.groebner(polynomials, order=order)

            # Определяем минимальные и максимальные степени по категориям
            max_degrees, min_degrees = get_min_max_degrees(GB)

            MAXMAX.append(max(max_degrees.values()))


        print(MAXMAX)
        print(get_min_max_degrees(GB))
        coefficients_rangeMax = max(MAXMAX)  # Максимальное значение из MAXMAX
        coefficients_rangeMin = min(MAXMAX)  # Минимальное значение из MAXMAX

        groebnerBasisReduction_complexity = complexity

        thematicClassification_mainCategory = "mathematicalPhysics"

        # Оценка основной категории на основе степени
        if max_degree > 3:
            thematicClassification_mainCategory = "mathematicalPhysics"  # Применяется в физике и теории поля
        elif max_degree == 2:
            thematicClassification_mainCategory = "economicModels"  # Используется в экономике для моделирования
            thematicClassification_subCategory = "econometrics" # Добавляем подкатегорию
        elif max_degree == 1:
            thematicClassification_mainCategory = "controlTheory"  # Может быть частью теории управления
            thematicClassification_subCategory = "linearControl"  # Линейные системы
        else:
            thematicClassification_mainCategory = "cryptography"  # Можно использовать в криптографии для малых систем

        # Пример классификации на основе типов полиномов (например, наличие квадратов и кубов)
        for poly in G:
            if any(isinstance(term, sp.Mul) and len(term.args) > 1 for term in poly.as_ordered_terms()):
                thematicClassification_tags.append("nonlinear")
            if any(isinstance(term, sp.Pow) and term.exp > 1 for term in poly.as_ordered_terms()):
                thematicClassification_tags.append("higherOrder")





        # Поиск данных в большом JSON файле
        if base_name in poly_data:
            print(f"\n--- Данные из poly_exmpl.json для {base_name} ---")

            # Извлечение значения ключа 'KEY'
            name = poly_data[base_name].get("key", "Ключ отсутствует")
            print(f"Значение ключа 'key': {name}")

            # Извлечение значения ключа 'description'
            description = poly_data[base_name].get("TITLE", "TITLE отсутствует")
            print(f"Значение ключа 'TITLE': {description}")

            # Извлечение значения ключа 'Editors'
            metadata_author = poly_data[base_name].get("Editors", "Editors отсутствует")
            print(f"Значение ключа 'Editors': {metadata_author}")

        else:
            print(f"\nЭлемент {base_name} отсутствует в poly_exmpl.json.")


        data = {
            "taskId": taskID,
            "name": name,
            "description": description,
            "structuralComplexity": {
              "systemDimension": {
                "variableCount": variableCount,
                "complexity": complexity,
                "description": description
              },
              "polynomialDegree": {
                "type": polynomialDegree_type,
                "maxDegree": polynomialDegree_maxDegree,
                "description": polynomialDegree_description
              },
              "equationSystem": {
                "equationCount": equationSystem_equationCount,
                "description": equationSystem_description
              },
              "coefficients": {
                "type": coefficients_type,
                "rangeMin": coefficients_rangeMin, # не верно считается
                "rangeMax": coefficients_rangeMax,
                "description": coefficients_description
              },
              "hasSymmetry": {
                "symmetric": hasSymmetry_symmetric,
                "symmetryType": hasSymmetry_symmetryType,
                "description": hasSymmetry_description
              }
            },
            "computationalCharacteristics": {
              "computationTime": {
                "value": computationTime_value,
                "unit": computationTime_unit,
                "description": computationTime_description
              },
              "intermediateCalculations": {
                "volume": intermediateCalculations_value,
                "unit": intermediateCalculations_unit,
                "description": intermediateCalculations_description
              },
              "memoryRequirements": {
                "value": memoryRequirements_value,
                "unit": memoryRequirements_unit,
                "description": memoryRequirements_description
              },
              "groebnerBasisReduction": {
                "complexity": groebnerBasisReduction_complexity,
                "description": groebnerBasisReduction_description
              }
            },
            "thematicClassification": {
              "mainCategory": thematicClassification_mainCategory,
              "subCategories": thematicClassification_subCategory,
              "tags": thematicClassification_tags,
              "description": thematicClassification_description
            },
            "metadata": {
                "createdAt":  metadata_createdAt,
                "updatedAt": datetime.utcnow().isoformat() + "Z",
                "author": metadata_author,
                "version": metadata_version
            }
        }

        # Формируем строку данных для записи
        data_row = [
            taskID,
            ", ".join(vars_list),
            ", ".join(equations),
            ", ".join(str(len(G)))
        ]

        # Название листа Excel
        sheet_name = taskID

        # Записываем данные в новый лист Excel
        append_to_excel_new_sheet(excel_file, data_row, sheet_name)

        # Преобразование в JSON строку
        json_string = json.dumps(data, indent=4, ensure_ascii=False)

        # Сохранение в файл
        with open(f"{taskID}.json", "w", encoding="utf-8") as file:
            file.write(json_string)

        print("JSON файл успешно создан!")


        # Записываем данные в Google Sheets
        append_to_google_sheets(credentials_path, google_sheet_name,sheet_name, excel_file)

