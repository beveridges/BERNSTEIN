import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtCore import QDate

from helpers.prueba_helpers import (
    get_next_prueba_contador_id,
    get_next_paciente_prueba_numero,
    insert_prueba,
    get_enum_options,
)


class NewMeasurementDialog(QDialog):
    def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/NewMeasurementDialog.ui")
        uic.loadUi(ui_path, self)

        self.selected_db = parent.databaseComboBox.currentText(
        ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

        self.inputTipo.addItems(get_enum_options("Pruebas", "tipo"))
        self.inputSimetria.addItems(get_enum_options("Pruebas", "simetria"))
        self.inputHombro.addItems(
            get_enum_options("Pruebas", "hombro_afectado"))

        # Store values or set them to the form
        if paciente_id:
            self.inputPacienteID.setText(str(paciente_id))
        if prueba_contador_id:
            self.inputContadorID.setText(str(prueba_contador_id))
        if paciente_prueba_numero:
            self.inputNumero.setText(str(paciente_prueba_numero))
        if fecha_realizacion:
            self.inputFecha.setDate(fecha_realizacion if isinstance(
                fecha_realizacion, QDate) else QDate.fromString(fecha_realizacion, "yyyy-MM-dd"))

        # Button connections
        self.btnUpload.clicked.connect(self.upload_file)
        self.buttonBox.accepted.connect(self.submit)
        self.buttonBox.rejected.connect(self.reject)

        self.uploaded_file = None  # placeholder

        self.btnCrearPrueba.clicked.connect(self.create_test_and_close)
        self.btnCancelar.clicked.connect(self.reject)

    def upload_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo", "", "Archivos CSV (*.csv);;Todos los archivos (*)")
        if file_path:
            self.uploaded_file = file_path
            QMessageBox.information(
                self, "Archivo cargado", f"Archivo seleccionado:\n{file_path}")
        else:
            self.uploaded_file = None

    def submit(self):
        try:
            paciente_id = self.inputPacienteID.text()

            prueba_contador_id = get_next_prueba_contador_id()
            paciente_prueba_numero = get_next_paciente_prueba_numero(
                paciente_id)

            tipo = self.inputTipo.currentText()
            simetria = self.inputSimetria.currentText()
            hombro = self.inputHombro.currentText()
            fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

            data = {
                "prueba_contador_id": prueba_contador_id,
                "paciente_id": paciente_id,
                "paciente_prueba_numero": paciente_prueba_numero,
                "fecha_realizacion": fecha_realizacion,
                "tipo": tipo,
                "simetria": simetria,
                "hombro_afectado": hombro,
                "archivo_medido": self.uploaded_file or None,
            }

            # insert_prueba(data)
            insert_prueba(data, db_choice=self.selected_db)

            QMessageBox.information(
                self, "Éxito", f"✅ Nueva serie registrada para paciente {paciente_id}")
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo registrar la serie:\n{str(e)}")

    def create_test_and_close(self):
        try:
            from helpers.prueba_helpers import (
                get_next_prueba_contador_id,
                get_next_paciente_prueba_numero,
                insert_prueba,
            )

            paciente_id = self.inputPacienteID.text()
            prueba_contador_id = get_next_prueba_contador_id()
            paciente_prueba_numero = get_next_paciente_prueba_numero(
                paciente_id)

            tipo = self.inputTipo.currentText()
            simetria = self.inputSimetria.currentText()
            hombro = self.inputHombro.currentText()
            fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

            data = {
                "prueba_contador_id": prueba_contador_id,
                "paciente_id": paciente_id,
                "paciente_prueba_numero": paciente_prueba_numero,
                "fecha_realizacion": fecha_realizacion,
                "tipo": tipo,
                "simetria": simetria,
                "hombro_afectado": hombro,
                "archivo_medido": self.uploaded_file or None,
            }

            # insert_prueba(data)
            insert_prueba(data, db_choice=self.selected_db)

            # Return the new prueba number to caller
            self.new_prueba_numero = paciente_prueba_numero
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"No se pudo crear la prueba:\n{str(e)}")
