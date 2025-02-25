import multiprocessing

def run_with_timeout(func, args, timeout):
    # Создаем процесс для выполнения функции
    process = multiprocessing.Process(target=func, args=args)  # Исправлено: Process с заглавной буквы
    process.start()

    # Ожидаем выполнения процесса в течение timeout секунд
    process.join(timeout)

    if process.is_alive():
        print("Превышено время выполнения! Завершаем процесс.")
        process.terminate()  # Завершаем процесс
        process.join()  # Ожидаем завершения процесса
    else:
        print("Функция выполнена успешно")