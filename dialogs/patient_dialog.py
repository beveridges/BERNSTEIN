# -*- coding: utf-8 -*-
"""
PatientDialog class with dynamic column header visibility.
"""

import sqlite3
import os
from PyQt5.QtWidgets import (
    QDialog, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout, QMessageBox, QAbstractItemView
)
from PyQt5.QtWidgets import QComboBox
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtCore import QDateTime
from PyQt5 import uic

from database.data_loader import get_column_names_and_data
from database.db import get_connection
from dialogs.new_patient_dialog import NewPatientDialog
from dialogs.new_measurement_dialog import NewMeasurementDialog
from reports.generate_report import ReportGenerator

from utilities.path_utils import base_path


class PatientDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/PatientDialog.ui")
        uic.loadUi(ui_path, self)

        self.pushButtonExit.clicked.connect(self.close)
        self.pushButtonSearch.clicked.connect(self.search_patients)
        self.pushButtonCreate.clicked.connect(self.open_new_patient_dialog)
        self.pushButtonNewSeries.clicked.connect(self.open_new_series_dialog)
        self.pushButtonClearPatient.clicked.connect(self.clear_patient_tables)
        self.pushButtonDeletePatient.clicked.connect(
            self.delete_selected_patient)
        self.tableWidgetPatients.cellClicked.connect(
            self.on_tableWidgetPatients_cellClicked)
        self.pushButtonGenerateReport.clicked.connect(
            self.generate_patient_report)
        self.pushButtonDeleteSeries.clicked.connect(
            self.delete_selected_series)
        self.pushButtonEditSeries.clicked.connect(self.edit_selected_series)

        self.pushButtonEditPatient.clicked.connect(self.edit_selected_patient)
        self.tableWidgetPatients.cellDoubleClicked.connect(
            self.edit_selected_patient_from_row)

        self.lineEditPatientName.setReadOnly(True)
        self.lineEditCedula.setReadOnly(True)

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
        self.tableWidgetPatients.setColumnWidth(0, 120)  # ID
        self.tableWidgetPatients.setColumnWidth(1, 120)  # Patient ID
        self.tableWidgetPatients.setColumnWidth(2, 120)   # Test #
        self.tableWidgetPatients.setColumnWidth(3, 220)  # Date/time

        self.tableWidgetSeries.setColumnWidth(0, 120)  # ID
        self.tableWidgetSeries.setColumnWidth(0, 120)  # ID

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

    def search_patients(self):
        paciente_id = self.lineEditPatientID.text().strip()

        if not paciente_id:
            QMessageBox.warning(self, "Input Error",
                                "Please enter a Patient ID.")
            return

        conn = get_connection()
        conn.row_factory = sqlite3.Row  # for dict access
        cursor = conn.cursor()

        if paciente_id == "*":
            query = """
            SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
            FROM Pacientes
            ORDER BY paciente_id DESC
            """
            cursor.execute(query)
        else:
            query = """
            SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, creado AS created_at, actualizado AS updated_at
            FROM Pacientes
            WHERE paciente_id = ?
            """
            cursor.execute(query, (paciente_id,))

        results = cursor.fetchall()
        results = [dict(row) for row in results] if results else []

        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetPatients.horizontalHeader().setVisible(False)

        if not results:
            QMessageBox.information(
                self, "  No hay resultados", f"No se encontró ningún paciente con identificación: {paciente_id}")

        else:
            self.load_patients(results)
            self.tableWidgetPatients.horizontalHeader().setVisible(True)
            if paciente_id != "*":
                self.load_patient_by_id(paciente_id)
                self.load_series(paciente_id)

        cursor.close()
        conn.close()

    def load_patients(self, patients):
        self.tableWidgetPatients.setRowCount(0)
        if not patients:
            self.tableWidgetPatients.horizontalHeader().setVisible(False)
            return

        self.tableWidgetPatients.setColumnCount(6)
        self.tableWidgetPatients.setHorizontalHeaderLabels([
            "Nombre", "Cédula", "Paciente ID", "Fecha de nacimiento", "Creado", "Actualizado"
        ])
        self.tableWidgetPatients.setRowCount(len(patients))
        self.tableWidgetPatients.horizontalHeader().setVisible(True)

        for row, patient in enumerate(patients):
            self.tableWidgetPatients.setItem(
                row, 0, QTableWidgetItem(patient["nombre"]))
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

        # self.tableWidgetPatients.resizeColumnsToContents()

    # def load_patient_by_id(self, paciente_id):
    #     # conn, db_type = self.get_selected_connection()

    #     conn = get_connection()
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT nombre, cedula, fecha_de_nacimiento
    #     FROM Pacientes
    #     WHERE paciente_id = %s
    #     """
    #     cursor.execute(query if db_type == "mysql" else query.replace(
    #         "%s", "?"), (paciente_id,))
    #     result = cursor.fetchone()

    #     if db_type == "sqlite" and result:
    #         result = dict(result)

    #     if result:
    #         self.lineEditPatientName.setText(result["nombre"])
    #         self.lineEditCedula.setText(str(result["cedula"]))

    #         fecha_valor = result["fecha_de_nacimiento"]

    #         if fecha_valor:
    #             if isinstance(fecha_valor, (str, bytes)):
    #                 # SQLite: 'YYYY-MM-DD' as a string
    #                 parts = fecha_valor.split("-")
    #                 if len(parts) == 3:
    #                     year, month, day = map(int, parts)
    #                     self.lineEditFechaNacimiento.setDate(
    #                         QDate(year, month, day))
    #             else:
    #                 # MySQL: datetime.date object
    #                 self.lineEditFechaNacimiento.setDate(QDate(
    #                     fecha_valor.year,
    #                     fecha_valor.month,
    #                     fecha_valor.day
    #                 ))
    #         else:
    #             self.lineEditFechaNacimiento.clear()

    #     cursor.close()
    #     conn.close()

    from database.db import get_connection
    import sqlite3
    from PyQt5.QtCore import QDate

    def load_patient_by_id(self, paciente_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row  # Allows dictionary-style access
        cursor = conn.cursor()

        query = """
        SELECT nombre, cedula, fecha_de_nacimiento
        FROM Pacientes
        WHERE paciente_id = ?
        """
        cursor.execute(query, (paciente_id,))
        result = cursor.fetchone()

        if result:
            result = dict(result)
            self.lineEditPatientName.setText(result["nombre"])
            self.lineEditCedula.setText(str(result["cedula"]))

            fecha_valor = result["fecha_de_nacimiento"]

            if fecha_valor:
                if isinstance(fecha_valor, (str, bytes)):
                    # SQLite returns string: 'YYYY-MM-DD'
                    parts = fecha_valor.split("-")
                    if len(parts) == 3:
                        year, month, day = map(int, parts)
                        self.lineEditFechaNacimiento.setDate(
                            QDate(year, month, day))
                else:
                    # In case SQLite gives a date object (rare)
                    self.lineEditFechaNacimiento.setDate(QDate(
                        fecha_valor.year,
                        fecha_valor.month,
                        fecha_valor.day
                    ))
            else:
                self.lineEditFechaNacimiento.clear()

        cursor.close()
        conn.close()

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

    def load_series(self, paciente_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
        SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion,
               tipo, simetria, hombro_afectado, responsable_tipo, responsable_id
        FROM Pruebas
        WHERE paciente_id = ?
        ORDER BY fecha_realizacion DESC
        """
        cursor.execute(query, (paciente_id,))
        data = [dict(row) for row in cursor.fetchall()]
        cursor.close()
        conn.close()

        self.tableWidgetSeries.setRowCount(0)
        self.tableWidgetSeries.setHorizontalHeaderLabels([
            "prueba_contador_id", "paciente_id", "paciente_prueba_numero", "fecha_realizacion", "tipo",
            "simetria", "hombro_afectado", "responsable_tipo", "responsable_id"
        ])

        if not data:
            self.tableWidgetSeries.horizontalHeader().setVisible(False)
            return

        self.tableWidgetSeries.setRowCount(len(data))
        self.tableWidgetSeries.setColumnCount(9)
        self.tableWidgetSeries.horizontalHeader().setVisible(True)

        for row_idx, row in enumerate(data):
            self.tableWidgetSeries.setItem(
                row_idx, 0, QTableWidgetItem(str(row["prueba_contador_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 1, QTableWidgetItem(str(row["paciente_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

            # Format datetime if needed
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

        self.tableWidgetSeries.resizeColumnsToContents()

    def on_patient_selected(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(row, 2)
        if paciente_id_item:
            paciente_id = paciente_id_item.text()
            self.load_series(paciente_id)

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

            # Construct folder name
            folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento}"
            pacientes_folder = os.path.join(".", "pacientes")
            full_path = os.path.join(pacientes_folder, folder_name)

            os.makedirs(pacientes_folder, exist_ok=True)

            SHOW_OVERWRITE_WARNING = True  # ⬅️ Set to False if needed for testing

            if os.path.exists(full_path):
                if SHOW_OVERWRITE_WARNING:
                    confirm = QMessageBox.question(
                        self,
                        "Carpeta ya existe",
                        f"La carpeta {folder_name} ya existe.\n¿Deseas sobrescribirla?",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    if confirm != QMessageBox.Yes:
                        return

            try:
                os.makedirs(full_path, exist_ok=True)
                QMessageBox.information(self, "Nuevo paciente",
                                        f"✅ Carpeta creada: {folder_name}")
            except Exception as e:
                QMessageBox.critical(
                    self, "Error", f"No se pudo crear la carpeta del paciente:\n{e}")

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

        dialog = NewMeasurementDialog(
            self,
            paciente_id=paciente_id,
            paciente_prueba_numero=next_prueba_numero,
            fecha_realizacion=fecha_realizacion
        )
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

    def clear_patient_tables(self):
        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetSeries.setRowCount(0)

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

    def generate_patient_report(self):

        selected_patient_row = self.tableWidgetPatients.currentRow()
        selected_series_row = self.tableWidgetSeries.currentRow()

        if selected_patient_row < 0 or selected_series_row < 0:
            QMessageBox.warning(
                self,
                "Selección incompleta",
                "Por favor selecciona un paciente y una serie para generar el reporte."
            )
            return

        paciente_id = self.tableWidgetPatients.item(
            selected_patient_row, 2).text()
        prueba_contador_id = self.tableWidgetSeries.item(
            selected_series_row, 0).text()

        print(paciente_id)
        print(prueba_contador_id)

        # # Create output path
        # output_dir = os.path.abspath(os.path.join(
        #     os.path.dirname(__file__), "..", "output"))
        # os.makedirs(output_dir, exist_ok=True)
        # output_path = os.path.join(
        #     output_dir, f"reporte_paciente_{paciente_id}.docx")

        # self.pushButtonGenerateReport.setEnabled(False)

        # try:
        #     # Step 1: Load MOT data and metadata
        #     mot_data = extract_mot_files_from_db(int(prueba_contador_id))
        #     meta = get_prueba_metadata(int(prueba_contador_id))
        #     replacements = build_report_replacements(meta)

        #     # Step 2: Generate plots to memory buffers
        #     image_map = {
        #         "joint_range_hi": BytesIO(),
        #         "joint_range_hd": BytesIO(),
        #         "tiempo_permanencia": plot_tiempo_de_permanencia_grid(mot_data),
        #         "radar_plot_hi": plot_radar_sets_from_mot_data(mot_data, "HI", show_debug=False),
        #         "radar_plot_hd": plot_radar_sets_from_mot_data(mot_data, "HD", show_debug=False),
        #         "angle_velocity": plot_angle_velocity_grid(mot_data, show_debug=False),
        #         "angle_acceleration": plot_angle_acceleration_grid(mot_data, show_debug=False)
        #     }

        #     plot_all_motions_per_shoulder(
        #         mot_data, image_map["joint_range_hi"], "HI")
        #     plot_all_motions_per_shoulder(
        #         mot_data, image_map["joint_range_hd"], "HD")

        #     # Step 3: Apply to Word template
        #     template_path = os.path.abspath(os.path.join(
        #         os.path.dirname(
        #             __file__), "..", "reports", "templates", "informe_plantilla.docx"
        #     ))

        #     replace_placeholders(template_path, output_path,
        #                          replacements, image_map)

        #     QMessageBox.information(self, "Reporte generado",
        #                             f"Reporte guardado en:\n{output_path}")

        # except Exception as e:
        #     QMessageBox.critical(self, "Error al generar el reporte", str(e))
        # finally:
        #     self.pushButtonGenerateReport.setEnabled(True)

    # def generate_patient_report(self):
    #     selected_patient_row = self.tableWidgetPatients.currentRow()
    #     selected_series_row = self.tableWidgetSeries.currentRow()

    #     if selected_patient_row < 0 or selected_series_row < 0:
    #         QMessageBox.warning(
    #             self,
    #             "Selección incompleta",
    #             "Por favor selecciona un paciente y una serie para generar el reporte."
    #         )
    #         return

        paciente_id_item = self.tableWidgetPatients.item(
            selected_patient_row, 2)
        prueba_contador_id_item = self.tableWidgetSeries.item(
            selected_series_row, 0)

        # print(f"DEBUG: Selected patient row: {selected_patient_row}")
        # print(f"DEBUG: Selected series row: {selected_series_row}")
        # print(f"DEBUG: paciente_id_item: {paciente_id_item}")
        # print(f"DEBUG: prueba_contador_id_item: {prueba_contador_id_item}")

        if not paciente_id_item.text().strip() or not prueba_contador_id_item.text().strip():
            QMessageBox.critical(
                self, "Error", "No se pudo obtener los IDs seleccionados.")
            return

        paciente_id = paciente_id_item.text()
        prueba_contador_id = prueba_contador_id_item.text()

        # Now you can pass these to your report generation logic:
        # db_choice = self.databaseComboBox.currentText()

        # -----------------------------------------------
        # HARDCODE output path for now

        EXPORT_DIR = base_path('reports/templates')
        print(EXPORT_DIR)
        output_path = os.path.join(
            EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")

        ReportGenerator.generate(
            paciente_id, output_path, prueba_contador_id)

        # # Disable the button to prevent multiple clicks
        # self.pushButtonGenerateReport.setEnabled(False)

        # # # Hardcoded for testing
        # # paciente_id = "61"

        # # db_choice = self.databaseComboBox.currentText()

        # # Default save path for testing (saves automatically in /output/)
        # save_dir = os.path.abspath(os.path.join(
        #     os.path.dirname(__file__),
        #     "..",
        #     "output"
        # ))

        # # # ✅ Create output folder if it doesn't exist
        # os.makedirs(save_dir, exist_ok=True)

        # save_path = os.path.join(
        #     save_dir,
        #     f"reporte_paciente_{paciente_id}.docx"
        # )

        # try:
        #     ReportGenerator.generate(
        #         paciente_id, save_path, prueba_contador_id
        #     )
        #     QMessageBox.information(
        #         self, "Reporte generado", f"Reporte guardado en:\n{save_path}"
        #     )
        # except Exception as e:
        #     QMessageBox.critical(
        #         self, "Error al generar el reporte", str(e)
        #     )
        # finally:
        #     self.pushButtonGenerateReport.setEnabled(True)

        # ReportGenerator.generate(
        #     paciente_id, save_path, prueba_contador_id)

        # # --- OPTIONAL: Allow user to pick save location manually (uncomment to use) ---
        # # from PyQt5.QtWidgets import QFileDialog
        # # options = QFileDialog.Options()
        # # file_path, _ = QFileDialog.getSaveFileName(
        # #     self,
        # #     "Save Report As",
        # #     save_path,  # default filename
        # #     "Word Documents (*.docx);;All Files (*)",
        # #     options=options
        # # )
        # # if file_path:
        # #     save_path = file_path
        # # else:
        # #     self.pushButtonGenerateReport.setEnabled(True)
        # #     return  # User cancelled save dialog

        # try:
        #     ReportGenerator.generate(
        #         paciente_id, save_path, db_choice=db_choice
        #     )
        #     QMessageBox.information(
        #         self, "Report Generated", f"Report saved to:\n{save_path}"
        #     )

        #     # --- OPTIONAL: Open the file automatically after creation ---
        #     try:
        #         import subprocess
        #         subprocess.Popen(['start', '', save_path], shell=True)
        #     except Exception as open_err:
        #         print(f"Could not open the file automatically: {open_err}")

        # except Exception as e:
        #     QMessageBox.critical(
        #         self, "Error Generating Report", str(e)
        #     )

        # finally:
        #     # Always re-enable the button even if error happens
        #     self.pushButtonGenerateReport.setEnabled(True)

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
            f"¿Estás seguro de que deseas eliminar {len(selected_rows)} pacientes y todas sus series?",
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

            # # Delete associated series from DB
            # cursor.execute(
            #     "DELETE FROM Pruebas WHERE paciente_id = ?", (paciente_id,))
            # Delete patient record from DB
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

    def delete_selected_series(self):
        selected_items = self.tableWidgetSeries.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Selecciona una o más series",
                                "Por favor selecciona una o más series para eliminar.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirmar eliminación",
            "¿Estás seguro de que deseas eliminar las series seleccionadas? Esta acción no se puede deshacer.",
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
            self, "Eliminación completa", f"✅ {len(prueba_ids)} series eliminadas.")

    # def delete_selected_series(self):
    #     selected_items = self.tableWidgetSeries.selectedItems()
    #     if not selected_items:
    #         QMessageBox.warning(self, "Selecciona una o más series",
    #                             "Por favor selecciona una o más series para eliminar.")
    #         return

    #     confirm = QMessageBox.question(
    #         self,
    #         "Confirmar eliminación",
    #         "¿Estás seguro de que deseas eliminar las series seleccionadas? Esta acción no se puede deshacer.",
    #         QMessageBox.Yes | QMessageBox.No
    #     )
    #     if confirm != QMessageBox.Yes:
    #         return

    #     # Get unique row numbers
    #     selected_rows = list(set(item.row() for item in selected_items))

    #     prueba_ids = []
    #     folders_to_rename = []

    #     for row in selected_rows:
    #         prueba_id_item = self.tableWidgetSeries.item(
    #             row, 0)  # assumes column 0 has prueba_contador_id
    #         folder_item = self.tableWidgetSeries.item(
    #             row, 1)     # assumes column 1 has folder name

    #         if prueba_id_item:
    #             prueba_ids.append(prueba_id_item.text())
    #         if folder_item:
    #             folders_to_rename.append(folder_item.text())

    #     # Delete from DB
    #     conn = self.get_connection()
    #     cursor = conn.cursor()
    #     cursor.executemany(
    #         "DELETE FROM Pruebas WHERE prueba_contador_id = ?", [
    #             (pid,) for pid in prueba_ids]
    #     )
    #     conn.commit()
    #     conn.close()

    #     # Rename folders with underscore prefix
    #     for folder in folders_to_rename:
    #         full_path = os.path.join(".", "pacientes", folder)
    #         try:
    #             if os.path.exists(full_path):
    #                 folder_name = os.path.basename(full_path)
    #                 prefixed_path = os.path.join(
    #                     os.path.dirname(full_path), f"_{folder_name}")
    #                 os.rename(full_path, prefixed_path)
    #         except Exception as e:
    #             print(f"❌ Error renaming folder {full_path}: {e}")

    #     # Refresh series table
    #     paciente_id = self.lineEditPatientID.text()
    #     self.load_series(paciente_id)

    #     QMessageBox.information(
    #         self, "Eliminación completa", f"✅ {len(prueba_ids)} series eliminadas.")

    # def edit_selected_series(self):
    #     selected_row = self.tableWidgetSeries.currentRow()
    #     if selected_row < 0:
    #         QMessageBox.warning(self, "Selecciona una serie",
    #                             "Selecciona una serie primero.")
    #         return

    #     prueba_contador_id = self.tableWidgetSeries.item(
    #         selected_row, 0).text()

    #     from helpers.prueba_helpers import get_prueba_by_id
    #     db_choice = self.databaseComboBox.currentText() if hasattr(
    #         self, "databaseComboBox") else "SQLite"
    #     prueba_data = get_prueba_by_id(prueba_contador_id, db_choice=db_choice)
    #     # prueba_data = get_prueba_by_id(
    #     #     prueba_contador_id, db_choice=self.selected_db)

    #     if not prueba_data:
    #         QMessageBox.critical(
    #             self, "Error", f"No se pudo cargar la serie con ID {prueba_contador_id}")
    #         return

    #     dialog = NewMeasurementDialog(
    #         self, edit_mode=True, prueba_data=prueba_data)
    #     if dialog.exec_():
    #         paciente_id = prueba_data["paciente_id"]
    #         self.load_series(paciente_id)

    def edit_selected_series(self):
        selected_row = self.tableWidgetSeries.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selecciona una prueba",
                                "Selecciona una prueba para editar.")
            return
        # Safely extract and parse responsable_id
        responsable_id_text = self.tableWidgetSeries.item(
            selected_row, 8).text()
        responsable_id = int(
            responsable_id_text) if responsable_id_text and responsable_id_text.isdigit() else None

        # Extract data from selected row
        prueba_data = {
            "prueba_contador_id": int(self.tableWidgetSeries.item(selected_row, 0).text()),
            "paciente_id": int(self.tableWidgetSeries.item(selected_row, 1).text()),
            "paciente_prueba_numero": int(self.tableWidgetSeries.item(selected_row, 2).text()),
            "fecha_realizacion": self.tableWidgetSeries.item(selected_row, 3).text(),
            "tipo": self.tableWidgetSeries.item(selected_row, 4).text(),
            "simetria": self.tableWidgetSeries.item(selected_row, 5).text(),
            "hombro_afectado": self.tableWidgetSeries.item(selected_row, 6).text(),
            "responsable_tipo": self.tableWidgetSeries.item(selected_row, 7).text(),
            "responsable_id": responsable_id
        }

        print("Opening edit dialog with prueba_data:", prueba_data)

        dialog = NewMeasurementDialog(
            self, edit_mode=True, prueba_data=prueba_data)

        dialog.validate_file_count_border()

        if dialog.exec_():
            paciente_id = prueba_data["paciente_id"]
            self.load_series(paciente_id)

    def open_series_from_table(self, row, column):
        prueba_contador_id = self.tableWidgetSeries.item(row, 0).text()

        from helpers.prueba_helpers import get_prueba_by_id
        db_choice = self.databaseComboBox.currentText() if hasattr(
            self, "databaseComboBox") else "SQLite"
        prueba_data = get_prueba_by_id(prueba_contador_id, db_choice=db_choice)

        if not prueba_data:
            QMessageBox.critical(
                self, "Error", f"No se pudo cargar la serie con ID {prueba_contador_id}")
            return

        dialog = NewMeasurementDialog(
            self, edit_mode=True, prueba_data=prueba_data)
        if dialog.exec_():
            paciente_id = prueba_data["paciente_id"]
            self.load_series(paciente_id)

    # def unused_tableWidgetSeries_cellClicked(self, row, column):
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
    #     dialog.exec_()

    #     # Refresh after dialog closes
    #     paciente_id = prueba_data["paciente_id"]
    #     self.load_series(paciente_id)

    # def edit_selected_series(self):
    #     row = self.tableWidgetSeries.currentRow()
    #     if row < 0:
    #         QMessageBox.warning(self, "Selecciona una serie",
    #                             "Selecciona una serie para editar.")
    #         return

    #     prueba_data = {
    #         "prueba_contador_id": self.tableWidgetSeries.item(row, 0).text(),
    #         "folder_name": self.tableWidgetSeries.item(row, 1).text(),
    #         "paciente_id": self.tableWidgetSeries.item(row, 2).text(),
    #         "paciente_prueba_numero": self.tableWidgetSeries.item(row, 3).text(),
    #         "fecha_realizacion": self.tableWidgetSeries.item(row, 4).text(),
    #         "tipo": self.tableWidgetSeries.item(row, 5).text(),
    #         "simetria": self.tableWidgetSeries.item(row, 6).text(),
    #         "hombro_afectado": self.tableWidgetSeries.item(row, 7).text(),
    #         "archivo_medido": self.tableWidgetSeries.item(row, 8).text()
    #     }

    #     dialog = NewMeasurementDialog(
    #         self,
    #         edit_mode=True,
    #         prueba_data=prueba_data
    #     )
    #     dialog.exec_()

    # def delete_selected_series(self):
    #     selected_items = self.tableWidgetSeries.selectedItems()
    #     if not selected_items:
    #         QMessageBox.warning(self, "Selecciona una o más series",
    #                             "Por favor selecciona una o más series para eliminar.")
    #         return

    #     confirm = QMessageBox.question(
    #         self,
    #         "Confirmar eliminación",
    #         "¿Estás seguro de que deseas eliminar las series seleccionadas? Esta acción no se puede deshacer.",
    #         QMessageBox.Yes | QMessageBox.No
    #     )
    #     if confirm != QMessageBox.Yes:
    #         return

    #     # Get unique row numbers
    #     selected_rows = list(set(item.row() for item in selected_items))

    #     prueba_ids = []
    #     folders_to_delete = []

    #     for row in selected_rows:
    #         prueba_id_item = self.tableWidgetSeries.item(
    #             row, 0)  # assumes column 0 has prueba_contador_id
    #         # assumes column 1 or another has folder name
    #         folder_item = self.tableWidgetSeries.item(row, 1)

    #         if prueba_id_item:
    #             prueba_ids.append(prueba_id_item.text())

    #         if folder_item:
    #             folders_to_delete.append(folder_item.text())

    #     # 🔥 Delete from DB
    #     conn, _ = self.get_selected_connection()
    #     cursor = conn.cursor()
    #     cursor.executemany(
    #         "DELETE FROM Pruebas WHERE prueba_contador_id = ?", [
    #             (pid,) for pid in prueba_ids]
    #     )
    #     conn.commit()
    #     conn.close()

    #     # 🔥 Delete folders
    #     for folder in folders_to_delete:
    #         full_path = os.path.join(".", "pacientes", folder)
    #         try:
    #             import shutil
    #             if os.path.exists(full_path):
    #                 # shutil.rmtree(full_path)
    #                 if os.path.exists(full_path):

    #                     Acceptedfolder_name = os.path.basename(full_path)
    #                     prefixed_path = os.path.join(
    #                         os.path.dirname(full_path), f"_{folder_name}")
    #                     os.rename(full_path, prefixed_path)
    #         except Exception as e:
    #             print(f"❌ Error deleting folder {full_path}: {e}")

    #     # Refresh series table
    #     paciente_id = self.lineEditPatientID.text()
    #     self.load_series(paciente_id)

    #     QMessageBox.information(
    #         self, "Eliminación completa", f"✅ {len(prueba_ids)} series eliminadas.")

    # def delete_selected_series(self):
    #     selected_row = self.tableWidgetSeries.currentRow()
    #     if selected_row < 0:
    #         QMessageBox.warning(self, "Selecciona una serie",
    #                             "Por favor selecciona una serie primero.")
    #         return

    #     confirm = QMessageBox.question(
    #         self,
    #         "Confirmar eliminación",
    #         "¿Estás seguro de que deseas eliminar esta serie? Esta acción no se puede deshacer.",
    #         QMessageBox.Yes | QMessageBox.No
    #     )
    #     if confirm != QMessageBox.Yes:
    #         return

    #     prueba_contador_id = self.tableWidgetSeries.item(
    #         selected_row, 0).text()
    #     paciente_id = self.lineEditPatientID.text()

    #     # Get folder name (you must be storing it or able to rebuild it)
    #     serie_folder = self.tableWidgetSeries.item(
    #         selected_row, 1).text()  # or another column where it's stored

    #     # Delete from database
    #     conn, _ = self.get_selected_connection()
    #     cursor = conn.cursor()
    #     cursor.execute(
    #         "DELETE FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
    #     conn.commit()
    #     conn.close()

    #     # Delete folder from disk
    #     folder_root = os.path.join(".", "pacientes")
    #     matching_folders = []
    #     for root, dirs, files in os.walk(folder_root):
    #         for name in dirs:
    #             if name.startswith(f"{prueba_contador_id}_"):
    #                 matching_folders.append(os.path.join(root, name))
    #         break  # only top level

    #     for path in matching_folders:
    #         try:
    #             import shutil
    #             shutil.rmtree(path)
    #         except Exception as e:
    #             print(f"❌ Error deleting folder {path}: {e}")

    #     # Refresh the series list
    #     self.load_series(paciente_id)

    #     QMessageBox.information(self, "Serie eliminada",
    #                             "✅ La serie ha sido eliminada correctamente.")
