"""
Главное окно приложения GINV (PyQt6).

Реализует дизайн из GINV.ui:
  - Ввод базиса вручную или загрузка JSON/TXT файла
  - Выбор режима: «Вычисления» (полный расчёт) или «Анализ» (только переменные)
  - Ввод максимального времени вычислений (QTimeEdit → секунды)
  - ScrollArea с QTextEdit для отображения результата (вместо терминала)
  - Кнопки «Скачать в формате JSON» и «Скачать в формате Excel»
"""

import gc
import json
import os
import threading
from datetime import datetime
from PyQt6 import QtWidgets
import sympy as sp
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTime
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTextBrowser, QPushButton, QComboBox,
    QTimeEdit, QScrollArea, QFrame, QTextEdit,
    QFileDialog, QMessageBox, QStatusBar, QMenuBar,
    QSizePolicy,
)

from Config import (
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
# Фоновый поток для вычислений (чтобы UI не замирал)
# ---------------------------------------------------------------------------

class GroebnerWorker(QThread):
    """Запускает расчёт базиса Грёбнера в отдельном потоке."""

    # Сигналы → принимает главный поток
    log_signal    = pyqtSignal(str)          # строка лога
    done_signal   = pyqtSignal(dict, str)    # (result_dict, task_id)
    error_signal  = pyqtSignal(str)

    def __init__(self, task_id: str, equations: list, variables: list,
                 mode: int, timeout: int, poly_examples: dict):
        super().__init__()
        self.task_id      = task_id
        self.equations    = equations
        self.variables    = variables
        self.mode         = mode          # 1 — полный расчёт, 2 — только переменные
        self.timeout      = timeout
        self.poly_examples = poly_examples

    # --- helpers ------------------------------------------------------------

    def _emit(self, text: str) -> None:
        self.log_signal.emit(text)

    # --- mode 2 -------------------------------------------------------------

    def _run_variables_only(self) -> dict:
        created_at = get_or_create_date(self.task_id, DATES_FILE)
        poly_meta  = self.poly_examples.get(self.task_id, {})
        return build_task_result(
            task_id           = self.task_id,
            variable_count    = len(self.variables),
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

    # --- mode 1 -------------------------------------------------------------

    def _run_groebner(self) -> dict:
        self._emit(f"[{self.task_id}] Запуск алгоритма (таймаут {self.timeout} с)…")

        gb_result  = run_groebner(self.equations, self.variables, self.timeout)
        timed_out  = gb_result.get("timed_out", False)
        comp_time  = gb_result.get("time",       NA)
        basis_strs = gb_result.get("basis_strs", [])
        basis_size = gb_result.get("basis_size", NA)

        if timed_out:
            self._emit(f"[{self.task_id}] Таймаут — базис не вычислен.")
        else:
            self._emit(
                f"[{self.task_id}] crit1={gb_result.get('crit1')}  "
                f"crit2={gb_result.get('crit2')}  "
                f"time={comp_time:.4f}s  basis size={basis_size}"
            )
            if basis_strs:
                self._emit("Базис Грёбнера:")
                for poly_str in basis_strs:
                    self._emit(f"  {poly_str}")

        # Память
        peak_memory = NA
        if not timed_out:
            try:
                from memory_profiler import memory_usage
                mem_list = memory_usage(-1, interval=0.1, timeout=1)
                peak_memory = max(mem_list) if mem_list else NA
            except Exception:
                pass

        # sympy-объекты
        polies: list = []
        for s in basis_strs:
            try:
                polies.append(sp.sympify(s))
            except Exception:
                pass

        # Анализ
        max_degree     = NA
        is_symmetric   = False
        coefficients_t = NA
        coeff_min      = NA
        coeff_max      = NA

        if polies:
            max_degree = get_max_degree(polies)
            sym_vars   = sp.symbols(self.variables)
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

        created_at = get_or_create_date(self.task_id, DATES_FILE)
        poly_meta  = self.poly_examples.get(self.task_id, {})

        result = build_task_result(
            task_id           = self.task_id,
            variable_count    = len(self.variables),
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
        gc.collect()
        return result

    # --- main ---------------------------------------------------------------

    def run(self) -> None:
        try:
            if self.mode == 2:
                result = self._run_variables_only()
            else:
                result = self._run_groebner()
            self.done_signal.emit(result, self.task_id)
        except Exception as exc:
            self.error_signal.emit(str(exc))


# ---------------------------------------------------------------------------
# Главное окно
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    """
    Главное окно GINV.

    Структура (повторяет GINV.ui):
      ┌──────────────────────────────────────────────────────┐
      │  Метка-подсказка                                     │
      │  [TextBrowser / ввод уравнений]  [Загрузить файл]    │
      │  Режим: [ComboBox]  Таймаут: [TimeEdit]              │
      │  Метка «Ответ GINV»                                  │
      │  ┌── ScrollArea ──────────────────────────────────┐  │
      │  │  QTextEdit (результат / лог)                   │  │
      │  └────────────────────────────────────────────────┘  │
      │  [Скачать JSON]  [Скачать Excel]                     │
      └──────────────────────────────────────────────────────┘
    """

    def __init__(self):
        super().__init__()
        self._result: dict | None = None      # последний вычисленный результат
        self._task_id: str        = "task"    # id текущей задачи
        self._worker: GroebnerWorker | None = None

        self._load_poly_examples()
        self._init_ui()

    # -----------------------------------------------------------------------
    # Загрузка poly_examples
    # -----------------------------------------------------------------------

    def _load_poly_examples(self) -> None:
        try:
            with open(POLY_EXAMPLES_FILE, "r", encoding="utf-8") as f:
                self._poly_examples = json.load(f)
        except Exception:
            self._poly_examples = {}

    # -----------------------------------------------------------------------
    # Построение интерфейса
    # -----------------------------------------------------------------------

    def _init_ui(self) -> None:
        self.setWindowTitle("GINV — Вычислитель базиса Грёбнера")
        self.resize(898, 594)

        # ---------- Central widget ----------
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        # --- 1. Подсказка ---
        hint_label = QLabel("Введите базис или загрузите файл для начала вычисления")
        hint_label.setFont(QFont("MS Shell Dlg 2", 9))
        root_layout.addWidget(hint_label)

        # --- 2. TextBrowser + кнопка загрузки ---
        input_row = QHBoxLayout()

        self.text_input = QTextBrowser()
        self.text_input.setReadOnly(False)           # разрешаем ввод
        self.text_input.setPlaceholderText("Введите уравнения (каждое с новой строки) или загрузите JSON/TXT файл")
        self.text_input.setMinimumHeight(80)
        input_row.addWidget(self.text_input, stretch=3)

        file_col = QVBoxLayout()
        self.btn_load = QPushButton("Загрузить файл")
        self.btn_load.setMinimumWidth(200)
        self.btn_load.clicked.connect(self._on_load_file)
        file_col.addWidget(self.btn_load)

        file_hint = QLabel("Только файлы формата JSON и TXT")
        file_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        file_hint.setStyleSheet("color: gray; font-size: 8pt;")
        file_col.addWidget(file_hint)
        file_col.addStretch()

        input_row.addLayout(file_col)
        root_layout.addLayout(input_row)

        # --- 3. Режим + таймаут ---
        settings_row = QHBoxLayout()

        lbl_mode = QLabel("Режим работы")
        settings_row.addWidget(lbl_mode)

        self.combo_mode = QComboBox()
        self.combo_mode.setMinimumWidth(200)
        self.combo_mode.addItem("Вычисления")   # index 0 → mode 1
        self.combo_mode.addItem("Анализ")        # index 1 → mode 2
        self.combo_mode.currentIndexChanged.connect(self._on_mode_changed)
        settings_row.addWidget(self.combo_mode)

        settings_row.addStretch()

        self.lbl_timeout = QLabel("Максимальное возможное время вычислений")
        settings_row.addWidget(self.lbl_timeout)

        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm:ss")
        self.time_edit.setTime(QTime(0, 5, 0))   # по умолчанию 5 минут
        self.time_edit.setMinimumWidth(200)
        settings_row.addWidget(self.time_edit)

        root_layout.addLayout(settings_row)

        # --- 4. Кнопка запуска ---
        run_row = QHBoxLayout()
        self.btn_run = QPushButton("▶  Запустить вычисление")
        self.btn_run.setMinimumHeight(36)
        self.btn_run.setStyleSheet(
            "QPushButton { background-color: #3c7dd9; color: white; "
            "border-radius: 4px; font-size: 10pt; }"
            "QPushButton:hover { background-color: #2f6bc4; }"
            "QPushButton:disabled { background-color: #a0a0a0; }"
        )
        self.btn_run.clicked.connect(self._on_run)
        run_row.addWidget(self.btn_run)

        self.btn_stop = QPushButton("⏹  Остановить")
        self.btn_stop.setMinimumHeight(36)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet(
            "QPushButton { background-color: #d94040; color: white; "
            "border-radius: 4px; font-size: 10pt; }"
            "QPushButton:hover { background-color: #b83333; }"
            "QPushButton:disabled { background-color: #a0a0a0; }"
        )
        self.btn_stop.clicked.connect(self._on_stop)
        run_row.addWidget(self.btn_stop)
        run_row.addStretch()

        root_layout.addLayout(run_row)

        # --- 5. Метка «Ответ GINV» ---
        answer_label = QLabel("Ответ GINV")
        answer_label.setFont(QFont("MS Shell Dlg 2", 9, QFont.Weight.Bold))
        root_layout.addWidget(answer_label)

        # --- 6. ScrollArea с QTextEdit для результата ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(190)

        scroll_contents = QWidget()
        scroll_layout   = QVBoxLayout(scroll_contents)
        scroll_layout.setContentsMargins(4, 4, 4, 4)

        self.result_frame = QFrame()
        self.result_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.result_frame.setFrameShadow(QFrame.Shadow.Raised)
        frame_layout = QVBoxLayout(self.result_frame)
        frame_layout.setContentsMargins(4, 4, 4, 4)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setFont(QFont("Courier New", 9))
        self.result_text.setPlaceholderText("Здесь появится результат вычисления…")
        frame_layout.addWidget(self.result_text)

        scroll_layout.addWidget(self.result_frame)
        scroll.setWidget(scroll_contents)
        root_layout.addWidget(scroll, stretch=1)

        # --- 7. Кнопки скачивания ---
        download_row = QHBoxLayout()

        self.btn_json = QPushButton("Скачать в формате JSON")
        self.btn_json.setEnabled(False)
        self.btn_json.clicked.connect(self._on_save_json)
        download_row.addWidget(self.btn_json)

        self.btn_excel = QPushButton("Скачать в формате Excel")
        self.btn_excel.setEnabled(False)
        self.btn_excel.clicked.connect(self._on_save_excel)
        download_row.addWidget(self.btn_excel)

        download_row.addStretch()
        root_layout.addLayout(download_row)

        # ---------- MenuBar & StatusBar (из .ui) ----------
        self.setMenuBar(QMenuBar(self))
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("Готов к работе")

    # -----------------------------------------------------------------------
    # Слоты
    # -----------------------------------------------------------------------

    def _on_mode_changed(self, index: int) -> None:
        """Скрываем/показываем таймаут в зависимости от режима."""
        is_calc = (index == 0)
        self.lbl_timeout.setVisible(is_calc)
        self.time_edit.setVisible(is_calc)

    def _on_load_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть файл задачи", "",
            "JSON / TXT files (*.json *.txt)"
        )
        if not path:
            return

        try:
            if path.endswith(".json"):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                equations = data.get("equations", [])
                variables = data.get("variables", [])
                self.text_input.setPlainText(
                    "# equations:\n" + "\n".join(equations) +
                    "\n\n# variables:\n" + ", ".join(variables)
                )
                self._task_id = os.path.splitext(os.path.basename(path))[0]
            else:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.text_input.setPlainText(content)
                self._task_id = os.path.splitext(os.path.basename(path))[0]

            self.statusBar().showMessage(f"Файл загружен: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", f"Не удалось прочитать файл:\n{exc}")

    def _parse_input(self) -> tuple[list[str], list[str]]:
        """
        Разбирает содержимое text_input.
        Поддерживает формат JSON-like комментариев (# equations: / # variables:)
        или просто список уравнений построчно.
        """
        text = self.text_input.toPlainText().strip()
        if not text:
            return [], []

        equations: list[str] = []
        variables: list[str] = []

        # Попытка разобрать как JSON напрямую
        try:
            data = json.loads(text)
            return data.get("equations", []), data.get("variables", [])
        except json.JSONDecodeError:
            pass

        # Текстовый формат с секциями
        section = "equations"
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("# equations"):
                section = "equations"
            elif line.startswith("# variables"):
                section = "variables"
            elif line.startswith("#"):
                continue
            elif section == "equations":
                equations.append(line)
            elif section == "variables":
                variables.extend(v.strip() for v in line.split(",") if v.strip())

        return equations, variables

    def _on_run(self) -> None:
        equations, variables = self._parse_input()

        if not equations:
            QMessageBox.warning(self, "Нет данных",
                                "Введите уравнения или загрузите файл.")
            return

        mode    = 1 if self.combo_mode.currentIndex() == 0 else 2
        t       = self.time_edit.time()
        timeout = t.hour() * 3600 + t.minute() * 60 + t.second()
        if timeout == 0:
            timeout = 300  # fallback 5 минут

        self.result_text.clear()
        self._result = None
        self.btn_json.setEnabled(False)
        self.btn_excel.setEnabled(False)
        self.btn_run.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.statusBar().showMessage("Вычисление запущено…")

        self._worker = GroebnerWorker(
            task_id      = self._task_id,
            equations    = equations,
            variables    = variables,
            mode         = mode,
            timeout      = timeout,
            poly_examples = self._poly_examples,
        )
        self._worker.log_signal.connect(self._on_log)
        self._worker.done_signal.connect(self._on_done)
        self._worker.error_signal.connect(self._on_error)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_stop(self) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.terminate()
            self._append_log("⏹ Вычисление остановлено пользователем.")
            self.statusBar().showMessage("Остановлено")

    def _on_log(self, text: str) -> None:
        self._append_log(text)

    def _on_done(self, result: dict, task_id: str) -> None:
        self._result  = result
        self._task_id = task_id

        # Сохраняем в output/ и Excel/Google Sheets
        try:
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            path = os.path.join(OUTPUT_DIR, f"{task_id}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=4, ensure_ascii=False)

            excel_row = build_excel_row(task_id, result)
            upsert_row(EXCEL_FILE, excel_row)
            gs_append_row(CREDENTIALS_FILE, GOOGLE_SHEET_URL, excel_row)
        except Exception as exc:
            self._append_log(f"[Предупреждение] Ошибка при сохранении: {exc}")

        # Показываем результат в окне
        self._append_log("\n─── Результат ───")
        self._append_log(json.dumps(result, indent=2, ensure_ascii=False))

        self.btn_json.setEnabled(True)
        self.btn_excel.setEnabled(True)
        self.statusBar().showMessage("Вычисление завершено ✓")

    def _on_error(self, msg: str) -> None:
        self._append_log(f"[Ошибка] {msg}")
        QMessageBox.critical(self, "Ошибка вычисления", msg)
        self.statusBar().showMessage("Ошибка")

    def _on_worker_finished(self) -> None:
        self.btn_run.setEnabled(True)
        self.btn_stop.setEnabled(False)

    # -----------------------------------------------------------------------
    # Сохранение
    # -----------------------------------------------------------------------

    def _on_save_json(self) -> None:
        if not self._result:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить JSON", f"{self._task_id}.json",
            "JSON files (*.json)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._result, f, indent=4, ensure_ascii=False)
            self.statusBar().showMessage(f"JSON сохранён: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def _on_save_excel(self) -> None:
        if not self._result:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить Excel", f"{self._task_id}.xlsx",
            "Excel files (*.xlsx)"
        )
        if not path:
            return
        try:
            import pandas as pd
            from Config import EXCEL_COLUMNS
            row = build_excel_row(self._task_id, self._result)
            df  = pd.DataFrame([row], columns=EXCEL_COLUMNS)
            df.to_excel(path, index=False)
            self.statusBar().showMessage(f"Excel сохранён: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    # -----------------------------------------------------------------------
    # Вспомогательные
    # -----------------------------------------------------------------------

    def _append_log(self, text: str) -> None:
        self.result_text.append(text)
        # Автоскролл вниз
        sb = self.result_text.verticalScrollBar()
        sb.setValue(sb.maximum())
