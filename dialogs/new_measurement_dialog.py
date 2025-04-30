import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import QAbstractItemView, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout


from PyQt5.QtCore import Qt
# from PyQt5.QtWidgets import QAbstractItemView, QTableWidgetItem, QCheckBox, QWidget, QHBoxLayout


from helpers.prueba_helpers import (
    get_next_prueba_contador_id,
    get_next_paciente_prueba_numero,
    insert_prueba,
    get_enum_options,
)

import datetime
import sqlite3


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

        if self.edit_mode and self.prueba_data:
            self.inputPacienteID.setText(str(self.prueba_data["paciente_id"]))
            self.inputContadorID.setText(
                str(self.prueba_data["prueba_contador_id"]))
            self.inputNumero.setText(
                str(self.prueba_data["paciente_prueba_numero"]))
            self.inputFecha.setDate(QDate.fromString(
                self.prueba_data["fecha_realizacion"], "yyyy-MM-dd"))
            self.inputTipo.setCurrentText(self.prueba_data["tipo"])
            self.inputSimetria.setCurrentText(self.prueba_data["simetria"])
            self.inputHombro.setCurrentText(
                self.prueba_data["hombro_afectado"])

        self.selected_db = parent.databaseComboBox.currentText(
        ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

        self.inputTipo.addItems(get_enum_options(
            "Pruebas", "tipo", db_choice=self.selected_db))
        self.inputSimetria.addItems(get_enum_options(
            "Pruebas", "simetria", db_choice=self.selected_db))
        self.inputHombro.addItems(
            get_enum_options("Pruebas", "hombro_afectado", db_choice=self.selected_db))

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

        self.btnGuardarPrueba.clicked.connect(self.save_test_and_create_folder)
        self.btnCancelar.clicked.connect(self.reject)
        # self.textUploadedFiles.setReadOnly(True)
        self.pushBorradatos.clicked.connect(self.clear_uploaded_files)

        # self.btnUpload.clicked.connect(self.upload_file)
        self.pushBorradatos.clicked.connect(self.clear_uploaded_files)
        self.tableUploadedFiles.setEditTriggers(
            QAbstractItemView.NoEditTriggers)

        self.uploaded_files = []

        prueba_contador_id = get_next_prueba_contador_id(self.selected_db)
        self.inputContadorID.setText(str(prueba_contador_id))

        # # fetch and display the incremented prueba number
        # paciente_prueba_numero = get_next_paciente_prueba_numero(
        #     self.paciente_id, db_choice=self.selected_db)
        # self.inputNumero.setText(str(paciente_prueba_numero))

        try:
            paciente_prueba_numero = get_next_paciente_prueba_numero(
                self.paciente_id, db_choice=self.selected_db)
        except Exception as e:
            print(f"❌ Failed to get next prueba number: {e}")
            paciente_prueba_numero = 1  # fallback

        self.inputNumero.setText(str(paciente_prueba_numero))

        if paciente_prueba_numero is not None:
            self.inputNumero.setText(str(paciente_prueba_numero))

    # def upload_file(self):
    #     file_paths, _ = QFileDialog.getOpenFileNames(
    #         self, "Seleccionar archivos", "", "Archivos MOT (*.mot);;Todos los archivos (*)")
    #     if file_paths:
    #         self.uploaded_files = file_paths
    #         self.populate_uploaded_files_table()
    #     else:
    #         self.uploaded_files = []

    def upload_file(self):

        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos de movimiento",
            "",
            "Archivos .sto (*.sto);;Todos los archivos (*)"
        )

        if file_paths:
            for path in file_paths:
                if path not in self.uploaded_files:
                    self.uploaded_files.append(path)

            # Optional: show feedback or update UI
            QMessageBox.information(
                self,
                "Archivos cargados",
                f"{len(file_paths)} archivo(s) agregado(s) correctamente."
            )

    def submit(self):
        try:
            from helpers.prueba_helpers import (
                get_next_prueba_contador_id,
                get_next_paciente_prueba_numero,
                insert_prueba,
                update_prueba
            )

            paciente_id = self.inputPacienteID.text()
            paciente_prueba_numero = int(self.inputNumero.text())
            fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")
            tipo = self.inputTipo.currentText()
            simetria = self.inputSimetria.currentText()
            hombro = self.inputHombro.currentText()

            if self.edit_mode:
                prueba_contador_id = int(self.inputContadorID.text())

                data = {
                    "paciente_id": paciente_id,
                    "paciente_prueba_numero": paciente_prueba_numero,
                    "fecha_realizacion": fecha_realizacion,
                    "tipo": tipo,
                    "simetria": simetria,
                    "hombro_afectado": hombro,
                    "archivo_medido": self.prueba_data.get("archivo_medido", None)
                }

                update_prueba(prueba_contador_id, data,
                              db_choice=self.selected_db)

                QMessageBox.information(
                    self, "Editado", "✅ Medición actualizada.")
                self.accept()
                return

            # New entry case (not edit mode)
            for file_path in self.uploaded_files:
                prueba_contador_id = get_next_prueba_contador_id(
                    db_choice=self.selected_db)
                paciente_prueba_numero = get_next_paciente_prueba_numero(
                    paciente_id, db_choice=self.selected_db)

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

            QMessageBox.information(
                self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}")
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo guardar:\n{str(e)}")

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

            fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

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
        rows_to_delete = []

        for row in range(self.tableUploadedFiles.rowCount()):
            cell_widget = self.tableUploadedFiles.cellWidget(
                row, 1)  # Checkbox is in column 1
            if cell_widget:
                checkbox = cell_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    rows_to_delete.append(row)

        # Delete rows starting from the bottom to avoid index shifting
        for row in reversed(rows_to_delete):
            self.tableUploadedFiles.removeRow(row)
            if row < len(self.uploaded_files):
                del self.uploaded_files[row]

    def populate_uploaded_files_table(self):
        self.tableUploadedFiles.setRowCount(0)

        for file_path in self.uploaded_files:
            row_position = self.tableUploadedFiles.rowCount()
            self.tableUploadedFiles.insertRow(row_position)

            file_name = os.path.basename(file_path)
            item = QTableWidgetItem(file_name)
            item.setFlags(item.flags() ^ Qt.ItemIsEditable)  # Make read-only
            self.tableUploadedFiles.setItem(row_position, 0, item)

            checkbox = QCheckBox()
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.addWidget(checkbox)
            layout.setAlignment(Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)
            widget.setLayout(layout)
            self.tableUploadedFiles.setCellWidget(row_position, 1, widget)

    def save_test_and_create_folder(self):
        try:
            from helpers.prueba_helpers import (
                get_next_prueba_contador_id,
                get_next_paciente_prueba_numero,
                insert_prueba,
            )
            import datetime
            import sqlite3

            paciente_id = self.inputPacienteID.text()

            tipo_map = {
                "Mover-Levantar": "ML",
                "MOVIMIENTOS NETOS": "MN"
            }
            simetria_map = {
                "Simetría Lateral": "ST",
                "Simetría Bilateral": "SB"
            }
            hombro_map = {
                "Hombro Derecho": "HD",
                "Hombro Izquierdo": "HI",
                "Hombro Ambos": "HA"
            }

            tipo_raw = self.inputTipo.currentText()
            simetria_raw = self.inputSimetria.currentText()
            hombro_raw = self.inputHombro.currentText()

            tipo = tipo_map.get(tipo_raw, tipo_raw)
            simetria = simetria_map.get(simetria_raw, simetria_raw)
            hombro = hombro_map.get(hombro_raw, hombro_raw)

            fecha_realizacion = self.inputFecha.date().toString("yyyy-MM-dd")

            # 🔍 Lookup cedula and fecha_nacimiento from Pacientes
            conn = sqlite3.connect(
                "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
            row = cursor.fetchone()
            cursor.close()
            conn.close()

            if row:
                cedula = row[0]
                fecha_nacimiento = str(row[1]).split(" ")[0]
            else:
                cedula = "000000000"
                fecha_nacimiento = "1900-01-01"

            if not hasattr(self, "uploaded_files"):
                self.uploaded_files = []

            # Root patient directory uses actual patient ID
            paciente_folder = f"{paciente_id}_{cedula}_{fecha_nacimiento}"
            paciente_dir = os.path.join(".", "pacientes", paciente_folder)
            os.makedirs(paciente_dir, exist_ok=True)

            if not self.uploaded_files:
                paciente_prueba_numero = get_next_paciente_prueba_numero(
                    paciente_id)
                prueba_contador_id = get_next_prueba_contador_id(
                    self.selected_db)

                data = {
                    "prueba_contador_id": prueba_contador_id,
                    "paciente_id": paciente_id,
                    "paciente_prueba_numero": paciente_prueba_numero,
                    "fecha_realizacion": fecha_realizacion,
                    "tipo": tipo,
                    "simetria": simetria,
                    "hombro_afectado": hombro,
                    "archivo_medido": None,
                }

                insert_prueba(data, db_choice=self.selected_db)

                timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{timestamp}"
                full_prueba_folder = os.path.join(paciente_dir, folder_name)
                os.makedirs(full_prueba_folder, exist_ok=True)

                QMessageBox.information(
                    self, "Éxito", f"✅ Se registró 1 nueva serie sin archivo para paciente {paciente_id}"
                )

            else:
                for file_path in self.uploaded_files:
                    paciente_prueba_numero = get_next_paciente_prueba_numero(
                        paciente_id)
                    prueba_contador_id = get_next_prueba_contador_id(
                        self.selected_db)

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

                    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                    folder_name = f"{paciente_prueba_numero}_{tipo}_{simetria}_{hombro}_{timestamp}"
                    full_prueba_folder = os.path.join(
                        paciente_dir, folder_name)
                    os.makedirs(full_prueba_folder, exist_ok=True)

                QMessageBox.information(
                    self, "Éxito", f"✅ {len(self.uploaded_files)} nuevas series registradas para paciente {paciente_id}"
                )

            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo registrar las series:\n{str(e)}")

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
