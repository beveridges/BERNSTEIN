# -*- coding: utf-8 -*-
"""
PatientDialog class with dynamic column header visibility.
"""

import sqlite3
import os
from PyQt5.QtWidgets import (
    QDialog, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout, QMessageBox
)
from PyQt5.QtWidgets import QComboBox
from PyQt5.QtCore import Qt, QDate
from PyQt5 import uic

from database.data_loader import get_column_names_and_data
from database.db import get_connection
from dialogs.new_patient_dialog import NewPatientDialog
from dialogs.new_measurement_dialog import NewMeasurementDialog
from reports.generate_report import ReportGenerator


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
        self.tableWidgetPatients.cellClicked.connect(
            self.on_tableWidgetPatients_cellClicked)
        self.pushButtonGenerateReport.clicked.connect(
            self.generate_patient_report)

        self.databaseComboBox.addItems(["MySQL", "SQLite"])
        self.databaseComboBox.setCurrentText("SQLite")

    def get_selected_connection(self):
        db_choice = self.databaseComboBox.currentText()
        if db_choice == "MySQL":
            from database.db import get_connection
            return get_connection(), "mysql"
        else:
            conn = sqlite3.connect("./sqlite/bmcdatabase.db")
            conn.row_factory = sqlite3.Row
            return conn, "sqlite"

    def search_patients(self):
        paciente_id = self.lineEditPatientID.text().strip()

        if not paciente_id:
            QMessageBox.warning(self, "Input Error",
                                "Please enter a Patient ID.")
            return

        conn, db_type = self.get_selected_connection()
        cursor = conn.cursor()

        if paciente_id == "*":
            query = """
            SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, created_at, updated_at
            FROM Pacientes
            ORDER BY paciente_id DESC
            """
            cursor.execute(query)
        else:
            query = """
            SELECT paciente_id, nombre, cedula, fecha_de_nacimiento, created_at, updated_at
            FROM Pacientes
            WHERE paciente_id = %s
            """
            cursor.execute(query if db_type == "mysql" else query.replace(
                "%s", "?"), (paciente_id,))

        results = cursor.fetchall()
        if db_type == "sqlite":
            results = [dict(row) for row in results]

        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetPatients.horizontalHeader().setVisible(False)

        if not results:
            QMessageBox.information(
                self, "No Results", f"No patient found with ID: {paciente_id}")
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

        self.tableWidgetPatients.resizeColumnsToContents()

    # def load_patient_by_id(self, paciente_id):
    #     conn, db_type = self.get_selected_connection()
    #     cursor = conn.cursor()

    #     query = """
    #     SELECT paciente_id, nombre, cedula, fecha_de_nacimiento
    #     FROM Pacientes
    #     WHERE paciente_id = %s
    #     """
    #     cursor.execute(query if db_type == "mysql" else query.replace(
    #         "%s", "?"), (paciente_id,))
    #     result = cursor.fetchone()
    #     cursor.close()
    #     conn.close()

    #     if result:
    #         self.lineEditPatientName.setText(result["nombre"])
    #         self.lineEditCedula.setText(str(result["cedula"]))
    #         self.lineEditFechaNacimiento.setText(
    #             str(result["fecha_de_nacimiento"]))

    def load_patient_by_id(self, paciente_id):
        conn, db_type = self.get_selected_connection()
        cursor = conn.cursor()

        query = """
        SELECT nombre, cedula, fecha_de_nacimiento
        FROM Pacientes
        WHERE paciente_id = %s
        """
        cursor.execute(query if db_type == "mysql" else query.replace(
            "%s", "?"), (paciente_id,))
        result = cursor.fetchone()

        if db_type == "sqlite" and result:
            result = dict(result)

        if result:
            self.lineEditPatientName.setText(result["nombre"])
            self.lineEditCedula.setText(str(result["cedula"]))
            self.lineEditFechaNacimiento.setText(
                str(result["fecha_de_nacimiento"]))

        cursor.close()
        conn.close()

    def load_series(self, paciente_id):
        conn, db_type = self.get_selected_connection()
        cursor = conn.cursor()

        query = """
        SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, tipo, simetria, hombro_afectado, entidad_id, medico_id
        FROM Pruebas
        WHERE paciente_id = %s
        ORDER BY fecha_realizacion DESC
        """
        cursor.execute(query if db_type == "mysql" else query.replace(
            "%s", "?"), (paciente_id,))
        data = cursor.fetchall()
        if db_type == "sqlite":
            data = [dict(row) for row in data]
        cursor.close()
        conn.close()

        self.tableWidgetSeries.setRowCount(0)
        self.tableWidgetSeries.setHorizontalHeaderLabels([
            "prueba_contador_id", "paciente_id", "paciente_prueba_numero", "fecha_realizacion", "tipo",
            "simetria", "hombro_afectado", "entidad_id", "medico_id", ""
        ])

        if not data:
            self.tableWidgetSeries.horizontalHeader().setVisible(False)
            return

        self.tableWidgetSeries.setRowCount(len(data))
        self.tableWidgetSeries.setColumnCount(10)
        self.tableWidgetSeries.horizontalHeader().setVisible(True)

        for row_idx, row in enumerate(data):
            self.tableWidgetSeries.setItem(
                row_idx, 0, QTableWidgetItem(str(row["prueba_contador_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 1, QTableWidgetItem(str(row["paciente_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))

            fecha = row["fecha_realizacion"]
            if hasattr(fecha, "strftime"):
                fecha = fecha.strftime("%Y-%m-%d")
            self.tableWidgetSeries.setItem(row_idx, 1, QTableWidgetItem(fecha))

            self.tableWidgetSeries.setItem(
                row_idx, 4, QTableWidgetItem(row["tipo"]))
            self.tableWidgetSeries.setItem(
                row_idx, 5, QTableWidgetItem(row["simetria"]))
            self.tableWidgetSeries.setItem(
                row_idx, 6, QTableWidgetItem(row["hombro_afectado"]))
            self.tableWidgetSeries.setItem(
                row_idx, 7, QTableWidgetItem(str(row["entidad_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 8, QTableWidgetItem(str(row["medico_id"])))

            checkbox = QCheckBox()
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(checkbox)
            layout.setAlignment(checkbox, Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)
            self.tableWidgetSeries.setCellWidget(row_idx, 9, container)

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
            QMessageBox.information(
                self, "Nuevo paciente", "El paciente fue creado exitosamente.\nPor favor ingresa el ID del paciente para continuar.")

    def open_new_series_dialog(self):
        selected_row = self.tableWidgetPatients.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selecciona un paciente",
                                "Por favor selecciona un paciente primero.")
            return

        paciente_id = self.tableWidgetPatients.item(selected_row, 2).text()
        fecha_realizacion = QDate.currentDate()
        prueba_contador_id = 1001
        paciente_prueba_numero = 1

        dialog = NewMeasurementDialog(
            self,
            paciente_id=paciente_id,
            prueba_contador_id=prueba_contador_id,
            paciente_prueba_numero=paciente_prueba_numero,
            fecha_realizacion=fecha_realizacion
        )
        if dialog.exec_():
            paciente_id = dialog.inputPacienteID.text()
            self.load_series(paciente_id)

    def clear_patient_tables(self):
        self.tableWidgetPatients.setRowCount(0)
        self.tableWidgetSeries.setRowCount(0)

    def on_tableWidgetPatients_cellClicked(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(row, 0)
        if paciente_id_item:
            paciente_id = paciente_id_item.text()
            self.lineEditPatientID.setText(paciente_id)
            self.load_patient_by_id(paciente_id)
            self.load_series(paciente_id)

    def on_tableWidgetPatients_cellClicked(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(row, 0)
        if not paciente_id_item:
            return

        paciente_id = paciente_id_item.text().strip()
        self.lineEditPatientID.setText(paciente_id)

        # This should fill in all patient fields (name, cedula, etc.)
        self.load_patient_by_id(paciente_id)

        # 📊 This loads the related series into the table
        self.load_series(paciente_id)

    def generate_patient_report(self):
        # Disable the button to prevent multiple clicks
        self.pushButtonGenerateReport.setEnabled(False)

        # Hardcoded for testing
        paciente_id = "61"

        db_choice = self.databaseComboBox.currentText()

        # Default save path for testing (saves automatically in /output/)
        save_dir = os.path.abspath(os.path.join(
            os.path.dirname(__file__),
            "..",
            "output"
        ))

        # ✅ Create output folder if it doesn't exist
        os.makedirs(save_dir, exist_ok=True)

        save_path = os.path.join(
            save_dir,
            f"reporte_paciente_{paciente_id}.docx"
        )

        # --- OPTIONAL: Allow user to pick save location manually (uncomment to use) ---
        # from PyQt5.QtWidgets import QFileDialog
        # options = QFileDialog.Options()
        # file_path, _ = QFileDialog.getSaveFileName(
        #     self,
        #     "Save Report As",
        #     save_path,  # default filename
        #     "Word Documents (*.docx);;All Files (*)",
        #     options=options
        # )
        # if file_path:
        #     save_path = file_path
        # else:
        #     self.pushButtonGenerateReport.setEnabled(True)
        #     return  # User cancelled save dialog

        try:
            ReportGenerator.generate(
                paciente_id, save_path, db_choice=db_choice
            )
            QMessageBox.information(
                self, "Report Generated", f"Report saved to:\n{save_path}"
            )

            # --- OPTIONAL: Open the file automatically after creation ---
            try:
                import subprocess
                subprocess.Popen(['start', '', save_path], shell=True)
            except Exception as open_err:
                print(f"Could not open the file automatically: {open_err}")

        except Exception as e:
            QMessageBox.critical(
                self, "Error Generating Report", str(e)
            )

        finally:
            # Always re-enable the button even if error happens
            self.pushButtonGenerateReport.setEnabled(True)
