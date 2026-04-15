"""
Запуск алгоритма Грёбнера в отдельном процессе с ограничением по времени.

Результат передаётся через временный JSON-файл на диске, а не через
multiprocessing.Queue — это позволяет корректно обрабатывать задачи
с массивными базисами (коэффициенты порядка 10^50 и выше), которые
подвешивают Queue при попытке pickle-сериализации.
"""
import json
import multiprocessing
import os
import tempfile

from ginv.monom import Monom
from ginv.poly import Poly
from ginv.gb import GB


def _init_vars(variables: list, order=Monom.TOPdeglex) -> None:
    """Инициализирует глобальные переменные мономов в текущем процессе."""
    Monom.init(variables)
    Monom.variables = variables.copy()
    Monom.zero = Monom(0 for _ in Monom.variables)
    Monom.cmp  = order
    for i, var in enumerate(Monom.variables):
        p = Poly()
        p.append([Monom(0 if l != i else 1 for l in range(len(Monom.variables))), 1])
        globals()[var] = p


def _worker(equations: list[str], variables: list[str], result_path: str) -> None:
    """
    Дочерний процесс: вычисляет базис Грёбнера и записывает результат
    в JSON-файл по пути result_path.

    Запись идёт сначала во временный файл рядом, затем атомарно
    переименовывается — родитель видит файл только после полной записи.
    """
    _init_vars(variables)
    eqs = [eval(eq.replace("^", "**")) for eq in equations]
    G   = GB()
    G.algorithm2(eqs)

    result = {
        "timed_out":  False,
        "crit1":      G.crit1,
        "crit2":      G.crit2,
        "time":       G.time,
        "basis_size": len(G),
        "basis_strs": [str(p) for p in G],
    }

    # Атомарная запись: сначала во временный файл, затем rename
    tmp_path = result_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    os.replace(tmp_path, result_path)


def run_groebner(equations: list[str], variables: list[str], timeout: int) -> dict:
    """
    Запускает вычисление базиса Грёбнера в отдельном процессе.

    Возвращает словарь с полями:
      timed_out, crit1, crit2, time, basis_size, basis_strs
    """
    _init_vars(variables)  # нужна инициализация и в родительском процессе

    # Временный файл для передачи результата
    fd, result_path = tempfile.mkstemp(suffix=".json", prefix="gb_result_")
    os.close(fd)
    os.unlink(result_path)  # удаляем пустышку — worker создаст файл сам

    process = multiprocessing.Process(
        target=_worker,
        args=(equations, variables, result_path),
    )
    process.start()
    process.join(timeout)

    # --- Таймаут ---
    if process.is_alive():
        process.terminate()
        process.join()
        _cleanup(result_path)
        print(f"[Gröbner] Превышено время ожидания ({timeout} с) для задачи.")
        return {
            "timed_out":  True,
            "time":       timeout,
            "crit1":      -1,
            "crit2":      -1,
            "basis_size": -1,
            "basis_strs": [],
        }

    # --- Процесс завершился — читаем результат из файла ---
    if os.path.exists(result_path):
        try:
            with open(result_path, "r", encoding="utf-8") as f:
                result = json.load(f)
            return result
        except Exception as exc:
            print(f"[Gröbner] Ошибка чтения результата: {exc}")
        finally:
            _cleanup(result_path)

    # Процесс завершился, но файл не создан (аварийное завершение внутри worker)
    print("[Gröbner] Процесс завершился без результата.")
    return {
        "timed_out":  False,
        "time":       0,
        "crit1":      -1,
        "crit2":      -1,
        "basis_size": -1,
        "basis_strs": [],
    }


def _cleanup(path: str) -> None:
    """Удаляет временный файл результата и его .tmp-версию, если они есть."""
    for p in (path, path + ".tmp"):
        try:
            if os.path.exists(p):
                os.unlink(p)
        except OSError:
            pass