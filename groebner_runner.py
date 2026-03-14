"""
Запуск алгоритма Грёбнера в отдельном процессе с ограничением по времени.
"""
import multiprocessing

from ginv.monom import Monom
from ginv.poly import Poly
from ginv.gb import GB


def _init_vars(variables: list, order=Monom.TOPdeglex) -> None:
    """Инициализирует глобальные переменные мономов в текущем процессе."""
    Monom.init(variables)
    Monom.variables = variables.copy()
    Monom.zero = Monom(0 for _ in Monom.variables)
    Monom.cmp  = order
    import builtins
    for i, var in enumerate(Monom.variables):
        p = Poly()
        p.append([Monom(0 if l != i else 1 for l in range(len(Monom.variables))), 1])
        # делаем переменную доступной в глобальном пространстве вызывающего модуля
        globals()[var] = p


def _worker(equations: list[str], variables: list[str], timeout: int, result_queue) -> None:
    """
    Дочерний процесс: инициализирует переменные, запускает algorithm2,
    кладёт результат в очередь.
    """
    _init_vars(variables)
    eqs = [eval(eq.replace("^", "**")) for eq in equations]
    G   = GB()
    G.algorithm2(eqs)
    result_queue.put({
        "crit1":       G.crit1,
        "crit2":       G.crit2,
        "time":        G.time,
        "basis_size":  len(G),
        "basis_strs":  [str(p) for p in G],
    })


def run_groebner(equations: list[str], variables: list[str], timeout: int) -> dict:
    """
    Запускает вычисление базиса Грёбнера в отдельном процессе.

    Возвращает словарь с полями:
      crit1, crit2, time, basis_size, basis_strs — при успехе;
      timed_out=True — при превышении таймаута.
    """
    _init_vars(variables)  # инициализация в родительском процессе тоже нужна

    queue   = multiprocessing.Queue()
    process = multiprocessing.Process(target=_worker, args=(equations, variables, timeout, queue))
    process.start()
    process.join(timeout)

    if process.is_alive():
        process.terminate()
        process.join()
        print(f"[Gröbner] Превышено время ожидания ({timeout} с) для задачи.")
        return {"timed_out": True, "time": timeout, "crit1": -1, "crit2": -1, "basis_size": -1, "basis_strs": []}

    if not queue.empty():
        return queue.get()

    return {"timed_out": False, "time": 0, "crit1": -1, "crit2": -1, "basis_size": -1, "basis_strs": []}
