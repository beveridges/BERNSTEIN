# -*- coding: utf-8 -*-
"""
Created on Tue Apr 15 17:49:40 2025

@author: Scott
"""

import os
from PyQt5.QtWidgets import (
    QDialog, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5 import uic

# CUSTOM
from database.data_loader import get_column_names_and_data
from database.db import get_connection
from dialogs.new_patient_dialog import NewPatientDialog
from dialogs.new_measurement_dialog import NewMeasurementDialog
from PyQt5.QtCore import QDate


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

    def search_patients(self):
        paciente_id = self.lineEditPatientID.text().strip()

        if not paciente_id:
            QMessageBox.warning(self, "Input Error",
                                "Please enter a Patient ID.")
            return

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT paciente_id, nombre, cedula, fecha_de_nacimiento
        FROM Pacientes
        WHERE paciente_id = %s
        """
        cursor.execute(query, (paciente_id,))
        results = cursor.fetchall()

        print("RESULTS:", results)  # DEBUG

        self.tableWidgetPatients.setRowCount(0)  # clear previous rows

        if not results:
            QMessageBox.information(
                self, "No Results", f"No patient found with ID: {paciente_id}")
        else:
            self.load_patients(results)  # fills the left-hand table
            # self.load_series(paciente_id)  #  optional: show test data
            # optional: fill top inputs
            self.load_patient_by_id(paciente_id)

        cursor.close()
        conn.close()

        # INITALLY FOCUS ON RETURNING PATIENT INFO AND NOT 'MEASUREMENT' INFO
        self.load_series(paciente_id)

    def load_patients(self, patients):
        self.tableWidgetPatients.setColumnCount(4)
        self.tableWidgetPatients.setHorizontalHeaderLabels([
            "Nombre", "Cédula", "Paciente ID", "Fecha de nacimiento"
        ])
        self.tableWidgetPatients.setRowCount(len(patients))

        for row, patient in enumerate(patients):
            self.tableWidgetPatients.setItem(
                row, 0, QTableWidgetItem(patient["nombre"]))
            self.tableWidgetPatients.setItem(
                row, 1, QTableWidgetItem(str(patient["cedula"])))
            self.tableWidgetPatients.setItem(
                row, 2, QTableWidgetItem(str(patient["paciente_id"])))
            self.tableWidgetPatients.setItem(
                row, 3, QTableWidgetItem(str(patient["fecha_de_nacimiento"])))

        # self.tableWidgetPatients.resizeColumnsToContents()

    def load_patient_by_id(self, paciente_id):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT paciente_id, nombre, cedula, fecha_de_nacimiento
        FROM Pacientes
        WHERE paciente_id = %s
        """
        cursor.execute(query, (paciente_id,))
        result = cursor.fetchone()

        if result:
            self.lineEditPatientName.setText(result["nombre"])
            self.lineEditCedula.setText(str(result["cedula"]))
            self.lineEditFechaNacimiento.setText(
                str(result["fecha_de_nacimiento"]))
        else:
            QMessageBox.warning(self, "No Result",
                                f"No patient found with ID: {paciente_id}")

        cursor.close()
        conn.close()

    def load_series(self, paciente_id):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, tipo, simetria, hombro_afectado, entidad_id, medico_id 
        FROM Pruebas
        WHERE paciente_id = %s
        ORDER BY fecha_realizacion DESC
        """
        cursor.execute(query, (paciente_id,))
        data = cursor.fetchall()
        cursor.close()
        conn.close()

        self.tableWidgetSeries.setRowCount(len(data))
        self.tableWidgetSeries.setColumnCount(10)
        self.tableWidgetSeries.setHorizontalHeaderLabels([
            "prueba_contador_id", "paciente_id", "paciente_prueba_numero", "fecha_realizacion", "tipo", "simetria", "hombro_afectado", "entidad_id", "medico_id", ""
        ])

        for row_idx, row in enumerate(data):
            self.tableWidgetSeries.setItem(
                row_idx, 0, QTableWidgetItem(str(row["prueba_contador_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 1, QTableWidgetItem(str(row["paciente_id"])))
            self.tableWidgetSeries.setItem(
                row_idx, 2, QTableWidgetItem(str(row["paciente_prueba_numero"])))
            self.tableWidgetSeries.setItem(
                row_idx, 3, QTableWidgetItem(row["fecha_realizacion"].strftime("%Y-%m-%d")))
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

            # Add checkbox to "Selected" column
            checkbox = QCheckBox()
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(checkbox)
            layout.setAlignment(checkbox, Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)
            self.tableWidgetSeries.setCellWidget(row_idx, 9, container)

        self.tableWidgetSeries.resizeColumnsToContents()

    def on_patient_selected(self, row, column):
        paciente_id_item = self.tableWidgetPatients.item(row, 2)  # ID column
        if paciente_id_item:
            paciente_id = paciente_id_item.text()
            self.load_series(paciente_id)

    def open_new_patient_dialog(self):
        dialog = NewPatientDialog(self)
        if dialog.exec_():  # modal dialog
            self.search_patients()

    def open_new_series_dialog(self):
        # Ensure a patient is selected from the left table
        selected_row = self.tableWidgetPatients.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Selecciona un paciente",
                                "Por favor selecciona un paciente primero.")
            return

        # Get patient data from the selected row
        paciente_id = self.tableWidgetPatients.item(
            selected_row, 2).text()  # assuming column 2 = patient ID
        fecha_realizacion = QDate.currentDate()

        # You can define or fetch the following however you wish:
        prueba_contador_id = 1001  # Example static/test value
        paciente_prueba_numero = 1  # You may want to query how many already exist

        # Launch dialog with patient context
        dialog = NewMeasurementDialog(
            self,
            paciente_id=paciente_id,
            prueba_contador_id=prueba_contador_id,
            paciente_prueba_numero=paciente_prueba_numero,
            fecha_realizacion=fecha_realizacion
        )
        if dialog.exec_():
            # Update the table if test was created
            paciente_id = dialog.inputPacienteID.text()
            self.load_series(paciente_id)  # Refresh right-hand side table
