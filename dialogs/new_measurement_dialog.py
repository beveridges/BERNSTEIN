# casi dialogs/new_measurement_dialog.py

from PyQt5.QtGui import QStandardItemModel, QStandardItem
from helpers.prueba_helpers import get_all_entidad_contratante, get_all_profesionales_medicos
import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtCore import QDate
from PyQt5.QtCore import QTime, QDateTime
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QAbstractItemView, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout
from PyQt5.QtWidgets import QSizePolicy
from PyQt5.QtWidgets import QHeaderView
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import QMessageBox

from PyQt5.QtCore import Qt

import re

from helpers.prueba_helpers import (
    get_next_prueba_contador_id,
    get_next_paciente_prueba_numero,
    insert_prueba,
    get_enum_options,
    delete_prueba_by_id,
    get_current_fecha_realizacion,
    insert_mot_results,
    update_prueba,
    get_session_folder_path,
    get_existing_mot_filenames,
    delete_mot_by_resultado_id_and_file,
    get_session_folder_from_db,
    delete_mot_by_resultado_id_and_file

)

# from helpers.prueba_helpers import get_session_folder_path
# from helpers.prueba_helpers import get_next_prueba_contador_id
# from helpers.prueba_helpers import insert_mot_results
# from helpers.prueba_helpers import get_all_entidad_contratante
# from helpers.prueba_helpers import get_medico_entidad_combo_options

from database.db import get_connection
from helpers.prueba_helpers import create_session_folder, delete_mot_by_resultado_id, get_mot_files_for_prueba
# from helpers.prueba_helpers import get_mot_files_for_prueba
# from helpers.prueba_helpers import create_session_folder
from config.constants import DEFAULT_FRECUENCIA_MUESTREO
from utilities.path_utils import base_path
import datetime
import sqlite3

from utilities.path_utils import base_path
from utilities.path_utils import resource_path


