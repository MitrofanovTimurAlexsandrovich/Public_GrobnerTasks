import sympy as sp

from multy import run_with_timeout

import time
import psutil
from datetime import datetime
import json
import tracemalloc
import pandas as pd
from openpyxl import load_workbook


from Config import *
from Google import append_to_google_sheets
from Calc import groebnerBasisReduction, is_symmetric_ideal, get_min_max_degrees, coefficient_type, get_or_create_date, VarCountDiff, polynomialDegreeData, computationTime_complexity, intermediateCalculations_complexity, get_max_degree


from ginv.monom import *
from ginv.poly import *
from ginv.gb import *


import re


from memory_profiler import memory_usage

import dill
from multiprocessing import Process, set_start_method


def run_algorithm2_in_process(equations, variables, t):
    print("Начало работы run_algorithm2_in_process")

    from ginv.monom import Monom
    from ginv.poly import Poly
    from ginv.gb import GB

    init(variables)  # Инициализация переменных в дочернем процессе

    eqs = [eval(eq.replace('^', '**')) for eq in equations]
    G = GB()
    G.algorithm2(eqs)

    print("crit1", G.crit1, "crit2", G.crit2, "time", G.time)
    print(G)

    # Возвращаем данные, которые можно сериализовать
    print("Завершение работы run_algorithm2_in_process")
    return {
        "polynomials": [str(p) for p in G],  # или другой сериализуемый формат
        "crit1": G.crit1,
        "crit2": G.crit2,
        "time": G.time
    }

def memory_f(equations, timeout, variables, G):
    """Функция для измерения памяти."""
    # Теперь run_algorithm2_in_process доступна для сериализации

    print("Начало работы memory_f")
    result = run_with_timeout(
        func=run_algorithm2_in_process,
        eqs=equations,
        variables=variables,
        timeout=timeout,
        G=G
    )

    global result_of_memory_f
    result_of_memory_f = result[1]

    print("Завершение работы memory_f")
    return





def blank_data():
    global result_of_memory_f
    result_of_memory_f = "Н/Д"
    global equations
    equations = []
    global vars_list
    vars_list = []
    global min_degrees
    min_degrees = "Н/Д"
    global max_degrees
    max_degrees = "Н/Д"
    global vars
    vars = "Н/Д"
    global taskID
    taskID = "Н/Д"
    global name
    name = "Н/Д"  # из poly
    global description
    description = "Н/Д"  # из poly

    global variableCount
    variableCount = "Н/Д"
    global complexity
    complexity = "Н/Д"
    global structuralComplexity_description
    structuralComplexity_description = "Н/Д"

    global polynomialDegree_type
    polynomialDegree_type = "Н/Д"
    global polynomialDegree_maxDegree
    polynomialDegree_maxDegree = "Н/Д"
    global polynomialDegree_description
    polynomialDegree_description = "Н/Д"

    global equationSystem_equationCount
    equationSystem_equationCount = "Н/Д"
    global equationSystem_description
    equationSystem_description = "Н/Д"

    global coefficients_type
    coefficients_type = "Н/Д"
    global coefficients_rangeMin
    coefficients_rangeMin = "Н/Д"
    global coefficients_rangeMax
    coefficients_rangeMax = "Н/Д"
    global coefficients_description
    coefficients_description = "Н/Д"

    "из поли файла"
    global hasSymmetry_symmetric
    hasSymmetry_symmetric = False
    global hasSymmetry_symmetryType
    hasSymmetry_symmetryType = "Н/Д"
    global hasSymmetry_description
    hasSymmetry_description = "Н/Д"

    global computationTime_value
    computationTime_value = "Н/Д"
    global computationTime_unit
    computationTime_unit = "sec"
    global computationTime_description
    computationTime_description = "Н/Д"

    global intermediateCalculations_value
    intermediateCalculations_value = "Н/Д"
    global intermediateCalculations_unit
    intermediateCalculations_unit = "Н/Д"
    global intermediateCalculations_description
    intermediateCalculations_description = 'Объем промежуточных вычислений при построении базиса'

    global memoryRequirements_value
    memoryRequirements_value = "Н/Д"
    global memoryRequirements_unit
    memoryRequirements_unit = "Н/Д"
    global memoryRequirements_description
    memoryRequirements_description = 'Пиковое использование памяти во время вычислений'

    global groebnerBasisReduction_complexity
    groebnerBasisReduction_complexity = "Н/Д"
    global groebnerBasisReduction_description
    groebnerBasisReduction_description = "Н/Д"

    global thematicClassification_mainCategory
    thematicClassification_mainCategory = "Н/Д"
    global thematicClassification_subCategory
    thematicClassification_subCategory = "Н/Д"
    global thematicClassification_tags
    thematicClassification_tags = []
    global thematicClassification_description
    thematicClassification_description = "Н/Д"

    global metadata_createdAt
    metadata_createdAt = "Н/Д"
    global metadata_updatedAt
    metadata_updatedAt = "Н/Д"
    global metadata_author
    metadata_author = "Н/Д"
    global metadata_version
    metadata_version = "Н/Д"

    global polynomialDegree_complexity
    polynomialDegree_complexity = "Н/Д"

