import sympy as sp

import time
import psutil
from datetime import datetime
import json
import tracemalloc
import pandas as pd
from openpyxl import load_workbook


from Config import *
from Google import append_to_google_sheets
from Calc import groebnerBasisReduction, is_symmetric_ideal, get_min_max_degrees, coefficient_type, get_or_create_date, VarCountDiff, polynomialDegreeData, computationTime_complexity, intermediateCalculations_complexity



def append_to_excel_new_sheet(file_path, data, sheet_name="From JSON"):
    try:
        # Преобразуем данные в DataFrame
        new_data = pd.DataFrame([data], columns=[
            "Task ID", "Сложность по переменным", "Количество перменных", "Сложность по степенени полиномов", "Сложность по требованию к памяти", "Сложность по времени вычислений"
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
                        # Обновляем данные строки с этим Task ID
                        sheet.loc[sheet["Task ID"] == new_data["Task ID"][0], :] = new_data.values[0]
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

        print(f"Данные успешно добавлены или обновлены в листе '{sheet_name}' файла: {file_path}")
    except Exception as e:
        print(f"Ошибка при записи данных в Excel: {e}")




choice = int(input("1 - Начать ввычисления\n2 - Просто отсортировать по количеству переменных\n"))



# Загрузка большого JSON файла
with open(poly_file_path, 'r', encoding='utf-8') as poly_file:
    poly_data = json.load(poly_file)

# Перебор всех JSON файлов в папке first
for json_file in os.listdir(json_list_folder):

    print(f"Подсчёт переменных для файла {json_file}!")

    equations = []
    vars_list = []
    min_degrees = "Н/Д"
    max_degrees = "Н/Д"
    vars = "Н/Д"
    taskID = "Н/Д"
    name = "Н/Д" # из poly
    description = "Н/Д" # из poly

    variableCount = "Н/Д"
    complexity = "Н/Д"
    structuralComplexity_description = "Н/Д"

    polynomialDegree_type = "Н/Д"
    polynomialDegree_maxDegree = "Н/Д"
    polynomialDegree_description = "Н/Д"

    equationSystem_equationCount = "Н/Д"
    equationSystem_description = "Н/Д"

    coefficients_type = "Н/Д"
    coefficients_rangeMin = "Н/Д"
    coefficients_rangeMax = "Н/Д"
    coefficients_description = "Н/Д"


    "из поли файла"
    hasSymmetry_symmetric = False
    hasSymmetry_symmetryType = "Н/Д"
    hasSymmetry_description = "Н/Д"

    computationTime_value = "Н/Д"
    computationTime_unit = "Н/Д"
    computationTime_description = "Н/Д"

    intermediateCalculations_value = "Н/Д"
    intermediateCalculations_unit = "Н/Д"
    intermediateCalculations_description = 'Объем промежуточных вычислений при построении базиса'

    memoryRequirements_value = "Н/Д"
    memoryRequirements_unit = "Н/Д"
    memoryRequirements_description = 'Пиковое использование памяти во время вычислений'

    groebnerBasisReduction_complexity = "Н/Д"
    groebnerBasisReduction_description = "Н/Д"

    thematicClassification_mainCategory = "Н/Д"
    thematicClassification_subCategory = "Н/Д"
    thematicClassification_tags = []
    thematicClassification_description = "Н/Д"

    metadata_createdAt = "Н/Д"
    metadata_updatedAt = "Н/Д"
    metadata_author = "Н/Д"
    metadata_version = "Н/Д"


    polynomialDegree_complexity = "Н/Д"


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
            intermediateCalculations_complexity(intermediateCalculations_value)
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




if choice == 1:

    # Считываем таблицу
    df = pd.read_excel(excel_file)

    # Сортируем по возрастанию значений в столбце "Количество переменных"
    df_sorted = df.sort_values(by='Количество переменных', ascending=True)

    # Перебираем строки отсортированной таблицы
    for index, row in df_sorted.iterrows():
        task_id = row['Task ID']

        # Проверяем, существует ли соответствующий JSON файл
        if os.path.join(json_list_folder, f'{task_id}.json'):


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
            G = sp.groebner(polynomials, sp.symbols(vars_list), order='lex')

           # Завершение мониторинга пикового использования памяти
            current,peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            memoryRequirements_value = peak/(1024 ** 2) # память в MB

            end_time = time.time()

            # Проверка на симметрию
            variables = sp.symbols(vars_list)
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


            intermediateCalculations_unit = "MB"


            memoryRequirements_unit = intermediateCalculations_unit

            computationTime_value = (end_time - start_time)/1000

            computationTime_unit = "s"

            intermediateCalculations_value = memory_used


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

            groebnerBasisReduction_description, groebnerBasisReduction_complexity = groebnerBasisReduction(len(G), max_degree)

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
                computationTime_complexity(computationTime_value),
                intermediateCalculations_complexity(intermediateCalculations_value)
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