class NewMeasurementDialog(QDialog):

    def __init__(self, parent=None, paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None, fecha_realizacion=None, edit_mode=False, prueba_data=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/NewMeasurementDialog.ui")
        uic.loadUi(ui_path, self)
        self.setWindowIcon(
            QIcon(resource_path('icons', 'icn_patient_file.png')))

        self.edit_mode = edit_mode
        self.prueba_data = prueba_data
        self.prueba_contador_id = prueba_data.get(
            "prueba_contador_id") if prueba_data else prueba_contador_id
        self.uploaded_files = []
        self.deleted_mots = []

        self.setWindowTitle(
            "Editar sesión" if self.edit_mode else "Nueva sesión")

        # Populate dropdowns
        self.inputTipo.addItem("")
        self.inputTipo.addItems(get_enum_options("Pruebas", "tipo"))
        self.inputSimetria.addItem("")
        self.inputSimetria.addItems(get_enum_options("Pruebas", "simetria"))
        self.inputHombro.addItem("")
        self.inputHombro.addItems(
            get_enum_options("Pruebas", "hombro_afectado"))
        self.load_entidad_contratante_options(keep_selection=self.edit_mode)

        # Assign patient and prueba IDs from data
        if self.edit_mode and prueba_data:

            self.patient_folder_path = prueba_data.get("folder_path")
            if not self.patient_folder_path and prueba_data.get("prueba_contador_id"):
                # Fallback: fetch from DB
                self.patient_folder_path = get_session_folder_path(
                    prueba_data["prueba_contador_id"])
                os.makedirs(session_folder_path, exist_ok=True)
                print(f"✅ Created session folder: {session_folder_path}")

            if not self.patient_folder_path:
                print(
                    "⚠️ WARNING: No session folder path available for this measurement.")

            # folder_path = prueba_data.get("folder_path")
            # if folder_path:
            #     self.patient_folder_path = folder_path
            # else:
            #     print("⚠️ WARNING: folder_path is missing from prueba_data.")
            #     # self.patient_folder_path = None

            self.paciente_id = prueba_data.get("paciente_id")
            self.prueba_contador_id = prueba_data.get("prueba_contador_id")
            self.paciente_prueba_numero = prueba_data.get(
                "paciente_prueba_numero")

            self.uploaded_files = get_mot_files_for_prueba(
                self.prueba_contador_id)

            self.populate_uploaded_files_table()

            # Fill form fields
            self.inputPacienteID.setText(str(self.paciente_id))
            self.inputContadorID.setText(str(self.prueba_contador_id))
            self.inputNumero.setText(str(self.paciente_prueba_numero))

            dt = QDateTime.fromString(
                prueba_data["fecha_realizacion"], "yyyy-MM-dd HH:mm:ss")
            self.inputFecha.setDateTime(dt)
            self.inputTipo.setCurrentText(prueba_data["tipo"])
            self.inputSimetria.setCurrentText(prueba_data["simetria"])
            self.inputHombro.setCurrentText(prueba_data["hombro_afectado"])

            responsable_id = prueba_data.get("responsable_id")
            if responsable_id:
                index = self.comboEntidadID.findText(str(responsable_id))
                if index != -1:
                    self.comboEntidadID.setCurrentIndex(index)
                self._update_fields_for_responsable_id(responsable_id)

        else:

            self.paciente_id = paciente_id
            self.prueba_contador_id = prueba_contador_id
            self.paciente_prueba_numero = paciente_prueba_numero

            if self.paciente_id:
                self.inputPacienteID.setText(str(self.paciente_id))

            if not self.prueba_contador_id:
                try:
                    self.prueba_contador_id = get_next_prueba_contador_id()
                except:
                    self.prueba_contador_id = 1001
            self.inputContadorID.setText(str(self.prueba_contador_id))

            if not self.paciente_prueba_numero:
                try:
                    self.paciente_prueba_numero = get_next_paciente_prueba_numero(
                        self.inputPacienteID.text())
                except:
                    self.paciente_prueba_numero = 1
            self.inputNumero.setText(str(self.paciente_prueba_numero))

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

        # UI signal connections
        self.btnUpload.clicked.connect(self.upload_file)
        self.buttonBox.accepted.connect(self.submit)
        self.buttonBox.rejected.connect(self.reject)
        self.btnGuardarPrueba.clicked.connect(self.submit)
        self.btnCancelar.clicked.connect(self.reject)
        self.btnCerrarPrueba.clicked.connect(self.reject)
        self.pushBorradatos.clicked.connect(self.clear_uploaded_files)
        self.pushButtonBorrar.clicked.connect(self.delete_responsable)
        self.pushButtonGuardarCambios.clicked.connect(
            self.save_responsable_changes)
        self.pushButtonEditar.clicked.connect(self.enable_edit_mode)

        self.tableUploadedFiles.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.comboResponsable.currentIndexChanged.connect(
            self.sync_responsable_details_from_responsable)
        self.comboEntidadID.currentIndexChanged.connect(
            self.sync_responsable_details_from_id)
        self.comboResponsable.currentIndexChanged.connect(
            self.sync_responsable_details)

        header = self.tableUploadedFiles.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Interactive)
        self.tableUploadedFiles.setColumnWidth(0, 658)

        self.selected_source_type = None
        self.selected_source_id = None

    def submit(self):
        if not self.validate_inputs():
            return

        new_data = self.collect_form_data()
        print(f"📦 Collected form data: {new_data}")

        # paciente_id = new_data["paciente_id"]
        # paciente_prueba_numero = new_data["paciente_prueba_numero"]
        tipo = new_data.get("tipo", "")

        if self.edit_mode:
            update_prueba(self.prueba_contador_id, new_data)
            session_folder = get_session_folder_from_db(
                self.prueba_contador_id)
            os.makedirs(session_folder, exist_ok=True)
        else:
            success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
                new_data)
            if not success:
                return

        # Step 1: DELETE marked .mot files
        for resultado_id, ejercicio, file_path in self.deleted_mots:
            delete_mot_by_resultado_id(self.prueba_contador_id, resultado_id)
            if file_path:
                filename = os.path.basename(file_path)
                session_file_path = os.path.join(session_folder, filename)
                if os.path.exists(session_file_path):
                    try:
                        os.remove(session_file_path)
                        print(
                            f"🗑️ Deleted file from session folder: {session_file_path}")
                    except Exception as e:
                        print(f"⚠️ Error deleting {session_file_path}: {e}")

        # Step 2: Avoid re-adding existing files
        from helpers.prueba_helpers import get_existing_mot_filenames
        existing_filenames = get_existing_mot_filenames(
            self.prueba_contador_id)
        print(f"🧠 Existing MOT filenames in DB: {existing_filenames}")

        new_files = [
            (res_id, ejercicio, tipo_m, file_path)
            for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
            if res_id is None and os.path.basename(file_path) not in existing_filenames
        ]

        # Step 3: Insert new .mot files into DB
        if new_files:
            resultado_ids = insert_mot_results(
                prueba_contador_id=self.prueba_contador_id,
                tipo_movimiento=tipo,
                uploaded_files=new_files,
            )

            # Step 4: Update uploaded_files with new resultado_ids
            idx = 0
            for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
                if res_id is None and os.path.basename(file_path) not in existing_filenames:
                    self.uploaded_files[i] = (
                        resultado_ids[idx], ejercicio, tipo_m, file_path)
                    idx += 1

            # Step 5: Copy files to session folder
            for _, _, _, file_path in new_files:
                if file_path:
                    try:
                        filename = os.path.basename(file_path)
                        dest_path = os.path.join(session_folder, filename)
                        with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
                            fdst.write(fsrc.read())
                    except Exception as e:
                        print(f"⚠️ Error saving {filename} to disk: {e}")

            saved_names = [os.path.basename(f[3]) for f in new_files]
            QMessageBox.information(
                self, "Resultados guardados",
                f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n" +
                "\n".join(saved_names)
            )
        else:
            QMessageBox.information(
                self, "Éxito", "Prueba guardada sin archivos .mot nuevos.")

        self.accept()

    # def submit(self):
    #     if not self.validate_inputs():
    #         return

    #     new_data = self.collect_form_data()
    #     print(f"📦 Collected form data: {new_data}")

    #     tipo = new_data.get("tipo", "")
    #     session_folder = None

    #     if self.edit_mode:

    #         delete_all_mots_by_prueba_id(self.prueba_contador_id)

    #         # Step 2: Remove previous .mot files from the session folder
    #         if self.session_folder and os.path.exists(self.session_folder):
    #             for file in os.listdir(self.session_folder):
    #                 if file.endswith(".mot"):
    #                     try:
    #                         os.remove(os.path.join(self.session_folder, file))
    #                         print(f"🗑️ Deleted old file from disk: {file}")
    #                     except Exception as e:
    #                         print(f"⚠️ Could not delete {file}: {e}")

    #         print("✏️ Edit mode active. Updating existing session...")
    #         update_prueba(self.prueba_contador_id, new_data)

    #         if hasattr(self, "patient_folder_path"):
    #             session_folder = os.path.join(
    #                 self.patient_folder_path,
    #                 f"sesion_{new_data['paciente_prueba_numero']}_pcid{self.prueba_contador_id}"
    #             )
    #             os.makedirs(session_folder, exist_ok=True)
    #             print(f"📁 Session folder (edit): {session_folder}")
    #         else:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo determinar el directorio de sesión.")
    #             return
    #     else:
    #         print("🆕 Creating new session...")
    #         success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
    #             new_data)
    #         print(
    #             f"✅ Created: success={success}, pcid={self.prueba_contador_id}, folder={session_folder}")
    #         if not success:
    #             return

    #     # 🗑️ Step 1: Delete any marked-for-deletion .mot files
    #     if hasattr(self, "deleted_mots") and self.deleted_mots:
    #         print(f"🗑️ Deleting {len(self.deleted_mots)} file(s)...")
    #         for resultado_id, ejercicio, file_path in self.deleted_mots:
    #             delete_mot_by_resultado_id(
    #                 self.prueba_contador_id, resultado_id)
    #             if file_path:
    #                 filename = os.path.basename(file_path)
    #                 target_path = os.path.join(session_folder, filename)
    #                 if os.path.exists(target_path):
    #                     try:
    #                         os.remove(target_path)
    #                         print(f"✅ Deleted from disk: {target_path}")
    #                     except Exception as e:
    #                         print(f"⚠️ Error deleting {target_path}: {e}")

    #     existing_filenames = get_existing_mot_filenames(
    #         self.prueba_contador_id)
    #     new_files = [
    #         (res_id, ejercicio, tipo, file_path)
    #         for res_id, ejercicio, tipo, file_path in self.uploaded_files
    #         if os.path.basename(file_path) not in existing_filenames
    #     ]

    #     if new_files:
    #         resultado_ids = insert_mot_results(
    #             prueba_contador_id=self.prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=new_files,
    #         )

    #     # 📤 Step 2: Upload new .mot files
    #     if hasattr(self, "uploaded_files") and self.uploaded_files:
    #         print(f"📤 Uploading {len(self.uploaded_files)} new file(s)...")
    #         resultado_ids = insert_mot_results(
    #             prueba_contador_id=self.prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=self.uploaded_files,
    #         )

    #         # Replace tuples with updated resultado_id
    #         for i, resultado_id in enumerate(resultado_ids):
    #             old = self.uploaded_files[i]
    #             self.uploaded_files[i] = (
    #                 resultado_id, old[1], old[2], old[3])

    #         saved_names = [os.path.basename(f[3])
    #                        for f in self.uploaded_files if f[3]]
    #         QMessageBox.information(
    #             self,
    #             "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s):\n\n" +
    #             "\n".join(saved_names),
    #         )

    #         # Copy files to session folder
    #         for _, _, _, file_path in self.uploaded_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                     print(f"📁 Copied: {file_path} ➜ {dest_path}")
    #                 except Exception as e:
    #                     print(
    #                         f"⚠️ Error copying {file_path} to {dest_path}: {e}")
    #     else:
    #         print("📭 No .mot files to upload.")
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    #     print("✅ Submission complete. Closing dialog.")
    #     self.accept()

    # def save_test_and_create_folder(self):
    #     connection = get_connection()
    #     cursor = connection.cursor()

    #     tipo = self.inputTipo.currentText().strip()
    #     simetria = self.inputSimetria.currentText().strip()
    #     hombro = self.inputHombro.currentText().strip()
    #     fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
    #     creado = actualizado = QDate.currentDate().toString("yyyy-MM-dd")

    #     # Retrieve cedula and fecha_nacimiento from Pacientes
    #     cursor.execute(
    #         "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #         (self.paciente_id,)
    #     )
    #     row = cursor.fetchone()
    #     if not row:
    #         QMessageBox.critical(
    #             self, "Error", "No se encontró el paciente en la base de datos.")
    #         return False, None, None

    #     cedula, fecha_de_nacimiento = row

    #     # ✅ Extract responsable fields safely from UI
    #     form_data = self.collect_form_data()
    #     responsable_tipo = form_data["responsable_tipo"]
    #     responsable_id = form_data["responsable_id"]

    #     # Step 1: Insert into Pruebas with dummy folder_path
    #     cursor.execute(
    #         """
    #         INSERT INTO Pruebas (
    #             paciente_id, paciente_prueba_numero, fecha_realizacion,
    #             tipo, simetria, hombro_afectado, responsable_tipo, responsable_id, folder_path
    #         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    #         """,
    #         (
    #             self.paciente_id,
    #             self.paciente_prueba_numero,
    #             fecha_realizacion,
    #             tipo,
    #             simetria,
    #             hombro,
    #             responsable_tipo,
    #             responsable_id,
    #             ""  # temporary placeholder
    #         )
    #     )

    #     self.prueba_contador_id = cursor.lastrowid
    #     connection.commit()

    #     # Step 2: Generate correct folder path using real prueba_contador_id
    #     corrected_session_folder = create_session_folder(
    #         patient_folder_path=self.patient_folder_path,
    #         cedula=cedula,
    #         fecha_de_nacimiento=fecha_de_nacimiento,
    #         paciente_id=self.paciente_id,
    #         paciente_prueba_numero=self.paciente_prueba_numero,
    #         prueba_contador_id=self.prueba_contador_id
    #     )

    #     # Step 3: Update the record with corrected folder path
    #     cursor.execute(
    #         "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
    #         (corrected_session_folder, self.prueba_contador_id)
    #     )
    #     connection.commit()

    #     cursor.close()
    #     connection.close()

    #     return True, self.prueba_contador_id, corrected_session_folder

    # def save_test_and_create_folder(self):
    #     # from database.db import get_selected_connection
    #     # from helpers.prueba_helpers import create_session_folder

    #     connection = get_connection()
    #     cursor = connection.cursor()

    #     tipo = self.inputTipo.currentText().strip()
    #     simetria = self.inputSimetria.currentText().strip()
    #     hombro = self.inputHombro.currentText().strip()
    #     creado = actualizado = QDate.currentDate().toString("yyyy-MM-dd")
    #     fecha_realizacion = creado

    #     new_data = self.collect_form_data()
    #     responsable_tipo = new_data["responsable_tipo"]
    #     responsable_id = new_data["responsable_id"]

    #     # Retrieve cedula and fecha_nacimiento to build folder
    #     cursor.execute(
    #         "SELECT cedula, fecha_de_nacimiento, folder_path FROM Pacientes WHERE paciente_id = ?",
    #         (self.paciente_id,)
    #     )
    #     row = cursor.fetchone()
    #     if not row:
    #         QMessageBox.critical(
    #             self, "Error", "No se encontró el paciente en la base de datos.")
    #         return False

    #     cedula, fecha_de_nacimiento, patient_folder_path = row
    #     print(f"patient_folder_path {patient_folder_path}")

    #     # Create session folder using helper
    #     # We use a dummy prueba_contador_id for now (0); real one will be generated by DB
    #     next_prueba_contador_id = get_next_prueba_contador_id()

    #     session_folder_path = create_session_folder(
    #         patient_folder_path,
    #         self.paciente_prueba_numero,
    #         next_prueba_contador_id
    #     )

    #     print(f"SESSION FODLER PATH:::: {session_folder_path}")
    #     # Insert into Pruebas with folder_path included
    #     cursor.execute(
    #         """
    #         INSERT INTO Pruebas (
    #             paciente_id, paciente_prueba_numero, fecha_realizacion,
    #             tipo, simetria, hombro_afectado, responsable_tipo, responsable_id,folder_path
    #         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    #         """,
    #         (
    #             self.paciente_id,
    #             self.paciente_prueba_numero,
    #             self.inputFecha.date().toString("yyyy-MM-dd"),
    #             tipo,
    #             simetria,
    #             hombro,
    #             responsable_tipo,
    #             responsable_id,
    #             session_folder_path
    #         )
    #     )

    #     self.prueba_contador_id = cursor.lastrowid
    #     connection.commit()
    #     return True, self.prueba_contador_id, session_folder_path

    # def submit(self):

    #     print(f"DEBUG: edit_mode = {self.edit_mode}")
    #     # Step 1: Validate inputs
    #     if not self.validate_inputs():
    #         return

    #     print(f"🐞 DEBUG: self.paciente_id = {self.paciente_id}")

    #     # Step 2: Collect form data
    #     new_data = self.collect_form_data()
    #     print(f"📦 DEBUG: new_data = {new_data}")

    #     paciente_id = new_data["paciente_id"]
    #     prueba_contador_id = new_data["prueba_contador_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     # Step 3: Insert or update record
    #     if self.edit_mode:
    #         update_prueba(prueba_contador_id, new_data)
    #         session_folder = os.path.join(
    #             self.patient_folder_path,
    #             f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
    #         )
    #     else:
    #         success, prueba_contador_id, session_folder = self.save_test_and_create_folder()
    #         if not success:
    #             return

    #     if self.edit_mode:
    #         update_prueba(self.prueba_contador_id, new_data)
    #         session_folder = existing_folder_from_db_or_rebuild()
    #     else:
    #         success, prueba_contador_id, session_folder = self.save_test_and_create_folder()

    # def submit(self):
    #     if not self.validate_inputs():
    #         return

    #     new_data = self.collect_form_data()
    #     print(f"📦 Collected form data: {new_data}")

    #     paciente_id = new_data["paciente_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     if self.edit_mode:
    #         update_prueba(self.prueba_contador_id, new_data)

    #         if hasattr(self, "patient_folder_path"):
    #             session_folder = os.path.join(
    #                 self.patient_folder_path,
    #                 f"sesion_{paciente_prueba_numero}_pcid{self.prueba_contador_id}"
    #             )
    #             os.makedirs(session_folder, exist_ok=True)
    #         else:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo determinar el directorio de sesión.")
    #             return
    #     else:
    #         success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
    #             new_data)
    #         if not success:
    #             return

    #     # Step 5: Delete any .mot marked for deletion
    #     if self.edit_mode and hasattr(self, "deleted_mots"):
    #         for resultado_id in self.deleted_mots:
    #             delete_mot_by_resultado_id(
    #                 self.prueba_contador_id, resultado_id)

    #     # Step 6: Upload new .mot files
    #     if hasattr(self, "uploaded_files") and self.uploaded_files:
    #         resultado_ids = insert_mot_results(
    #             prueba_contador_id=self.prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=self.uploaded_files,
    #         )

    #         for i, resultado_id in enumerate(resultado_ids):
    #             old = self.uploaded_files[i]
    #             self.uploaded_files[i] = (resultado_id, old[1], old[2], old[3])

    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n" +
    #             "\n".join(saved_names)
    #         )

    #         for _, _, _, file_path in self.uploaded_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    #     self.accept()

    # def submit(self):
    #     if not self.validate_inputs():
    #         return

    #     new_data = self.collect_form_data()
    #     print(f"📦 Collected form data: {new_data}")

    #     paciente_id = new_data["paciente_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     if self.edit_mode:
    #         update_prueba(self.prueba_contador_id, new_data)

    #         if hasattr(self, "patient_folder_path"):
    #             session_folder = os.path.join(
    #                 self.patient_folder_path,
    #                 f"sesion_{paciente_prueba_numero}_pcid{self.prueba_contador_id}"
    #             )
    #             os.makedirs(session_folder, exist_ok=True)
    #         else:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo determinar el directorio de sesión.")
    #             return
    #     else:
    #         success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
    #             new_data)
    #         if not success:
    #             return

    #     # Step 5: Delete any .mot marked for deletion
    #     if self.edit_mode and hasattr(self, "deleted_mots"):
    #         session_folder = get_session_folder_from_db(
    #             self.prueba_contador_id)
    #         for resultado_id, ejercicio, file_path in self.deleted_mots:
    #             delete_mot_by_resultado_id(
    #                 self.prueba_contador_id, resultado_id)

    #             if file_path:
    #                 filename = os.path.basename(file_path)
    #                 session_file_path = os.path.join(session_folder, filename)

    #                 if os.path.exists(session_file_path):
    #                     try:
    #                         os.remove(session_file_path)
    #                         print(
    #                             f"🗑️ Deleted file from session folder: {session_file_path}")
    #                     except Exception as e:
    #                         print(
    #                             f"⚠️ Error deleting {session_file_path}: {e}")

    #             if hasattr(self, "deleted_mots"):
    #                 deleted_paths = {entry[2] for entry in self.deleted_mots}
    #                 self.uploaded_files = [
    #                     entry for entry in self.uploaded_files
    #                     if entry[3] not in deleted_paths
    #                 ]

    #             # Step 6: Upload new .mot files
    #             if hasattr(self, "uploaded_files") and self.uploaded_files:
    #                 resultado_ids = insert_mot_results(
    #                     prueba_contador_id=self.prueba_contador_id,
    #                     tipo_movimiento=tipo,
    #                     uploaded_files=self.uploaded_files,
    #                 )

    #         for i, resultado_id in enumerate(resultado_ids):
    #             old = self.uploaded_files[i]
    #             self.uploaded_files[i] = (resultado_id, old[1], old[2], old[3])

    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n" +
    #             "\n".join(saved_names)
    #         )

    #         for _, _, _, file_path in self.uploaded_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    #     self.accept()

    # def submit(self):
    #     if not self.validate_inputs():
    #         return

    #     new_data = self.collect_form_data()
    #     print(f"📦 Collected form data: {new_data}")

    #     # paciente_id = new_data["paciente_id"]
    #     # paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     # Get or create session folder
    #     if self.edit_mode:
    #         update_prueba(self.prueba_contador_id, new_data)
    #         session_folder = get_session_folder_from_db(
    #             self.prueba_contador_id)
    #         if not session_folder:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo encontrar el directorio de sesión.")
    #             return
    #     else:
    #         success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
    #             new_data)
    #         print(
    #             f"✅ Saved new test: success={success}, pcid={self.prueba_contador_id}, folder={session_folder}")

    #         if not success:
    #             return

    #     # Step 1: Delete .mot files marked for deletion
    #     if self.edit_mode and self.deleted_mots:
    #         for resultado_id, ejercicio, file_path in self.deleted_mots:
    #             delete_mot_by_resultado_id(
    #                 self.prueba_contador_id, resultado_id)

    #             # Remove from session folder (not source)
    #             if file_path:
    #                 filename = os.path.basename(file_path)
    #                 session_file_path = os.path.join(session_folder, filename)
    #                 if os.path.exists(session_file_path):
    #                     try:
    #                         os.remove(session_file_path)
    #                         print(
    #                             f"🗑️ Deleted from session folder: {session_file_path}")
    #                     except Exception as e:
    #                         print(
    #                             f"⚠️ Error deleting {session_file_path}: {e}")

    #         # Purge deleted entries from uploaded_files
    #         deleted_paths = {entry[2] for entry in self.deleted_mots}
    #         self.uploaded_files = [
    #             entry for entry in self.uploaded_files if entry[3] not in deleted_paths]

    #     # Step 2: Save new .mot files
    #     resultado_ids = []
    #     new_uploads = [(res_id, ejercicio, tipo_m, file_path)
    #                    for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
    #                    if res_id is None]

    #     if new_uploads:
    #         # Avoid inserting duplicates based on filename
    #         existing_filenames = get_existing_mot_filenames(
    #             self.prueba_contador_id) if self.edit_mode else set()
    #         filtered_uploads = [
    #             (res_id, ejercicio, tipo_m, file_path)
    #             for res_id, ejercicio, tipo_m, file_path in new_uploads
    #             if os.path.basename(file_path) not in existing_filenames
    #         ]

    #         prepared = [
    #             (None, ejercicio, self.to_binary_blob(file_path), file_path)
    #             for _, ejercicio, _, file_path in filtered_uploads
    #         ]

    #         if prepared:
    #             resultado_ids = insert_mot_results(
    #                 prueba_contador_id=self.prueba_contador_id,
    #                 tipo_movimiento=tipo,
    #                 uploaded_files=prepared
    #             )

    #             # Update uploaded_files with resultado_ids
    #             idx = 0
    #             for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
    #                 if res_id is None and os.path.basename(file_path) not in existing_filenames:
    #                     self.uploaded_files[i] = (
    #                         resultado_ids[idx], ejercicio, tipo_m, file_path)
    #                     idx += 1

    #             # Save to session folder
    #             for _, _, _, file_path in filtered_uploads:
    #                 if file_path:
    #                     try:
    #                         filename = os.path.basename(file_path)
    #                         dest_path = os.path.join(session_folder, filename)
    #                         with open(file_path, 'rb') as src, open(dest_path, 'wb') as dst:
    #                             dst.write(src.read())
    #                     except Exception as e:
    #                         print(
    #                             f"⚠️ Error writing {file_path} to {dest_path}: {e}")

    #             saved = "\n".join(os.path.basename(f)
    #                               for _, _, _, f in filtered_uploads)
    #             QMessageBox.information(
    #                 self, "Éxito", f"{len(resultado_ids)} archivo(s) .mot guardado(s):\n\n{saved}")
    #         else:
    #             QMessageBox.information(
    #                 self, "Sin duplicados", "No se encontraron nuevos archivos para guardar.")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    #     self.accept()

    # def submit(self):
    #     if not self.validate_inputs():
    #         return

    #     new_data = self.collect_form_data()
    #     print(f"📦 Collected form data: {new_data}")

    #     paciente_id = new_data["paciente_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     if self.edit_mode:
    #         update_prueba(self.prueba_contador_id, new_data)
    #         session_folder = get_session_folder_from_db(
    #             self.prueba_contador_id)
    #     else:
    #         success, self.prueba_contador_id, session_folder = self.save_test_and_create_folder(
    #             new_data)
    #         if not success:
    #             return

    #     # ✅ Step 5: Delete marked .mot files (from DB and session folder ONLY)
    #     for resultado_id, ejercicio, file_path in self.deleted_mots:
    #         delete_mot_by_resultado_id(self.prueba_contador_id, resultado_id)

    #         if file_path:
    #             filename = os.path.basename(file_path)
    #             session_file_path = os.path.join(session_folder, filename)

    #             if os.path.exists(session_file_path):
    #                 try:
    #                     os.remove(session_file_path)
    #                     print(
    #                         f"🗑️ Deleted file from session folder: {session_file_path}")
    #                 except Exception as e:
    #                     print(f"⚠️ Error deleting {session_file_path}: {e}")

    #     # ✅ Step 6: Save new .mot files
    #     if self.uploaded_files:
    #         resultado_ids = insert_mot_results(
    #             prueba_contador_id=self.prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=self.uploaded_files,
    #         )

    #         for i, resultado_id in enumerate(resultado_ids):
    #             old = self.uploaded_files[i]
    #             self.uploaded_files[i] = (resultado_id, old[1], old[2], old[3])

    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n" +
    #             "\n".join(saved_names)
    #         )

    #         for _, _, _, file_path in self.uploaded_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    #     self.accept()

    def save_test_and_create_folder(self, new_data):
        connection = get_connection()
        cursor = connection.cursor()

        tipo = new_data["tipo"]
        simetria = new_data["simetria"]
        hombro = new_data["hombro_afectado"]
        responsable_tipo = new_data["responsable_tipo"]
        responsable_id = new_data["responsable_id"]
        fecha_realizacion = new_data["fecha_realizacion"]

        # Get cedula and fecha_nacimiento for folder creation
        cursor.execute(
            "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
            (self.paciente_id,)
        )
        row = cursor.fetchone()
        if not row:
            QMessageBox.critical(
                self, "Error", "No se encontró el paciente en la base de datos.")
            return False, None, None

        cedula, fecha_nacimiento = row

        # Step 1: Insert into DB with placeholder folder_path
        cursor.execute(
            """
            INSERT INTO Pruebas (
                paciente_id, paciente_prueba_numero, fecha_realizacion,
                tipo, simetria, hombro_afectado, responsable_tipo, responsable_id,
                folder_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                self.paciente_id,
                self.paciente_prueba_numero,
                fecha_realizacion,
                tipo,
                simetria,
                hombro,
                responsable_tipo,
                responsable_id,
                "[TEMPORARY]"
            )
        )

        self.prueba_contador_id = cursor.lastrowid

        # Step 2: Create folder using the real prueba_contador_id
        from helpers.prueba_helpers import create_session_folder
        session_folder_path = create_session_folder(
            patient_folder_path=self.patient_folder_path,
            paciente_prueba_numero=self.paciente_prueba_numero,
            prueba_contador_id=self.prueba_contador_id
        )

        # Step 3: Update DB with real folder path
        cursor.execute(
            "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
            (session_folder_path, self.prueba_contador_id)
        )

        connection.commit()
        cursor.close()
        connection.close()

        return True, self.prueba_contador_id, session_folder_path

    def update_folder_path(self, prueba_contador_id, folder_path, session_folder, tipo):
        from helpers.database import get_connection
        from helpers.prueba_helpers import get_existing_mot_filenames

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
            (folder_path, prueba_contador_id)
        )
        conn.commit()
        cursor.close()
        conn.close()

        # ✅ Step 1: Delete .mot files from DB
        if self.edit_mode and hasattr(self, "deleted_mots"):
            print(f"🗑️ About to delete resultado_ids: {self.deleted_mots}")
            for resultado_id, ejercicio, file_path in self.deleted_mots:
                delete_mot_by_resultado_id(prueba_contador_id, resultado_id)

        # ✅ Step 2: Remove deleted files from uploaded_files
        deleted_paths = {f[2] for f in getattr(self, "deleted_mots", [])}
        self.uploaded_files = [
            entry for entry in self.uploaded_files
            if entry[3] not in deleted_paths
        ]

        # ✅ Step 3: Get fresh list of filenames in DB (after deletion)
        existing_filenames = get_existing_mot_filenames(prueba_contador_id)
        print(
            f"🧠 Existing MOT filenames in DB (after deletion): {existing_filenames}")

        # ✅ Step 4: Identify new files to insert
        raw_new_files = [
            (res_id, ejercicio, tipo_m, file_path)
            for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
            if res_id is None and os.path.basename(file_path) not in existing_filenames
        ]

        # ✅ Step 5: Convert to binary and insert
        new_files_to_insert = [
            (res_id, ejercicio, self.to_binary_blob(file_path), file_path)
            for res_id, ejercicio, tipo_m, file_path in raw_new_files
        ]

        resultado_ids = []
        if new_files_to_insert:
            print(f"📤 Uploading {len(self.uploaded_files)} files to DB...")

            resultado_ids = insert_mot_results(
                prueba_contador_id=prueba_contador_id,
                tipo_movimiento=tipo,
                uploaded_files=new_files_to_insert,
            )

        # ✅ Step 6: Patch uploaded_files with resultado_ids
        idx = 0
        for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
            if res_id is None and idx < len(resultado_ids):
                self.uploaded_files[i] = (
                    resultado_ids[idx], ejercicio, tipo_m, file_path
                )
                idx += 1

        # ✅ Step 7: Report
        saved_names = [
            os.path.basename(file_path) if file_path else "[SIN RUTA]"
            for _, _, _, file_path in self.uploaded_files
        ]
        message = "\n".join(saved_names)
        QMessageBox.information(
            self, "Resultados guardados",
            f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
        )

        # ✅ Step 8: Save new files to disk
        for _, _, _, file_path in raw_new_files:
            if file_path:
                try:
                    filename = os.path.basename(file_path)
                    dest_path = os.path.join(session_folder, filename)
                    with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
                        fdst.write(fsrc.read())
                        print(f"📁 Copying {file_path} ➜ {dest_path}")
                except Exception as e:
                    print(f"⚠️ Error saving {filename} to disk: {e}")

   # def update_folder_path(self, prueba_contador_id, folder_path, session_folder, tipo):
    #     from helpers.database import get_connection
    #     from helpers.prueba_helpers import get_existing_mot_filenames

    #     conn = get_connection()
    #     cursor = conn.cursor()
    #     cursor.execute(
    #         "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
    #         (folder_path, prueba_contador_id)
    #     )
    #     conn.commit()
    #     cursor.close()
    #     conn.close()

    #     session_folder = get_session_folder_from_db(prueba_contador_id)
    #     if not session_folder or not os.path.isdir(session_folder):
    #         QMessageBox.critical(
    #             self, "Error", "No se pudo encontrar el directorio de sesión.")
    #         return

    #     #
    #     if self.edit_mode and hasattr(self, "deleted_mots"):

    #         for resultado_id, ejercicio, file_path in self.deleted_mots:
    #             delete_mot_by_resultado_id(prueba_contador_id, resultado_id)

    #         if file_path:
    #             if os.path.exists(file_path):
    #                 os.remove(file_path)

    #     if hasattr(self, "deleted_mots"):
    #         deleted_file_paths = {f[2] for f in self.deleted_mots}
    #         self.uploaded_files = [
    #             entry for entry in self.uploaded_files
    #             if entry[3] not in deleted_file_paths
    #         ]

    #     # ✅ Step 5: Insert new .mot files
    #     if self.uploaded_files:
    #         raw_new_files = [
    #             (res_id, ejercicio, tipo_m, file_path)
    #             for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
    #             if res_id is None
    #         ]

    #         if self.edit_mode:
    #             existing_filenames = get_existing_mot_filenames(
    #                 prueba_contador_id)
    #             print(f"🧠 Existing MOT filenames in DB: {existing_filenames}")

    #             raw_new_files = [
    #                 (res_id, ejercicio, tipo_m, file_path)
    #                 for res_id, ejercicio, tipo_m, file_path in raw_new_files
    #                 if file_path and os.path.basename(file_path) not in existing_filenames
    #             ]

    #         new_files_to_insert = [
    #             (res_id, ejercicio, self.to_binary_blob(file_path), file_path)
    #             for res_id, ejercicio, tipo_m, file_path in raw_new_files
    #         ]

    #         # if hasattr(self, "deleted_mots"):
    #         #     deleted_file_paths = {f[2] for f in self.deleted_mots}
    #         #     self.uploaded_files = [
    #         #         entry for entry in self.uploaded_files
    #         #         if entry[3] not in deleted_file_paths
    #         #     ]

    #         resultado_ids = []
    #         if new_files_to_insert:
    #             resultado_ids = insert_mot_results(
    #                 prueba_contador_id=prueba_contador_id,
    #                 tipo_movimiento=tipo,
    #                 uploaded_files=new_files_to_insert,
    #             )

    #         # ✅ Assign generated resultado_ids back
    #         idx = 0
    #         for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
    #             if res_id is None:
    #                 filename = os.path.basename(file_path)
    #                 if not self.edit_mode or filename not in existing_filenames:
    #                     self.uploaded_files[i] = (
    #                         resultado_ids[idx], ejercicio, tipo_m, file_path
    #                     )
    #                     idx += 1

    #         # ✅ Report success
    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         message = "\n".join(saved_names)
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
    #         )

    #         # ✅ Save physical files
    #         for _, _, _, file_path in raw_new_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    # def save_test_and_create_folder(self):
    #     connection = get_connection()
    #     cursor = connection.cursor()

    #     tipo = self.inputTipo.currentText().strip()
    #     simetria = self.inputSimetria.currentText().strip()
    #     hombro = self.inputHombro.currentText().strip()
    #     creado = actualizado = QDate.currentDate().toString("yyyy-MM-dd")

    #     # ✅ Get cedula and fecha_de_nacimiento for folder creation
    #     cursor.execute(
    #         "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #         (self.paciente_id,)
    #     )
    #     row = cursor.fetchone()
    #     if not row:
    #         QMessageBox.critical(self, "Error", "Paciente no encontrado.")
    #         return False, None, None

    #     cedula, fecha_nacimiento = row

    #     # ✅ Build patient folder path
    #     if not hasattr(self, "patient_folder_path"):
    #         QMessageBox.critical(
    #             self, "Error", "Ruta del paciente no encontrada.")
    #         return False, None, None

    #     patient_folder = self.patient_folder_path

    #     # ✅ Get responsable data directly from UI
    #     responsable_tipo = self.comboResponsable.currentText().strip()
    #     match = re.match(r"\[(.*?)\]", responsable_tipo)
    #     responsable_tipo = match.group(1) if match else None
    #     responsable_id = self.comboEntidadID.currentText().strip()

    #     # ✅ INSERT the session into DB
    #     cursor.execute(
    #         """
    #         INSERT INTO Pruebas (
    #             paciente_id, paciente_prueba_numero, fecha_realizacion,
    #             tipo, simetria, hombro_afectado, responsable_tipo, responsable_id,
    #             folder_path
    #         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    #         """,
    #         (
    #             self.paciente_id,
    #             self.paciente_prueba_numero,
    #             self.inputFecha.date().toString("yyyy-MM-dd"),
    #             tipo,
    #             simetria,
    #             hombro,
    #             responsable_tipo,
    #             responsable_id,
    #             "[TEMPORARY]"  # we will overwrite this after we get the ID
    #         )
    #     )

    #     # ✅ Get real prueba_contador_id
    #     self.prueba_contador_id = cursor.lastrowid

    #     # ✅ Now create the correct folder with real prueba_contador_id
    #     from helpers.prueba_helpers import create_session_folder
    #     session_folder_path = create_session_folder(
    #         patient_folder_path=patient_folder,
    #         # paciente_id=self.paciente_id,
    #         paciente_prueba_numero=self.paciente_prueba_numero,
    #         prueba_contador_id=self.prueba_contador_id
    #     )

    #     # ✅ Update DB with real folder path
    #     cursor.execute(
    #         "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
    #         (session_folder_path, self.prueba_contador_id)
    #     )

    #     connection.commit()
    #     cursor.close()
    #     connection.close()

    #     return True, self.prueba_contador_id, session_folder_path

    def to_binary_blob(self, file_path):
        with open(file_path, 'rb') as f:
            return f.read()

    # def update_folder_path(prueba_contador_id, folder_path):
    #     conn = get_connection()
    #     cursor = conn.cursor()
    #     cursor.execute(  # ✅ THIS LINE WAS MISSING
    #         "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
    #         (folder_path, prueba_contador_id)
    #     )
    #     conn.commit()
    #     cursor.close()
    #     conn.close()

    #     # Step 4: Delete .mot files marked for deletion
    #     if self.edit_mode and hasattr(self, "deleted_mots"):
    #         print(f"🗑️ About to delete resultado_ids: {self.deleted_mots}")
    #         for resultado_id in self.deleted_mots:
    #             delete_mot_by_resultado_id(prueba_contador_id, resultado_id)

    #     # Step 5: Insert new .mot files
    #     if self.uploaded_files:
    #         # Filter to get new (unsaved) files
    #         raw_new_files = [
    #             (res_id, ejercicio, tipo_m, file_path)
    #             for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
    #             if res_id is None
    #         ]

    #         # Skip duplicates if in edit mode
    #         if self.edit_mode:
    #             existing_filenames = get_existing_mot_filenames(
    #                 prueba_contador_id)
    #             print(f"🧠 Existing MOT filenames in DB: {existing_filenames}")
    #             raw_new_files = [
    #                 (res_id, ejercicio, tipo_m, file_path)
    #                 for res_id, ejercicio, tipo_m, file_path in raw_new_files
    #                 if file_path and os.path.basename(file_path) not in existing_filenames
    #             ]

    #         # Convert to binary
    #         new_files_to_insert = [
    #             (res_id, ejercicio, self.to_binary_blob(file_path), file_path)
    #             for res_id, ejercicio, tipo_m, file_path in raw_new_files
    #         ]

    #         resultado_ids = []
    #         if hasattr(self, "deleted_mots"):
    #             deleted_file_paths = {f[2] for f in self.deleted_mots}
    #             self.uploaded_files = [
    #                 entry for entry in self.uploaded_files
    #                 if entry[3] not in deleted_file_paths
    #             ]
    #         if new_files_to_insert:
    #             resultado_ids = insert_mot_results(
    #                 prueba_contador_id=prueba_contador_id,
    #                 tipo_movimiento=tipo,
    #                 uploaded_files=new_files_to_insert,
    #             )

    #         # Update uploaded_files with new resultado_ids
    #         idx = 0
    #         for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
    #             if res_id is None:
    #                 filename = os.path.basename(file_path)
    #                 if not self.edit_mode or filename not in existing_filenames:
    #                     self.uploaded_files[i] = (
    #                         resultado_ids[idx], ejercicio, tipo_m, file_path
    #                     )
    #                     idx += 1

    #         # Report success
    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         message = "\n".join(saved_names)
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
    #         )

    #         # Save files to disk
    #         for _, _, _, file_path in raw_new_files:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    # def submit(self):
    #     # Step 1: Validate inputs
    #     if not self.validate_inputs():
    #         return

    #     print(f"🐞 DEBUG: self.paciente_id = {self.paciente_id}")

    #     # Step 2: Collect form data
    #     new_data = self.collect_form_data()
    #     print(new_data)

    #     paciente_id = new_data["paciente_id"]
    #     prueba_contador_id = new_data["prueba_contador_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     print(f"📦 DEBUG: new_data = {new_data}")

    #     # Step 3: Insert or update record
    #     if self.edit_mode:
    #         update_prueba(prueba_contador_id, new_data)

    #         if hasattr(self, "patient_folder_path"):
    #             session_folder = os.path.join(
    #                 self.patient_folder_path,
    #                 f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
    #             )
    #             os.makedirs(session_folder, exist_ok=True)
    #         else:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo determinar el directorio de sesión.")
    #             return
    #     else:
    #         success, prueba_contador_id, session_folder = self.save_test_and_create_folder()
    #         if not success:
    #             return

    #     def to_binary_blob(file_path):
    #         with open(file_path, 'rb') as f:
    #             return f.read()

    #     # Step 4: Delete .mot files marked for deletion
    #     if self.edit_mode and hasattr(self, "deleted_mots"):
    #         print(f"🗑️ About to delete resultado_ids: {self.deleted_mots}")
    #         for resultado_id in self.deleted_mots:
    #             delete_mot_by_resultado_id(prueba_contador_id, resultado_id)

    #     # Step 5: Insert new .mot files
    #     if self.uploaded_files:
    #         new_files_to_insert = [
    #             (res_id, ejercicio, to_binary_blob(file_path), file_path)
    #             for res_id, ejercicio, tipo_m, file_path in new_files_to_insert]
    #         # new_files_to_insert = [
    #         #     (res_id, ejercicio, tipo_m, file_path)
    #         #     for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
    #         #     if res_id is None
    #         # ]

    #         # 🧠 Remove duplicates if in edit mode
    #         if self.edit_mode:
    #             existing_filenames = get_existing_mot_filenames(
    #                 prueba_contador_id)
    #             print(f"🧠 Existing MOT filenames in DB: {existing_filenames}")

    #             filtered_new_files = []
    #             for res_id, ejercicio, tipo_m, file_path in new_files_to_insert:
    #                 filename = os.path.basename(file_path)
    #                 if filename in existing_filenames:
    #                     print(f"⚠️ Skipping duplicate: {filename}")
    #                 else:
    #                     filtered_new_files.append(
    #                         (res_id, ejercicio, tipo_m, file_path))
    #             new_files_to_insert = filtered_new_files

    #         # Insert new entries into the DB
    #         resultado_ids = []
    #         if new_files_to_insert:
    #             resultado_ids = insert_mot_results(
    #                 prueba_contador_id=prueba_contador_id,
    #                 tipo_movimiento=tipo,
    #                 uploaded_files=new_files_to_insert,
    #             )

    #         # Update uploaded_files list with new resultado_ids (skip if duplicate)
    #         idx = 0
    #         for i, (res_id, ejercicio, tipo_m, file_path) in enumerate(self.uploaded_files):
    #             if res_id is None:
    #                 filename = os.path.basename(file_path)
    #                 if not self.edit_mode or filename not in existing_filenames:
    #                     self.uploaded_files[i] = (
    #                         resultado_ids[idx], ejercicio, tipo_m, file_path
    #                     )
    #                     idx += 1

    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         message = "\n".join(saved_names)
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
    #         )

    #         # Save the actual files to disk
    #         for _, _, _, file_path in new_files_to_insert:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    # def submit(self):

    #     # Step 1: Validate inputs
    #     if not self.validate_inputs():
    #         return

    #     print(f"🐞 DEBUG: self.paciente_id = {self.paciente_id}")

    #     # Step 2: Collect form data
    #     new_data = self.collect_form_data()
    #     print(new_data)

    #     paciente_id = new_data["paciente_id"]
    #     prueba_contador_id = new_data["prueba_contador_id"]
    #     paciente_prueba_numero = new_data["paciente_prueba_numero"]
    #     tipo = new_data.get("tipo", "")

    #     print(f"📦 DEBUG: new_data = {new_data}")

    #     # Step 3: Insert or update record
    #     if self.edit_mode:
    #         update_prueba(prueba_contador_id, new_data)

    #         # ✅ Recover session folder path for edit mode
    #         if hasattr(self, "patient_folder_path"):
    #             session_folder = os.path.join(
    #                 self.patient_folder_path,
    #                 f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
    #             )
    #             os.makedirs(session_folder, exist_ok=True)
    #         else:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo determinar el directorio de sesión.")
    #             return
    #     else:
    #         success, prueba_contador_id, session_folder = self.save_test_and_create_folder()
    #         if not success:
    #             return

    #     # Step 5: Delete .mot files marked for deletion
    #     if self.edit_mode and hasattr(self, "deleted_mots"):
    #         print(f"🗑️ About to delete resultado_ids: {self.deleted_mots}")
    #         for resultado_id in self.deleted_mots:
    #             delete_mot_by_resultado_id(prueba_contador_id, resultado_id)

    #     # Step 6: Handle uploaded files
    #     if self.uploaded_files:

    #         new_files_to_insert = [
    #             (res_id, ejercicio, tipo_m, file_path)
    #             for res_id, ejercicio, tipo_m, file_path in self.uploaded_files
    #             if res_id is None
    #         ]

    #         # 🧠 Filter out duplicates if in edit mode
    #         if self.edit_mode:
    #             existing_filenames = get_existing_mot_filenames(
    #                 prueba_contador_id)
    #             print(f"🧠 Existing MOT filenames in DB: {existing_filenames}")

    #             filtered_new_files = []
    #             for res_id, ejercicio, tipo_m, file_path in new_files_to_insert:
    #                 filename = os.path.basename(file_path)
    #                 if filename in existing_filenames:
    #                     print(f"⚠️ Skipping duplicate: {filename}")
    #                 else:
    #                     filtered_new_files.append(
    #                         (res_id, ejercicio, tipo_m, file_path))

    #             new_files_to_insert = filtered_new_files

    #         # Insert remaining new ones
    #         resultado_ids = []
    #         if new_files_to_insert:
    #             resultado_ids = insert_mot_results(
    #                 prueba_contador_id=prueba_contador_id,
    #                 tipo_movimiento=tipo,
    #                 uploaded_files=new_files_to_insert,
    #             )

    #         idx = 0
    #         for i in range(len(self.uploaded_files)):
    #             if self.uploaded_files[i][0] is None:
    #                 filename = os.path.basename(self.uploaded_files[i][3])
    #                 if filename not in existing_filenames:  # Only update inserted ones
    #                     self.uploaded_files[i] = (
    #                         resultado_ids[idx],
    #                         self.uploaded_files[i][1],
    #                         self.uploaded_files[i][2],
    #                         self.uploaded_files[i][3]
    #                     )
    #                     idx += 1

    #         saved_names = [
    #             os.path.basename(file_path) if file_path else "[SIN RUTA]"
    #             for _, _, _, file_path in self.uploaded_files
    #         ]
    #         message = "\n".join(saved_names)
    #         QMessageBox.information(
    #             self, "Resultados guardados",
    #             f"{len(saved_names)} archivo(s) .mot guardado(s) en la base de datos:\n\n{message}"
    #         )

    #         # Copy all files (old and new) to disk
    #         # for _, _, _, file_path in self.uploaded_files:
    #         for _, _, _, file_path in new_files_to_insert:
    #             if file_path:
    #                 try:
    #                     filename = os.path.basename(file_path)
    #                     dest_path = os.path.join(session_folder, filename)
    #                     with open(file_path, 'rb') as fsrc, open(dest_path, 'wb') as fdst:
    #                         fdst.write(fsrc.read())
    #                 except Exception as e:
    #                     print(f"⚠️ Error saving {filename} to disk: {e}")
    #     else:
    #         QMessageBox.information(
    #             self, "Éxito", "Prueba guardada sin archivos .mot.")

    def validate_inputs(self):
        required_fields = [
            self.inputTipo,
            self.inputSimetria,
            self.inputHombro,
            self.comboResponsable,
            self.comboEntidadID,
        ]

        for field in required_fields:
            if field is None:
                QMessageBox.warning(
                    self,
                    "Campos requeridos",
                    "Por favor completa todos los campos obligatorios antes de continuar."
                )
                return False
        return True

    def collect_form_data(self):

        full_text = self.comboResponsable.currentText().strip()
        match = re.match(r"\[(.*?)\]", full_text)

        print(f"full_text  {full_text}")
        print(f"match  {match}")

        if match:
            responsable_tipo = match.group(1)
        else:
            responsable_tipo = None  # or fallback/default

        return {
            "paciente_id": self.paciente_id,
            "prueba_contador_id": self.inputContadorID.text().strip(),
            "paciente_prueba_numero": self.paciente_prueba_numero,
            "fecha_realizacion": self.inputFecha.date().toString("yyyy-MM-dd"),
            "tipo": self.inputTipo.currentText().strip(),
            "simetria": self.inputSimetria.currentText().strip(),
            "hombro_afectado": self.inputHombro.currentText().strip(),
            "responsable_tipo": responsable_tipo,
            "responsable_id": int(self.comboEntidadID.currentText().strip()) if self.comboEntidadID.currentText().strip().isdigit() else None, }

    def load_entidad_contratante_options(self, keep_selection=False):
        from helpers.prueba_helpers import get_all_responsables

        current_responsable_index = self.comboResponsable.currentIndex()
        current_entidad_id = self.comboEntidadID.currentText()

        self.comboResponsable.clear()
        self.comboEntidadID.clear()
        self.responsable_lookup = {}

        # Add blank entry first
        self.comboResponsable.addItem("")
        self.comboEntidadID.addItem("")
        self.responsable_lookup[0] = None

        rows = get_all_responsables()

        for idx, row in enumerate(rows, start=1):
            display = f"[{row['tipo'].capitalize()}] {row['nombre']}"
            self.comboResponsable.addItem(display)
            self.comboEntidadID.addItem(str(row["responsable_id"]))
            self.responsable_lookup[idx] = {
                "responsable_id": row["responsable_id"],
                "tipo": row["tipo"]
            }

        # Restore previous selection if desired
        if keep_selection:
            self.comboResponsable.setCurrentIndex(
                current_responsable_index)

            idx = self.comboEntidadID.findText(current_entidad_id)
            if idx != -1:
                self.comboEntidadID.setCurrentIndex(idx)
        else:
            # Default to blank (index 0)
            self.comboResponsable.setCurrentIndex(0)
            self.comboEntidadID.setCurrentIndex(0)

    def validate_file_count_border(self):
        if len(self.uploaded_files) != 9:
            self.tableUploadedFiles.setStyleSheet(
                "QTableWidget { border: 2px solid red; }"
            )
        else:
            self.tableUploadedFiles.setStyleSheet(
                "QTableWidget { border: 1px solid gray; }"
            )
            # ✅ Force font to stay consistent

        font = QFont("Segoe UI", 12)
        self.tableUploadedFiles.setFont(font)
        self.tableUploadedFiles.verticalHeader().setFont(font)

    # def load_entidad_contrante_options(self):
    #     from helpers.prueba_helpers import get_all_responsables
    #     self.comboResponsable.clear()
    #     self.comboEntidadID.clear()
    #     self.responsable_lookup = {}

    #     # Add blank entry first
    #     self.comboResponsable.addItem("")
    #     self.comboEntidadID.addItem("")
    #     self.responsable_lookup[0] = None

    #     rows = get_all_responsables()

    #     for idx, row in enumerate(rows, start=1):
    #         display = f"[{row['tipo'].capitalize()}] {row['nombre']}"
    #         self.comboResponsable.addItem(display)
    #         self.comboEntidadID.addItem(str(row["responsable_id"]))

    #         self.responsable_lookup[idx] = {
    #             "responsable_id": row["responsable_id"],
    #             "tipo": row["tipo"]
    #         }

    #     # Default to blank (index 0)
    #     self.comboResponsable.setCurrentIndex(0)
    #     self.comboEntidadID.setCurrentIndex(0)

    # def load_entidad_contrante_options(self):
    #     from helpers.prueba_helpers import get_all_responsables
    #     self.comboResponsable.clear()
    #     self.comboEntidadID.clear()
    #     self.responsable_lookup = {}

    #     rows = get_all_responsables()

    #     for idx, row in enumerate(rows):
    #         display = f"[{row['tipo'].capitalize()}] {row['nombre']}"
    #         self.comboResponsable.addItem(display)
    #         self.responsable_lookup[idx] = {
    #             "responsable_id": row["responsable_id"],
    #             "tipo": row["tipo"]
    #         }

    #         # 🔁 Populate comboEntidadID with just the raw ID values
    #         self.comboEntidadID.addItem(str(row["responsable_id"]))

    #     if self.comboResponsable.count() > 0:
    #         self.comboResponsable.setCurrentIndex(0)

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
                "Movimientos Netos": "MN",
            }
            simetria_map = {
                "Simetría Temporal": "ST",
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
                    "responsable_id": self.responsable_id,
                    "responsable_tipo": self.responsable_tipo,
                }

                insert_prueba(data)

                # ✅ After inserting, create prueba folder
                timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                folder_name = f"{tipo}_{simetria}_{hombro}_{timestamp}"

                pacientes_dir = os.path.join(
                    ".", "pacientes", str(paciente_id))
                full_prueba_folder = os.path.join(pacientes_dir, folder_name)

                # os.makedirs(pacientes_dir, exist_ok=True)
                # os.makedirs(full_prueba_folder, exist_ok=True)

            self.new_prueba_numero = paciente_prueba_numero
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo crear las pruebas:\n{str(e)}")

    from helpers.prueba_helpers import get_session_folder_from_db
    import os

    def clear_uploaded_files(self):
        selected_rows = sorted(set(
            index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

        print(f"🧹 clear_uploaded_files() triggered")
        print(f"Selected rows: {selected_rows}")

        if not selected_rows:
            QMessageBox.warning(
                self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
            return

        if not hasattr(self, "deleted_mots"):
            self.deleted_mots = []

        for row in selected_rows:
            if 0 <= row < len(self.uploaded_files):
                entry = self.uploaded_files[row]

                if isinstance(entry, tuple) and len(entry) == 4:
                    resultado_id, ejercicio, tipo_mov, file_path = entry

                    # ✅ Only mark for deletion if file was saved to DB
                    if resultado_id is not None:
                        self.deleted_mots.append(
                            (resultado_id, ejercicio, file_path))
                        print(
                            f"🧹 Marked for deletion: resultado_id = {resultado_id}")

                        # ✅ Also delete from session folder (not source)
                        if self.edit_mode:
                            from helpers.prueba_helpers import get_session_folder_from_db
                            session_folder = get_session_folder_from_db(
                                self.prueba_contador_id)

                            if session_folder:
                                filename = os.path.basename(file_path)
                                session_file_path = os.path.join(
                                    session_folder, filename)

                                if os.path.exists(session_file_path):
                                    try:
                                        os.remove(session_file_path)
                                        print(
                                            f"🗑️ Deleted from session folder: {session_file_path}")
                                    except Exception as e:
                                        print(
                                            f"⚠️ Error deleting {session_file_path}: {e}")
                                else:
                                    print(
                                        f"⚠️ File not found: {session_file_path}")
                            else:
                                print("❌ Could not get session folder path from DB")

                # ✅ Always remove from UI and memory, whether saved or not
                del self.uploaded_files[row]
                self.tableUploadedFiles.removeRow(row)

        self.validate_file_count_border()

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     print(f"🧹 clear_uploaded_files() triggered")
    #     print(f"Selected rows: {selected_rows}")

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     if not hasattr(self, "deleted_mots"):
    #         self.deleted_mots = []

    #     session_folder = None
    #     if self.edit_mode:
    #         session_folder = get_session_folder_from_db(
    #             self.prueba_contador_id)
    #         if not session_folder:
    #             QMessageBox.critical(
    #                 self, "Error", "No se pudo obtener la ruta de la sesión desde la base de datos.")
    #             return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id, ejercicio, tipo_mov, file_path = entry

    #                 if resultado_id is not None:
    #                     self.deleted_mots.append(
    #                         (resultado_id, ejercicio, file_path))
    #                     print(
    #                         f"🧹 Marked for deletion: resultado_id = {resultado_id}")

    #                     if self.edit_mode:
    #                         # Only delete from session folder (safe)
    #                         filename = os.path.basename(file_path)
    #                         session_file_path = os.path.join(
    #                             session_folder, filename)

    #                         if os.path.exists(session_file_path):
    #                             try:
    #                                 os.remove(session_file_path)
    #                                 print(
    #                                     f"🗑️ Deleted from session folder: {session_file_path}")
    #                             except Exception as e:
    #                                 print(
    #                                     f"⚠️ Error deleting from session folder: {e}")
    #                         else:
    #                             print(
    #                                 f"⚠️ File not found in session folder: {session_file_path}")
    #                 else:
    #                     print(f"⚠️ Skipping unsaved file (row {row})")

    #             # Remove from memory and UI
    #             del self.uploaded_files[row]
    #             self.tableUploadedFiles.removeRow(row)

    #     self.validate_file_count_border()

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     if not hasattr(self, "deleted_mots"):
    #         self.deleted_mots = []

    #     # Get session folder from DB
    #     session_folder = get_session_folder_from_db(self.prueba_contador_id)
    #     if not session_folder:
    #         QMessageBox.critical(
    #             self, "Error", "No se pudo obtener la ruta de la sesión desde la base de datos.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]
    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id, ejercicio, _, file_path = entry
    #                 if resultado_id is not None:
    #                     self.deleted_mots.append(
    #                         (resultado_id, ejercicio, file_path))
    #                     print(
    #                         f"🗑️ Marked for deletion: resultado_id = {resultado_id}")

    #                     # Delete from session folder
    #                     filename = os.path.basename(file_path)
    #                     session_file_path = os.path.join(
    #                         session_folder, filename)
    #                     if os.path.exists(session_file_path):
    #                         try:
    #                             os.remove(session_file_path)
    #                             print(
    #                                 f"🧹 Deleted from session folder: {session_file_path}")
    #                         except Exception as e:
    #                             print(
    #                                 f"⚠️ Could not delete from session folder: {e}")
    #                 else:
    #                     print(f"⚠️ Skipped unsaved file (row {row})")

    #                 # Remove from list and UI
    #                 del self.uploaded_files[row]
    #                 self.tableUploadedFiles.removeRow(row)

    #     self.validate_file_count_border()

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     print(f"🧹 clear_uploaded_files() triggered")
    #     print(f"Selected rows: {selected_rows}")

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     if not hasattr(self, "deleted_mots"):
    #         self.deleted_mots = []

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             # ✅ You were missing this line
    #             entry = self.uploaded_files[row]

    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id, ejercicio, _, file_path = entry
    #                 if resultado_id is not None:
    #                     self.deleted_mots.append(
    #                         (resultado_id, ejercicio, file_path))
    #                     print(
    #                         f"🧹 Marked for deletion: resultado_id = {resultado_id}")
    #                 else:
    #                     print(
    #                         f"⚠️ Skipping file not yet saved to DB (row {row})")

    #             # Remove from internal list and UI
    #             del self.uploaded_files[row]
    #             self.tableUploadedFiles.removeRow(row)

    #     self.validate_file_count_border()

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     print(f"🧹 clear_uploaded_files() triggered")
    #     print(f"Selected rows: {selected_rows}")

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     if not hasattr(self, "deleted_mots"):
    #         self.deleted_mots = []

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             # entry = self.uploaded_files[row]
    #             resultado_id, ejercicio, _, file_path = entry
    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 # resultado_id = entry[0]
    #                 if resultado_id is not None:
    #                     self.deleted_mots.append(
    #                         (resultado_id, ejercicio, file_path))
    #                     print(
    #                         f"🧹 Marked for deletion: resultado_id = {resultado_id}")
    #                 # if resultado_id is not None:
    #                 #     # self.deleted_mots.append(resultado_id)
    #                 #     self.deleted_mots.append(
    #                 #         (resultado_id, ejercicio, file_path))
    #                     print(
    #                         f"🧹 Marked for deletion: resultado_id = {resultado_id}")
    #                 else:
    #                     print(
    #                         f"⚠️ Skipping file not yet saved to DB (row {row})")

    #             # Remove from list and UI
    #             del self.uploaded_files[row]
    #             self.tableUploadedFiles.removeRow(row)
    #     self.validate_file_count_border()

    def upload_file(self):

        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos de movimiento",
            "",
            "Archivos de movimiento (*.mot);;Todos los archivos (*)"
        )

        if file_paths:
            added_files = 0

            for path in file_paths:
                new_file_name = os.path.basename(path)

                # Check if a file with the same name already exists
                existing_index = next(
                    (i for i, f in enumerate(self.uploaded_files)
                     if os.path.basename(f[3]) == new_file_name),
                    None
                )

                if existing_index is not None:
                    reply = QMessageBox.question(
                        self,
                        "Archivo duplicado",
                        f"Ya existe un archivo llamado '{new_file_name}' en esta prueba.\n¿Deseas reemplazarlo?",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.No
                    )
                    if reply == QMessageBox.No:
                        continue
                    else:
                        # Remove the existing file entry
                        del self.uploaded_files[existing_index]

                try:
                    with open(path, "rb") as f:
                        binary = f.read()

                    ejercicio = os.path.splitext(new_file_name)[0]
                    self.uploaded_files.append(
                        (None, ejercicio, binary, path)
                    )
                    added_files += 1

                except Exception as e:
                    print(f"❌ Error de lectura {path}: {e}")
                    continue

            self.populate_uploaded_files_table()

            if added_files:
                QMessageBox.information(
                    self,
                    "Archivos cargados",
                    f"{added_files} archivo(s) agregado(s) correctamente."
                )
            else:
                QMessageBox.information(
                    self,
                    "Carga cancelada",
                    "No se agregó ningún archivo nuevo."
                )
        else:
            QMessageBox.information(
                self, "Sin selección", "No se seleccionaron archivos.")

        self.validate_file_count_border()

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     print(f"🧹 clear_uploaded_files() triggered")
    #     print(f"Selected rows: {selected_rows}")

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # if isinstance(entry, tuple) and len(entry) == 4:
    #             #     resultado_id = entry[0]
    #             #     if not hasattr(self, "deleted_mots"):
    #             #         self.deleted_mots = []
    #             #     self.deleted_mots.append(resultado_id)
    #             #     print(
    #             #         f"🧹 Marked for deletion: resultado_id = {resultado_id}")

    #             # Remove from list and UI
    #             del self.uploaded_files[row]
    #             self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     print("🧹 clear_uploaded_files() triggered")

    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)
    #     print("Selected rows:", selected_rows)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id = entry[0]
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 self.deleted_mots.append(resultado_id)
    #                 print(
    #                     f"🗑 Marked for deletion: resultado_id = {resultado_id}")

    #             # ✅ Remove from UI and memory
    #             self.tableUploadedFiles.removeRow(row)

    #     # ✅ Must be done AFTER removing rows from UI
    #     self.uploaded_files = [
    #         entry for i, entry in enumerate(self.uploaded_files)
    #         if i not in selected_rows
    #     ]

    #     print("🧹 clear_uploaded_files() triggered")
    #     print("Selected rows:", selected_rows)
    #     print("Current uploaded_files structure:")
    #     for i, entry in enumerate(self.uploaded_files):
    #         print(f"Row {i}: {entry}")

    # def clear_uploaded_files(self):

    #     print("🧹 clear_uploaded_files() triggered")
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)
    #     print("Selected rows:", selected_rows)
    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # ✅ Extract resultado_id
    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id = entry[0]
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 self.deleted_mots.append(resultado_id)
    #                 print(
    #                     f"🧹 Marked for deletion: resultado_id = {resultado_id}")

    #             # ✅ Remove from list and UI
    #             self.uploaded_files.pop(row)
    #             self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # ✅ Check if it's an entry with resultado_id
    #             if isinstance(entry, tuple) and len(entry) == 4:
    #                 resultado_id = entry[0]
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 self.deleted_mots.append(resultado_id)
    #                 print(
    #                     f"🧹 Marked for deletion: resultado_id = {resultado_id}")

    #             del self.uploaded_files[row]

    #         self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             if len(entry) == 4:
    #                 resultado_id = entry[0]
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 self.deleted_mots.append(resultado_id)
    #                 print(
    #                     f"🧹 Marking for deletion resultado_id = {resultado_id}")

    #             del self.uploaded_files[row]
    #         self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]
    #             if self.edit_mode:
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 resultado_id = entry[0]  # Now the first item in tuple
    #                 self.deleted_mots.append(resultado_id)

    #             del self.uploaded_files[row]
    #         self.tableUploadedFiles.removeRow(row)

        # for row in selected_rows:
        #     if 0 <= row < len(self.uploaded_files):
        #         # ✅ Track resultado_id (1-based) for deletion
        #         if self.edit_mode:
        #             if not hasattr(self, "deleted_mots"):
        #                 self.deleted_mots = []
        #             resultado_id = row + 1
        #             self.deleted_mots.append(resultado_id)

        #         # ✅ Remove from internal list and table
        #         del self.uploaded_files[row]
        #     self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # Track resultado_id for deletion in edit mode
    #             if self.edit_mode:
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 resultado_id = row + 1  # 1-based index like in DB
    #                 self.deleted_mots.append(resultado_id)

    #             # Remove file from memory/UI
    #             del self.uploaded_files[row]
    #         self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # Determine file_path for possible use (still useful in UI)
    #             if isinstance(entry, tuple) and len(entry) == 3:
    #                 ejercicio, blob, file_path = entry
    #             else:
    #                 ejercicio, blob = entry
    #                 file_path = None

    #             # ✅ Track resultado_id if in edit mode
    #             if self.edit_mode:
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 resultado_id = row + 1  # assuming 1-based indexing as in DB
    #                 self.deleted_mots.append(resultado_id)

    #             # Remove from memory/UI
    #             del self.uploaded_files[row]
    #         self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             entry = self.uploaded_files[row]

    #             # Handle both 2-tuple and 3-tuple formats
    #             if isinstance(entry, tuple) and len(entry) == 3:
    #                 ejercicio, blob, file_path = entry
    #             else:
    #                 ejercicio, blob = entry
    #                 file_path = None

    #             # Track deletions if editing
    #             if self.edit_mode and file_path:
    #                 if not hasattr(self, "deleted_mots"):
    #                     self.deleted_mots = []
    #                 self.deleted_mots.append(file_path)

    #             # Remove from uploaded list
    #             del self.uploaded_files[row]

    #         # Remove from UI
    #         self.tableUploadedFiles.removeRow(row)

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)

    #     if not selected_rows:
    #         QMessageBox.warning(
    #             self, "Nada seleccionado", "Por favor selecciona al menos un archivo para borrar.")
    #         return

    #     for row in selected_rows:
    #         if 0 <= row < len(self.uploaded_files):
    #             del self.uploaded_files[row]
    #         self.tableUploadedFiles.removeRow(row)

    #     # Optional: mark that files were removed, if in edit mode
    #     if self.edit_mode:
    #         print("✅ Archivo(s) marcado(s) para eliminación del DB al guardar.")

    # def clear_uploaded_files(self):
    #     selected_rows = sorted(set(
    #         index.row() for index in self.tableUploadedFiles.selectedIndexes()), reverse=True)
    #     for row in selected_rows:
    #         filepath = self.uploaded_files[row]
    #         self.uploaded_files.remove(filepath)
    #         self.tableUploadedFiles.removeRow(row)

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

    # def populate_uploaded_files_table(self):
    #     self.tableUploadedFiles.setRowCount(len(self.uploaded_files))
    #     for row_idx, entry in enumerate(self.uploaded_files):
    #         if len(entry) == 4:
    #             resultado_id, ejercicio, _, file_path = entry
    #             label = os.path.basename(file_path) if file_path else ejercicio
    #         elif len(entry) == 2:
    #             file_path, _ = entry
    #             label = os.path.basename(file_path)
    #         else:
    #             label = "Archivo desconocido"

    #         item = QTableWidgetItem(label)
    #         item.setToolTip(label)
    #         self.tableUploadedFiles.setItem(row_idx, 0, item)

    def populate_uploaded_files_table(self):
        self.tableUploadedFiles.setRowCount(0)

        for row_idx, entry in enumerate(self.uploaded_files):
            if len(entry) == 4:
                resultado_id, ejercicio, _, file_path = entry
            elif len(entry) == 2:
                file_path, _ = entry
                resultado_id, cursor.execute = None, os.path.splitext(
                    os.path.basename(file_path))[0]
            else:
                resultado_id, ejercicio, file_path = None, "Desconocido", None

            if file_path:
                file_name = os.path.basename(file_path)
                label = f"{file_name}  ({file_path})"
            else:
                label = ejercicio

            item = QTableWidgetItem(label)
            item.setToolTip(label)  # Optional: keep tooltip too
            self.tableUploadedFiles.insertRow(row_idx)
            self.tableUploadedFiles.setItem(row_idx, 0, item)
        self.validate_file_count_border()

    # def populate_uploaded_files_table(self):
    #     self.tableUploadedFiles.setRowCount(len(self.uploaded_files))

    #     for row_idx, entry in enumerate(self.uploaded_files):
    #         if len(entry) == 4:
    #             resultado_id, ejercicio, _, file_path = entry
    #             label = os.path.basename(file_path) if file_path else ejercicio
    #         elif len(entry) == 2:
    #             file_path, _ = entry
    #             label = os.path.basename(file_path)
    #         else:
    #             label = "Archivo desconocido"
    #             file_path = None

    #         item = QTableWidgetItem(label)
    #         item.setToolTip(
    #             file_path if file_path else "Archivo cargado sin ruta")
    #         self.tableUploadedFiles.setItem(row_idx, 0, item)

    # def populate_uploaded_files_table(self):
    #     # from PyQt5.QtWidgets import QTableWidgetItem

    #     self.tableUploadedFiles.setRowCount(len(self.uploaded_files))
    #     self.tableUploadedFiles.setColumnCount(1)
    #     self.tableUploadedFiles.setHorizontalHeaderLabels(["Archivo"])
    #     self.tableUploadedFiles.setMinimumWidth(400)
    #     self.tableUploadedFiles.setSizePolicy(
    #         QSizePolicy.Expanding, QSizePolicy.Preferred)
    #     self.tableUploadedFiles.setColumnWidth(0, 659)

    #     # for row_idx, (file_path, _) in enumerate(self.uploaded_files):
    #     #     # filename_item = QTableWidgetItem(os.path.basename(file_path))
    #     #     item = QTableWidgetItem(file_path)
    #     #     item.setToolTip(file_path)
    #     #     self.tableUploadedFiles.setItem(row_idx, 0, item)

    #     for row_idx, (_, ejercicio, _, file_path) in enumerate(self.uploaded_files):
    #         self.tableUploadedFiles.insertRow(row_idx)

    #         # Column 0: Show file name or path
    #         item = QTableWidgetItem(file_path)
    #         item.setToolTip(file_path)
    #         self.tableUploadedFiles.setItem(row_idx, 0, item)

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

    # def save_test_and_create_folder(self):
    #     import os
    #     import datetime
    #     from PyQt5.QtWidgets import QMessageBox
    #     from helpers.prueba_helpers import insert_prueba, get_next_prueba_contador_id, get_next_paciente_prueba_numero, insert_mot_results

    #     paciente_id = self.inputPacienteID.text().strip()
    #     fecha_realizacion = self.inputFecha.dateTime().toString("yyyy-MM-dd HH:mm:ss")
    #     tipo = self.inputTipo.currentText()
    #     simetria = self.inputSimetria.currentText()
    #     hombro_afectado = self.inputHombro.currentText()
    #     selected_db = self.selected_db

    #     if not self.uploaded_files:
    #         QMessageBox.warning(
    #             self, "Faltan archivos", "Por favor, suba al menos un archivo .mot o .sto.")
    #         return

    #     saved_names = []

    #     for file_path in self.uploaded_files:
    #         new_prueba_contador_id = get_next_prueba_contador_id(
    #             db_choice=selected_db)
    #         paciente_prueba_numero = get_next_paciente_prueba_numero(
    #             paciente_id, db_choice=selected_db)
    #         archivo_medido = os.path.basename(file_path)

    #         # Insert Pruebas row
    #         insert_prueba({
    #             "prueba_contador_id": new_prueba_contador_id,
    #             "paciente_id": paciente_id,
    #             "paciente_prueba_numero": paciente_prueba_numero,
    #             "fecha_realizacion": fecha_realizacion,
    #             "tipo": tipo,
    #             "simetria": simetria,
    #             "hombro_afectado": hombro_afectado,
    #             "archivo_medido": archivo_medido,
    #             "responsable_tipo": self.selected_source_type,
    #             "responsable_id": self.selected_source_id
    #         }, db_choice=selected_db)

    #         # Copy file to patient folder
    #         timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    #         folder_name = f"{tipo}_{simetria}_{hombro_afectado}_{timestamp}"
    #         target_folder = os.path.join("pacientes", paciente_id, folder_name)
    #         # os.makedirs(target_folder, exist_ok=True)

    #         dest_path = os.path.join(target_folder, archivo_medido)
    #         try:
    #             with open(file_path, 'rb') as src, open(dest_path, 'wb') as dst:
    #                 dst.write(src.read())
    #         except Exception as e:
    #             print(f"❌ Error copying {file_path} → {dest_path}: {e}")
    #             continue

    #         # Insert into PruebaResultados
    #         insert_mot_results(
    #             prueba_contador_id=new_prueba_contador_id,
    #             tipo_movimiento=tipo,
    #             uploaded_files=[file_path],
    #             db_choice=selected_db
    #         )

    #         saved_names.append(archivo_medido)

    #     QMessageBox.information(
    #         self,
    #         "Guardado",
    #         f"{len(saved_names)} archivo(s) guardado(s):\n\n" +
    #         "\n".join(saved_names)
    #     )
    #     self.accept()

    # def save_test_and_create_folder(self):
    #     from database.db import get_selected_connection
    #     from helpers.prueba_helpers import create_session_folder

    #     connection = get_selected_connection()
    #     cursor = connection.cursor()

    #     tipo = self.inputTipo.currentText().strip()
    #     simetria = self.inputSimetria.currentText().strip()
    #     hombro = self.inputHombro.currentText().strip()

    #     creado = actualizado = QDate.currentDate().toString("yyyy-MM-dd")

    #     # Insert test row into Pruebas table
    #     cursor.execute(
    #         """
    #         INSERT INTO Pruebas (
    #             paciente_id, paciente_prueba_numero, fecha_realizacion,
    #             tipo, simetria, hombro_afectado, creado, actualizado
    #         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    #         """,
    #         (
    #             self.paciente_id,
    #             self.paciente_prueba_numero,
    #             self.fecha_realizacion,
    #             tipo,
    #             simetria,
    #             hombro,
    #             creado,
    #             actualizado
    #         )
    #     )
    #     self.prueba_contador_id = cursor.lastrowid

    #     # Retrieve cedula and fecha_nacimiento to build folder
    #     cursor.execute(
    #         "SELECT cedula, fecha_nacimiento FROM Pacientes WHERE paciente_id = ?", (self.paciente_id,))
    #     row = cursor.fetchone()
    #     if not row:
    #         QMessageBox.critical(
    #             self, "Error", "No se encontró el paciente en la base de datos.")
    #         return False

    #     cedula, fecha_nacimiento = row

    #     # Create session folder using helper
    #     session_folder_path = create_session_folder(
    #         paciente_id=self.paciente_id,
    #         cedula=cedula,
    #         fecha_nacimiento=fecha_nacimiento,
    #         paciente_prueba_numero=self.paciente_prueba_numero,
    #         prueba_contador_id=self.prueba_contador_id
    #     )

    #     # Save folder_path to Pruebas table
    #     cursor.execute(
    #         "UPDATE Pruebas SET folder_path = ? WHERE prueba_contador_id = ?",
    #         (session_folder_path, self.prueba_contador_id)
    #     )

    #     connection.commit()
    #     return True

    def populate_entidad_fields(self, data):
        self.inputNIT.setText(data.get("nit", ""))
        self.inputDireccion.setText(data.get("direccion", ""))
        self.inputTelefono.setText(data.get("telefono", ""))
        self.inputCorreo.setText(data.get("correo", ""))
        self.inputContrato.setText(data.get("contrato", ""))
        self.inputFechaContrato.setText(data.get("fecha", ""))

    def sync_responsable_details(self):
        idx = self.comboResponsable.currentIndex()
        if idx < 0:
            return

        selected = self.responsable_lookup.get(idx)
        if not selected:
            return

        responsable_id = selected["responsable_id"]
        tipo = selected["tipo"]

        self.selected_source_type = tipo
        self.selected_source_id = responsable_id

        from helpers.prueba_helpers import get_responsable_by_id
        data = get_responsable_by_id(responsable_id)

        if not data:
            return

        # Set comboEntidadID to the correct ID (if exists)
        id_str = str(responsable_id)
        id_index = self.comboEntidadID.findText(id_str)
        if id_index >= 0:
            self.comboEntidadID.setCurrentIndex(id_index)
        else:
            self.comboEntidadID.setCurrentIndex(-1)

        # Update other text fields
        self.inputDireccion.setText(data.get("direccion", ""))
        self.inputTelefono.setText(data.get("telefono", ""))
        self.inputCorreo.setText(data.get("correo", ""))
        self.inputNIT.setText(data.get("nit", ""))
        self.inputContrato.setText(data.get("numero_contrato", ""))
        self.inputFechaContrato.setText(data.get("fecha_contrato", ""))

    def sync_responsable_details_from_responsable(self):
        idx = self.comboResponsable.currentIndex()
        if idx <= 0:
            return  # Skip if blank or not selected

        selected = self.responsable_lookup.get(idx)
        if not selected:
            return

        responsable_id = selected["responsable_id"]
        self._update_fields_for_responsable_id(responsable_id)

    def sync_responsable_details_from_id(self):
        id_text = self.comboEntidadID.currentText()
        if not id_text.isdigit():
            return

        responsable_id = int(id_text)
        self._update_fields_for_responsable_id(responsable_id)

    def _update_fields_for_responsable_id(self, responsable_id):
        from helpers.prueba_helpers import get_responsable_by_id
        data = get_responsable_by_id(responsable_id)

        if not data:
            return

        # Set the matching index in comboResponsable
        for i, item in self.responsable_lookup.items():
            if item and item["responsable_id"] == responsable_id:
                self.comboResponsable.setCurrentIndex(i)
                self.selected_source_type = item["tipo"]
                self.selected_source_id = responsable_id
                break

        self.comboEntidadID.setCurrentText(str(responsable_id))
        self.inputDireccion.setText(data.get("direccion", ""))
        self.inputTelefono.setText(data.get("telefono", ""))
        self.inputCorreo.setText(data.get("correo", ""))
        self.inputContrato.setText(data.get("numero_contrato", ""))
        self.inputFechaContrato.setText(data.get("fecha_contrato", ""))
        self.inputNIT.setText(data.get("nit", ""))

    def save_responsable_changes(self):
        responsable_id = self.comboEntidadID.currentText()
        if not responsable_id:
            QMessageBox.warning(
                self, "Error", "No hay responsable seleccionado.")
            return

        from database.db import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Responsables
            SET direccion = ?, telefono = ?, nit = ?, correo = ?, numero_contrato = ?, fecha_contrato = ?
            WHERE responsable_id = ?
        """, (
            self.inputDireccion.text(),
            self.inputTelefono.text(),
            self.inputNIT.text(),
            self.inputCorreo.text(),
            self.inputContrato.text(),
            self.inputFechaContrato.text(),
            responsable_id
        ))
        conn.commit()
        conn.close()

        QMessageBox.information(
            self, "Guardado", "Datos actualizados correctamente.")
        # self.pushButtonGuardarCambios.hide()
        # self.pushButtonGuardarCambios.hide()
        self.set_fields_read_only(True)

    def delete_responsable(self):
        responsable_id = self.comboEntidadID.currentText()
        if not responsable_id:
            QMessageBox.warning(
                self, "Error", "No hay responsable seleccionado.")
            return

        confirm = QMessageBox.warning(
            self,
            "Confirmar eliminación",
            "¿Seguro que deseas eliminar este responsable? \n El contratante será eliminado permanentemente de la base de datos.",
            QMessageBox.Yes | QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            from database.db import get_connection
            conn = get_connection("SQLite")
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM Responsables WHERE responsable_id = ?", (responsable_id,))
            conn.commit()
            conn.close()

            QMessageBox.information(
                self, "Eliminado", "Responsable eliminado correctamente.")

            self.clear_contratante_fields()
            self.reload_responsables()  # Refresh dropdowns

    def reload_responsables(self):

        conn = get_connection("SQLite")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT responsable_id, nombre, tipo
            FROM Responsables
            ORDER BY nombre ASC
        """)
        responsables = cursor.fetchall()
        conn.close()

        self.comboResponsable.clear()
        self.comboEntidadID.clear()

        for r_id, nombre, tipo in responsables:
            label = f"[{tipo.capitalize()}] {nombre}"
            self.comboResponsable.addItem(label)
            self.comboEntidadID.addItem(str(r_id))

    # def delete_responsable(self):
    #     responsable_id = self.comboEntidadID.currentText()
    #     if not responsable_id:
    #         QMessageBox.warning(
    #             self, "Error", "No hay responsable seleccionado.")
    #         return

    #     confirm = QMessageBox.question(self, "Confirmar eliminación",
    #                                    "¿Seguro que deseas eliminar este responsable?",
    #                                    QMessageBox.Yes | QMessageBox.No)
    #     if confirm == QMessageBox.Yes:
    #         from database.db import get_connection
    #         conn = get_connection("SQLite")
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "DELETE FROM Responsables WHERE responsable_id = ?", (responsable_id,))
    #         conn.commit()
    #         conn.close()
    #         QMessageBox.information(
    #             self, "Eliminado", "Responsable eliminado correctamente.")
    #         self.clear_contratante_fields()

    def set_fields_read_only(self, value):
        self.inputDireccion.setReadOnly(value)
        self.inputTelefono.setReadOnly(value)
        self.inputNIT.setReadOnly(value)
        self.inputCorreo.setReadOnly(value)
        self.inputContrato.setReadOnly(value)
        self.inputFechaContrato.setReadOnly(value)

    def clear_contratante_fields(self):
        self.inputDireccion.clear()
        self.inputTelefono.clear()
        self.inputNIT.clear()
        self.inputCorreo.clear()
        self.inputContrato.clear()
        self.inputFechaContrato.clear()

    def enable_edit_mode(self):
        responsable_id = self.comboEntidadID.currentText().strip()

        if not responsable_id or not responsable_id.isdigit():
            QMessageBox.warning(self, "Sin selección",
                                "No hay responsable seleccionado para editar.")
            return

        self.set_fields_read_only(False)
        self.pushButtonGuardarCambios.setEnabled(True)

    # def create_session_folder(self, paciente_id, prueba_contador_id):
    #     import os
    #     from datetime import datetime
    #     # from helpers.database import get_connection
    #     from database.db import get_connection

    #     # ✅ Use the timestamped patient folder created during patient save
    #     base_folder = getattr(self, "patient_folder_path", None)

    #     if not base_folder:
    #         # Fallback only if not passed
    #         try:
    #             conn = get_connection()
    #             cursor = conn.cursor()
    #             cursor.execute(
    #                 "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #                 (paciente_id,)
    #             )
    #             row = cursor.fetchone()
    #             cursor.close()
    #             conn.close()

    #             if not row:
    #                 raise ValueError("No se encontró el paciente.")

    #             cedula, fecha_nacimiento = row
    #             fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #             timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    #             base_folder = os.path.join(
    #                 "pacientes",
    #                 f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}_{timestamp}"
    #             )

    #             os.makedirs(base_folder, exist_ok=True)

    #         except Exception as e:
    #             print(f"⚠️ Error creando carpeta base: {e}")
    #             return None

    #     # ✅ Always create session folder inside the base (timestamped) folder
    #     paciente_prueba_numero = getattr(self, "paciente_prueba_numero", "X")
    #     session_folder = os.path.join(
    #         base_folder,
    #         f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
    #     )

    #     try:
    #         os.makedirs(session_folder, exist_ok=True)
    #     except Exception as e:
    #         print(f"⚠️ Error creando carpeta de sesión: {e}")
    #         return None

    #     return session_folder

    # def create_session_folder(self, paciente_id, prueba_contador_id):
    #     from database.db import get_connection
    #     import os
    #     import datetime

    #     try:
    #         conn = get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()

    #         if not row:
    #             raise ValueError(f"No paciente found for ID {paciente_id}")

    #         cedula, fecha_nacimiento = row
    #         fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")

    #         # Final path: pacientes/{paciente_id}_{cedula}_{fecha_nacimiento}/serie_{prueba_contador_id}
    #         folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
    #         full_path = os.path.join(
    #             "pacientes", folder_name, f"serie_{prueba_contador_id}")
    #         os.makedirs(full_path, exist_ok=True)

    #         return full_path

    #     except Exception as e:
    #         print(f"⚠️ Error creating session folder: {e}")
    #         return None