def init(variables, order = Monom.TOPdeglex):
  #variables = ['x1', 'x2', 'x3', 'x4', 'x5']
  Monom.init(variables)
  Monom.variables = variables.copy()
  Monom.zero = Monom(0 for _ in Monom.variables)
  Monom.cmp = order
  for i in range(len(Monom.variables)):
    p = Poly()
    p.append([Monom(0 if l != i else 1 for l in range(len(Monom.variables))), 1])
    globals()[Monom.variables[i]] = p


def append_to_excel_new_sheet(file_path, data, sheet_name="From JSON"):
    try:
        # Преобразуем данные в DataFrame
        new_data = pd.DataFrame([data], columns=[
            "Task ID", "Сложность по переменным", "Количество переменных", "Сложность по степени полиномов",
            "Сложность по требованию к памяти", "Сложность по времени вычислений", "Время вычислений", "Объем вычислений"
        ])

        if os.path.exists(file_path):
            # Загружаем существующий файл
            with pd.ExcelWriter(file_path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                # Проверяем, существует ли указанный лист
                if sheet_name in writer.book.sheetnames:
                    # Читаем существующий лист
                    sheet = pd.read_excel(file_path, sheet_name=sheet_name)

                    # Проверяем, существует ли строка с таким Task ID
                    if new_data["Task ID"][0] in sheet["Task ID"].values:
                        # Получаем индекс строки с данным Task ID
                        index = sheet.index[sheet["Task ID"] == new_data["Task ID"][0]].tolist()[0]

                        # Обновляем только те данные, которые не равны "Н/Д"
                        for col in new_data.columns:
                            if new_data.at[0, col] != "Н/Д":
                                sheet.at[index, col] = new_data.at[0, col]
                    else:
                        # Добавляем новую строку, если Task ID отсутствует
                        sheet = pd.concat([sheet, new_data], ignore_index=True)

                    # Перезаписываем лист с обновленными данными
                    sheet.to_excel(writer, index=False, sheet_name=sheet_name)
                else:
                    # Если лист не существует, создаем его
                    new_data.to_excel(writer, index=False, sheet_name=sheet_name)
        else:
            # Если файл не существует, создаем его
            with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
                new_data.to_excel(writer, index=False, sheet_name=sheet_name)

        #print(f"Данные успешно добавлены или обновлены в листе '{sheet_name}' файла: {file_path}")
    except Exception as e:
        print(f"Ошибка при записи данных в Excel: {e}")



if __name__ == "__main__":
    choice = int(input("1 - Начать ввычисления\n2 - Просто отсортировать по количеству переменных\n"))

    if choice == 1:
        timeout = int(input("Сколько секунд предельное время расчёта Грёбнера?"))



    # Загрузка большого JSON файла
    with open(poly_file_path, 'r', encoding='utf-8') as poly_file:
        poly_data = json.load(poly_file)

    # Перебор всех JSON файлов в папке first
    for json_file in os.listdir(json_list_folder):

        if json_file.endswith('.json'):
            print(f"Подсчёт переменных для файла {json_file}!")

            blank_data()

            json_path = os.path.join(json_list_folder, json_file)
            base_name = os.path.splitext(json_file)[0]  # Имя без расширения
            taskID = base_name

            # Чтение и вывод содержимого JSON файла
            with open(json_path, 'r', encoding='utf-8') as file:
                json_data = json.load(file)
                equations = json_data.get("equations", [])
                vars_list = json_data.get("variables", [])
                #print(vars_list)
                vars = " ".join(vars_list)

                # print(f"\n--- Содержимое файла {json_file} ---")
                # print(json.dumps(json_data, indent=4, ensure_ascii=False))



            """РАБОТА С УРАВНЕНИЯМИ И ФАЙЛОМ НОМЕР 1"""

            Time_description = ' MSI' # Название и характеристики вашего устройства
            computationTime_description = 'Среднее время вычисления базиса Грёбнера на'+Time_description

            variableCount = len(vars_list)

            data = {
                "taskId": taskID,
                "name": name,
                "description": description,
                "structuralComplexity": {
                    "systemDimension": {
                        "variableCount": variableCount,
                        "complexity": VarCountDiff(variableCount),
                        "description": description
                    },
                    "polynomialDegree": {
                        "type": polynomialDegree_type,
                        "maxDegree": polynomialDegree_maxDegree,
                        "complexity": polynomialDegree_complexity,
                        "description": polynomialDegree_description
                    },
                    "equationSystem": {
                        "equationCount": equationSystem_equationCount,
                        "description": equationSystem_description
                    },
                    "coefficients": {
                        "type": coefficients_type,
                        "rangeMin": coefficients_rangeMin,  # не верно считается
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
                        "complexity": computationTime_complexity(computationTime_value),
                        "description": computationTime_description
                    },
                    "intermediateCalculations": {
                        "volume": intermediateCalculations_value,
                        "unit": intermediateCalculations_unit,
                        "complexity": intermediateCalculations_complexity(intermediateCalculations_value),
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
                    "createdAt": metadata_createdAt,
                    "updatedAt": datetime.utcnow().isoformat() + "Z",
                    "author": metadata_author,
                    "version": metadata_version
                }
            }

            # Формируем строку данных для записи
            data_row = [
                taskID,
                VarCountDiff(variableCount),
                variableCount,
                polynomialDegree_complexity,
                computationTime_complexity(computationTime_value),
                intermediateCalculations_complexity(intermediateCalculations_value),
                computationTime_value,
                intermediateCalculations_value
            ]

            # Записываем данные в новый лист Excel
            append_to_excel_new_sheet(excel_file, data_row)

            # Преобразование в JSON строку
            json_string = json.dumps(data, indent=4, ensure_ascii=False)

            # Сохранение в файл
            with open(os.path.join(json_list_output_folder, f"{taskID}.json"), "w", encoding="utf-8") as file:
                file.write(json_string)

            #print("JSON файл успешно создан!")

            # Записываем данные в Google Sheets
            append_to_google_sheets(credentials_path, google_sheet_name, excel_file)




    if choice == 1:

        # Считываем таблицу
        df = pd.read_excel(excel_file)

        # Сортируем по возрастанию значений в столбце "Количество переменных"
        df_sorted = df.sort_values(by='Количество переменных', ascending=True)

        #print(df_sorted)

        # Перебираем строки отсортированной таблицы
        for index, row in df_sorted.iterrows():
            task_id = row['Task ID']

            # Проверяем, существует ли соответствующий JSON файл
            if os.path.isfile(os.path.join(json_list_folder, f'{task_id}.json')):

                blank_data()

                base_name = task_id # Имя без расширения
                taskID = base_name

                # Чтение и вывод содержимого JSON файла
                with open(os.path.join(json_list_folder, f'{task_id}.json'), 'r', encoding='utf-8') as file:
                    json_data = json.load(file)
                    equations = json_data.get("equations", [])
                    vars_list = json_data.get("variables", [])
                    #print(vars_list)
                    vars = " ".join(vars_list)

                    # print(f"\n--- Содержимое файла {json_file} ---")
                    # print(json.dumps(json_data, indent=4, ensure_ascii=False))

                variableCount = len(vars_list)

                taskID = task_id

                print(f'работа с {task_id}.json')

                # задача используемых переменных (статическое поле класса Моном)
                variables = vars_list
                # init(variables)  # нужно вызывать инит

                eqs=0

                print(variables)

                init(variables)

                G = GB()
                # memory_used = memory_usage(memory_f)
                # Вариант 1: измерить память однократно
                memory_used = memory_usage(proc=(memory_f, (equations,), {'timeout': timeout, 'G':G, 'variables':variables}), max_iterations=1, max_usage=True)

                print(f"Memory usage: {memory_used} ")

                print(result_of_memory_f)

                print("DONE")




                computationTime_value = G.time

                intermediateCalculations_unit = "MB"

                intermediateCalculations_value = memory_used

                # вывод базиса
                #print('Grobner Basis:')
                #print(G)
               # print(", ".join(str(g.lm()) for g in G))  # вывод старших степеней
                print("crit1 =", G.crit1, "crit2 =", G.crit2)
                print("time %.6f" % G.time)  # вывод времени вычислений

                polies = []

                for poly in result_of_memory_f:
                    poly = str(poly)
                    polies.append(sp.sympify(poly))

                # Проверка на симметрию
                variables = sp.symbols(vars_list)
                is_symmetric = is_symmetric_ideal(polies, variables) #Сломалось после перехода на новую систему вычислений


                hasSymmetry_symmetric = is_symmetric
                if (is_symmetric == False):
                    hasSymmetry_description = 'Идеал не симметричен'
                else:
                    hasSymmetry_description = '-'




                # Путь к файлу, где будет сохранена дата
                date_file = "created_date.json"

                metadata_createdAt = get_or_create_date(taskID, date_file)



                print(type(polies[0]))

                max_degree = get_max_degree(polies)

                groebnerBasisReduction_description, groebnerBasisReduction_complexity = groebnerBasisReduction(len(G), max_degree)

                polynomialDegree_maxDegree = max_degree


                equationSystem_equationCount = len(G)

                # Определение типа коэффициентов в базисе
                coefficients_type = 'integer'
                for poly in polies:
                    poly_type = coefficient_type(poly, polies[0])
                    if poly_type == 'fractional':
                        coefficients_type = 'fractional'
                        break
                    elif poly_type == 'mixed':
                        coefficients_type = 'mixed'
                        break

                MAXMAX = []
                # for order in orders:
                #
                #     eqs = []
                #     for eq in equations:
                #         eqs.append(eval(eq.replace('^', '**')))
                #
                #     G = GB()
                #
                #     G.algorithm2(eqs)
                #
                #     polies = []
                #
                #     for poly in G:
                #         poly = str(poly)
                #         polies.append(sp.sympify(poly))


                # Определяем минимальные и максимальные степени по категориям
                max_degrees, min_degrees = get_min_max_degrees(polies)

                MAXMAX.append(max(max_degrees.values()))


                #print(MAXMAX)
                #print(get_min_max_degrees(polies))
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
                for poly in polies:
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

                polynomialDegree_type, polynomialDegree_complexity = polynomialDegreeData(polynomialDegree_maxDegree)

                data = {
                    "taskId": taskID,
                    "name": name,
                    "description": description,
                    "structuralComplexity": {
                      "systemDimension": {
                        "variableCount": variableCount,
                        "complexity": VarCountDiff(variableCount),
                        "description": description
                      },
                      "polynomialDegree": {
                        "type": polynomialDegree_type,
                        "maxDegree": polynomialDegree_maxDegree,
                        "complexity": polynomialDegree_complexity,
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
                        "complexity": computationTime_complexity(computationTime_value),
                        "description": computationTime_description
                      },
                      "intermediateCalculations": {
                        "volume": intermediateCalculations_value,
                        "unit": intermediateCalculations_unit,
                        "complexity": intermediateCalculations_complexity(intermediateCalculations_value),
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
                    VarCountDiff(variableCount),
                    variableCount,
                    polynomialDegree_complexity,
                    intermediateCalculations_complexity(intermediateCalculations_value),
                    computationTime_complexity(computationTime_value),
                    computationTime_value,
                    intermediateCalculations_value
                ]

                # Записываем данные в новый лист Excel
                append_to_excel_new_sheet(excel_file, data_row)

                # Преобразование в JSON строку
                json_string = json.dumps(data, indent=4, ensure_ascii=False)

                # Сохранение в файл
                with open(os.path.join(json_list_output_folder, f"{taskID}.json"), "w", encoding="utf-8") as file:
                    file.write(json_string)

                print("JSON файл успешно создан!")


                # Записываем данные в Google Sheets
                append_to_google_sheets(credentials_path, google_sheet_name, excel_file)


