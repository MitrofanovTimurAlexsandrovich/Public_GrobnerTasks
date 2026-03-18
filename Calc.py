"""
Вспомогательные вычислительные функции:
  - анализ полиномов (степени, коэффициенты, симметрия)
  - классификация сложности
  - работа с датами задач
"""
import itertools
import json
import os
from datetime import datetime

import sympy as sp
from sympy import Poly


# ---------------------------------------------------------------------------
# Степени и коэффициенты
# ---------------------------------------------------------------------------

def get_max_degree(polynomials: list) -> int:
    """Максимальная суммарная степень среди всех полиномов."""
    degrees = []
    for poly in polynomials:
        try:
            degrees.append(Poly(poly).total_degree())
        except Exception:
            if poly.is_constant():
                degrees.append(0)
    return max(degrees) if degrees else 0


def get_min_max_degrees(polynomials: list) -> tuple[dict, dict]:
    """
    Возвращает (max_degrees, min_degrees) — словари {переменная: степень}
    по всем полиномам.
    """
    min_deg: dict = {}
    max_deg: dict = {}
    for poly in polynomials:
        for exponents, _ in poly.as_poly().terms():
            for i, exp in enumerate(exponents):
                var = f"x{i + 1}"
                min_deg[var] = min(min_deg.get(var, float("inf")), exp)
                max_deg[var] = max(max_deg.get(var, 0), exp)
    return max_deg, min_deg


def coefficient_type(poly, reference_term) -> str:
    """
    Возвращает тип коэффициентов полинома: 'integer', 'fractional' или 'mixed'.
    """
    for monomial in poly.as_ordered_terms():
        coeff = monomial.coeff(reference_term)
        if coeff.is_integer:
            continue
        elif coeff.is_rational:
            return "fractional"
        else:
            return "mixed"
    return "integer"


# ---------------------------------------------------------------------------
# Симметрия
# ---------------------------------------------------------------------------

def is_symmetric_ideal(groebner_basis: list, variables: list) -> bool:
    """
    Проверяет симметричность базиса Грёбнера относительно перестановок переменных.
    """
    for poly in groebner_basis:
        for perm in itertools.permutations(variables):
            substituted = poly.subs({variables[i]: perm[i] for i in range(len(variables))})
            if not any(substituted.equals(p) for p in groebner_basis):
                return False
    return True


# ---------------------------------------------------------------------------
# Классификация сложности
# ---------------------------------------------------------------------------

def var_count_complexity(n: int) -> str:
    """Сложность системы по количеству переменных."""
    if n <= 4:
        return "small system"
    elif n <= 7:
        return "medium system"
    return "big system"


def polynomial_degree_data(max_degree: int) -> tuple[str, str]:
    """Возвращает (тип полинома, сложность) по максимальной степени."""
    table = {
        1: ("linear",    "small system"),
        2: ("quadratic", "small system"),
        3: ("cubic",     "medium system"),
    }
    return table.get(max_degree, ("higher", "big system"))


def computation_time_complexity(value) -> str:
    """Сложность по времени вычислений (секунды)."""
    if value == "Н/Д":
        return "Н/Д"
    if value < 1:
        return "small system"
    elif value <= 60:
        return "medium system"
    return "big system"


def intermediate_calc_complexity(value) -> str:
    """Сложность по объёму промежуточных вычислений (МБ)."""
    if value == "Н/Д":
        return "Н/Д"
    if value < 100:
        return "small system"
    elif value <= 1024:
        return "medium system"
    return "big system"


def groebner_basis_reduction(basis_size, max_degree) -> tuple[str, str]:
    """
    Возвращает (описание, сложность) редукции базиса Грёбнера.
    """
    if basis_size == "Н/Д" or max_degree == "Н/Д":
        return "Н/Д", "Н/Д"
    if basis_size <= 2 or max_degree <= 2:
        complexity    = "low"
        description   = f"Редукция требует малых вычислительных ресурсов, базис содержит {basis_size} полиномов"
    elif basis_size <= 5 or max_degree <= 3:
        complexity    = "medium"
        description   = f"Редукция требует умеренных вычислительных ресурсов, базис содержит {basis_size} полиномов"
    else:
        complexity    = "high"
        description   = f"Редукция требует больших вычислительных ресурсов, базис содержит {basis_size} полиномов"
    return description, complexity


def thematic_classification(max_degree, polynomials: list) -> dict:
    """
    Возвращает словарь тематической классификации системы.
    """
    if max_degree == "Н/Д":
        return {
            "mainCategory":  "Н/Д",
            "subCategories": "Н/Д",
            "tags":          [],
            "description":   "Н/Д",
        }
    if max_degree > 3:
        main_category = "mathematicalPhysics"
        sub_category  = "Н/Д"
    elif max_degree == 2:
        main_category = "economicModels"
        sub_category  = "econometrics"
    elif max_degree == 1:
        main_category = "controlTheory"
        sub_category  = "linearControl"
    else:
        main_category = "cryptography"
        sub_category  = "Н/Д"

    tags = []
    for poly in polynomials:
        if any(isinstance(t, sp.Mul) and len(t.args) > 1 for t in poly.as_ordered_terms()):
            if "nonlinear" not in tags:
                tags.append("nonlinear")
        if any(isinstance(t, sp.Pow) and t.exp > 1 for t in poly.as_ordered_terms()):
            if "higherOrder" not in tags:
                tags.append("higherOrder")

    return {
        "mainCategory":   main_category,
        "subCategories":  sub_category,
        "tags":           tags,
        "description":    "Н/Д",
    }


# ---------------------------------------------------------------------------
# Даты задач
# ---------------------------------------------------------------------------

def get_or_create_date(task_id: str, dates_file: str) -> str:
    """
    Возвращает дату создания задачи. Если её нет — создаёт и сохраняет.
    """
    data: dict = {}
    if os.path.exists(dates_file):
        try:
            with open(dates_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            pass

    if task_id in data:
        return data[task_id]

    created_at = datetime.utcnow().isoformat() + "Z"
    data[task_id] = created_at
    with open(dates_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    return created_at