# def create_session_folder(self, paciente_id, prueba_contador_id):
    #     import os
    #     import sqlite3

    #     # ✅ Prefer using the timestamped patient folder if it's been passed in
    #     base_folder = getattr(self, "patient_folder_path", None)

    #     if not base_folder:
    #         # Fallback: Try to construct non-timestamped path manually
    #         db_path = "main.db"  # 🔁 Change if your DB is elsewhere
    #         try:
    #             conn = sqlite3.connect(db_path)
    #             cursor = conn.cursor()
    #             cursor.execute(
    #                 "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #                 (paciente_id,)
    #             )
    #             row = cursor.fetchone()
    #             cursor.close()
    #             conn.close()

    #             if not row:
    #                 return None  # 🚫 Can't build folder without patient data

    #             cedula, fecha_nacimiento = row
    #             fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #             folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
    #             base_folder = os.path.join("pacientes", folder_name)

    #         except Exception as e:
    #             print(f"⚠️ Error accessing DB for patient folder: {e}")
    #             return None

    #     # ✅ Always return a session subfolder
    #     session_folder = os.path.join(
    #         base_folder, f"sesion_{prueba_contador_id}")
    #     os.makedirs(session_folder, exist_ok=True)
    #     return session_folder

    # def create_session_folder(self, paciente_id, prueba_contador_id):
    #     import os
    #     from helpers.database import get_connection

    #     # ✅ Prefer using the timestamped patient folder if it's been passed in
    #     base_folder = getattr(self, "patient_folder_path", None)

    #     if not base_folder:
    #         # Fallback: Rebuild non-timestamped folder name (not ideal)
    #         conn = get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #             (paciente_id,)
    #         )
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()

    #         if not row:
    #             return None  # 🚫 Can't build folder without data

    #         cedula, fecha_nacimiento = row
    #         fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #         folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
    #         base_folder = os.path.join("pacientes", folder_name)

    #     # ✅ Build session subfolder inside the correct patient folder
    #     session_folder = os.path.join(
    #         base_folder, f"sesion_{prueba_contador_id}")
    #     os.makedirs(session_folder, exist_ok=True)
    #     return session_folder

    # def create_session_folder(self, paciente_id, prueba_contador_id):
    #     import os

    #     try:
    #         conn = get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute(
    #             "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
    #             (paciente_id,)
    #         )
    #         row = cursor.fetchone()
    #         cursor.close()
    #         conn.close()
    #     except Exception as e:
    #         print(f"❌ Error fetching patient info: {e}")
    #         return None

    #     if not row:
    #         return None

    #     cedula, fecha_nacimiento = row
    #     fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #     base_prefix = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"

    #     pacientes_dir = os.path.join(".", "pacientes")

    #     # 🔍 Find the correct folder (with military time)
    #     matching_folders = [
    #         d for d in os.listdir(pacientes_dir)
    #         if os.path.isdir(os.path.join(pacientes_dir, d)) and d.startswith(base_prefix)
    #     ]

    #     if not matching_folders:
    #         print(
    #             f"❌ No matching patient folder found for prefix: {base_prefix}")
    #         return None

    #     # 🟢 Use the newest matching folder (assuming it's unique)
    #     patient_folder_path = os.path.join(pacientes_dir, matching_folders[0])
    #     session_folder_path = os.path.join(
    #         patient_folder_path, f"sesion_{prueba_contador_id}")
    #     os.makedirs(session_folder_path, exist_ok=True)

    #     return session_folder_path

    # def create_session_folder(self, paciente_id, prueba_contador_id):
    #     from datetime import datetime
    #     import os

    #     # 📂 Root pacientes folder
    #     pacientes_dir = os.path.join(".", "pacientes")

    #     # 🔍 Find the matching patient folder (using prefix match)
    #     for folder in os.listdir(pacientes_dir):
    #         if folder.startswith(f"{paciente_id}_"):
    #             patient_folder_path = os.path.join(pacientes_dir, folder)
    #             break
    #     else:
    #         QMessageBox.warning(self, "Paciente no encontrado",
    #                             f"No se encontró la carpeta para el paciente ID {paciente_id}")
    #         return None

    #     # 🗂️ Create session folder inside patient folder
    #     session_folder = os.path.join(
    #         patient_folder_path, f"sesion_{prueba_contador_id}")
    #     try:
    #         os.makedirs(session_folder, exist_ok=True)
    #         return session_folder
    #     except Exception as e:
    #         QMessageBox.critical(self, "Error al crear carpeta",
    #                              f"No se pudo crear la carpeta de la sesión:\n{e}")
    #         return None


