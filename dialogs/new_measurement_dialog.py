import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtCore import QDate
from PyQt5.QtCore import QTime, QDateTime
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QAbstractItemView, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout
from PyQt5.QtWidgets import QSizePolicy

from PyQt5.QtCore import Qt
# from PyQt5.QtWidgets import QAbstractItemView, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout


from helpers.prueba_helpers import (
    get_next_prueba_contador_id,
    get_next_paciente_prueba_numero,
    insert_prueba,
    get_enum_options,
    delete_prueba_by_id,
    get_current_fecha_realizacion,
)

from helpers.prueba_helpers import get_next_prueba_contador_id
from helpers.prueba_helpers import insert_mot_results


import datetime
import sqlite3


# from helpers.prueba_helpers import delete_prueba_by_id


class NewMeasurementDialog(QDialog):
    # def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None):

    def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/NewMeasurementDialog.ui")
        uic.loadUi(ui_path, self)

        self.edit_mode = edit_mode
        self.prueba_data = prueba_data
        self.paciente_id = paciente_id
        self.selected_db = parent.databaseComboBox.currentText(
        ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

        self.setWindowTitle(
            "Editar medición" if self.edit_mode else "Nueva medición")

        # Populate dropdowns
        self.inputTipo.addItems(get_enum_options(
            "Pruebas", "tipo", db_choice=self.selected_db))
        self.inputSimetria.addItems(get_enum_options(
            "Pruebas", "simetria", db_choice=self.selected_db))
        self.inputHombro.addItems(get_enum_options(
            "Pruebas", "hombro_afectado", db_choice=self.selected_db))

        if self.edit_mode and self.prueba_data:
            self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
            self.inputContadorID.setText(
                str(self.prueba_data["prueba_contador_id"]))
            self.inputNumero.setText(
                str(self.prueba_data["paciente_prueba_numero"]))

            dt = QDateTime.fromString(
                self.prueba_data["fecha_realizacion"], "yyyy-MM-dd HH:mm:ss")
            self.inputFecha.setDateTime(dt)

            self.inputTipo.setCurrentText(self.prueba_data["tipo"])
            self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
            self.inputHombro.setCurrentText(
                self.prueba_data["hombro_afectado"])
        else:
            if paciente_id:
                self.inputPacienteID.setText(str(paciente_id))

            if prueba_contador_id:
                self.inputContadorID.setText(str(prueba_contador_id))
            else:
                try:
                    contador_id = get_next_prueba_contador_id(self.selected_db)
                    self.inputContadorID.setText(str(contador_id))
                except Exception as e:
                    print(f"❌ Failed to get next contador ID: {e}")
                    self.inputContadorID.setText("1001")

            try:
                if not paciente_prueba_numero:
                    paciente_prueba_numero = get_next_paciente_prueba_numero(
                        self.inputPacienteID.text(), db_choice=self.selected_db)
                self.inputNumero.setText(str(paciente_prueba_numero))
            except Exception as e:
                print(f"❌ Failed to get next prueba number: {e}")
                self.inputNumero.setText("1")

            if fecha_realizacion:
                if isinstance(fecha_realizacion, QDateTime):
                    dt = fecha_realizacion
                elif isinstance(fecha_realizacion, QDate):
                    dt = QDateTime(fecha_realizacion, QTime.currentTime())
                else:
                    dt = QDateTime.fromString(
                        fecha_realizacion, "yyyy-MM-dd HH:mm:ss")
                self.inputFecha.setDateTime(dt)
            else:
                self.inputFecha.setDateTime(QDateTime.currentDateTime())

        # Connect signals
        self.btnUpload.clicked.connect(self.upload_file)
        self.buttonBox.accepted.connect(self.submit)
        self.buttonBox.rejected.connect(self.reject)
        self.btnGuardarPrueba.clicked.connect(self.submit)
        self.btnCancelar.clicked.connect(self.reject)
        self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

        self.uploaded_files = []
        self.tableUploadedFiles.setEditTriggers(
            QAbstractItemView.NoEditTriggers)

    # def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):
    #     super().__init__(parent)

    #     ui_path = os.path.join(os.path.dirname(
    #         __file__), "../uis/NewMeasurementDialog.ui")
    #     uic.loadUi(ui_path, self)

    #     self.edit_mode = edit_mode
    #     self.prueba_data = prueba_data
    #     self.paciente_id = paciente_id
    #     self.selected_db = parent.databaseComboBox.currentText(
    #     ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

    #     # Set dialog title
    #     self.setWindowTitle(
    #         "Editar medición" if self.edit_mode else "Nueva medición")

    #     # Populate dropdowns
    #     self.inputTipo.addItems(get_enum_options(
    #         "Pruebas", "tipo", db_choice=self.selected_db))
    #     self.inputSimetria.addItems(get_enum_options(
    #         "Pruebas", "simetria", db_choice=self.selected_db))
    #     self.inputHombro.addItems(get_enum_options(
    #         "Pruebas", "hombro_afectado", db_choice=self.selected_db))

    #     if self.edit_mode and self.prueba_data:
    #         self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
    #         self.inputContadorID.setText(
    #             str(self.prueba_data["prueba_contador_id"]))
    #         self.inputNumero.setText(
    #             str(self.prueba_data["paciente_prueba_numero"]))

    #         dt = QDateTime.fromString(
    #             self.prueba_data["fecha_realizacion"], "yyyy-MM-dd HH:mm:ss")
    #         self.inputFecha.setDateTime(dt)

    #         self.inputTipo.setCurrentText(self.prueba_data["tipo"])
    #         self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
    #         self.inputHombro.setCurrentText(
    #             self.prueba_data["hombro_afectado"])
    #     else:
    #         if paciente_id:
    #             self.inputPacienteID.setText(str(paciente_id))

    #         if prueba_contador_id:
    #             self.inputContadorID.setText(str(prueba_contador_id))
    #         else:
    #             try:
    #                 contador_id = get_next_prueba_contador_id(self.selected_db)
    #                 self.inputContadorID.setText(str(contador_id))
    #             except Exception as e:
    #                 print(f"❌ Failed to get next contador ID: {e}")
    #                 self.inputContadorID.setText("1001")

    #         try:
    #             if not paciente_prueba_numero:
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     self.inputPacienteID.text(), db_choice=self.selected_db)
    #             self.inputNumero.setText(str(paciente_prueba_numero))
    #         except Exception as e:
    #             print(f"❌ Failed to get next prueba number: {e}")
    #             self.inputNumero.setText("1")

    #         if fecha_realizacion:
    #             dt = fecha_realizacion if isinstance(fecha_realizacion, QDateTime) else QDateTime.fromString(
    #                 fecha_realizacion, "yyyy-MM-dd HH:mm:ss")
    #             self.inputFecha.setDateTime(dt)
    #         else:
    #             self.inputFecha.setDateTime(QDateTime.currentDateTime())

    #     # Setup buttons
    #     self.btnUpload.clicked.connect(self.upload_file)
    #     self.buttonBox.accepted.connect(self.submit)
    #     self.buttonBox.rejected.connect(self.reject)
    #     self.btnGuardarPrueba.clicked.connect(self.submit)
    #     self.btnCancelar.clicked.connect(self.reject)
    #     self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

    #     self.uploaded_files = []
    #     self.tableUploadedFiles.setEditTriggers(
    #         QAbstractItemView.NoEditTriggers)


