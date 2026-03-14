"""
Формирование итоговой JSON-структуры и строки Excel для одной задачи.
"""
from datetime import datetime

from calc import (
    var_count_complexity,
    polynomial_degree_data,
    computation_time_complexity,
    intermediate_calc_complexity,
    groebner_basis_reduction,
    thematic_classification,
)

NA = "Н/Д"


def build_task_result(
    task_id:          str,
    variable_count:   int,
    max_degree:       int,
    basis_size:       int,
    computation_time,           # float | "Н/Д"
    intermediate_mem,           # float | "Н/Д"
    is_symmetric:     bool,
    coefficients_type: str,
    coeff_min,                  # numeric | "Н/Д"
    coeff_max,                  # numeric | "Н/Д"
    polynomials:      list,
    poly_meta:        dict,
    created_at:       str,
) -> dict:
    """
    Собирает полный словарь-результат для задачи.
    poly_meta — словарь из poly_exmpl.json для данного task_id (или {}).
    """
    degree_type, degree_complexity = polynomial_degree_data(max_degree)
    basis_desc, basis_complexity   = groebner_basis_reduction(basis_size, max_degree)
    thematic                       = thematic_classification(max_degree, polynomials)

    symmetry_description = NA if not is_symmetric else "Идеал симметричен"

    return {
        "taskId":      task_id,
        "name":        poly_meta.get("key", [NA])[0] if poly_meta else NA,
        "description": poly_meta.get("TITLE", NA)    if poly_meta else NA,

        "structuralComplexity": {
            "systemDimension": {
                "variableCount": variable_count,
                "complexity":    var_count_complexity(variable_count),
                "description":   NA,
            },
            "polynomialDegree": {
                "type":        degree_type,
                "maxDegree":   max_degree,
                "complexity":  degree_complexity,
                "description": NA,
            },
            "equationSystem": {
                "equationCount": basis_size,
                "description":   NA,
            },
            "coefficients": {
                "type":        coefficients_type,
                "rangeMin":    coeff_min,
                "rangeMax":    coeff_max,
                "description": NA,
            },
            "hasSymmetry": {
                "symmetric":    is_symmetric,
                "symmetryType": NA,
                "description":  symmetry_description,
            },
        },

        "computationalCharacteristics": {
            "computationTime": {
                "value":       computation_time,
                "unit":        "sec",
                "complexity":  computation_time_complexity(computation_time),
                "description": NA,
            },
            "intermediateCalculations": {
                "volume":      intermediate_mem,
                "unit":        "MB",
                "complexity":  intermediate_calc_complexity(intermediate_mem),
                "description": "Объем промежуточных вычислений при построении базиса",
            },
            "memoryRequirements": {
                "value":       intermediate_mem,
                "unit":        "MB",
                "description": "Пиковое использование памяти во время вычислений",
            },
            "groebnerBasisReduction": {
                "complexity":  basis_complexity,
                "description": basis_desc,
            },
        },

        "thematicClassification": thematic,

        "metadata": {
            "createdAt": created_at,
            "updatedAt": datetime.utcnow().isoformat() + "Z",
            "author":    poly_meta.get("Editors", NA) if poly_meta else NA,
            "version":   NA,
        },
    }


def build_excel_row(task_id: str, result: dict) -> list:
    """
    Формирует строку для записи в Excel из итогового словаря.
    Порядок столбцов соответствует EXCEL_COLUMNS в config.py.
    """
    sc   = result["structuralComplexity"]
    cc   = result["computationalCharacteristics"]
    return [
        task_id,
        sc["systemDimension"]["complexity"],
        sc["systemDimension"]["variableCount"],
        sc["polynomialDegree"]["complexity"],
        cc["memoryRequirements"]["value"],
        cc["computationTime"]["complexity"],
        cc["computationTime"]["value"],
        cc["intermediateCalculations"]["volume"],
    ]