# def enable_edit_mode(self):
    #     self.inputDireccion.setReadOnly(False)
    #     self.inputTelefono.setReadOnly(False)
    #     self.inputNIT.setReadOnly(False)
    #     self.inputCorreo.setReadOnly(False)
    #     self.inputContrato.setReadOnly(False)
    #     self.inputFechaContrato.setReadOnly(False)
    #     # self.pushButtonGuardarCambios.show()

    #     self.set_fields_read_only(False)
    #     self.pushButtonGuardarCambios.setEnabled(True)

    # def sync_responsable_details(self):
    #     idx = self.comboResponsable.currentIndex()
    #     if idx < 0:
    #         return

    #     selected = self.responsable_lookup.get(idx)
    #     if not selected:
    #         return

    #     responsable_id = selected["responsable_id"]
    #     tipo = selected["tipo"]

    #     self.selected_source_type = tipo
    #     self.selected_source_id = responsable_id

    #     from helpers.prueba_helpers import get_responsable_by_id
    #     data = get_responsable_by_id(responsable_id)

    #     if not data:
    #         return

    #     # Fill fields
    #     index = self.comboEntidadID.findText(str(responsable_id))
    #     if index >= 0:
    #         self.comboEntidadID.setCurrentIndex(index)
    #     else:
    #         self.comboEntidadID.setCurrentIndex(-1)
    #     self.inputDireccion.setText(data.get("direccion", ""))
    #     self.inputTelefono.setText(data.get("telefono", ""))
    #     self.inputCorreo.setText(data.get("correo", ""))
    #     self.inputContrato.setText(data.get("numero_contrato", ""))
    #     self.inputFechaContrato.setText(data.get("fecha_contrato", ""))

    # def load_medico_entidad_options(self):
    #     self.comboMedicoEntidad.clear()
    #     options = get_medico_entidad_combo_options(self.selected_db)
    #     for label, value in options:
    #         self.comboMedicoEntidad.addItem(label, value)

    # def load_entidad_contrante_options(self):
    #     rows = get_all_entidad_contratante()
    #     self.comboEntidadID.clear()
    #     self.comboEntidadNombre.clear()
    #     self.entidad_map = {}

    #     # Add placeholder to Nombre (styled)
    #     nombre_model = QStandardItemModel()
    #     placeholder_item = QStandardItem("<seleccionar opción>")
    #     placeholder_item.setForeground(Qt.gray)
    #     nombre_model.appendRow(placeholder_item)
    #     self.comboEntidadNombre.setModel(nombre_model)

    #     # Add placeholder to ID (unstyled but blank)
    #     self.comboEntidadID.addItem("")

    #     for row in rows:
    #         entidad_id, nombre, *rest = row
    #         self.comboEntidadID.addItem(str(entidad_id))

    #         item = QStandardItem(nombre)
    #         nombre_model.appendRow(item)

    #         self.entidad_map[str(entidad_id)] = {
    #             "nombre": nombre,
    #             "nit": rest[0],
    #             "direccion": rest[1],
    #             "telefono": rest[2],
    #             "correo": rest[3],
    #             "contrato": rest[4],
    #             "fecha": rest[5]
    #         }


