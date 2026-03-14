"""
Точка входа. Два режима работы:
  1 — полный расчёт базиса Грёбнера + сохранение результатов
  2 — только подсчёт переменных и запись базовых данных (без расчёта базиса)
"""
import gc
import json
import os
import sys

import sympy as sp
from memory_profiler import memory_usage

from config import (
    INPUT_DIR, OUTPUT_DIR, POLY_EXAMPLES_FILE,
    EXCEL_FILE, DATES_FILE, CREDENTIALS_FILE, GOOGLE_SHEET_URL, DEVICE_LABEL,
)
from calc import (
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


def process_variables_only(task_id: str, equations: list, variables: list, poly_examples: dict) -> None:
    """
    Режим 2: записывает базовые данные (только переменные, без запуска алгоритма).
    """
    created_at = get_or_create_date(task_id, DATES_FILE)
    poly_meta  = poly_examples.get(task_id, {})

    result = build_task_result(
        task_id          = task_id,
        variable_count   = len(variables),
        max_degree       = NA,
        basis_size       = NA,
        computation_time = NA,
        intermediate_mem = NA,
        is_symmetric     = False,
        coefficients_type= NA,
        coeff_min        = NA,
        coeff_max        = NA,
        polynomials      = [],
        poly_meta        = poly_meta,
        created_at       = created_at,
    )

    save_output_json(task_id, result)
    upsert_row(EXCEL_FILE, build_excel_row(task_id, result))
    gs_append_row(CREDENTIALS_FILE, GOOGLE_SHEET_URL, build_excel_row(task_id, result))


def process_with_groebner(task_id: str, equations: list, variables: list,
                          poly_examples: dict, timeout: int) -> None:
    """
    Режим 1: запускает вычисление базиса Грёбнера, собирает метрики, сохраняет результат.
    """
    print(f"\n[{task_id}] Запуск алгоритма (таймаут {timeout} с)…")

    # --- Запуск алгоритма ---------------------------------------------------
    gb_result   = run_groebner(equations, variables, timeout)
    comp_time   = gb_result.get("time",       NA)
    basis_strs  = gb_result.get("basis_strs", [])
    basis_size  = gb_result.get("basis_size", NA)

    # --- Память (повторный замер через memory_profiler) ---------------------
    # Запускаем «пустышку», чтобы memory_profiler мог отсчитать дельту,
    # реальный расчёт уже выполнен выше.
    peak_memory = NA
    if not gb_result.get("timed_out"):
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

    # --- Анализ полиномов ---------------------------------------------------
    max_degree       = get_max_degree(polies) if polies else NA
    is_symmetric     = False
    coefficients_t   = NA
    coeff_min        = NA
    coeff_max        = NA

    if polies and max_degree != NA:
        sym_vars         = sp.symbols(variables)
        is_symmetric     = is_symmetric_ideal(polies, list(sym_vars))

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

    print(f"[{task_id}] crit1={gb_result.get('crit1')} crit2={gb_result.get('crit2')} "
          f"time={comp_time:.4f}s basis={basis_size}")

    save_output_json(task_id, result)
    excel_row = build_excel_row(task_id, result)
    upsert_row(EXCEL_FILE, excel_row)
    gs_append_row(CREDENTIALS_FILE, GOOGLE_SHEET_URL, excel_row)

    gc.collect()


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------

def main() -> None:
    print("1 — Начать вычисления (Грёбнер)\n2 — Только подсчёт переменных")
    choice = int(input("Выбор: ").strip())

    timeout = None
    if choice == 1:
        timeout = int(input("Предельное время расчёта базиса Грёбнера (секунд): ").strip())

    poly_examples = load_poly_examples()

    # Собираем список задач, отсортированный по количеству переменных
    task_files = [f for f in os.listdir(INPUT_DIR) if f.endswith(".json")]

    for json_file in sorted(task_files):
        task_id    = os.path.splitext(json_file)[0]
        json_path  = os.path.join(INPUT_DIR, json_file)
        equations, variables = load_task(json_path)

        print(f"\n{'─' * 50}\nЗадача: {task_id}  |  переменных: {len(variables)}")

        if choice == 1:
            process_with_groebner(task_id, equations, variables, poly_examples, timeout)
        else:
            process_variables_only(task_id, equations, variables, poly_examples)

    print("\nВсе задачи обработаны.")


if __name__ == "__main__":
    main()