# def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):
    #     super().__init__(parent)

    #     ui_path = os.path.join(os.path.dirname(
    #         __file__), "../uis/NewMeasurementDialog.ui")
    #     uic.loadUi(ui_path, self)

    #     self.edit_mode = edit_mode
    #     self.prueba_data = prueba_data
    #     self.paciente_id = paciente_id
    #     self.selected_db = parent.databaseComboBox.currentText(
    #     ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

    #     # Set dialog title
    #     self.setWindowTitle(
    #         "Editar medición" if self.edit_mode else "Nueva medición")

    #     # Populate dropdowns
    #     self.inputTipo.addItems(get_enum_options(
    #         "Pruebas", "tipo", db_choice=self.selected_db))
    #     self.inputSimetria.addItems(get_enum_options(
    #         "Pruebas", "simetria", db_choice=self.selected_db))
    #     self.inputHombro.addItems(get_enum_options(
    #         "Pruebas", "hombro_afectado", db_choice=self.selected_db))

    #     # Set values depending on mode
    #     if self.edit_mode and self.prueba_data:
    #         self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
    #         self.inputContadorID.setText(
    #             str(self.prueba_data["prueba_contador_id"]))
    #         self.inputNumero.setText(
    #             str(self.prueba_data["paciente_prueba_numero"]))
    #         # self.inputFecha.setDate(QDate.fromString(
    #         #     self.prueba_data["fecha_realizacion"], "yyyy-MM-dd"))
    #         self.inputFecha.setDateTime(QDateTime.fromString(
    #             self.prueba_data["fecha_realizacion"], "yyyy-MM-dd HH:mm:ss"))

    #         self.inputTipo.setCurrentText(self.prueba_data["tipo"])
    #         self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
    #         self.inputHombro.setCurrentText(
    #             self.prueba_data["hombro_afectado"])
    #     else:
    #         if paciente_id:
    #             self.inputPacienteID.setText(str(paciente_id))

    #         if prueba_contador_id:
    #             self.inputContadorID.setText(str(prueba_contador_id))
    #         else:
    #             try:
    #                 contador_id = get_next_prueba_contador_id(self.selected_db)
    #                 self.inputContadorID.setText(str(contador_id))
    #             except Exception as e:
    #                 print(f"❌ Failed to get next contador ID: {e}")
    #                 self.inputContadorID.setText("1001")

    #         try:
    #             if not paciente_prueba_numero:
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     self.inputPacienteID.text(), db_choice=self.selected_db)
    #             self.inputNumero.setText(str(paciente_prueba_numero))
    #         except Exception as e:
    #             print(f"❌ Failed to get next prueba number: {e}")
    #             self.inputNumero.setText("1")

    #         if fecha_realizacion:
    #             self.inputFecha.setDate(fecha_realizacion if isinstance(
    #                 fecha_realizacion, QDate) else QDate.fromString(fecha_realizacion, "yyyy-MM-dd"))
    #         else:
    #             self.inputFecha.setDate(QDate.currentDate())

    #     # Setup buttons
    #     self.btnUpload.clicked.connect(self.upload_file)
    #     self.buttonBox.accepted.connect(self.submit)
    #     self.buttonBox.rejected.connect(self.reject)
    #     # self.btnGuardarPrueba.clicked.connect(self.save_test_and_create_folder)
    #     self.btnGuardarPrueba.clicked.connect(self.submit)
    #     self.btnCancelar.clicked.connect(self.reject)
    #     self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

    #     self.uploaded_files = []
    #     self.tableUploadedFiles.setEditTriggers(
    #         QAbstractItemView.NoEditTriggers)

    # def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):
    #     super().__init__(parent)

    #     ui_path = os.path.join(os.path.dirname(
    #         __file__), "../uis/NewMeasurementDialog.ui")
    #     uic.loadUi(ui_path, self)

    #     self.edit_mode = edit_mode
    #     self.prueba_data = prueba_data
    #     self.paciente_id = paciente_id  # default if not overridden
    #     self.selected_db = parent.databaseComboBox.currentText(
    #     ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

    #     # Set dialog title dynamically
    #     if self.edit_mode:
    #         self.setWindowTitle("Editar medición")
    #     else:
    #         self.setWindowTitle("Nueva medición")

    #     # Load enum options
    #     self.inputTipo.addItems(get_enum_options(
    #         "Pruebas", "tipo", db_choice=self.selected_db))
    #     self.inputSimetria.addItems(get_enum_options(
    #         "Pruebas", "simetria", db_choice=self.selected_db))
    #     self.inputHombro.addItems(get_enum_options(
    #         "Pruebas", "hombro_afectado", db_choice=self.selected_db))

    #     # Set form values from prueba_data if editing
    #     if self.edit_mode and self.prueba_data:
    #         self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
    #         self.inputContadorID.setText(
    #             str(self.prueba_data["prueba_contador_id"]))
    #         self.inputNumero.setText(
    #             str(self.prueba_data["paciente_prueba_numero"]))
    #         self.inputFecha.setDate(QDate.fromString(
    #             self.prueba_data["fecha_realizacion"], "yyyy-MM-dd"))
    #         self.inputTipo.setCurrentText(self.prueba_data["tipo"])
    #         self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
    #         self.inputHombro.setCurrentText(
    #             self.prueba_data["hombro_afectado"])
    #     else:
    #         # Only set these if not in edit mode
    #         if paciente_id:
    #             self.inputPacienteID.setText(str(paciente_id))

    #         if prueba_contador_id:
    #             self.inputContadorID.setText(str(prueba_contador_id))
    #         else:
    #             try:
    #                 contador_id = get_next_prueba_contador_id(self.selected_db)
    #                 self.inputContadorID.setText(str(contador_id))
    #             except Exception as e:
    #                 print(f"❌ Failed to get next contador ID: {e}")
    #                 self.inputContadorID.setText("1001")

    #         try:
    #             if not paciente_prueba_numero:
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     self.inputPacienteID.text(), db_choice=self.selected_db)
    #             self.inputNumero.setText(str(paciente_prueba_numero))
    #         except Exception as e:
    #             print(f"❌ Failed to get next prueba number: {e}")
    #             self.inputNumero.setText("1")

    #         if fecha_realizacion:
    #             self.inputFecha.setDate(fecha_realizacion if isinstance(
    #                 fecha_realizacion, QDate) else QDate.fromString(fecha_realizacion, "yyyy-MM-dd"))
    #         else:
    #             self.inputFecha.setDate(QDate.currentDate())

    #     # Hook up UI events
    #     self.btnUpload.clicked.connect(self.upload_file)
    #     self.buttonBox.accepted.connect(self.submit)
    #     self.buttonBox.rejected.connect(self.reject)
    #     self.btnGuardarPrueba.clicked.connect(self.save_test_and_create_folder)
    #     self.btnCancelar.clicked.connect(self.reject)
    #     self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

    #     self.tableUploadedFiles.setEditTriggers(
    #         QAbstractItemView.NoEditTriggers)
    #     self.uploaded_files = []


