"""
Точка входа. Два режима работы:
  1 — полный расчёт базиса Грёбнера + сохранение результатов
  2 — только подсчёт переменных и запись базовых данных (без расчёта базиса)

Источники задач:
  input  — все JSON-файлы, сортировка по имени файла
  input2 — JSON-файлы в порядке, заданном input2/order.txt
"""
import gc
import json
import os

import sympy as sp
from memory_profiler import memory_usage

from Config import (
    INPUT_DIR, INPUT2_DIR, ORDER_FILE,
    OUTPUT_DIR, POLY_EXAMPLES_FILE,
    EXCEL_FILE, DATES_FILE, CREDENTIALS_FILE, GOOGLE_SHEET_URL, DEVICE_LABEL,
)
from Calc import (
    get_max_degree, get_min_max_degrees,
    coefficient_type, is_symmetric_ideal, get_or_create_date,
)
from excel_writer import upsert_row
from google_sheets import append_row as gs_append_row
from groebner_runner import run_groebner
from output_builder import build_task_result, build_excel_row

NA = "Н/Д"


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def load_poly_examples() -> dict:
    with open(POLY_EXAMPLES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_task(json_path: str) -> tuple[list[str], list[str]]:
    """Читает equations и variables из JSON-файла задачи."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("equations", []), data.get("variables", [])


def save_output_json(task_id: str, result: dict) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, f"{task_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=4, ensure_ascii=False)


def collect_tasks(source_dir: str, order_file: str | None = None) -> list[str]:
    """
    Возвращает упорядоченный список имён задач (без расширения .json).

    Если order_file задан — порядок берётся из него, файлы которых нет
    в папке — пропускаются с предупреждением.
    Если order_file не задан — все JSON из source_dir, сортировка по имени.
    """
    available = {
        os.path.splitext(f)[0]
        for f in os.listdir(source_dir)
        if f.endswith(".json")
    }

    if order_file is None:
        return sorted(available)

    # Читаем order.txt
    if not os.path.exists(order_file):
        print(f"[Внимание] Файл порядка не найден: {order_file}")
        print("           Задачи будут обработаны в алфавитном порядке.")
        return sorted(available)

    ordered: list[str] = []
    skipped: list[str] = []
    with open(order_file, "r", encoding="utf-8") as f:
        for raw_line in f:
            name = raw_line.strip()
            if not name or name.startswith("#"):   # пустые строки и комментарии
                continue
            if name in available:
                ordered.append(name)
            else:
                skipped.append(name)

    if skipped:
        print(f"[Внимание] Следующие задачи из order.txt не найдены в {source_dir}:")
        for s in skipped:
            print(f"           • {s}")

    # Задачи, которые есть в папке, но не упомянуты в order.txt — добавляем в конец
    mentioned = set(ordered)
    extras = sorted(available - mentioned)
    if extras:
        print(f"[Инфо] Задачи, не указанные в order.txt, добавлены в конец ({len(extras)} шт.):")
        for e in extras:
            print(f"       • {e}")
        ordered.extend(extras)

    return ordered


# ---------------------------------------------------------------------------
# Режим 2: только переменные
# ---------------------------------------------------------------------------

def process_variables_only(task_id: str, equations: list, variables: list,
                            poly_examples: dict) -> None:
    created_at = get_or_create_date(task_id, DATES_FILE)
    poly_meta  = poly_examples.get(task_id, {})

    result = build_task_result(
        task_id           = task_id,
        variable_count    = len(variables),
        max_degree        = NA,
        basis_size        = NA,
        computation_time  = NA,
        intermediate_mem  = NA,
        is_symmetric      = False,
        coefficients_type = NA,
        coeff_min         = NA,
        coeff_max         = NA,
        polynomials       = [],
        poly_meta         = poly_meta,
        created_at        = created_at,
    )

    save_output_json(task_id, result)
    upsert_row(EXCEL_FILE, build_excel_row(task_id, result))
    gs_append_row(CREDENTIALS_FILE, GOOGLE_SHEET_URL, build_excel_row(task_id, result))


# ---------------------------------------------------------------------------
# Режим 1: полный расчёт
# ---------------------------------------------------------------------------

def process_with_groebner(task_id: str, equations: list, variables: list,
                          poly_examples: dict, timeout: int) -> None:
    print(f"\n[{task_id}] Запуск алгоритма (таймаут {timeout} с)…")

    gb_result  = run_groebner(equations, variables, timeout)
    timed_out  = gb_result.get("timed_out", False)
    comp_time  = gb_result.get("time",       NA)
    basis_strs = gb_result.get("basis_strs", [])
    basis_size = gb_result.get("basis_size", NA)

    # --- Вывод базиса в консоль ---------------------------------------------
    if timed_out:
        print(f"[{task_id}] Таймаут — базис не вычислен.")
    else:
        print(f"[{task_id}] crit1={gb_result.get('crit1')} crit2={gb_result.get('crit2')} "
              f"time={comp_time:.4f}s  basis size={basis_size}")
        if basis_strs:
            print("Базис Грёбнера:")
            for poly_str in basis_strs:
                print(" ", poly_str)

    # --- Память (только если расчёт завершился) -----------------------------
    peak_memory = NA
    if not timed_out:
        try:
            mem_list = memory_usage(-1, interval=0.1, timeout=1)
            peak_memory = max(mem_list) if mem_list else NA
        except Exception:
            pass

    # --- Преобразование базиса в sympy-объекты ------------------------------
    polies: list = []
    if basis_strs:
        for s in basis_strs:
            try:
                polies.append(sp.sympify(s))
            except Exception:
                pass

    # --- Анализ полиномов (только если есть базис) --------------------------
    max_degree     = NA
    is_symmetric   = False
    coefficients_t = NA
    coeff_min      = NA
    coeff_max      = NA

    if polies:
        max_degree = get_max_degree(polies)
        sym_vars   = sp.symbols(variables)

        is_symmetric = is_symmetric_ideal(polies, list(sym_vars))

        coefficients_t = "integer"
        for poly in polies:
            ct = coefficient_type(poly, polies[0])
            if ct == "fractional":
                coefficients_t = "fractional"
                break
            elif ct == "mixed":
                coefficients_t = "mixed"
                break

        max_deg_dict, _ = get_min_max_degrees(polies)
        if max_deg_dict:
            coeff_max = max(max_deg_dict.values())
            coeff_min = min(max_deg_dict.values())

    # --- Метаданные ---------------------------------------------------------
    created_at = get_or_create_date(task_id, DATES_FILE)
    poly_meta  = poly_examples.get(task_id, {})

    result = build_task_result(
        task_id           = task_id,
        variable_count    = len(variables),
        max_degree        = max_degree,
        basis_size        = basis_size,
        computation_time  = comp_time,
        intermediate_mem  = peak_memory,
        is_symmetric      = is_symmetric,
        coefficients_type = coefficients_t,
        coeff_min         = coeff_min,
        coeff_max         = coeff_max,
        polynomials       = polies,
        poly_meta         = poly_meta,
        created_at        = created_at,
    )
    result["computationalCharacteristics"]["computationTime"]["description"] = (
        f"Среднее время вычисления базиса Грёбнера на {DEVICE_LABEL}"
    )

    save_output_json(task_id, result)
    excel_row = build_excel_row(task_id, result)
    upsert_row(EXCEL_FILE, excel_row)
    gs_append_row(CREDENTIALS_FILE, GOOGLE_SHEET_URL, excel_row)

    gc.collect()


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------

def main() -> None:
    # --- Выбор источника задач ----------------------------------------------
    print("Источник задач:")
    print("  1 — input   (все файлы, алфавитный порядок)")
    print("  2 — input2  (порядок из input2/order.txt)")
    src_choice = input("Источник: ").strip()

    if src_choice == "2":
        source_dir = INPUT2_DIR
        order_file = ORDER_FILE
        print(f"Источник: input2  (order.txt: {ORDER_FILE})")
    else:
        source_dir = INPUT_DIR
        order_file = None
        print("Источник: input")

    # --- Выбор режима -------------------------------------------------------
    print("\nРежим работы:")
    print("  1 — Полный расчёт базиса Грёбнера")
    print("  2 — Только подсчёт переменных")
    mode = int(input("Режим: ").strip())

    timeout = None
    if mode == 1:
        timeout = int(input("Предельное время расчёта базиса Грёбнера (секунд): ").strip())

    # --- Сбор и обработка задач ---------------------------------------------
    poly_examples = load_poly_examples()
    task_ids      = collect_tasks(source_dir, order_file)

    if not task_ids:
        print(f"Не найдено ни одного JSON-файла в {source_dir}")
        return

    print(f"\nНайдено задач: {len(task_ids)}")

    for task_id in task_ids:
        json_path            = os.path.join(source_dir, f"{task_id}.json")
        equations, variables = load_task(json_path)

        print(f"\n{'─' * 50}\nЗадача: {task_id}  |  переменных: {len(variables)}")

        if mode == 1:
            process_with_groebner(task_id, equations, variables, poly_examples, timeout)
        else:
            process_variables_only(task_id, equations, variables, poly_examples)

    print("\nВсе задачи обработаны.")


if __name__ == "__main__":
    main()