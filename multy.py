import multiprocessing
from ginv.monom import *
from ginv.poly import *
from ginv.gb import *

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

def run_with_timeout(func, eqs, variables, timeout, G):
    print("Начало работы run_with_timeout")

    init(variables)
    pool = multiprocessing.Pool(1)
    result = pool.apply_async(func, args=(eqs, variables, timeout))

    try:
        result_data = result.get(timeout=timeout)
    except multiprocessing.TimeoutError:
        pool.terminate()
        raise TimeoutError("Превышено время выполнения")

    pool.close()
    pool.join()

    # Восстанавливаем объект G из данных (если нужно)
    G.crit1 = result_data["crit1"]
    G.crit2 = result_data["crit2"]
    G.time = result_data["time"]

    print(G)
    print(result_data["polynomials"])
    print("Завершение работы run_with_timeout")
    return G, result_data["polynomials"]