# def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):

    #     super().__init__(parent)

    #     ui_path = os.path.join(os.path.dirname(
    #         __file__), "../uis/NewMeasurementDialog.ui")
    #     uic.loadUi(ui_path, self)

    #     self.edit_mode = edit_mode
    #     self.prueba_data = prueba_data
    #     self.paciente_id = paciente_id

    #     if self.edit_mode:
    #         self.setWindowTitle("Editar medición")
    #     else:
    #         self.setWindowTitle("Nueva medición")

    #     if self.edit_mode and self.prueba_data:
    #         self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
    #         self.inputContadorID.setText(
    #             str(self.prueba_data["prueba_contador_id"]))
    #         self.inputNumero.setText(
    #             str(self.prueba_data["paciente_prueba_numero"]))
    #         self.inputFecha.setDate(QDate.fromString(
    #             self.prueba_data["fecha_realizacion"], "yyyy-MM-dd"))
    #         self.inputTipo.setCurrentText(self.prueba_data["tipo"])
    #         self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
    #         self.inputHombro.setCurrentText(
    #             self.prueba_data["hombro_afectado"])

    #     self.selected_db = parent.databaseComboBox.currentText(
    #     ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

    #     self.inputTipo.addItems(get_enum_options(
    #         "Pruebas", "tipo", db_choice=self.selected_db))
    #     self.inputSimetria.addItems(get_enum_options(
    #         "Pruebas", "simetria", db_choice=self.selected_db))
    #     self.inputHombro.addItems(
    #         get_enum_options("Pruebas", "hombro_afectado", db_choice=self.selected_db))

    #     # Store values or set them to the form
    #     if paciente_id:
    #         self.inputPacienteID.setText(str(paciente_id))
    #     if prueba_contador_id:
    #         self.inputContadorID.setText(str(prueba_contador_id))
    #     if paciente_prueba_numero:
    #         self.inputNumero.setText(str(paciente_prueba_numero))
    #     if fecha_realizacion:
    #         self.inputFecha.setDate(fecha_realizacion if isinstance(
    #             fecha_realizacion, QDate) else QDate.fromString(fecha_realizacion, "yyyy-MM-dd"))

    #     # Button connections
    #     self.btnUpload.clicked.connect(self.upload_file)
    #     self.buttonBox.accepted.connect(self.submit)
    #     self.buttonBox.rejected.connect(self.reject)

    #     self.uploaded_file = None  # placeholder

    #     self.btnGuardarPrueba.clicked.connect(self.save_test_and_create_folder)
    #     self.btnCancelar.clicked.connect(self.reject)
    #     # self.textUploadedFiles.setReadOnly(True)
    #     self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

    #     # self.btnUpload.clicked.connect(self.upload_file)
    #     self.pushBorradatos.clicked.connect(self.clear_uploaded_files)
    #     self.tableUploadedFiles.setEditTriggers(
    #         QAbstractItemView.NoEditTriggers)

    #     self.uploaded_files = []

    #     prueba_contador_id = get_next_prueba_contador_id(self.selected_db)
    #     self.inputContadorID.setText(str(prueba_contador_id))

    #     # # fetch and display the incremented prueba number
    #     # paciente_prueba_numero = get_next_paciente_prueba_numero(
    #     #     self.paciente_id, db_choice=self.selected_db)
    #     # self.inputNumero.setText(str(paciente_prueba_numero))

    #     try:
    #         paciente_prueba_numero = get_next_paciente_prueba_numero(
    #             self.paciente_id, db_choice=self.selected_db)
    #     except Exception as e:
    #         print(f"❌ Failed to get next prueba number: {e}")
    #         paciente_prueba_numero = 1  # fallback

    #     self.inputNumero.setText(str(paciente_prueba_numero))

    #     if paciente_prueba_numero is not None:
    #         self.inputNumero.setText(str(paciente_prueba_numero))

    # def upload_file(self):
    #     file_paths, _ = QFileDialog.getOpenFileNames(
    #         self, "Seleccionar archivos", "", "Archivos MOT (*.mot);;Todos los archivos (*)")
    #     if file_paths:
    #         self.uploaded_files = file_paths
    #         self.populate_uploaded_files_table()
    #     else:
    #         self.uploaded_files = []

    # def upload_file(self):

    #     file_paths, _ = QFileDialog.getOpenFileNames(
    #         self,
    #         "Seleccionar archivos de movimiento",
    #         "",
    #         "Archivos .sto (*.mot);;Todos los archivos (*)"
    #     )

    #     if file_paths:
    #         for path in file_paths:
    #             if path not in self.uploaded_files:
    #                 self.uploaded_files.append(path)

    #         # Optional: show feedback or update UI
    #         QMessageBox.information(
    #             self,
    #             "Archivos cargados",
    #             f"{len(file_paths)} archivo(s) agregado(s) correctamente."
    #         )


    def upload_file(self):
        from PyQt5.QtWidgets import QFileDialog, QMessageBox

        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos de movimiento",
            "",
            "Archivos de movimiento (*.mot);;Todos los archivos (*)"
        )

        if file_paths:
            for path in file_paths:
                if path not in self.uploaded_files:
                    self.uploaded_files.append(path)

            self.populate_uploaded_files_table()  # 👈 this was missing
            QMessageBox.information(
                self,
                "Archivos cargados",
                f"{len(file_paths)} archivo(s) agregado(s) correctamente."
            )
        else:
            QMessageBox.information(
                self, "Sin selección", "No se seleccionaron archivos.")

    def submit(self):
        from helpers.prueba_helpers import insert_prueba, delete_prueba_by_id, get_next_prueba_contador_id, insert_mot_results
        import os
        from PyQt5.QtWidgets import QMessageBox

        paciente_id = self.inputPacienteID.text().strip()
        paciente_prueba_numero = int(self.inputNumero.text())
        fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        tipo = self.inputTipo.currentText()
        simetria = self.inputSimetria.currentText()
        hombro_afectado = self.inputHombro.currentText()
        selected_db = self.selected_db

        # Delete previous entry if editing
        if self.edit_mode and self.prueba_data:
            old_id = int(self.prueba_data.get("prueba_contador_id"))
            delete_prueba_by_id(old_id, selected_db)

            # Rename folder if it exists
            old_folder = self.prueba_data.get("folder_name")
            if old_folder:
                cedula = self.prueba_data.get("cedula", "")
                fecha_nacimiento = self.prueba_data.get("fecha_nacimiento", "")
                root_dir = os.path.join(
                    "pacientes", f"{paciente_id}_{cedula}_{fecha_nacimiento}")
                old_path = os.path.join(root_dir, old_folder)
                if os.path.exists(old_path):
                    os.rename(old_path, f"{old_path}_old")

        # Insert new Pruebas entry
        new_prueba_contador_id = get_next_prueba_contador_id(selected_db)
        new_data = {
            "prueba_contador_id": new_prueba_contador_id,
            "paciente_id": paciente_id,
            "paciente_prueba_numero": paciente_prueba_numero,
            "fecha_realizacion": fecha_realizacion,
            "tipo": tipo,
            "simetria": simetria,
            "hombro_afectado": hombro_afectado,
            "archivo_medido": None
        }

        insert_prueba(new_data, selected_db)

        # Optional: save .mot files to PruebaResultados
        if hasattr(self, "uploaded_files") and self.uploaded_files:
            insert_mot_results(
                prueba_contador_id=new_prueba_contador_id,
                tipo_movimiento=tipo,
                uploaded_files=self.uploaded_files,
                db_choice=selected_db
            )

            saved_names = [os.path.basename(f) for f in self.uploaded_files]
            message = "\n".join(saved_names)
            QMessageBox.information(
                self,
                "Resultados guardados",
                f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
            )
        else:
            QMessageBox.information(
                self, "Éxito", "Prueba guardada sin archivos .mot.")

        self.accept()

    # def submit(self):

    #     paciente_id = self.inputPacienteID.text().strip()
    #     paciente_prueba_numero = int(self.inputNumero.text())
    #     fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
    #     tipo = self.inputTipo.currentText()
    #     simetria = self.inputSimetria.currentText()
    #     hombro_afectado = self.inputHombro.currentText()
    #     selected_db = self.selected_db

    #     # Delete previous entry if editing
    #     if self.edit_mode and self.prueba_data:
    #         old_id = int(self.prueba_data.get("prueba_contador_id"))
    #         delete_prueba_by_id(old_id, selected_db)

    #         # Rename folder if it exists
    #         old_folder = self.prueba_data.get("folder_name")
    #         if old_folder:
    #             cedula = self.prueba_data.get("cedula", "")
    #             fecha_nacimiento = self.prueba_data.get("fecha_nacimiento", "")
    #             root_dir = os.path.join(
    #                 "pacientes", f"{paciente_id}_{cedula}_{fecha_nacimiento}")
    #             old_path = os.path.join(root_dir, old_folder)
    #             if os.path.exists(old_path):
    #                 os.rename(old_path, f"{old_path}_old")

    #     # Insert new entry
    #     new_prueba_contador_id = get_next_prueba_contador_id(selected_db)
    #     new_data = {
    #         "prueba_contador_id": new_prueba_contador_id,
    #         "paciente_id": paciente_id,
    #         "paciente_prueba_numero": paciente_prueba_numero,
    #         "fecha_realizacion": fecha_realizacion,
    #         "tipo": tipo,
    #         "simetria": simetria,
    #         "hombro_afectado": hombro_afectado,
    #         "archivo_medido": None  # Add logic if needed
    #     }

    #     insert_prueba(new_data, selected_db)
    #     QMessageBox.information(
    #         self, "Éxito", "Prueba guardada correctamente.")
    #     self.accept()

    # def submit(self):
    #     from helpers.prueba_helpers import insert_prueba, delete_prueba_by_id, get_next_prueba_contador_id
    #     import os
    #     from PyQt5.QtWidgets import QMessageBox

    #     paciente_id = self.inputPacienteID.text().strip()
    #     # paciente_prueba_numero = self.spinBoxNumero.value()
    #     paciente_prueba_numero = int(self.inputNumero.text())

    #     # fecha_realizacion = self.dateFechaRealizacion.date().toString("yyyy-MM-dd")
    #     # fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #     fecha_realizacion = get_current_fecha_realizacion(
    #         self.inputFecha.date())

    #     tipo = self.inputTipo.currentText()
    #     simetria = self.inputSimetria.currentText()
    #     hombro_afectado = self.inputHombro.currentText()

    #     # # --- DELETE OLD ENTRY AND FOLDER IF EDITING ---
    #     # if hasattr(self, "prueba_data") and self.prueba_data:
    #     #     old_id = self.prueba_data.get("prueba_contador_id")
    #     #     delete_prueba_by_id(old_id)

    #     print("👀 Checking prueba_data before delete:", self.prueba_data)
    #     if hasattr(self, "prueba_data") and self.prueba_data:
    #         old_id = int(self.prueba_data.get("prueba_contador_id"))
    #         selected_db = self.parent().databaseComboBox.currentText()
    #         print(f"🔥 Calling delete_prueba_by_id({old_id}, {selected_db})")
    #         delete_prueba_by_id(old_id, selected_db)

    #         # Rename old folder
    #         old_folder = self.prueba_data.get("folder_name")
    #         if old_folder:
    #             cedula = self.prueba_data.get("cedula")
    #             fecha_nacimiento = self.prueba_data.get("fecha_nacimiento")
    #             root_dir = os.path.join(
    #                 "pacientes", f"{paciente_id}_{cedula}_{fecha_nacimiento}")
    #             old_path = os.path.join(root_dir, old_folder)
    #             if os.path.exists(old_path):
    #                 os.rename(old_path, f"{old_path}_old")

    #     # --- INSERT NEW ENTRY ---
    #     new_prueba_contador_id = get_next_prueba_contador_id()
    #     new_data = {
    #         "prueba_contador_id": new_prueba_contador_id,
    #         "paciente_id": paciente_id,
    #         "paciente_prueba_numero": paciente_prueba_numero,
    #         "fecha_realizacion": fecha_realizacion,
    #         "tipo": tipo,
    #         "simetria": simetria,
    #         "hombro_afectado": hombro_afectado,
    #         # You can add entidad_id, medico_id, archivo_medido here too if needed
    #     }

    #     insert_prueba(new_data)
    #     QMessageBox.information(
    #         self, "Éxito", "Prueba guardada correctamente.")
    #     self.accept()

    # def submit(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime
    #         import sqlite3
    #         import os

    #         paciente_id = self.inputPacienteID.text().strip()
    #         paciente_prueba_numero = int(self.inputNumero.text())
    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #         tipo = self.inputTipo.currentText()
    #         simetria = self.inputSimetria.currentText()
    #         hombro = self.inputHombro.currentText()

    #         if self.edit_mode and self.prueba_data:
    #             # Step 1: Delete old DB record
    #             old_prueba_id = self.prueba_data.get("prueba_contador_id")
    #             old_folder_name = self.prueba_data.get("folder_name")

    #             try:
    #                 conn = sqlite3.connect(
    #                     "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #                 cursor = conn.cursor()
    #                 cursor.execute(
    #                     "DELETE FROM Pruebas WHERE prueba_contador_id = ?", (old_prueba_id,))
    #                 conn.commit()
    #                 conn.close()
    #             except Exception as e:
    #                 QMessageBox.warning(
    #                     self, "Error", f"❌ Error deleting previous record:\n{e}")

    #             # Step 2: Rename old folder
    #             try:
    #                 conn = sqlite3.connect(
    #                     "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #                 cursor = conn.cursor()
    #                 cursor.execute(
    #                     "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #                 row = cursor.fetchone()
    #                 cursor.close()
    #                 conn.close()

    #                 if row:
    #                     cedula = str(row[0])
    #                     fecha_nacimiento = str(row[1]).split(" ")[0]
    #                     root_dir = os.path.join(
    #                         "pacientes", f"{paciente_id}_{cedula}_{fecha_nacimiento}")
    #                     old_folder_path = os.path.join(
    #                         root_dir, old_folder_name)
    #                     if os.path.exists(old_folder_path):
    #                         os.rename(old_folder_path,
    #                                   old_folder_path + "_old")
    #             except Exception as e:
    #                 print(f"⚠️ Could not rename folder: {e}")

    #             # Step 3: Insert new version
    #             new_prueba_id = get_next_prueba_contador_id(self.selected_db)
    #             data = {
    #                 "prueba_contador_id": new_prueba_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": self.prueba_data.get("archivo_medido", None)
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             QMessageBox.information(
    #                 self, "Editado", "✅ Medición actualizada como nueva versión.")
    #             self.accept()
    #             return

    #         # ➕ New entry case
    #         for file_path in self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 db_choice=self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id, db_choice=self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": file_path,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #         QMessageBox.information(
    #             self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo guardar:\n{str(e)}")

    # def submit(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #             update_prueba
    #         )

    #         paciente_id = self.inputPacienteID.text()
    #         paciente_prueba_numero = int(self.inputNumero.text())
    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #         tipo = self.inputTipo.currentText()
    #         simetria = self.inputSimetria.currentText()
    #         hombro = self.inputHombro.currentText()

    #         if self.edit_mode:
    #             prueba_contador_id = int(self.inputContadorID.text())

    #             data = {
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": self.prueba_data.get("archivo_medido", None)
    #             }

    #             update_prueba(prueba_contador_id, data,
    #                           db_choice=self.selected_db)

    #             QMessageBox.information(
    #                 self, "Editado", "✅ Medición actualizada.")
    #             self.accept()
    #             return  # 🔒 PREVENT FALL-THROUGH TO INSERT

    #         # ⬇️ New entry case
    #         for file_path in self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 db_choice=self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id, db_choice=self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": file_path,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             # Delete old row
    #             delete_prueba_by_id(
    #                 self.prueba_data["prueba_contador_id"], db_choice=self.selected_db)

    #         QMessageBox.information(
    #             self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo guardar:\n{str(e)}")

    # def submit(self):
    #     try:
    #         from helpers.prueba_helpers import insert_prueba, update_prueba
    #         import sqlite3
    #         import datetime
    #         import os

    #         paciente_id = self.inputPacienteID.text()
    #         paciente_prueba_numero = self.inputNumero.text()
    #         prueba_contador_id = self.inputContadorID.text()
    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()
    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "MOVIMIENTOS NETOS": "MN"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB"
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA"
    #         }

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         # 🔁 Rename folder if this is an edit
    #         if self.edit_mode and self.prueba_data.get("folder_name"):
    #             conn = sqlite3.connect(
    #                 "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #             cursor = conn.cursor()
    #             cursor.execute(
    #                 "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #             row = cursor.fetchone()
    #             conn.close()

    #             if row:
    #                 cedula = row[0]
    #                 fecha_nacimiento = str(row[1]).split(" ")[0]
    #             else:
    #                 cedula = "000000000"
    #                 fecha_nacimiento = "1900-01-01"

    #             root_dir = os.path.join(
    #                 ".", "pacientes", f"{paciente_id}_{cedula}_{fecha_nacimiento}")
    #             old_folder_name = self.prueba_data["folder_name"]
    #             old_folder_path = os.path.join(root_dir, old_folder_name)

    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             new_folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{timestamp}"
    #             new_folder_path = os.path.join(root_dir, new_folder_name)

    #             if old_folder_path != new_folder_path and os.path.exists(old_folder_path):
    #                 os.rename(old_folder_path, new_folder_path)

    #         # Build data dictionary for DB update/insert
    #         data = {
    #             "prueba_contador_id": prueba_contador_id,
    #             "paciente_id": paciente_id,
    #             "paciente_prueba_numero": paciente_prueba_numero,
    #             "fecha_realizacion": fecha_realizacion,
    #             "tipo": tipo,
    #             "simetria": simetria,
    #             "hombro_afectado": hombro,
    #             "archivo_medido": None  # Optional: handle uploaded file
    #         }

    #         if self.edit_mode:
    #             update_prueba(data, db_choice=self.selected_db)
    #         else:
    #             insert_prueba(data, db_choice=self.selected_db)

    #         QMessageBox.information(
    #             self, "Éxito", "✅ La medición ha sido guardada exitosamente.")
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo guardar la medición:\n{str(e)}")

    # def submit(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #             update_prueba
    #         )

    #         paciente_id = self.inputPacienteID.text()
    #         paciente_prueba_numero = int(self.inputNumero.text())
    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #         tipo = self.inputTipo.currentText()
    #         simetria = self.inputSimetria.currentText()
    #         hombro = self.inputHombro.currentText()

    #         if self.edit_mode:
    #             prueba_contador_id = int(self.inputContadorID.text())

    #             data = {
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": self.prueba_data.get("archivo_medido", None)
    #             }

    #             update_prueba(prueba_contador_id, data,
    #                           db_choice=self.selected_db)

    #             QMessageBox.information(
    #                 self, "Editado", "✅ Medición actualizada.")
    #             self.accept()
    #             return

    #         # New entry case (not edit mode)
    #         for file_path in self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 db_choice=self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id, db_choice=self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": file_path,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #         QMessageBox.information(
    #             self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo guardar:\n{str(e)}")

    # def submit(self):
    #     try:
    #         paciente_id = self.inputPacienteID.text()

    #         tipo = self.inputTipo.currentText()
    #         simetria = self.inputSimetria.currentText()
    #         hombro = self.inputHombro.currentText()
    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         for file_path in self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 db_choice=self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id, db_choice=self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": file_path,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #         QMessageBox.information(
    #             self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    def create_test_and_close(self):
        try:
            from helpers.prueba_helpers import (
                get_next_prueba_contador_id,
                get_next_paciente_prueba_numero,
                insert_prueba,
            )

            paciente_id = self.inputPacienteID.text()

            # Raw user selections
            tipo_raw = self.inputTipo.currentText()
            simetria_raw = self.inputSimetria.currentText()
            hombro_raw = self.inputHombro.currentText()

            # Mapping full Spanish names to short codes
            tipo_map = {
                "Mover-Levantar": "ML",
                "Flexión-Extensión": "FE",
            }
            simetria_map = {
                "Simetría Lateral": "ST",
                "Simetría Bilateral": "SB",
            }
            hombro_map = {
                "Hombro Derecho": "HD",
                "Hombro Izquierdo": "HI",
                "Hombro Ambos": "HA",
            }

            # Translate to short codes
            tipo = tipo_map.get(tipo_raw, tipo_raw)
            simetria = simetria_map.get(simetria_raw, simetria_raw)
            hombro = hombro_map.get(hombro_raw, hombro_raw)

            # fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
            # fecha_realizacion = get_current_fecha_realizacion(
            #     self.inputFecha.date())

            fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")

            for file_path in self.uploaded_files:
                prueba_contador_id = get_next_prueba_contador_id()
                paciente_prueba_numero = get_next_paciente_prueba_numero(
                    paciente_id)

                data = {
                    "prueba_contador_id": prueba_contador_id,
                    "paciente_id": paciente_id,
                    "paciente_prueba_numero": paciente_prueba_numero,
                    "fecha_realizacion": fecha_realizacion,
                    "tipo": tipo,
                    "simetria": simetria,
                    "hombro_afectado": hombro,
                    "archivo_medido": file_path,
                }

                insert_prueba(data, db_choice=self.selected_db)

                # ✅ After inserting, create prueba folder
                timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"

                pacientes_dir = os.path.join(
                    ".", "pacientes", str(paciente_id))
                full_prueba_folder = os.path.join(pacientes_dir, folder_name)

                os.makedirs(pacientes_dir, exist_ok=True)
                os.makedirs(full_prueba_folder, exist_ok=True)

            self.new_prueba_numero = paciente_prueba_numero
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo crear las pruebas:\n{str(e)}")

    def clear_uploaded_files(self):
        selected_rows = sorted(set(
            index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)
        for row in selected_rows:
            filepath = self.uploaded_files[row]
            self.uploaded_files.remove(filepath)
            self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     rows_to_delete = []

    #     for row in range(self.tableUploadedFiles.rowCount()):
    #         cell_widget = self.tableUploadedFiles.cellWidget(
    #             row, 1)  # Checkbox is in column 1
    #         if cell_widget:
    #             checkbox = cell_widget.findChild(QCheckBox)
    #             if checkbox and checkbox.isChecked():
    #                 rows_to_delete.append(row)

    #     # Delete rows starting from the bottom to avoid index shifting
    #     for row in reversed(rows_to_delete):
    #         self.tableUploadedFiles.removeRow(row)
    #         if row < len(self.uploaded_files):
    #             del self.uploaded_files[row]

    def populate_uploaded_files_table(self):
        # from PyQt5.QtWidgets import QTableWidgetItem

        self.tableUploadedFiles.setRowCount(len(self.uploaded_files))
        self.tableUploadedFiles.setColumnCount(0)
        self.tableUploadedFiles.setHorizontalHeaderLabels(["Archivo"])
        self.tableUploadedFiles.setMinimumWidth(800)
        self.tableUploadedFiles.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.tableUploadedFiles.setColumnWidth(0, 780)

        # self.tableUploadedFiles.horizontalHeader().setStretchLastSection(True)

        # self.tableUploadedFiles.setColumnCount(1)
        # self.tableUploadedFiles.setColumnWidth(
        #     0, self.tableUploadedFiles.viewport().width())

        for row_idx, file_path in enumerate(self.uploaded_files):
            filename_item = QTableWidgetItem(os.path.basename(file_path))
            filename_item = QTableWidgetItem(file_path)
            filename_item.setToolTip(file_path)
            self.tableUploadedFiles.setItem(row_idx, 0, filename_item)

        # Delay the column width setting until the table is rendered
        # QTimer.singleShot(0, lambda: self.tableUploadedFiles.setColumnWidth(
        #     0, self.tableUploadedFiles.viewport().width()))

    # def populate_uploaded_files_table(self):
    #     from PyQt5.QtWidgets import QTableWidgetItem

    #     self.tableUploadedFiles.setRowCount(len(self.uploaded_files))
    #     self.tableUploadedFiles.setColumnCount(1)
    #     self.tableUploadedFiles.setHorizontalHeaderLabels(["Archivo"])

    #     for row_idx, file_path in enumerate(self.uploaded_files):
    #         filename_item = QTableWidgetItem(os.path.basename(file_path))
    #         self.tableUploadedFiles.setItem(row_idx, 0, filename_item)

    # def populate_uploaded_files_table(self):
    #     self.tableUploadedFiles.setRowCount(0)

    #     for file_path in self.uploaded_files:
    #         row_position = self.tableUploadedFiles.rowCount()
    #         self.tableUploadedFiles.insertRow(row_position)

    #         file_name = os.path.basename(file_path)
    #         item = QTableWidgetItem(file_name)
    #         item.setFlags(item.flags() ^ Qt.ItemIsEditable)  # Make read-only
    #         self.tableUploadedFiles.setItem(row_position, 0, item)

    #         checkbox = QCheckBox()
    #         widget = QWidget()
    #         layout = QHBoxLayout(widget)
    #         layout.addWidget(checkbox)
    #         layout.setAlignment(Qt.AlignCenter)
    #         layout.setContentsMargins(0, 0, 0, 0)
    #         widget.setLayout(layout)
    #         self.tableUploadedFiles.setCellWidget(row_position, 1, widget)

    def save_test_and_create_folder(self):
        import os
        import datetime
        from PyQt5.QtWidgets import QMessageBox
        from helpers.prueba_helpers import insert_prueba, get_next_prueba_contador_id, get_next_paciente_prueba_numero, insert_mot_results

        paciente_id = self.inputPacienteID.text().strip()
        fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        tipo = self.inputTipo.currentText()
        simetria = self.inputSimetria.currentText()
        hombro_afectado = self.inputHombro.currentText()
        selected_db = self.selected_db

        if not self.uploaded_files:
            QMessageBox.warning(
                self, "Faltan archivos", "Por favor, suba al menos un archivo .mot o .sto.")
            return

        saved_names = []

        for file_path in self.uploaded_files:
            new_prueba_contador_id = get_next_prueba_contador_id(selected_db)
            paciente_prueba_numero = get_next_paciente_prueba_numero(
                paciente_id, db_choice=selected_db)
            archivo_medido = os.path.basename(file_path)

            # Insert Pruebas row
            insert_prueba({
                "prueba_contador_id": new_prueba_contador_id,
                "paciente_id": paciente_id,
                "paciente_prueba_numero": paciente_prueba_numero,
                "fecha_realizacion": fecha_realizacion,
                "tipo": tipo,
                "simetria": simetria,
                "hombro_afectado": hombro_afectado,
                "archivo_medido": archivo_medido
            }, db_choice=selected_db)

            # Copy file to patient folder
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            folder_name = f"{tipo}_{simetria}_{hombro_afectado}_{timestamp}"
            target_folder = os.path.join("pacientes", paciente_id, folder_name)
            os.makedirs(target_folder, exist_ok=True)

            dest_path = os.path.join(target_folder, archivo_medido)
            try:
                with open(file_path, 'rb') as src, open(dest_path, 'wb') as dst:
                    dst.write(src.read())
            except Exception as e:
                print(f"❌ Error copying {file_path} → {dest_path}: {e}")
                continue

            # Insert into PruebaResultados
            insert_mot_results(
                prueba_contador_id=new_prueba_contador_id,
                tipo_movimiento=tipo,
                uploaded_files=[file_path],
                db_choice=selected_db
            )

            saved_names.append(archivo_medido)

        QMessageBox.information(
            self,
            "Guardado",
            f"{len(saved_names)} archivo(s) guardado(s):\n\n" +
            "\n".join(saved_names)
        )
        self.accept()

    # def save_test_and_create_folder(self):
    #     import os
    #     from PyQt5.QtWidgets import QMessageBox
    #     from helpers.prueba_helpers import (
    #         insert_prueba,
    #         get_next_prueba_contador_id,
    #         get_next_paciente_prueba_numero,
    #     )
    #     import datetime

    #     paciente_id = self.inputPacienteID.text().strip()
    #     fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
    #     tipo = self.inputTipo.currentText()
    #     simetria = self.inputSimetria.currentText()
    #     hombro_afectado = self.inputHombro.currentText()
    #     selected_db = self.selected_db

    #     pacientes_dir = os.path.join("pacientes", paciente_id)
    #     os.makedirs(pacientes_dir, exist_ok=True)

    #     # No files: create one prueba with archivo_medido = None
    #     if not self.uploaded_files:
    #         prueba_contador_id = get_next_prueba_contador_id(selected_db)
    #         paciente_prueba_numero = get_next_paciente_prueba_numero(
    #             paciente_id, db_choice=selected_db)

    #         insert_prueba({
    #             "prueba_contador_id": prueba_contador_id,
    #             "paciente_id": paciente_id,
    #             "paciente_prueba_numero": paciente_prueba_numero,
    #             "fecha_realizacion": fecha_realizacion,
    #             "tipo": tipo,
    #             "simetria": simetria,
    #             "hombro_afectado": hombro_afectado,
    #             "archivo_medido": None
    #         }, db_choice=selected_db)

    #         insert_mot_results(
    #             prueba_contador_id=new_prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=self.uploaded_files,
    #             db_choice=selected_db
    #         )

    #         saved_names = [os.path.basename(f) for f in self.uploaded_files]
    #         message = "\n".join(saved_names)
    #         QMessageBox.information(
    #             self,
    #             "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
    #         )
    #         # Create empty folder
    #         timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #         folder_name = f"{tipo}_{simetria}_{hombro_afectado}_{timestamp}"
    #         full_path = os.path.join(pacientes_dir, folder_name)
    #         os.makedirs(full_path, exist_ok=True)

    #         QMessageBox.information(
    #             self, "Guardado", f"✅ Se registró una serie sin archivo para paciente {paciente_id}")
    #         self.accept()
    #         return

    #     # Files provided: one prueba per file
    #     for file_path in self.uploaded_files:
    #         prueba_contador_id = get_next_prueba_contador_id(selected_db)
    #         paciente_prueba_numero = get_next_paciente_prueba_numero(
    #             paciente_id, db_choice=selected_db)
    #         archivo_medido = os.path.basename(file_path)

    #         # Register prueba
    #         insert_prueba({
    #             "prueba_contador_id": prueba_contador_id,
    #             "paciente_id": paciente_id,
    #             "paciente_prueba_numero": paciente_prueba_numero,
    #             "fecha_realizacion": fecha_realizacion,
    #             "tipo": tipo,
    #             "simetria": simetria,
    #             "hombro_afectado": hombro_afectado,
    #             "archivo_medido": archivo_medido
    #         }, db_choice=selected_db)

    #         # Folder per file
    #         timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #         folder_name = f"{tipo}_{simetria}_{hombro_afectado}_{timestamp}"
    #         target_folder = os.path.join(pacientes_dir, folder_name)
    #         os.makedirs(target_folder, exist_ok=True)

    #         dest_path = os.path.join(target_folder, archivo_medido)
    #         try:
    #             with open(file_path, 'rb') as src, open(dest_path, 'wb') as dst:
    #                 dst.write(src.read())
    #         except Exception as e:
    #             print(f"❌ Error copying {file_path} → {dest_path}: {e}")

    #     QMessageBox.information(
    #         self, "Guardado", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
    #     self.accept()

    # def save_test_and_create_folder(self):
    #     import os
    #     from PyQt5.QtWidgets import QMessageBox
    #     from helpers.prueba_helpers import insert_prueba, get_next_prueba_contador_id

    #     if not self.uploaded_files:
    #         QMessageBox.warning(self, "Faltan archivos",
    #                             "Por favor, suba al menos un archivo .mot o .sto.")
    #         return

    #     paciente_id = self.inputPacienteID.text().strip()
    #     paciente_prueba_numero = int(self.inputNumero.text())
    #     fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
    #     tipo = self.inputTipo.currentText()
    #     simetria = self.inputSimetria.currentText()
    #     hombro_afectado = self.inputHombro.currentText()
    #     selected_db = self.selected_db

    #     new_prueba_contador_id = get_next_prueba_contador_id(selected_db)

    #     # Create patient folder
    #     folder_name = f"{new_prueba_contador_id}_{paciente_prueba_numero}_{tipo}_{simetria}_{hombro_afectado}"
    #     patient_dir = os.path.join("pacientes", f"{paciente_id}")
    #     target_folder = os.path.join(patient_dir, folder_name)
    #     os.makedirs(target_folder, exist_ok=True)

    #     # Copy uploaded files to the new folder
    #     for file_path in self.uploaded_files:
    #         filename = os.path.basename(file_path)
    #         dest_path = os.path.join(target_folder, filename)
    #         if os.path.abspath(file_path) != os.path.abspath(dest_path):
    #             try:
    #                 with open(file_path, 'rb') as src, open(dest_path, 'wb') as dst:
    #                     dst.write(src.read())
    #             except Exception as e:
    #                 print(f"❌ Error copying {file_path} → {dest_path}: {e}")

    #     archivo_medido = os.path.basename(
    #         self.uploaded_files[0])  # Just the first file

    #     insert_prueba({
    #         "prueba_contador_id": new_prueba_contador_id,
    #         "paciente_id": paciente_id,
    #         "paciente_prueba_numero": paciente_prueba_numero,
    #         "fecha_realizacion": fecha_realizacion,
    #         "tipo": tipo,
    #         "simetria": simetria,
    #         "hombro_afectado": hombro_afectado,
    #         "archivo_medido": archivo_medido
    #     }, db_choice=selected_db)

    #     QMessageBox.information(
    #         self, "Éxito", "✅ Prueba guardada y archivo(s) cargado(s) correctamente.")
    #     self.accept()

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime
    #         import sqlite3

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "MOVIMIENTOS NETOS": "MN"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB"
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA"
    #         }

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         # fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #         fecha_realizacion = get_current_fecha_realizacion(
    #             self.inputFecha.date())

    #         # 🔍 Lookup cedula and fecha_nacimiento from Pacientes
    #         conn = sqlite3.connect(
    #             "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()

    #         if row:
    #             cedula = row[0]
    #             fecha_nacimiento = str(row[1]).split(" ")[0]
    #         else:
    #             cedula = "000000000"
    #             fecha_nacimiento = "1900-01-01"

    #         if not hasattr(self, "uploaded_files"):
    #             self.uploaded_files = []

    #         # Root patient directory uses actual patient ID
    #         paciente_folder = f"{paciente_id}_{cedula}_{fecha_nacimiento}"
    #         paciente_dir = os.path.join(".", "pacientes", paciente_folder)
    #         os.makedirs(paciente_dir, exist_ok=True)

    #         if not self.uploaded_files:
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id)
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": None,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{timestamp}"
    #             full_prueba_folder = os.path.join(paciente_dir, folder_name)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
    #             )

    #         else:
    #             for file_path in self.uploaded_files:
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     paciente_id)
    #                 prueba_contador_id = get_next_prueba_contador_id(
    #                     self.selected_db)

    #                 data = {
    #                     "prueba_contador_id": prueba_contador_id,
    #                     "paciente_id": paciente_id,
    #                     "paciente_prueba_numero": paciente_prueba_numero,
    #                     "fecha_realizacion": fecha_realizacion,
    #                     "tipo": tipo,
    #                     "simetria": simetria,
    #                     "hombro_afectado": hombro,
    #                     "archivo_medido": file_path,
    #                 }

    #                 insert_prueba(data, db_choice=self.selected_db)

    #                 timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #                 folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{timestamp}"
    #                 full_prueba_folder = os.path.join(
    #                     paciente_dir, folder_name)
    #                 os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #             )

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime
    #         import sqlite3

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "MOVIMIENTOS NETOS": "MN"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB"
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA"
    #         }

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         # 🔍 Lookup cedula and fecha_nacimiento from Pacientes
    #         conn = sqlite3.connect(
    #             "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()

    #         if row:
    #             cedula = row[0]
    #             fecha_nacimiento = str(row[1]).split(" ")[0]
    #         else:
    #             cedula = "000000000"
    #             fecha_nacimiento = "1900-01-01"

    #         if not hasattr(self, "uploaded_files"):
    #             self.uploaded_files = []

    #         # Determine root patient folder name (uses test number + cedula + dob)
    #         paciente_prueba_numero = get_next_paciente_prueba_numero(
    #             paciente_id)
    #         paciente_folder = f"{paciente_prueba_numero}_{cedula}_{fecha_nacimiento}"
    #         paciente_dir = os.path.join(".", "pacientes", paciente_folder)
    #         os.makedirs(paciente_dir, exist_ok=True)

    #         if not self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 self.selected_db)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": None,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #             full_prueba_folder = os.path.join(paciente_dir, folder_name)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
    #             )

    #         else:
    #             for file_path in self.uploaded_files:
    #                 prueba_contador_id = get_next_prueba_contador_id(
    #                     self.selected_db)

    #                 data = {
    #                     "prueba_contador_id": prueba_contador_id,
    #                     "paciente_id": paciente_id,
    #                     "paciente_prueba_numero": paciente_prueba_numero,
    #                     "fecha_realizacion": fecha_realizacion,
    #                     "tipo": tipo,
    #                     "simetria": simetria,
    #                     "hombro_afectado": hombro,
    #                     "archivo_medido": file_path,
    #                 }

    #                 insert_prueba(data, db_choice=self.selected_db)

    #                 timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #                 folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #                 full_prueba_folder = os.path.join(
    #                     paciente_dir, folder_name)
    #                 os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #             )

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "MOVIMIENTOS NETOS": "MN"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB",
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA",
    #         }

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         # 🔍 Lookup cedula and fecha_nacimiento from Pacientes
    #         conn = sqlite3.connect(
    #             "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()

    #         if row:
    #             cedula = row[0]
    #             fecha_nacimiento = str(row[1]).split(" ")[0]
    #         else:
    #             cedula = "000000000"
    #             fecha_nacimiento = "1900-01-01"

    #         if not hasattr(self, "uploaded_files"):
    #             self.uploaded_files = []

    #         if not self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": None,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{fecha_realizacion}"
    #             full_prueba_folder = os.path.join(
    #                 ".", "pacientes", folder_name)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
    #             )

    #         else:
    #             for file_path in self.uploaded_files:
    #                 prueba_contador_id = get_next_prueba_contador_id(
    #                     self.selected_db)
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     paciente_id)

    #                 data = {
    #                     "prueba_contador_id": prueba_contador_id,
    #                     "paciente_id": paciente_id,
    #                     "paciente_prueba_numero": paciente_prueba_numero,
    #                     "fecha_realizacion": fecha_realizacion,
    #                     "tipo": tipo,
    #                     "simetria": simetria,
    #                     "hombro_afectado": hombro,
    #                     "archivo_medido": file_path,
    #                 }

    #                 insert_prueba(data, db_choice=self.selected_db)

    #                 folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{fecha_realizacion}"
    #                 full_prueba_folder = os.path.join(
    #                     ".", "pacientes", folder_name)
    #                 os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #             )

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "Flexión-Extensión": "FE",
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB",
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA",
    #         }

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         if not hasattr(self, "uploaded_files"):
    #             self.uploaded_files = []

    #         pacientes_dir = os.path.join(".", "pacientes", str(paciente_id))
    #         os.makedirs(pacientes_dir, exist_ok=True)

    #         if not self.uploaded_files:
    #             # ✅ No file uploaded — still create one prueba + folder
    #             prueba_contador_id = get_next_prueba_contador_id(
    #                 self.selected_db)
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": None,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #             full_prueba_folder = os.path.join(pacientes_dir, folder_name)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
    #             )

    #         else:
    #             # ✅ One prueba and folder per uploaded file
    #             for file_path in self.uploaded_files:
    #                 prueba_contador_id = get_next_prueba_contador_id(
    #                     self.selected_db)
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     paciente_id)

    #                 data = {
    #                     "prueba_contador_id": prueba_contador_id,
    #                     "paciente_id": paciente_id,
    #                     "paciente_prueba_numero": paciente_prueba_numero,
    #                     "fecha_realizacion": fecha_realizacion,
    #                     "tipo": tipo,
    #                     "simetria": simetria,
    #                     "hombro_afectado": hombro,
    #                     "archivo_medido": file_path,
    #                 }

    #                 insert_prueba(data, db_choice=self.selected_db)

    #                 timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #                 folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #                 full_prueba_folder = os.path.join(
    #                     pacientes_dir, folder_name)
    #                 os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #             )

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "Flexión-Extensión": "FE",
    #             "Otro Tipo": "OTRO"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB",
    #             "Otra Simetría": "OTRO"
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA",
    #             "Otro": "OTRO"
    #         }

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         for file_path in self.uploaded_files:
    #             prueba_contador_id = get_next_prueba_contador_id()
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": file_path,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             # ✅ Create prueba folder
    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"

    #             pacientes_dir = os.path.join(
    #                 ".", "pacientes", str(paciente_id))
    #             full_prueba_folder = os.path.join(pacientes_dir, folder_name)

    #             os.makedirs(pacientes_dir, exist_ok=True)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #         QMessageBox.information(
    #             self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #         )
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

    # def save_test_and_create_folder(self):
    #     try:
    #         from helpers.prueba_helpers import (
    #             get_next_prueba_contador_id,
    #             get_next_paciente_prueba_numero,
    #             insert_prueba,
    #         )
    #         import datetime

    #         paciente_id = self.inputPacienteID.text()

    #         tipo_raw = self.inputTipo.currentText()
    #         simetria_raw = self.inputSimetria.currentText()
    #         hombro_raw = self.inputHombro.currentText()

    #         tipo_map = {
    #             "Mover-Levantar": "ML",
    #             "Flexión-Extensión": "FE",
    #             "Otro Tipo": "OTRO"
    #         }
    #         simetria_map = {
    #             "Simetría Lateral": "ST",
    #             "Simetría Bilateral": "SB",
    #             "Otra Simetría": "OTRO"
    #         }
    #         hombro_map = {
    #             "Hombro Derecho": "HD",
    #             "Hombro Izquierdo": "HI",
    #             "Hombro Ambos": "HA",
    #             "Otro": "OTRO"
    #         }

    #         tipo = tipo_map.get(tipo_raw, tipo_raw)
    #         simetria = simetria_map.get(simetria_raw, simetria_raw)
    #         hombro = hombro_map.get(hombro_raw, hombro_raw)

    #         fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

    #         if not hasattr(self, "uploaded_files"):
    #             self.uploaded_files = []

    #         pacientes_dir = os.path.join(".", "pacientes", str(paciente_id))
    #         os.makedirs(pacientes_dir, exist_ok=True)

    #         if not self.uploaded_files:
    #             # ✅ No file uploaded: insert one prueba and create folder
    #             prueba_contador_id = get_next_prueba_contador_id()
    #             paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                 paciente_id)

    #             data = {
    #                 "prueba_contador_id": prueba_contador_id,
    #                 "paciente_id": paciente_id,
    #                 "paciente_prueba_numero": paciente_prueba_numero,
    #                 "fecha_realizacion": fecha_realizacion,
    #                 "tipo": tipo,
    #                 "simetria": simetria,
    #                 "hombro_afectado": hombro,
    #                 "archivo_medido": None,
    #             }

    #             insert_prueba(data, db_choice=self.selected_db)

    #             timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #             folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #             full_prueba_folder = os.path.join(pacientes_dir, folder_name)
    #             os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
    #             )
    #         else:
    #             # ✅ One folder per file, one prueba per file
    #             for file_path in self.uploaded_files:
    #                 prueba_contador_id = get_next_prueba_contador_id()
    #                 paciente_prueba_numero = get_next_paciente_prueba_numero(
    #                     paciente_id)

    #                 data = {
    #                     "prueba_contador_id": prueba_contador_id,
    #                     "paciente_id": paciente_id,
    #                     "paciente_prueba_numero": paciente_prueba_numero,
    #                     "fecha_realizacion": fecha_realizacion,
    #                     "tipo": tipo,
    #                     "simetria": simetria,
    #                     "hombro_afectado": hombro,
    #                     "archivo_medido": file_path,
    #                 }

    #                 insert_prueba(data, db_choice=self.selected_db)

    #                 timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #                 folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"
    #                 full_prueba_folder = os.path.join(
    #                     pacientes_dir, folder_name)
    #                 os.makedirs(full_prueba_folder, exist_ok=True)

    #             QMessageBox.information(
    #                 self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
    #             )

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")