# def load_entidad_contrante_options(self):
#     rows = get_all_entidad_contratante()
#     self.comboEntidadID.clear()
#     self.comboEntidadNombre.clear()
#     self.entidad_map = {}

#     # ✅ Add placeholder to Nombre (styled)
#     nombre_model = QStandardItemModel()
#     placeholder_item = QStandardItem("<seleccionar opción>")
#     placeholder_item.setForeground(Qt.gray)
#     nombre_model.appendRow(placeholder_item)
#     self.comboEntidadNombre.setModel(nombre_model)

#     # ✅ Add placeholder to ID (unstyled but blank)
#     self.comboEntidadID.addItem("")

#     for row in rows:
#         entidad_id, nombre, *rest = row
#         self.comboEntidadID.addItem(str(entidad_id))

#         item = QStandardItem(nombre)
#         nombre_model.appendRow(item)

#         self.entidad_map[str(entidad_id)] = {
#             "nombre": nombre,
#             "nit": rest[0],
#             "direccion": rest[1],
#             "telefono": rest[2],
#             "correo": rest[3],
#             "contrato": rest[4],
#             "fecha": rest[5]
#         }

    # def load_entidad_contrante_options(self):
    #     rows = get_all_entidad_contratante()
    #     self.comboEntidadID.clear()
    #     self.comboEntidadNombre.clear()
    #     self.entidad_map = {}

    #     # ✅ Add placeholder
    #     self.comboEntidadID.addItem("")
    #     self.comboEntidadNombre.addItem("<seleccionar opción>")

    #     for row in rows:
    #         entidad_id, nombre, *rest = row
    #         self.comboEntidadID.addItem(str(entidad_id))
    #         self.comboEntidadNombre.addItem(nombre)
    #         self.entidad_map[str(entidad_id)] = {
    #             "nombre": nombre,
    #             "nit": rest[0],
    #             "direccion": rest[1],
    #             "telefono": rest[2],
    #             "correo": rest[3],
    #             "contrato": rest[4],
    #             "fecha": rest[5]
    #         }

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
