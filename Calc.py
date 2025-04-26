import itertools
import os
import json
from datetime import datetime
from sympy import Poly, sympify
from collections import defaultdict
from sympy.core.numbers import Number

# Функция для нахождения максимальной степени
def get_max_degree(polies):
    degrees = []

    for poly in polies:
        # Преобразуем выражение в полином (если возможно)
        try:
            poly_obj = Poly(poly)
            degrees.append(poly_obj.total_degree())
        except:
            # Если преобразование в полином не удалось, проверяем, является ли выражение константой
            if poly.is_constant():
                degrees.append(0)
            # Если это не константа и не полином - пропускаем

    if not degrees:  # Если не найдено ни одного подходящего полинома
        return 0, 0

    return max(degrees)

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

def VarCountDiff(number_of_vars):
    if number_of_vars <= 4:
        return "small system"
    elif 5 <= number_of_vars <= 7:
        return "medium system"
    elif 8 <= number_of_vars:
        return "big system"


def polynomialDegreeData(max_degree):
    # Определение типа полинома на основе максимальной степени
    if max_degree == 1:
        polynomialDegree_type = 'linear'
        polynomialDegree_complexity = 'small system'
    elif max_degree == 2:
        polynomialDegree_type = 'quadratic'
        polynomialDegree_complexity = 'small system'
    elif max_degree == 3:
        polynomialDegree_type = 'cubic'
        polynomialDegree_complexity = 'medium system'
    else:
        polynomialDegree_type = 'higher'  # Для полиномов с высшей степенью, чем 3
        polynomialDegree_complexity = 'big system'

    return polynomialDegree_type, polynomialDegree_complexity

def computationTime_complexity(computationTime_value):
    if computationTime_value == "Н/Д":
        return "Н/Д"
    if computationTime_value < 1:
        return 'small system'
    elif 1 <= computationTime_value <= 60:
        return 'medium system'
    else:
        return 'big system'

def intermediateCalculations_complexity(intermediateCalculations_value):

    if intermediateCalculations_value == "Н/Д":
        return "Н/Д"
    if intermediateCalculations_value < 100:
        return 'small system'
    elif 100 <= intermediateCalculations_value <= 1024:
        return 'medium system'
    else:
        return 'big system'

def groebnerBasisReduction(len_g, max_degree):
    # Оценка сложности ?
    if len_g <= 2 or max_degree <= 2:
        groebnerBasisReduction_complexity = 'low'
        groebnerBasisReduction_description = 'Редукция требует малых вычислительных ресурсов, базис содержит ' + str(len_g) + ' полиномов'
    elif len_g <= 5 or max_degree <= 3:
        groebnerBasisReduction_complexity = 'medium'
        groebnerBasisReduction_description = 'Редукция требует умеренных вычислительных ресурсов, базис содержит ' + str(len_g) + ' полиномов'
    else:
        groebnerBasisReduction_complexity = 'high'
        groebnerBasisReduction_description = 'Редукция требует больших вычислительных ресурсов, базис содержит ' + str(len_g) + ' полиномов'

    return groebnerBasisReduction_description, groebnerBasisReduction_complexity

