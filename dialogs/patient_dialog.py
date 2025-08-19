# -*- coding: utf-8 -*-
"""
PatientDialog class with dynamic column header visibility.
"""

import sqlite3
import os
from PyQt5.QtWidgets import (
    QDialog, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout, QMessageBox, QTableWidget, QAbstractItemView
)
# from PyQt5.QtWidgets import QComboBox
from PyQt5.QtCore import QDate, QDateTime, Qt, QTimer, QThreadPool, QUrl
from PyQt5.QtGui import QIcon, QFont, QDesktopServices
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication

# -- CUSTOM ---------------------
from database.data_loader import get_column_names_and_data
from database.db import get_connection
from dialogs.new_measurement_dialog import NewMeasurementDialog
from dialogs.new_patient_dialog import NewPatientDialog
from helpers.prueba_helpers import get_folder_path
from reports.generate_report import ReportGenerator
from utilities.path_utils import resource_path
from utilities.path_utils import base_path
from utilities.preferences import Preferences
from utilities.workers import Worker


class PatientDialog(QDialog):
    def __init__(self, parent=None, prefs=None):
        super().__init__(parent)
        self.prefs = prefs

        ui_path = os.path.join(base_path("uis", "PatientDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'icn_patient.png')))

        self.tableWidgetPatients.setColumnCount(6)
        self.tableWidgetPatients.setHorizontalHeaderLabels([
            "Nombre", "Cédula", "Paciente ID", "Fecha de nacimiento", "Creado", "Actualizado"
        ])

        self.tableWidgetSeries.setColumnCount(9)
        self.tableWidgetSeries.setHorizontalHeaderLabels([
            "Paciente ID", "Prueba contador ID", "Paciente prueba numero", "Fecha realizacion", "Tipo",
            "Simetria", "Hombro afectado", "Responsable tipo", "Responsable ID"
        ])

        self.pushButtonExit.clicked.connect(self.close)
        self.pushButtonSearch.clicked.connect(self.search_patients)
        self.pushButtonCreate.clicked.connect(self.open_new_patient_dialog)
        self.pushButtonNewSeries.clicked.connect(self.open_new_series_dialog)
        self.pushButtonClearPatient.clicked.connect(self.clear_patient_tables)
        self.pushButtonDeletePatient.clicked.connect(
            self.delete_selected_patient)
        self.tableWidgetPatients.cellClicked.connect(
            self.on_tableWidgetPatients_cellClicked)
        self.tableWidgetPatients.cellClicked.connect(
            self.on_patient_row_clicked)
        self.pushButtonGenerateReport.clicked.connect(
            self.generate_patient_report)
        self.pushButtonDeleteSeries.clicked.connect(
            self.delete_selected_series)
        self.pushButtonEditSeries.clicked.connect(self.edit_selected_series)

        self.pushButtonEditPatient.clicked.connect(self.edit_selected_patient)
        self.tableWidgetPatients.cellDoubleClicked.connect(
            self.edit_selected_patient_from_row)

        self.tableWidgetSeries.itemSelectionChanged.connect(
            self.update_series_selection_dependent_ui
        )

        # self.lineEditPatientName.setReadOnly(True)
        # self.lineEditCedula.setReadOnly(True)

        self.lineEditCedula.setReadOnly(False)
        self.lineEditPatientName.setReadOnly(False)
        self.lineEditFechaNacimiento.setEnabled(True)

        self.tableWidgetSeries.setSelectionBehavior(
            QAbstractItemView.SelectRows)
        self.tableWidgetSeries.setSelectionMode(
            QAbstractItemView.ExtendedSelection)

        self.tableWidgetSeries.cellDoubleClicked.connect(
            lambda row, col: self.edit_selected_series())

        self.tableWidgetPatients.setSelectionMode(
            QAbstractItemView.ExtendedSelection)
        self.tableWidgetPatients.setSelectionBehavior(
            QAbstractItemView.SelectRows)

        # Set columns widths in table
        self.tableWidgetPatients.setColumnWidth(0, 120)  # Nombre
        self.tableWidgetPatients.setColumnWidth(1, 120)  # Cedula
        self.tableWidgetPatients.setColumnWidth(2, 120)  # Patient ID
        self.tableWidgetPatients.setColumnWidth(3, 170)  # Fecha naci

        self.tableWidgetSeries.setColumnWidth(0, 120)  # Patient ID
        self.tableWidgetSeries.setColumnWidth(1, 170)  # Prueba contador ID
        self.tableWidgetSeries.setColumnWidth(2, 200)  # Paciente prueba numero
        self.tableWidgetSeries.setColumnWidth(3, 170)  # Fecha realizacion

        self.tableWidgetPatientsCheck.setRowCount(0)
        self.tableWidgetPatientsCheck.setColumnCount(1)
        self.tableWidgetPatientsCheck.setColumnWidth(0, 90)
        self.tableWidgetPatientsCheck.setHorizontalHeaderLabels(["✔"])

        self.tableWidgetSeriesCheck.setRowCount(0)
        self.tableWidgetSeriesCheck.setColumnCount(1)
        self.tableWidgetSeriesCheck.setColumnWidth(0, 90)
        self.tableWidgetSeriesCheck.setHorizontalHeaderLabels(["✔"])

        # font = QFont()
        # font.setPointSize(12)

        # self.tableWidgetPatients.verticalHeader().setFont(font)
        # self.tableWidgetPatientsCheck.verticalHeader().setFont(font)

        # self.tableWidgetSeries.verticalHeader().setFont(font)
        # self.tableWidgetSeriesCheck.verticalHeader().setFont(font)

        # header.setFont(font)
        # header = self.tableWidgetPatientsCheck.horizontalHeader()
        # header = self.tableWidgetSeriesCheck.horizontalHeader()

        # header.setFont(font)
        # self.tableWidgetSeries.horizontalHeader().setFont(font)
        # header.setFont(font)

        self.tableWidgetPatients.horizontalHeader().setVisible(False)
        self.tableWidgetPatientsCheck.horizontalHeader().setVisible(False)
        self.tableWidgetSeries.horizontalHeader().setVisible(False)
        self.tableWidgetSeriesCheck.horizontalHeader().setVisible(False)

        self.lineEditFechaNacimiento.setDate(QDate.currentDate())
        # self.lineEditFechaNacimiento.setEnabled(False)

        self.configure_table(self.tableWidgetPatients)
        self.configure_table(self.tableWidgetPatientsCheck,
                             is_check_column=True)
        self.configure_table(self.tableWidgetSeries)
        self.configure_table(self.tableWidgetSeriesCheck, is_check_column=True)

        # self._disable_scrollbars()
        QTimer.singleShot(100, self._disable_scrollbars)

        self.threadpool = QThreadPool()

        # self.sync_row_heights(self.tableWidgetPatients,
        #                       self.tableWidgetPatientsCheck)
        # self.sync_row_heights(self.tableWidgetSeries,
        #                       self.tableWidgetSeriesCheck)

    # def configure_table(self, table, is_check_column=False):
    #     table.setAlternatingRowColors(True)
    #     table.setShowGrid(True)
    #     table.setWordWrap(False)
    #     table.setSelectionBehavior(QAbstractItemView.SelectRows)
    #     table.setSelectionMode(QAbstractItemView.SingleSelection)
    #     table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    #     table.setFont(QFont("Segoe UI", 12))
    #     table.setContentsMargins(0, 0, 0, 0)
    #     table.verticalHeader().setVisible(False)
    #     table.verticalHeader().setDefaultSectionSize(30)
    #     table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    #     table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    #     if is_check_column:
    #         table.horizontalHeader().setVisible(False)
    #         table.setColumnCount(1)
    #         table.setColumnWidth(0, 40)
    #     else:
    #         table.horizontalHeader().setStretchLastSection(True)
    #         table.horizontalHeader().setDefaultAlignment(
    #             Qt.AlignLeft | Qt.AlignVCenter)

    # def generate_patient_summary(self, rows):
    #     # Collect selected series info into a list of dicts
    #     selected = []
    #     for r in rows:
    #         pac_id = self.tableWidgetSeries.item(r, 0).text().strip()
    #         pcid = self.tableWidgetSeries.item(r, 1).text().strip()
    #         pnum = self.tableWidgetSeries.item(r, 2).text(
    #         ).strip() if self.tableWidgetSeries.item(r, 2) else ""
    #         selected.append({
    #             "paciente_id": pac_id,
    #             "prueba_contador_id": pcid,
    #             "paciente_prueba_numero": pnum
    #         })

    #     if not selected:
    #         QMessageBox.warning(self, "Advertencia",
    #                             "No se pudieron leer las series seleccionadas.")
    #         return

    #     # Output path
    #     EXPORT_DIR = base_path('test_exports')
    #     os.makedirs(EXPORT_DIR, exist_ok=True)
    #     ts = QDateTime.currentDateTime().toString("yyyyMMdd_HHmmss")
    #     output_path = os.path.join(
    #         EXPORT_DIR, f"reporte_sumario_{len(selected)}series_{ts}.docx")

    #     # Progress UI
    #     self.progressBar.setValue(0)
    #     self.progressBar.setVisible(True)
    #     QApplication.processEvents()

    #     # Worker for background execution
    #     def task():
    #         return ReportGenerator.generate_summary(
    #             selected_series=selected,
    #             output_path=output_path,
    #             progress_callback=self.report_worker.signals.progress.emit
    #         )

    #     self.report_worker = Worker(task)
    #     self.report_worker.signals.result.connect(self.on_report_finished)
    #     self.report_worker.signals.error.connect(self.on_report_error)
    #     self.report_worker.signals.progress.connect(self.progressBar.setValue)
    #     self.threadpool.start(self.report_worker)

    def _disable_scrollbars(self):

        self.tableWidgetPatients.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.tableWidgetPatients.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)

        self.tableWidgetSeries.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.tableWidgetSeries.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)

        self.tableWidgetPatients.horizontalHeader().setVisible(False)
        self.tableWidgetPatientsCheck.horizontalHeader().setVisible(False)
        self.tableWidgetSeries.horizontalHeader().setVisible(False)
        self.tableWidgetSeriesCheck.horizontalHeader().setVisible(False)

    def _enable_scrollbars(self):
        self.tableWidgetPatients.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded)
        self.tableWidgetPatients.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded)

        self.tableWidgetSeries.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded)
        self.tableWidgetSeries.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded)

    def _to_like(self, text: str):
        """Build a SQLite LIKE pattern from user input.
        - '*' works as wildcard
        - If no '*' given, do a contains search: %text%
        - Empty/None -> None (ignored)"""
        if text is None:
            return None
        s = text.strip()
        if not s:
            return None
        if s == "*":
            return "%"              # match anything
        if "*" in s:
            return s.replace("*", "%")
        return f"%{s}%"

    def configure_table(self, table, is_check_column=False):
        table.setAlternatingRowColors(True)
        table.setShowGrid(True)
        table.setWordWrap(False)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setFont(QFont("Segoe UI", 12))
        table.setContentsMargins(0, 0, 0, 0)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(28)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        if is_check_column:
            # table.horizontalHeader().setVisible(False)
            table.setColumnCount(1)
            table.setColumnWidth(0, 90)
            table.setHorizontalHeaderLabels(["✔"])
            header = table.horizontalHeader()
            table.setContentsMargins(0, 0, 0, 0)

            font = QFont("Segoe UI", 12)
            font.setBold(False)
            header.setFont(font)
            header.setStyleSheet("QHeaderView::section { height:30px; }")
        else:
            table.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
            header = table.horizontalHeader()

        font = QFont("Segoe UI", 12)
        font.setBold(False)
        header.setFont(font)
        header.setStyleSheet("QHeaderView::section { height:30px; }")

    def clear_patient_tables(self):

        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetSeries.setRowCount(0)

        self.tableWidgetPatientsCheck.setRowCount(0)
        self.tableWidgetSeriesCheck.setRowCount(0)

        self.lineEditFechaNacimiento.setDate(QDate.currentDate())

        # Optionally clear other UI fields
        self.lineEditPatientID.clear()
        self.lineEditPatientName.clear()
        self.lineEditCedula.clear()
        self.lineEditPatientName.clear()

        self._disable_scrollbars()

    def delete_selected_patient(self):
        selected_rows = sorted(set(
            index.row() for index in self.tableWidgetPatients.selectedIndexes()), reverse=True)

        if not selected_rows:
            QMessageBox.warning(self, "Eliminar paciente",
                                "Selecciona uno o más pacientes para eliminar.")
            return

        confirm = QMessageBox.question(
            self,
            "¿Eliminar pacientes?",
            f"¿Estás seguro de que deseas eliminar {len(selected_rows)} pacientes y todas sus sesiones?",
            QMessageBox.Yes | QMessageBox.No
        )

        if confirm != QMessageBox.Yes:
            return

        # conn, _ = self.get_selected_connection()
        # conn.execute("PRAGMA foreign_keys = ON")
        from database.db import get_connection
        conn = get_connection()
        cursor = conn.cursor()

        for row in selected_rows:
            paciente_id = self.tableWidgetPatients.item(
                row, 2).text()  # assuming ID is in column 2
            cedula = self.tableWidgetPatients.item(
                row, 3).text()       # update index if needed
            fecha_nacimiento = self.tableWidgetPatients.item(
                row, 4).text()  # update index if needed

            cursor.execute(
                "DELETE FROM Pacientes WHERE paciente_id = ?", (paciente_id,))

            # Rename patient folder
            folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento}"
            folder_path = os.path.join("pacientes", folder_name)
            if os.path.exists(folder_path):
                try:
                    os.rename(folder_path, os.path.join(
                        "pacientes", f"_{folder_name}"))
                except Exception as e:
                    print(f"❌ Error renaming folder for {paciente_id}: {e}")

        conn.commit()
        conn.close()

        QMessageBox.information(
            self, "Pacientes eliminados", "✅ Eliminación completada.")

        # Tidy up and clear after patient delete
        self.lineEditPatientID.clear()
        self.clear_patient_tables()
        self.lineEditPatientName.clear()
        self.lineEditCedula.clear()
        self.lineEditFechaNacimiento.setSpecialValueText("00/00/0000")
        self.lineEditFechaNacimiento.setDate(
            self.lineEditFechaNacimiento.minimumDate())

    def delete_selected_series(self):
        selected_items = self.tableWidgetSeries.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Selecciona una o más sesiones",
                                "Por favor selecciona una o más sesiones para eliminar.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirmar eliminación",
            "¿Estás seguro de que deseas eliminar las protocolos seleccionadas? Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        selected_rows = list(set(item.row() for item in selected_items))
        prueba_ids = []
        folders_to_rename = []

        for row in selected_rows:
            prueba_id_item = self.tableWidgetSeries.item(row, 0)  # ID
            folder_item = self.tableWidgetSeries.item(
                row, 1)      # Folder name

            if prueba_id_item:
                prueba_ids.append(prueba_id_item.text())
            if folder_item:
                folders_to_rename.append(folder_item.text())

        from database.db import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.executemany(
            "DELETE FROM Pruebas WHERE prueba_contador_id = ?",
            [(pid,) for pid in prueba_ids]
        )
        conn.commit()
        conn.close()

        for folder in folders_to_rename:
            full_path = os.path.join(".", "pacientes", folder)
            try:
                if os.path.exists(full_path):
                    folder_name = os.path.basename(full_path)
                    prefixed_path = os.path.join(
                        os.path.dirname(full_path), f"_{folder_name}")
                    os.rename(full_path, prefixed_path)
            except Exception as e:
                print(f"❌ Error renaming folder {full_path}: {e}")

        paciente_id = self.lineEditPatientID.text()
        self.load_series(paciente_id)

        QMessageBox.information(
            self, "Eliminación completa", f"✅ {len(prueba_ids)} sesiones eliminadas.")

    def edit_selected_series(self):
        selected_row = self.tableWidgetSeries.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selecciona una prueba",
                                "Selecciona una prueba para editar.")
            return

        responsable_id_text = self.tableWidgetSeries.item(
            selected_row, 8).text()
        responsable_id = int(
            responsable_id_text) if responsable_id_text and responsable_id_text.isdigit() else None

        prueba_data = {
            "paciente_id": int(self.tableWidgetSeries.item(selected_row, 0).text()),
            "prueba_contador_id": int(self.tableWidgetSeries.item(selected_row, 1).text()),
            "paciente_prueba_numero": int(self.tableWidgetSeries.item(selected_row, 2).text()),
            "fecha_realizacion": self.tableWidgetSeries.item(selected_row, 3).text(),
            "tipo": self.tableWidgetSeries.item(selected_row, 4).text(),
            "simetria": self.tableWidgetSeries.item(selected_row, 5).text(),
            "hombro_afectado": self.tableWidgetSeries.item(selected_row, 6).text(),
            "responsable_tipo": self.tableWidgetSeries.item(selected_row, 7).text(),
            "responsable_id": responsable_id
        }

        folder_path = get_folder_path(
            int(self.tableWidgetSeries.item(selected_row, 0).text()), prueba_contador_id=int(self.tableWidgetSeries.item(selected_row, 1).text()))
        if folder_path:
            prueba_data["folder_path"] = folder_path
        else:
            print(
                f"⚠️ No folder_path found for paciente_id={int(self.tableWidgetSeries.item(selected_row, 0).text())}, prueba_contador_id={int(self.tableWidgetSeries.item(selected_row, 1).text())}")

        dialog = NewMeasurementDialog(
            self, edit_mode=True, prueba_data=prueba_data)

        # Inject patient folder path if available (fixes timestamp folder issue)
        if hasattr(self, "patient_folder_path"):
            dialog.patient_folder_path = self.patient_folder_path

        dialog.validate_file_count_border()

        if dialog.exec_():
            paciente_id = prueba_data["paciente_id"]
            self.load_series(paciente_id)

    def edit_selected_patient(self):
        selected_items = self.tableWidgetPatients.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Seleccionar paciente",
                                "Por favor selecciona un paciente para editar.")
            return

        paciente_id = selected_items[2].text()
        self.edit_selected_patient_by_id(paciente_id)

    def edit_selected_patient_by_id(self, paciente_id):
        # Get full patient data from DB
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
        patient_data = cursor.fetchone()
        conn.close()

        if not patient_data:
            QMessageBox.critical(
                self, "Error", f"No se encontró el paciente con ID {paciente_id}")
            return

        patient_data = dict(patient_data)

        dialog = NewPatientDialog(
            self, edit_mode=True, patient_data=patient_data)
        dialog.paciente_id = paciente_id

        if dialog.exec_():
            self.search_patients()

    def edit_selected_patient_from_row(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(
            row, 2)  # Column 2 = paciente_id
        if not paciente_id_item:
            QMessageBox.warning(
                self, "Error", "No se pudo obtener el ID del paciente.")
            return

        paciente_id = paciente_id_item.text()
        self.edit_selected_patient_by_id(paciente_id)

    # def compare_bilateral(self, row):
    #     pcid = self.tableWidgetSeries.item(row, 1).text().strip()
    #     simetria, hombro = self.get_simetria_hombro_from_db(pcid)

    #     print("=== BILATERAL COMPARISON TEST ===")
    #     print(f"Row index: {row}")
    #     print(f"Prueba Contador ID: {pcid}")
    #     print(f"Simetría: {simetria}")
    #     print(f"Hombro: {hombro}")

    #     QMessageBox.information(
    #         self,
    #         "Bilateral Test",
    #         f"Row: {row}\n"
    #         f"Prueba Contador ID: {pcid}\n"
    #         f"Simetría: {simetria}\n"
    #         f"Hombro: {hombro}"
    #     )

    def generate_patient_summary(self, rows):
        # Build the list of dicts to pass to ReportGenerator
        selected = []
        for r in rows:
            pac_id = self.tableWidgetSeries.item(r, 0).text().strip()
            pcid = self.tableWidgetSeries.item(r, 1).text().strip()
            pnum = self.tableWidgetSeries.item(r, 2).text(
            ).strip() if self.tableWidgetSeries.item(r, 2) else ""
            selected.append({
                "paciente_id": pac_id,
                "prueba_contador_id": pcid,
                "paciente_prueba_numero": pnum
            })

        if not selected:
            QMessageBox.warning(self, "Advertencia",
                                "No se pudieron leer las series seleccionadas.")
            return

        # # (Optional) UI confirmation
        # QMessageBox.information(
        #     self,
        #     "Modo sumario (prueba)",
        #     f"Se detectaron {len(selected)} series seleccionadas.\n"
        #     "Consulta la consola para ver detalles."
        # )

        EXPORT_DIR = base_path('test_exports')
        os.makedirs(EXPORT_DIR, exist_ok=True)
        ts = QDateTime.currentDateTime().toString("yyyyMMdd_HHmmss")
        output_path = os.path.join(
            EXPORT_DIR, f"reporte_sumario_{len(selected)}series_{ts}.docx")

        self.progressBar.setValue(0)
        self.progressBar.setVisible(True)
        QApplication.processEvents()

        # Background worker
        def task():
            return ReportGenerator.generate_summary(
                selected_series=selected,
                output_path=output_path,
                progress_callback=self.report_worker.signals.progress.emit
            )

        self.report_worker = Worker(task)
        self.report_worker.signals.result.connect(self.on_report_finished)
        self.report_worker.signals.error.connect(self.on_report_error)
        self.report_worker.signals.progress.connect(self.progressBar.setValue)
        self.threadpool.start(self.report_worker)

    def get_checked_row(self, checkbox_table):
        for row in range(checkbox_table.rowCount()):
            cell_widget = checkbox_table.cellWidget(row, 0)
            if cell_widget:
                checkbox = cell_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    return row
        return -1

    def get_next_prueba_numero(self, paciente_id):
        # conn = sqlite3.connect("./sqlite/bmcdatabase.db")
        # cursor = conn.cursor()
        from database.db import get_connection
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = ?", (paciente_id,))
        result = cursor.fetchone()
        conn.close()
        return (result[0] or 0) + 1

    def get_checked_patient_ids(self):
        checked_ids = []
        for row in range(self.tableWidgetPatientsCheck.rowCount()):
            widget = self.tableWidgetPatientsCheck.cellWidget(row, 0)
            if widget:
                checkbox = widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    # Get the patient ID from the main data table (column 2)
                    id_item = self.tableWidgetPatients.item(row, 2)
                    if id_item:
                        checked_ids.append(id_item.text())
                return checked_ids

    def get_patient_id_by_cedula(self, cedula):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT paciente_id FROM Pacientes WHERE cedula = ?", (cedula,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    def get_selected_series_rows(self):
        """Return a list of selected row indexes for tableWidgetSeries.
        Prefers the checkbox column (SeriesCheck) if present; falls back to actual row selection."""
        rows = []

        # If you’re using the parallel checkbox column (series_checkboxes) built in load_series(), use it.
        if hasattr(self, "series_checkboxes") and self.series_checkboxes:
            for i, cb in enumerate(self.series_checkboxes):
                if cb.isChecked():
                    rows.append(i)

        # Fallback: ExtendedSelection on the main table
        if not rows:
            sel = self.tableWidgetSeries.selectionModel()
            if sel:
                rows = sorted({idx.row() for idx in sel.selectedRows()})

        return rows

    # def on_generate_summary_clicked(self):
        rows = self.get_selected_series_rows()

        if not rows:
            QMessageBox.warning(self, "Advertencia",
                                "Selecciona al menos una serie para resumen.")
            return

        # Read simetria + hombro from DB for all selected series
        series_info = []
        for r in rows:
            pcid = self.tableWidgetSeries.item(r, 1).text().strip()
            simetria, hombro = self.get_simetria_hombro_from_db(pcid)
            if not simetria or not hombro:
                QMessageBox.warning(
                    self, "Advertencia", f"No se pudo obtener datos de la serie {pcid}.")
                return
            series_info.append({
                "row": r,
                "prueba_contador_id": pcid,
                "simetria": simetria.strip().lower(),
                "hombro": hombro.strip().lower()
            })

        # Determine comparison type from the first series
        sim_type = series_info[0]["simetria"]

        # === Scenario 1: Bilateral simetría ===
        if "bilateral" in sim_type:
            if len(rows) != 1:
                QMessageBox.warning(
                    self, "Advertencia", "Para Simetría Bilateral, selecciona solo una serie.")
                return
            self.compare_bilateral(rows[0])
            return

        # === Scenario 2: Temporal simetría ===
        elif "temporal" in sim_type:
            if len(rows) < 2:
                QMessageBox.warning(
                    self, "Advertencia", "Para Simetría Temporal, selecciona al menos dos series.")
                return

            # Ensure all simetria values match
            sim_set = {s["simetria"] for s in series_info}
            if len(sim_set) > 1:
                QMessageBox.warning(
                    self, "Advertencia", "Las series seleccionadas tienen diferente tipo de simetría.")
                return

            # Ensure hombro values match
            hombro_set = {s["hombro"] for s in series_info}
            if len(hombro_set) > 1:
                QMessageBox.warning(
                    self, "Advertencia", "Las series seleccionadas tienen diferente hombro.")
                return

            self.compare_temporal([s["row"] for s in series_info])
            return

        else:
            QMessageBox.warning(self, "Advertencia",
                                f"Tipo de simetría no reconocido: {sim_type}")

    def generate_patient_report(self):
        # Use the unified selector so it works with checkboxes OR direct row selection
        rows = self.get_selected_series_rows()

        if len(rows) == 0:
            QMessageBox.warning(self, "Advertencia",
                                "Selecciona al menos una serie.")
            return

        # === MULTI-SERIES PATH ===
        if len(rows) >= 2:
            try:
                self.generate_patient_summary(rows)
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"Ocurrió un error en el informe sumario:\n\n{e}")
            return

        # === SINGLE-SERIES PATH (original logic preserved) ===
        # Keep patient selection rule exactly as you had it
        patient_row = self.get_checked_row(self.tableWidgetPatientsCheck)
        if patient_row == -1:
            QMessageBox.warning(self, "Advertencia",
                                "Selecciona un paciente y una serie.")
            return

        # For the series, use the one row from our unified selection
        series_row = rows[0]

        nombre = self.tableWidgetPatients.item(patient_row, 0).text()
        apellido = self.tableWidgetPatients.item(patient_row, 0).text()
        cedula = self.tableWidgetPatients.item(patient_row, 1).text()

        pac_id = self.tableWidgetSeries.item(series_row, 0).text()
        pac_cont_id = self.tableWidgetSeries.item(series_row, 1).text()
        pac_prue_num = self.tableWidgetSeries.item(series_row, 2).text()

        full_name = f"{nombre} {apellido}"

        if self.prefs.get("General", "suppress_warning", fallback="False") != "True":
            QMessageBox.information(
                self,
                "Confirmación de generación de informe",
                f'Estás a punto de crear un <b>{self.pushButtonGenerateReport.text()[8:]}</b> con los siguientes datos:<br><br>'
                f'Nombre:&nbsp;&nbsp;{full_name}<br>'
                f'Cédula:&nbsp;&nbsp;{cedula}<br><br>'
                f'Paciente ID:&nbsp;&nbsp;{pac_id}<br>'
                f'Prueba contador id:&nbsp;&nbsp;{pac_cont_id}<br>'
                f'Paciente prueba numero:&nbsp;&nbsp;{pac_prue_num}<br>'
            )

        simetria = self.tableWidgetSeries.item(
            series_row, 5).text().strip().lower()
        hombro = self.tableWidgetSeries.item(
            series_row, 6).text().strip().lower()

        include_both_shoulders = (
            simetria == "simetría bilateral" and hombro == "hombro ambos"
        )

        EXPORT_DIR = base_path('test_exports')
        output_path = os.path.join(
            EXPORT_DIR, f"reporte_paciente_{pac_id}.docx")

        self.progressBar.setValue(0)
        self.progressBar.setVisible(True)
        QApplication.processEvents()

        def task():
            ReportGenerator.generate(
                paciente_id=pac_id,
                output_path=output_path,
                prueba_contador_id=pac_cont_id,
                include_both_shoulders=include_both_shoulders,
                hombro_afectado=hombro,
                progress_callback=self.report_worker.signals.progress.emit  # ✅ pass emitter directly
            )
            return output_path

        self.report_worker = Worker(task)
        self.report_worker.signals.result.connect(self.on_report_finished)
        self.report_worker.signals.error.connect(self.on_report_error)
        self.report_worker.signals.progress.connect(self.progressBar.setValue)

        self.threadpool.start(self.report_worker)

    def generate_summary_report_for_multiple_series(self, prueba_ids):
        """
        Generate a summary report (Informe de resumen) when multiple sessions are selected.
        Uses informe_plantilla_summary.docx and includes radar overlay plots.
        """
        import os
        from io import BytesIO
        from reports.plotters.radar_plotter import plot_sessions_radar_overlay
        from reports.report_generator import replace_placeholders
        from PyQt5.QtWidgets import QMessageBox

        # Template path for summary report
        template_path = os.path.join(
            "templates", "informe_plantilla_summary.docx")

        # Prepare replacements dictionary
        replacements = {}
        replacements["tipo_de_informe"] = "Informe de resumen"

        # Generate radar overlay images for all three hombro modes
        image_map = {}

        for hombro_key, hombro_label in [("ambos", "radar_overlay_ambos"),
                                         ("hi", "radar_overlay_hi"),
                                         ("hd", "radar_overlay_hd")]:
            plots_dict = plot_sessions_radar_overlay(
                prueba_ids, hombro=hombro_key, debug=False)
            if plots_dict and isinstance(plots_dict, dict):
                # RadarPlotter returns {key: BytesIO}; get the first BytesIO
                first_plot = next(iter(plots_dict.values()), None)
                if first_plot:
                    image_map[hombro_label] = first_plot

        # Output path
        output_dir = os.path.join("reports", "generated")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "informe_resumen.docx")

        # Replace placeholders and generate report
        replace_placeholders(template_path, output_path,
                             replacements, image_map)

        # Show success message
        QMessageBox.information(
            self,
            "Informe generado",
            f"Informe de resumen generado con éxito:\n{output_path}"
        )

    # def compare_temporal(self, rows):
    #     print("=== TEMPORAL COMPARISON TEST ===")
    #     info_lines = []

    #     for r in rows:
    #         pcid = self.tableWidgetSeries.item(r, 1).text().strip()
    #         simetria, hombro = self.get_simetria_hombro_from_db(pcid)
    #         print(f"Row index: {r}")
    #         print(f"Prueba Contador ID: {pcid}")
    #         print(f"Simetría: {simetria}")
    #         print(f"Hombro: {hombro}")
    #         info_lines.append(
    #             f"Row: {r} | ID: {pcid} | Simetría: {simetria} | Hombro: {hombro}")

    #     QMessageBox.information(
    #         self,
    #         "Temporal Test",
    #         "Series seleccionadas:\n\n" + "\n".join(info_lines)
    #     )

    # def get_simetria_hombro_from_db(self, prueba_contador_id: str):
    #     """
    #     Returns (simetria, hombro) for a given prueba_contador_id from the DB.
    #     Falls back to reading current table row if DB lookup fails.
    #     """
    #     try:
    #         # Adjust import/path if your helper lives elsewhere
    #         from database.db import get_connection
    #         conn = get_connection()
    #         cur = conn.cursor()

    #         # ⚠️ Adjust table/column names if your schema differs
    #         cur.execute(
    #             "SELECT simetria, hombro FROM pruebas WHERE prueba_contador_id = ?",
    #             (prueba_contador_id,)
    #         )
    #         row = cur.fetchone()
    #         cur.close()
    #         conn.close()

    #         if row and len(row) >= 2:
    #             # Normalize a bit
    #             simetria = (row[0] or "").strip()
    #             hombro = (row[1] or "").strip()
    #             if simetria and hombro:
    #                 return simetria, hombro

    #     except Exception as e:
    #         # Optional: log instead of print if you have a logger
    #         print(
    #             f"[WARN] DB lookup failed for pcid={prueba_contador_id}: {e}")

    #     # 🔁 Fallback: try to read from the currently selected row in the UI
    #     try:
    #         # Find the row in tableWidgetSeries that matches the pcid
    #         for r in range(self.tableWidgetSeries.rowCount()):
    #             cell_pcid = self.tableWidgetSeries.item(r, 1)
    #             if cell_pcid and cell_pcid.text().strip() == prueba_contador_id:
    #                 simetria_item = self.tableWidgetSeries.item(
    #                     r, 5)  # col 5 per your earlier code
    #                 hombro_item = self.tableWidgetSeries.item(
    #                     r, 6)  # col 6 per your earlier code
    #                 simetria = simetria_item.text().strip() if simetria_item else ""
    #                 hombro = hombro_item.text().strip() if hombro_item else ""
    #                 if simetria or hombro:
    #                     print("[INFO] Using UI fallback for simetría/hombro.")
    #                     return simetria, hombro
    #     except Exception as e2:
    #         print(
    #             f"[WARN] UI fallback failed for pcid={prueba_contador_id}: {e2}")

    #     return None, None

    # def on_generate_summary_clicked(self):
    #     rows = self.get_selected_series_rows()

    #     if not rows:
    #         QMessageBox.warning(self, "Advertencia",
    #                             "Selecciona al menos una serie para resumen.")
    #         return

    #     simetria_type = self.inputSimetria.currentText().strip().lower()

    #     if len(rows) == 1 and "bilateral" in simetria_type:
    #         self.compare_bilateral(rows[0])

    #     elif len(rows) == 2 and "temporal" in simetria_type:
    #         self.compare_temporal(rows)

    #     else:
    #         QMessageBox.warning(self, "Advertencia",
    #                             "Selección inválida para informe resumen.")

    # def get_simetria_for_prueba(self, prueba_contador_id):
    #     from database.db import get_connection  # adjust if your db import path differs
    #     conn = get_connection()
    #     cursor = conn.cursor()
    #     cursor.execute(
    #         "SELECT simetria FROM pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
    #     row = cursor.fetchone()
    #     cursor.close()
    #     conn.close()
    #     return row[0] if row else None

    # def update_series_selection_dependent_ui(self):
    #     rows = self.get_selected_series_rows()
    #     if len(rows) >= 2:
    #         self.pushButtonGenerateReport.setText("Generar informe sumario")
    #     else:
    #         self.pushButtonGenerateReport.setText("Generar informe de sesión")

    # def run_report_generation(self, paciente_id, output_path, prueba_contador_id, include_both_shoulders, hombro):
    #     ReportGenerator.generate(
    #         paciente_id,
    #         output_path,
    #         prueba_contador_id,
    #         include_both_shoulders,
    #         hombro_afectado=hombro
    #     )
    #     return output_path

    # def search_patients(self):
    #     paciente_id = self.lineEditPatientID.text().strip()
    #     cedula = self.lineEditCedula.text().strip()

    #     # default_date = QDate.currentDate().toString("yyyy-MM-dd")
    #     # dob_widget = self.lineEditFechaNacimiento
    #     # dob = dob_widget.date().toString("yyyy-MM-dd") if dob_widget else ""

    #     selected_date = self.lineEditFechaNacimiento.date()
    #     dob = selected_date.toString("yyyy-MM-dd")
    #     default_date = QDate.currentDate().toString("yyyy-MM-dd")
    #     use_dob = dob != default_date

    #     if not paciente_id and not cedula and not use_dob:
    #         QMessageBox.warning(
    #             self, "Error", "Por favor ingrese al menos un criterio de búsqueda.")
    #         return

    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
    #     FROM Pacientes
    #     WHERE 1=1
    #     """
    #     params = []

    #     # Only allow '*' wildcard when it's the ONLY input
    #     if paciente_id == "*" and not cedula and not dob:
    #         # No additional filters
    #         pass
    #     else:
    #         if paciente_id and paciente_id != "*":
    #             query += " AND paciente_id = ?"
    #             params.append(paciente_id)

    #         if cedula:
    #             query += " AND cedula = ?"
    #             params.append(cedula)

    #         if use_dob and self.lineEditFechaNacimiento.date().isValid():
    #             query += " AND fecha_de_nacimiento = ?"
    #             params.append(dob)

    #     query += " ORDER BY paciente_id DESC"

    #     try:
    #         cursor.execute(query, params)
    #         results = cursor.fetchall()
    #         results = [dict(row) for row in results] if results else []

    #         self.tableWidgetPatients.setRowCount(0)
    #         self.tableWidgetPatients.horizontalHeader().setVisible(False)

    #         if not results:
    #             QMessageBox.information(
    #                 self, "  No hay resultados", "No se encontraron pacientes con esos datos.")
    #         else:
    #             self.load_patients(results)
    #             self.tableWidgetPatients.horizontalHeader().setVisible(True)

    #             if paciente_id and paciente_id != "*" and len(results) == 1:
    #                 self.load_patient_by_id(paciente_id)
    #                 self.load_series(paciente_id)

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"Ocurrió un error al buscar: {e}")
    #     finally:
    #         cursor.close()
    #         conn.close()

    def search_patients(self):
        paciente_id_raw = self.lineEditPatientID.text()
        cedula_raw = self.lineEditCedula.text()
        nombre_raw = self.lineEditPatientName.text()

        # Date-of-birth handling (unchanged)
        selected_date = self.lineEditFechaNacimiento.date()
        dob = selected_date.toString("yyyy-MM-dd")
        default_date = QDate.currentDate().toString("yyyy-MM-dd")
        use_dob = dob != default_date

        # Build LIKE patterns (partial by default, '*' supported)
        pid_pat = self._to_like(paciente_id_raw)
        ced_pat = self._to_like(cedula_raw)
        name_pat = self._to_like(nombre_raw)

        # If nothing to search, warn
        if not any([pid_pat, ced_pat, name_pat, use_dob]):
            QMessageBox.warning(self, "Error",
                                "Por favor ingrese al menos un criterio de búsqueda (ID, nombre, cédula o fecha).")
            return

        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
        SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, 
               creado AS created_at, actualizado AS updated_at
        FROM Pacientes
        WHERE 1=1
        """
        params = []

        # Apply filters if present
        if pid_pat:
            query += " AND CAST(paciente_id AS TEXT) LIKE ?"
            params.append(pid_pat)

        if ced_pat:
            query += " AND CAST(cedula AS TEXT) LIKE ?"
            params.append(ced_pat)

        if name_pat:
            # Case-insensitive name match
            query += " AND LOWER(nombre) LIKE ?"
            params.append(name_pat.lower())

        if use_dob and self.lineEditFechaNacimiento.date().isValid():
            query += " AND fecha_de_nacimiento = ?"
            params.append(dob)

        query += " ORDER BY paciente_id DESC"

        try:
            cursor.execute(query, params)
            results = cursor.fetchall()
            results = [dict(row) for row in results] if results else []

            self.tableWidgetPatients.setRowCount(0)
            self.tableWidgetPatients.horizontalHeader().setVisible(False)

            if not results:
                QMessageBox.information(self, "  No hay resultados",
                                        "No se encontraron pacientes con esos datos.")
            else:
                self.load_patients(results)
                self.tableWidgetPatients.horizontalHeader().setVisible(True)

                # If a single match, auto-load details+series (keeps your old behavior)
                if len(results) == 1:
                    only_id = str(results[0]["paciente_id"])
                    self.load_patient_by_id(only_id)
                    self.load_series(only_id)

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Ocurrió un error al buscar: {e}")
        finally:
            cursor.close()
            conn.close()

    # def search_patients(self):
    #     paciente_id = self.lineEditPatientID.text().strip()
    #     cedula = self.lineEditCedula.text().strip()
    #     dob = self.lineEditFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not paciente_id and not cedula and not dob:
    #         QMessageBox.warning(
    #             self, "Error", "Por favor ingrese al menos un criterio de búsqueda.")
    #         return

    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
    #     FROM Pacientes
    #     WHERE 1=1
    #     """
    #     params = []

    #     if paciente_id == "*":
    #         # No filter on paciente_id
    #         pass
    #     elif paciente_id:
    #         query += " AND paciente_id = ?"
    #         params.append(paciente_id)

    #     if cedula:
    #         query += " AND cedula = ?"
    #         params.append(cedula)

    #     if dob:
    #         query += " AND fecha_de_nacimiento = ?"
    #         params.append(dob)

    #     query += " ORDER BY paciente_id DESC"

    #     try:
    #         cursor.execute(query, params)
    #         results = cursor.fetchall()
    #         results = [dict(row) for row in results] if results else []

    #         self.tableWidgetPatients.setRowCount(0)
    #         self.tableWidgetPatients.horizontalHeader().setVisible(False)

    #         if not results:
    #             QMessageBox.information(
    #                 self, "  No hay resultados", "No se encontraron pacientes con esos datos.")
    #         else:
    #             self.load_patients(results)
    #             self.tableWidgetPatients.horizontalHeader().setVisible(True)
    #             if paciente_id and paciente_id != "*":
    #                 self.load_patient_by_id(paciente_id)
    #                 self.load_series(paciente_id)
    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"Ocurrió un error al buscar: {e}")
    #     finally:
    #         cursor.close()
    #         conn.close()

    # def search_patients(self):
    #     paciente_id = self.lineEditPatientID.text().strip()
    #     cedula = self.lineEditCedula.text().strip()
    #     dob = self.lineEditFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not paciente_id and not cedula and not dob:
    #         QMessageBox.warning(
    #             self, "Error", "Por favor ingrese al menos un criterio de búsqueda.")
    #         return

    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
    #     FROM Pacientes
    #     WHERE 1=1
    #     """
    #     params = []

    #     if paciente_id == "*":
    #         # No filter for paciente_id
    #         pass
    #     elif paciente_id:
    #         query += " AND paciente_id = ?"
    #         params.append(paciente_id)

    #     if cedula:
    #         query += " AND cedula = ?"
    #         params.append(cedula)

    #     if dob:
    #         query += " AND fecha_de_nacimiento = ?"
    #         params.append(dob)

    #     query += " ORDER BY paciente_id DESC"

    #     cursor.execute(query, params)
    #     results = cursor.fetchall()
    #     results = [dict(row) for row in results] if results else []

    #     self.tableWidgetPatients.setRowCount(0)
    #     self.tableWidgetPatients.horizontalHeader().setVisible(False)

    #     if not results:
    #         QMessageBox.information(
    #             self, "  No hay resultados", "No se encontraron pacientes con esos datos.")
    #     else:
    #         self.load_patients(results)
    #         self.tableWidgetPatients.horizontalHeader().setVisible(True)
    #         if paciente_id and paciente_id != "*":
    #             self.load_patient_by_id(paciente_id)
    #             self.load_series(paciente_id)

    #     cursor.close()
    #     conn.close()

    # def search_patients(self):
    #     cedula = self.lineEditCedula.text().strip()
    #     dob = self.lineEditFechaNacimiento.date().toString("yyyy-MM-dd")
    #     dob_valid = self.lineEditFechaNacimiento.date().isValid()
    #     patient_id = self.lineEditPatientID.text().strip()

    #     query = "SELECT * FROM pacientes WHERE 1=1"
    #     params = []

    #     # Wildcard "*" in Patient ID = select all
    #     if patient_id == "*":
    #         pass  # no additional filters
    #     else:
    #         if patient_id:
    #             query += " AND id = ?"
    #             params.append(patient_id)

    #         if cedula:
    #             query += " AND cedula LIKE ?"
    #             params.append(f"%{cedula}%")

    #         if dob_valid:
    #             query += " AND fecha_nacimiento = ?"
    #             params.append(dob)

    #     self.cursor.execute(query, params)
    #     results = self.cursor.fetchall()
    #     self.populate_table(results)

    # def search_patients(self):
    #     paciente_id = self.lineEditPatientID.text().strip()

    #     if not paciente_id:
    #         QMessageBox.warning(self, "Input Error",
    #                             "Please enter a Patient ID.")
    #         return

    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row  # for dict access
    #     cursor = conn.cursor()

    #     if paciente_id == "*":
    #         query = """
    #         SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
    #         FROM Pacientes
    #         ORDER BY paciente_id DESC
    #         """
    #         cursor.execute(query)
    #     else:
    #         query = """
    #         SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
    #         FROM Pacientes
    #         WHERE paciente_id = ?
    #         """
    #         cursor.execute(query, (paciente_id,))

    #     results = cursor.fetchall()
    #     results = [dict(row) for row in results] if results else []

    #     self.tableWidgetPatients.setRowCount(0)
    #     self.tableWidgetPatients.horizontalHeader().setVisible(False)

    #     if not results:
    #         QMessageBox.information(
    #             self, "  No hay resultados", f"No se encontró ningún paciente con identificación: {paciente_id}")

    #     else:
    #         self.load_patients(results)
    #         self.tableWidgetPatients.horizontalHeader().setVisible(True)
    #         if paciente_id != "*":
    #             self.load_patient_by_id(paciente_id)
    #             self.load_series(paciente_id)

    #     cursor.close()
    #     conn.close()

    def load_patients(self, patients):

        # Initialize
        self.patient_checkboxes = []

        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetPatientsCheck.setRowCount(0)

        if not patients:
            self.tableWidgetPatients.horizontalHeader().setVisible(False)
            self.tableWidgetPatientsCheck.horizontalHeader().setVisible(False)
            return

        # === Setup headers ===
        # self.tableWidgetPatients.setColumnCount(6)
        # self.tableWidgetPatients.setHorizontalHeaderLabels([
        #     "Nombre", "Cédula", "Paciente ID", "Fecha de nacimiento", "Creado", "Actualizado"
        # ])

        self.tableWidgetPatientsCheck.setColumnCount(1)
        self.tableWidgetPatientsCheck.setHorizontalHeaderLabels(["✔"])
        # font = QFont()
        # font.setPointSize(12)
        # header = self.tableWidgetPatientsCheck.horizontalHeader()
        # header.setFont(font)

        # self.tableWidgetPatients.setShowGrid(False)
        # self.tableWidgetPatientsCheck.setShowGrid(False)

        # === Load rows ===
        self.tableWidgetPatients.setRowCount(len(patients))
        self.tableWidgetPatientsCheck.setRowCount(len(patients))

        for row, patient in enumerate(patients):
            # 🟦 Patient info table
            self.tableWidgetPatients.setItem(
                row, 0, QTableWidgetItem(str(patient["nombre"])))
            self.tableWidgetPatients.setItem(
                row, 1, QTableWidgetItem(str(patient["cedula"])))
            self.tableWidgetPatients.setItem(
                row, 2, QTableWidgetItem(str(patient["paciente_id"])))
            self.tableWidgetPatients.setItem(
                row, 3, QTableWidgetItem(str(patient["fecha_de_nacimiento"])))
            self.tableWidgetPatients.setItem(
                row, 4, QTableWidgetItem(str(patient["created_at"])))
            self.tableWidgetPatients.setItem(
                row, 5, QTableWidgetItem(str(patient["updated_at"])))

            # self.tableWidgetPatients.setRowHeight(row, 30)
            # self.tableWidgetPatientsCheck.setRowHeight(row, 30)

            checkbox = QCheckBox()
            checkbox.setFixedSize(18, 18)
            font = checkbox.font()
            font.setPointSize(12)
            checkbox.setFont(font)
            checkbox.stateChanged.connect(
                lambda state, r=row: self.on_patient_checkbox_state_changed(r, state))
            self.patient_checkboxes.append(checkbox)

            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(checkbox)
            layout.setAlignment(Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)
            self.tableWidgetPatientsCheck.setCellWidget(row, 0, container)

            # Checkbox table
            # checkbox = QCheckBox()
            # checkbox.setFixedSize(18, 18)
            # checkbox.setStyleSheet("margin-left:0px;")

            # container = QWidget()
            # layout = QHBoxLayout(container)
            # layout.addWidget(checkbox)
            # layout.setAlignment(Qt.AlignCenter)
            # layout.setContentsMargins(0, 0, 0, 0)
            # self.tableWidgetPatientsCheck.setCellWidget(row, 0, container)

            # checkbox = QCheckBox()
            # font = checkbox.font()
            # font.setPointSize(12)
            # checkbox.setFont(font)
            # checkbox.stateChanged.connect(
            #     lambda state, r=row: self.on_patient_checkbox_state_changed(r, state))
            # self.patient_checkboxes.append(checkbox)

            # container = QWidget()
            # layout = QHBoxLayout(container)
            # layout.addWidget(checkbox)
            # layout.setAlignment(Qt.AlignCenter)
            # layout.setContentsMargins(0, 0, 0, 0)
            # self.tableWidgetPatientsCheck.setCellWidget(row, 0, container)

        self.tableWidgetPatientsCheck.horizontalHeader().setVisible(True)
        self.tableWidgetPatientsCheck.horizontalHeader().setSectionsClickable(True)

        self._enable_scrollbars()
        self.lineEditFechaNacimiento.setEnabled(False)

    def load_patient_by_id(self, paciente_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT paciente_id, nombre, cedula, fecha_de_nacimiento
                FROM Pacientes
                WHERE paciente_id = ?
            """, (paciente_id,))
            row = cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

        if not row:
            # Keep the typed ID visible, clear other fields
            self.lineEditPatientID.setText(str(paciente_id))
            self.lineEditPatientName.clear()
            self.lineEditCedula.clear()
            self.lineEditFechaNacimiento.setDate(QDate.currentDate())
            return

        rec = dict(row)

        # ✅ also set the ID field (this was missing before)
        self.lineEditPatientID.setText(str(rec.get("paciente_id", "")))
        self.lineEditPatientName.setText(str(rec.get("nombre", "")))
        self.lineEditCedula.setText(str(rec.get("cedula", "")))

        fecha_valor = rec.get("fecha_de_nacimiento")

        if fecha_valor:
            if isinstance(fecha_valor, (str, bytes)):
                s = fecha_valor.decode() if isinstance(fecha_valor, bytes) else fecha_valor
                s = s.split(" ")[0]  # handle "YYYY-MM-DD HH:MM:SS"
                parts = s.split("-")
                if len(parts) == 3:
                    try:
                        year, month, day = map(int, parts)
                        self.lineEditFechaNacimiento.setDate(
                            QDate(year, month, day))
                    except Exception:
                        self.lineEditFechaNacimiento.setDate(
                            QDate.currentDate())
                else:
                    self.lineEditFechaNacimiento.setDate(QDate.currentDate())
            else:
                # date/datetime-like object
                y = getattr(fecha_valor, "year", None)
                m = getattr(fecha_valor, "month", None)
                d = getattr(fecha_valor, "day", None)
                if all(isinstance(v, int) for v in (y, m, d)):
                    self.lineEditFechaNacimiento.setDate(QDate(y, m, d))
                else:
                    self.lineEditFechaNacimiento.setDate(QDate.currentDate())
        else:
            # No DOB stored
            self.lineEditFechaNacimiento.setDate(QDate.currentDate())

  # def load_patient_by_id(self, paciente_id):
    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row  # Allows dictionary-style access
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT nombre, cedula, fecha_de_nacimiento
    #     FROM Pacientes
    #     WHERE paciente_id = ?
    #     """
    #     cursor.execute(query, (paciente_id,))
    #     result = cursor.fetchone()

    #     if result:
    #         result = dict(result)
    #         self.lineEditPatientName.setText(result["nombre"])
    #         self.lineEditCedula.setText(str(result["cedula"]))

    #         fecha_valor = result["fecha_de_nacimiento"]

    #         if fecha_valor:
    #             if isinstance(fecha_valor, (str, bytes)):
    #                 # SQLite returns string: 'YYYY-MM-DD'
    #                 parts = fecha_valor.split("-")
    #                 if len(parts) == 3:
    #                     year, month, day = map(int, parts)
    #                     self.lineEditFechaNacimiento.setDate(
    #                         QDate(year, month, day))
    #             else:
    #                 # In case SQLite gives a date object (rare)
    #                 self.lineEditFechaNacimiento.setDate(QDate(
    #                     fecha_valor.year,
    #                     fecha_valor.month,
    #                     fecha_valor.day
    #                 ))
    #         else:
    #             self.lineEditFechaNacimiento.clear()

    #     cursor.close()
    #     conn.close()

    # def load_series(self, paciente_id):
    #     # conn, db_type = self.get_selected_connection()

    #     conn = get_connection()
    #     cursor = conn.cursor()

    #     # query = """
    #     # SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, tipo, simetria, hombro_afectado, entidad_id, medico_id
    #     # FROM Pruebas
    #     # WHERE paciente_id = %s
    #     # ORDER BY fecha_realizacion DESC
    #     # """

    #     query = """
    #     SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion,
    #            tipo, simetria, hombro_afectado, responsable_tipo, responsable_id
    #     FROM Pruebas
    #     WHERE paciente_id = %s
    #     ORDER BY fecha_realizacion DESC
    #     """

    #     cursor.execute(query if db_type == "mysql" else query.replace(
    #         "%s", "?"), (paciente_id,))
    #     data = cursor.fetchall()
    #     if db_type == "sqlite":
    #         data = [dict(row) for row in data]
    #     cursor.close()
    #     conn.close()

    #     self.tableWidgetSeries.setRowCount(0)
    #     self.tableWidgetSeries.setHorizontalHeaderLabels([
    #         "prueba_contador_id", "paciente_id", "paciente_prueba_numero", "fecha_realizacion", "tipo",
    #         "simetria", "hombro_afectado", "responsable_tipo", "responsable_id"
    #     ])

    #     if not data:
    #         self.tableWidgetSeries.horizontalHeader().setVisible(False)
    #         return

    #     self.tableWidgetSeries.setRowCount(len(data))
    #     self.tableWidgetSeries.setColumnCount(9)
    #     self.tableWidgetSeries.horizontalHeader().setVisible(True)

    #     # for row_idx, row in enumerate(data):
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 0, QTableWidgetItem(str(row["prueba_contador_id"])))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 1, QTableWidgetItem(str(row["paciente_id"])))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

    #     #     fecha = row["fecha_realizacion"]
    #     #     if hasattr(fecha, "strftime"):
    #     #         fecha = fecha.strftime("%Y-%m-%d")
    #     #     self.tableWidgetSeries.setItem(row_idx, 1, QTableWidgetItem(fecha))

    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 4, QTableWidgetItem(row["tipo"]))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 5, QTableWidgetItem(row["simetria"]))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 6, QTableWidgetItem(row["hombro_afectado"]))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 7, QTableWidgetItem(str(row["entidad_id"])))
    #     #     self.tableWidgetSeries.setItem(
    #     #         row_idx, 8, QTableWidgetItem(str(row["medico_id"])))

    #     #     checkbox = QCheckBox()
    #     #     container = QWidget()
    #     #     layout = QHBoxLayout(container)
    #     #     layout.addWidget(checkbox)
    #     #     layout.setAlignment(checkbox, Qt.AlignCenter)
    #     #     layout.setContentsMargins(0, 0, 0, 0)
    #     #     self.tableWidgetSeries.setCellWidget(row_idx, 9, container)

    #     for row_idx, row in enumerate(data):
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 0, QTableWidgetItem(str(row["prueba_contador_id"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 1, QTableWidgetItem(str(row["paciente_id"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

    #         # fecha = row["fecha_realizacion"]
    #         # if hasattr(fecha, "strftime"):
    #         #     fecha = fecha.strftime("%Y-%m-%d")
    #         # elif isinstance(fecha, str):
    #         #     fecha = fecha.split(" ")[0]
    #         # self.tableWidgetSeries.setItem(
    #         #     row_idx, 3, QTableWidgetItem(fecha))  # ✅ correct column

    #         fecha = row["fecha_realizacion"]
    #         if isinstance(fecha, str):
    #             dt = QDateTime.fromString(fecha, "yyyy-MM-dd HH:mm:ss")
    #             fecha = dt.toString("yyyy-MM-dd HH:mm:ss")
    #         elif hasattr(fecha, "strftime"):
    #             fecha = fecha.strftime("%Y-%m-%d %H:%M:%S")

    #         self.tableWidgetSeries.setItem(row_idx, 3, QTableWidgetItem(fecha))

    #         self.tableWidgetSeries.setItem(
    #             row_idx, 4, QTableWidgetItem(row["tipo"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 5, QTableWidgetItem(row["simetria"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 6, QTableWidgetItem(row["hombro_afectado"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 7, QTableWidgetItem(str(row["responsable_tipo"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 8, QTableWidgetItem(str(row["responsable_id"])))

    #         # checkbox = QCheckBox()
    #         # container = QWidget()
    #         # layout = QHBoxLayout(container)
    #         # layout.addWidget(checkbox)
    #         # layout.setAlignment(checkbox, Qt.AlignCenter)
    #         # layout.setContentsMargins(0, 0, 0, 0)
    #         # self.tableWidgetSeries.setCellWidget(row_idx, 9, container)
    #     self.tableWidgetSeries.resizeColumnsToContents()

    # def load_series(self, paciente_id):
    #     conn = get_connection()
    #     conn.row_factory = sqlite3.Row
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion,
    #            tipo, simetria, hombro_afectado, responsable_tipo, responsable_id
    #     FROM Pruebas
    #     WHERE paciente_id = ?
    #     ORDER BY fecha_realizacion DESC
    #     """
    #     cursor.execute(query, (paciente_id,))
    #     data = [dict(row) for row in cursor.fetchall()]
    #     cursor.close()
    #     conn.close()

    #     self.tableWidgetSeries.setRowCount(0)
    #     self.tableWidgetSeries.setHorizontalHeaderLabels([
    #         "Paciente ID", "prueba_contador_id", "paciente_prueba_numero", "fecha_realizacion", "tipo",
    #         "simetria", "hombro_afectado", "responsable_tipo", "responsable_id"
    #     ])

    #     if not data:
    #         self.tableWidgetSeries.horizontalHeader().setVisible(False)
    #         return

    #     self.tableWidgetSeries.setRowCount(len(data))
    #     self.tableWidgetSeries.setColumnCount(9)
    #     self.tableWidgetSeries.horizontalHeader().setVisible(True)

    #     for row_idx, row in enumerate(data):
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 0, QTableWidgetItem(str(row["paciente_id"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 1, QTableWidgetItem(str(row["prueba_contador_id"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

    #         # Format datetime if needed
    #         fecha = row["fecha_realizacion"]
    #         if isinstance(fecha, str):
    #             dt = QDateTime.fromString(fecha, "yyyy-MM-dd HH:mm:ss")
    #             fecha = dt.toString("yyyy-MM-dd HH:mm:ss")
    #         elif hasattr(fecha, "strftime"):
    #             fecha = fecha.strftime("%Y-%m-%d %H:%M:%S")

    #         self.tableWidgetSeries.setItem(row_idx, 3, QTableWidgetItem(fecha))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 4, QTableWidgetItem(row["tipo"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 5, QTableWidgetItem(row["simetria"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 6, QTableWidgetItem(row["hombro_afectado"]))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 7, QTableWidgetItem(str(row["responsable_tipo"])))
    #         self.tableWidgetSeries.setItem(
    #             row_idx, 8, QTableWidgetItem(str(row["responsable_id"])))

    #     self.tableWidgetSeries.resizeColumnsToContents()

    def load_series(self, paciente_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
        SELECT paciente_id, prueba_contador_id, paciente_prueba_numero, fecha_realizacion,
               tipo, simetria, hombro_afectado, responsable_tipo, responsable_id
        FROM Pruebas
        WHERE paciente_id = ?
        ORDER BY fecha_realizacion DESC
        """
        cursor.execute(query, (paciente_id,))
        data = [dict(row) for row in cursor.fetchall()]
        cursor.close()
        conn.close()

        # Initialize
        self.series_checkboxes = []

        self.tableWidgetSeries.setRowCount(0)
        self.tableWidgetSeries.setColumnCount(9)
        self.tableWidgetSeries.setHorizontalHeaderLabels([
            "Paciente ID", "prueba_contador_id", "paciente_prueba_numero", "fecha_realizacion", "tipo",
            "simetria", "hombro_afectado", "responsable_tipo", "responsable_id"
        ])
        self.tableWidgetSeries.horizontalHeader().setVisible(True)

        # 🔁 Sync the check table
        self.tableWidgetSeriesCheck.setRowCount(0)
        self.tableWidgetSeriesCheck.setColumnCount(1)
        self.tableWidgetSeriesCheck.setHorizontalHeaderLabels(["✔"])
        self.tableWidgetSeriesCheck.horizontalHeader().setVisible(True)
        self.tableWidgetSeriesCheck.horizontalHeader().setSectionsClickable(True)
        self.tableWidgetSeriesCheck.setColumnWidth(0, 90)

        if not data:
            self.tableWidgetSeries.horizontalHeader().setVisible(False)
            return

        self.tableWidgetSeries.setRowCount(len(data))
        self.tableWidgetSeriesCheck.setRowCount(len(data))

        for row_idx, row in enumerate(data):
            self.tableWidgetSeries.setItem(
                row_idx, 0, QTableWidgetItem(str(row["paciente_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 1, QTableWidgetItem(str(row["prueba_contador_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

            # Format datetime
            fecha = row["fecha_realizacion"]
            if isinstance(fecha, str):
                dt = QDateTime.fromString(fecha, "yyyy-MM-dd HH:mm:ss")
                fecha = dt.toString("yyyy-MM-dd HH:mm:ss")
            elif hasattr(fecha, "strftime"):
                fecha = fecha.strftime("%Y-%m-%d %H:%M:%S")

            self.tableWidgetSeries.setItem(row_idx, 3, QTableWidgetItem(fecha))
            self.tableWidgetSeries.setItem(
                row_idx, 4, QTableWidgetItem(row["tipo"]))
            self.tableWidgetSeries.setItem(
                row_idx, 5, QTableWidgetItem(row["simetria"]))
            self.tableWidgetSeries.setItem(
                row_idx, 6, QTableWidgetItem(row["hombro_afectado"]))
            self.tableWidgetSeries.setItem(
                row_idx, 7, QTableWidgetItem(str(row["responsable_tipo"])))
            self.tableWidgetSeries.setItem(
                row_idx, 8, QTableWidgetItem(str(row["responsable_id"])))

            self.tableWidgetSeries.setRowHeight(row_idx, 30)
            self.tableWidgetSeriesCheck.setRowHeight(row_idx, 30)

            # Add checkbox to check column
            checkbox = QCheckBox()
            checkbox.setFixedSize(18, 18)
            checkbox.stateChanged.connect(
                self.on_checkbox_series_state_changed)
            self.series_checkboxes.append(checkbox)

            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(checkbox)
            layout.setAlignment(Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)

            # self.tableWidgetSeriesCheck.setRowHeight(row_idx, 30)
            self.tableWidgetSeriesCheck.setCellWidget(row_idx, 0, container)

            # print(f"✅ Added checkbox for series row {row_idx}")

            self.tableWidgetSeries.resizeColumnsToContents()
            self.tableWidgetSeries.setSortingEnabled(True)
            header = self.tableWidgetSeries.horizontalHeader()
            header.setSectionsClickable(True)
            header.sectionClicked.connect(self.tableWidgetSeries.sortItems)
        self.tableWidgetPatients.setSortingEnabled(True)

        self.update_series_selection_dependent_ui()

    # def on_patient_selected(self, row, column):
    #     paciente_id_item = self.tableWidgetPatients.item(row, 2)
    #     if paciente_id_item:
    #         paciente_id = paciente_id_item.text()
    #         self.load_series(paciente_id)

    def open_new_patient_dialog(self):
        dialog = NewPatientDialog(self)
        if dialog.exec_():
            self.clear_patient_tables()
            self.lineEditPatientID.clear()

            # paciente_id = dialog.lineEditPatientID.text().strip()
            paciente_id = dialog.paciente_id

            cedula = dialog.lineEditCedula.text().strip()
            fecha_nacimiento = dialog.inputFechaNacimiento.date().toString("yyyy-MM-dd")

            if not (paciente_id and cedula and fecha_nacimiento):
                QMessageBox.warning(
                    self, "Datos faltantes", "Faltan el ID, la cédula o la fecha de nacimiento.")
                return

            # # Construct folder name
            # folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento}"
            # pacientes_folder = os.path.join(".", "pacientes")
            # full_path = os.path.join(pacientes_folder, folder_name)

            # os.makedirs(pacientes_folder, exist_ok=True)

            # SHOW_OVERWRITE_WARNING = True  # ⬅️ Set to False if needed for testing

            # if os.path.exists(full_path):
            #     if SHOW_OVERWRITE_WARNING:
            #         confirm = QMessageBox.question(
            #             self,
            #             "Carpeta ya existe",
            #             f"La carpeta {folder_name} ya existe.\n¿Deseas sobrescribirla?",
            #             QMessageBox.Yes | QMessageBox.No
            #         )
            #         if confirm != QMessageBox.Yes:
            #             return

            # try:
            #     os.makedirs(full_path, exist_ok=True)
            #     QMessageBox.information(self, "Nuevo paciente",
            #                             f"✅ Carpeta creada: {folder_name}")
            # except Exception as e:
            #     QMessageBox.critical(
            #         self, "Error", f"No se pudo crear la carpeta del paciente:\n{e}")

    # def open_new_patient_dialog(self):
    #     dialog = NewPatientDialog(self)
    #     if dialog.exec_():
    #         self.clear_patient_tables()
    #         self.lineEditPatientID.clear()
    #         QMessageBox.information(
    #             self, "Nuevo paciente", "El paciente fue creado exitosamente.\nPor favor ingresa el ID del paciente para continuar.")

    # def open_new_patient_dialog(self):
    #     dialog = NewPatientDialog(self)
    #     if dialog.exec_():
    #         self.clear_patient_tables()
    #         self.lineEditPatientID.clear()
    #         QMessageBox.information(
    #             self, "Nuevo paciente", "El paciente fue creado exitosamente.\nPor favor ingresa el ID del paciente para continuar.")

    #         # After patient creation, create directory
    #         paciente_id = dialog.lineEditPacienteID.text().strip()  # Assuming this field exists
    #         cedula = dialog.lineEditCedula.text().strip()
    #         # Assume format DD/MM/YYYY
    #         fecha_nacimiento = dialog.lineEditFechaNacimiento.text().strip()

    #         if not (paciente_id and cedula and fecha_nacimiento):
    #             QMessageBox.warning(
    #                 self, "Missing data", "Cannot create patient folder: Missing ID, Cedula, or Date of Birth.")
    #             return

    #         # Clean date format if needed
    #         fecha_nacimiento_clean = fecha_nacimiento.replace(
    #             "/", "-")  # Safer for filenames

    #         folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
    #         pacientes_folder = os.path.join(".", "pacientes")
    #         full_path = os.path.join(pacientes_folder, folder_name)

    #         # Make sure the main ./pacientes/ folder exists
    #         os.makedirs(pacientes_folder, exist_ok=True)

    #         if os.path.exists(full_path):
    #             if SHOW_OVERWRITE_WARNING:
    #                 confirm = QMessageBox.question(
    #                     self,
    #                     "Directory Exists",
    #                     f"The folder {folder_name} already exists.\nDo you want to overwrite it?",
    #                     QMessageBox.Yes | QMessageBox.No
    #                 )
    #                 if confirm != QMessageBox.Yes:
    #                     return

    #             # Optionally clean it if you want to (os.rmdir, shutil.rmtree)
    #         try:
    #             os.makedirs(full_path, exist_ok=True)
    #         except Exception as e:
    #             QMessageBox.critical(
    #                 self, "Error", f"Could not create patient folder:\n{e}")

    def open_new_series_dialog(self):
        selected_row = self.tableWidgetPatients.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selecciona un paciente",
                                "Por favor selecciona un paciente primero.")
            return

        paciente_id = self.tableWidgetPatients.item(selected_row, 2).text()
        next_prueba_numero = self.get_next_prueba_numero(paciente_id)
        fecha_realizacion = QDate.currentDate()

        # Fetch the stored folder path
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT folder_path FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        patient_folder_path = row[0] if row else None

        dialog = NewMeasurementDialog(
            self,
            paciente_id=paciente_id,
            paciente_prueba_numero=next_prueba_numero,
            fecha_realizacion=fecha_realizacion
        )

        if patient_folder_path:
            dialog.patient_folder_path = patient_folder_path

        # if hasattr(self, "patient_folder_path"):
        #     dialog.patient_folder_path = self.patient_folder_path

        if dialog.exec_():
            self.load_series(paciente_id)

    # def open_new_series_dialog(self):
    #     selected_row = self.tableWidgetPatients.currentRow()
    #     if selected_row < 0:
    #         QMessageBox.warning(self, "Selecciona un paciente",
    #                             "Por favor selecciona un paciente primero.")
    #         return

    #     paciente_id = self.tableWidgetPatients.item(selected_row, 2).text()
    #     next_prueba_numero = self.get_next_prueba_numero(paciente_id)
    #     fecha_realizacion = QDate.currentDate()
    #     # prueba_contador_id = 1001
    #     # paciente_prueba_numero = 1

    #     dialog = NewMeasurementDialog(
    #         self,
    #         paciente_id=paciente_id,
    #         prueba_contador_id=prueba_contador_id,
    #         paciente_prueba_numero=next_prueba_numero,
    #         fecha_realizacion=fecha_realizacion
    #     )
    #     if dialog.exec_():
    #         paciente_id = dialog.inputPacienteID.text()
    #         self.load_series(paciente_id)

        # self.tableWidgetPatients.horizontalHeader().setVisible(False)
        # self.tableWidgetPatientsCheck.horizontalHeader().setVisible(False)
        # self.tableWidgetSeries.horizontalHeader().setVisible(False)
        # self.tableWidgetSeriesCheck.horizontalHeader().setVisible(False)

    # def on_tableWidgetPatients_cellClicked(self, row, column):
    #     paciente_id_item = self.tableWidgetPatients.item(row, 0)
    #     if paciente_id_item:
    #         paciente_id = paciente_id_item.text()
    #         self.lineEditPatientID.setText(paciente_id)
    #         self.load_patient_by_id(paciente_id)
    #         self.load_series(paciente_id)

    def on_tableWidgetPatients_cellClicked(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(row, 2)
        if not paciente_id_item:
            return

        paciente_id = paciente_id_item.text().strip()
        self.lineEditPatientID.setText(paciente_id)

        # This should fill in all patient fields (name, cedula, etc.)
        self.load_patient_by_id(paciente_id)

        # This loads the related series into the table
        self.load_series(paciente_id)

    # def generate_patient_report(self):
    #     patient_row = self.get_checked_row(self.tableWidgetPatientsCheck)
    #     series_row = self.get_checked_row(self.tableWidgetSeriesCheck)

    #     if patient_row == -1 or series_row == -1:
    #         QMessageBox.warning(self, "Advertencia",
    #                             "Selecciona un paciente y una serie.")
    #         return

    #     nombre = self.tableWidgetPatients.item(patient_row, 0).text()
    #     apellido = self.tableWidgetPatients.item(patient_row, 0).text()
    #     cedula = self.tableWidgetPatients.item(patient_row, 1).text()

    #     pac_id = self.tableWidgetSeries.item(series_row, 0).text()
    #     pac_cont_id = self.tableWidgetSeries.item(series_row, 1).text()
    #     pac_prue_num = self.tableWidgetSeries.item(series_row, 2).text()

    #     full_name = f"{nombre} {apellido}"

    #     if self.prefs.get("General", "suppress_warning", fallback="False") != "True":
    #         QMessageBox.information(
    #             self,
    #             "Confirmación de generación de informe",
    #             f'Estás a punto de crear un <b>{self.pushButtonGenerateReport.text()[8:]}</b> con los siguientes datos:<br><br>'
    #             f'Nombre:&nbsp;&nbsp;{full_name}<br>'
    #             f'Cédula:&nbsp;&nbsp;{cedula}<br><br>'
    #             f'Paciente ID:&nbsp;&nbsp;{pac_id}<br>'
    #             f'Prueba contador id:&nbsp;&nbsp;{pac_cont_id}<br>'
    #             f'Paciente prueba numero:&nbsp;&nbsp;{pac_prue_num}<br>'
    #         )

    #     simetria = self.tableWidgetSeries.item(
    #         series_row, 5).text().strip().lower()
    #     hombro = self.tableWidgetSeries.item(
    #         series_row, 6).text().strip().lower()

    #     include_both_shoulders = (
    #         simetria == "simetría bilateral" and hombro == "hombro ambos"
    #     )

    #     EXPORT_DIR = base_path('test_exports')
    #     output_path = os.path.join(
    #         EXPORT_DIR, f"reporte_paciente_{pac_id}.docx")

    #     self.progressBar.setValue(0)
    #     self.progressBar.setVisible(True)
    #     QApplication.processEvents()

    #     def task():
    #         ReportGenerator.generate(
    #             paciente_id=pac_id,
    #             output_path=output_path,
    #             prueba_contador_id=pac_cont_id,
    #             include_both_shoulders=include_both_shoulders,
    #             hombro_afectado=hombro,
    #             progress_callback=self.report_worker.signals.progress.emit  # ✅ pass emitter directly
    #         )
    #         return output_path

    # def task(progress_callback):
    #     ReportGenerator.generate(
    #         paciente_id=pac_id,
    #         output_path=output_path,
    #         prueba_contador_id=pac_cont_id,
    #         include_both_shoulders=include_both_shoulders,
    #         hombro_afectado=hombro,
    #         progress_callback=progress_callback
    #     )
    #     return output_path

    # # self.report_worker = Worker(task)
    # self.report_worker = Worker(task)
    # self.report_worker.signals.result.connect(self.on_report_finished)
    # self.report_worker.signals.error.connect(self.on_report_error)
    # self.report_worker.signals.progress.connect(self.progressBar.setValue)

    # self.threadpool.start(self.report_worker)

    # def generate_patient_report(self):
    #     # current_row = self.tableWidgetPatients.currentRow()
    #     # if current_row == -1:
    #     #     QMessageBox.warning(self, "Advertencia",
    #     #                         "No hay paciente seleccionado.")
    #     #     return

    #     patient_row = self.get_checked_row(self.tableWidgetPatientsCheck)
    #     series_row = self.get_checked_row(self.tableWidgetSeriesCheck)

    #     if patient_row == -1 or series_row == -1:
    #         QMessageBox.warning(self, "Advertencia",
    #                             "Selecciona un paciente y una serie.")
    #         return

    #     nombre = self.tableWidgetPatients.item(patient_row, 0).text()
    #     apellido = self.tableWidgetPatients.item(patient_row, 0).text()
    #     cedula = self.tableWidgetPatients.item(patient_row, 1).text()

    #     pac_id = self.tableWidgetSeries.item(series_row, 0).text()
    #     pac_cont_id = self.tableWidgetSeries.item(series_row, 1).text()
    #     pac_prue_num = self.tableWidgetSeries.item(series_row, 2).text()

    #     full_name = f"{nombre} {apellido}"

    #     if self.prefs.get("General", "suppress_warning", fallback="False") != "True":
    #         QMessageBox.information(
    #             self,
    #             "Confirmación de generación de informe",
    #             f'Estás a punto de crear un <b>{self.pushButtonGenerateReport.text()[8:]}</b> con los siguientes datos:<br><br>'
    #             f'Nombre:&nbsp;&nbsp;{full_name}<br>'
    #             f'Cédula:&nbsp;&nbsp;{cedula}<br><br>'
    #             f'Paciente ID:&nbsp;&nbsp;{pac_id}<br>'
    #             f'Prueba contador id:&nbsp;&nbsp;{pac_cont_id}<br>'
    #             f'Paciente prueba numero:&nbsp;&nbsp;{pac_prue_num}<br>'
    #         )

    #         paciente_id_item = self.tableWidgetPatients.item(
    #             patient_row, 0)
    #         prueba_contador_id_item = self.tableWidgetSeries.item(
    #             series_row, 1)

    #         if not paciente_id_item.text().strip() or not prueba_contador_id_item.text().strip():
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo obtener los IDs seleccionados.")
    #             return

    #         # paciente_id = paciente_id_item.text()
    #         # prueba_contador_id = prueba_contador_id_item.text()
    #         paciente_id = pac_id
    #         prueba_contador_id = pac_cont_id

    #         EXPORT_DIR = base_path('test_exports')
    #         print(EXPORT_DIR)
    #         output_path = os.path.join(
    #             EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")

    #         # Get simetria and hombro_afectado from the selected row
    #         simetria = self.tableWidgetSeries.item(
    #             series_row, 5).text().strip().lower()
    #         hombro = self.tableWidgetSeries.item(
    #             series_row, 6).text().strip().lower()

    #         # Check if both HI and HD should be plotted
    #         include_both_shoulders = (
    #             simetria == "simetría bilateral" and hombro == "hombro ambos"
    #         )

    #         # ReportGenerator.generate(
    #         #     paciente_id, output_path, prueba_contador_id,
    #         #     include_both_shoulders, hombro_afectado=hombro)

    #         self.progressBar.setValue(0)
    #         self.progressBar.setVisible(True)
    #         QApplication.processEvents()

    #         # Wrap your task
    #         def task():
    #             return self.run_report_generation(
    #                 paciente_id,
    #                 output_path,
    #                 prueba_contador_id,
    #                 include_both_shoulders,
    #                 hombro
    #             )

    #         self.report_worker = Worker(task)
    #         self.report_worker.signals.result.connect(self.on_report_finished)
    #         self.report_worker.signals.error.connect(self.on_report_error)
    #         self.report_worker.signals.progress.connect(
    #             self.progressBar.setValue)  # optional, if you emit progress

    #         self.threadpool.start(self.report_worker)

    # QMessageBox.information(self, "Confirmación de generación de informe",
    #                         f'Estas a punto de crear un <b>{self.pushButtonGenerateReport.text()[8:]}</b> con los siguientes datos:<br><br>'f'Nombre:&nbsp;&nbsp;{full_name}<br>'f'Cédula:&nbsp;&nbsp;{cedula}<br><br>'fPaciente ID: & nbsp
    #                         & nbsp
    #                         {pac_id}')

    # def on_report_finished(self, output_path):
    #     self.progressBar.setValue(100)
    #     QMessageBox.information(
    #         self, "Informe generado", f"✅ El informe ha sido guardado en:\n{output_path}")
    #     self.progressBar.setVisible(False)

    def on_report_finished(self, output_path):
        self.progressBar.setValue(100)
        self.progressBar.setVisible(False)

        msg = QMessageBox(self)
        msg.setWindowTitle("Informe generado")
        msg.setText(f"✅ El informe ha sido guardado en:\n{output_path}")
        msg.setIcon(QMessageBox.Information)

        ok_button = msg.addButton("OK", QMessageBox.AcceptRole)
        show_button = msg.addButton("Mostrar informe", QMessageBox.ActionRole)
        show_button.setMinimumWidth(180)
        msg.addButton(show_button, QMessageBox.ActionRole)

        msg.exec_()

        if msg.clickedButton() == show_button:
            QDesktopServices.openUrl(QUrl.fromLocalFile(output_path))

    def on_report_error(self, exception):
        self.progressBar.setVisible(False)
        QMessageBox.critical(
            self, "Error", f"Ocurrió un error:\n\n{exception}")

    # def edit_selected_series(self):
    #     selected_row = self.tableWidgetSeries.currentRow()
    #     if selected_row < 0:
    #         QMessageBox.warning(self, "Selecciona una prueba",
    #                             "Selecciona una prueba para editar.")
    #         return
    #     # Safely extract and parse responsable_id
    #     responsable_id_text = self.tableWidgetSeries.item(
    #         selected_row, 8).text()
    #     responsable_id = int(
    #         responsable_id_text) if responsable_id_text and responsable_id_text.isdigit() else None

    #     # Extract data from selected row
    #     prueba_data = {
    #         "paciente_id": int(self.tableWidgetSeries.item(selected_row, 0).text()),
    #         "prueba_contador_id": int(self.tableWidgetSeries.item(selected_row, 1).text()),
    #         "paciente_prueba_numero": int(self.tableWidgetSeries.item(selected_row, 2).text()),
    #         "fecha_realizacion": self.tableWidgetSeries.item(selected_row, 3).text(),
    #         "tipo": self.tableWidgetSeries.item(selected_row, 4).text(),
    #         "simetria": self.tableWidgetSeries.item(selected_row, 5).text(),
    #         "hombro_afectado": self.tableWidgetSeries.item(selected_row, 6).text(),
    #         "responsable_tipo": self.tableWidgetSeries.item(selected_row, 7).text(),
    #         "responsable_id": responsable_id
    #     }

    #     dialog = NewMeasurementDialog(
    #         self, edit_mode=True, prueba_data=prueba_data)

    #     # Inject patient folder path if available (fixes timestamp folder issue)
    #     if hasattr(self, "patient_folder_path"):
    #         dialog.patient_folder_path = self.patient_folder_path

    #     dialog.validate_file_count_border()

    #     if dialog.exec_():
    #         paciente_id = prueba_data["paciente_id"]
    #         self.load_series(paciente_id)

    # def open_series_from_table(self, row, column):
    #     prueba_contador_id = self.tableWidgetSeries.item(row, 0).text()

    #     from helpers.prueba_helpers import get_prueba_by_id
    #     db_choice = self.databaseComboBox.currentText() if hasattr(
    #         self, "databaseComboBox") else "SQLite"
    #     prueba_data = get_prueba_by_id(prueba_contador_id, db_choice=db_choice)

    #     if not prueba_data:
    #         QMessageBox.critical(
    #             self, "Error", f"No se pudo cargar la serie con ID {prueba_contador_id}")
    #         return

    #     dialog = NewMeasurementDialog(
    #         self, edit_mode=True, prueba_data=prueba_data)
    #     if dialog.exec_():
    #         paciente_id = prueba_data["paciente_id"]
    #         self.load_series(paciente_id)

    # def on_show_checked_patients(self):
    #     ids = self.get_checked_patient_ids()
    #     QMessageBox.information(
    #         self, "Selected Patients", f"IDs: {', '.join(ids)}")

    def on_checkbox_series_state_changed(self):
        selected_rows = []
        for row, checkbox in enumerate(self.series_checkboxes):
            if checkbox.isChecked():
                selected_rows.append(row)

        self.tableWidgetSeries.clearSelection()
        self.tableWidgetSeriesCheck.clearSelection()
        for row in selected_rows:
            self.tableWidgetSeries.selectRow(row)
            self.tableWidgetSeriesCheck.selectRow(row)

        self.update_series_selection_dependent_ui()

        # if len(selected_rows) >= 2:
        #     self.pushButtonGenerateReport.setText("Generar informe sumario")
        # else:
        #     self.pushButtonGenerateReport.setText("Generar informe de sesión")

        # self.update_series_selection_dependent_ui()

    def on_patient_row_clicked(self, row, column):
        self.tableWidgetPatients.selectRow(row)

        cell_widget = self.tableWidgetPatients.cellWidget(row, 0)
        if cell_widget:
            checkbox = cell_widget.findChild(QCheckBox)
            if checkbox:
                # Toggle checkbox state
                checkbox.setChecked(not checkbox.isChecked())

    # def select_patient_row(self, row):
    #     self.tableWidgetPatients.selectRow(row)

    def on_patient_checkbox_state_changed(self, row, state):
        # Uncheck all other checkboxes to enforce mutual exclusivity
        for i, cb in enumerate(self.patient_checkboxes):
            if i != row:
                cb.blockSignals(True)
                cb.setChecked(False)
                cb.blockSignals(False)

        # Select the corresponding row in tableWidgetPatients
        self.tableWidgetPatients.selectRow(row)

        # Get patient ID from the correct column (probably col 1)
        paciente_id = self.tableWidgetPatients.item(row, 2).text()

        # Load series for selected patient
        self.load_series(paciente_id)

    def update_series_selection_dependent_ui(self):
        rows = self.get_selected_series_rows()
        if len(rows) >= 2:
            self.pushButtonGenerateReport.setText("Generar informe sumario")
            self.pushButtonGenerateReport.setToolTip(
                "Crea un informe con múltiples series seleccionadas.")
        else:
            self.pushButtonGenerateReport.setText("Generar informe de sesión")
            self.pushButtonGenerateReport.setToolTip(
                "Crea un informe para la serie seleccionada.")

        # self.pushButtonGenerateReport.setText("Generar informe")
