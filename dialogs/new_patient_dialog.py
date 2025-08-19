# from datetime import date, timedelta
import os
# from PyQt5.QtGui import QFont
from PyQt5.QtCore import QDate
from PyQt5 import uic
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QDialog, QMessageBox
# import random
# from random import choice, randint
import sqlite3

from database.db import get_connection

from utilities.new_patient_dropdown_info import GENERO_OPCIONES, BARRIO_OPCIONES, COMUNA_OPCIONES
from utilities.path_utils import resource_path
from utilities.path_utils import base_path


DEBUG_MODE = True  # Set to False in production
SHOW_OVERWRITE_WARNING = True


class NewPatientDialog(QDialog):
    def __init__(self, parent=None, edit_mode=False, patient_data=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "NewPatientDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(
            QIcon(resource_path('icons', 'icn_add_patient.png')))

        # Get database selection from parent dialog
        self.selected_db = parent.databaseComboBox.currentText(
        ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

        self.edit_mode = edit_mode
        self.patient_data = patient_data or {}
        self.paciente_id = None  # used for editing updates

        # Load dropdown values
        self.inputGenero.clear()
        self.inputGenero.addItems(["Hombre", "Mujer", "Otro"])
        self.inputBarrio.clear()
        self.inputBarrio.addItems(
            ["Laureles", "El Poblado", "Belén", "Robledo", "Buenos Aires"])
        self.inputComuna.clear()
        self.inputComuna.addItems(
            ["Laureles-Estadio", "El Poblado", "Belén", "Castilla", "Buenos Aires"])

        # Populate fields if in edit mode
        if self.edit_mode:
            self.setWindowTitle("Editar paciente")
            self.populate_fields()
        else:
            self.setWindowTitle("Nuevo paciente")

        if hasattr(self, "btnSimulate"):
            if DEBUG_MODE:
                self.btnSimulate.clicked.connect(self.simulate_data)
                self.btnSimulate.setShortcut("Ctrl+R")
            else:
                self.btnSimulate.hide()

        # Connect buttons
        self.btnGuardar.clicked.connect(self.save_patient)
        self.btnCancelar.clicked.connect(self.reject)

    def simulate_and_save(self):
        self.simulate_data()
        self.save_patient()  # now handles both insert and update

    # def get_selected_connection(self):
    #     if self.selected_db == "MySQL":
    #         from database.db import get_connection
    #         return get_connection(), "mysql"
    #     else:
    #         db_path = os.path.join(os.path.dirname(
    #             __file__), ".././sqlite/bmcdatabase.db")
    #         conn = sqlite3.connect(db_path)
    #         conn.row_factory = sqlite3.Row
    #         return conn, "sqlite"

    def get_selected_connection(self):
        # Always use the app's central connector
        from database.db import get_connection
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
        except Exception:
            pass
        return conn, "sqlite"

    # def insert_patient(self):

    #     nombre = self.inputNombre.text().strip()
    #     cedula = self.inputCedula.text().strip()
    #     fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not (nombre and cedula and fecha_nacimiento):
    #         QMessageBox.critical(
    #             self,
    #             "Faltan datos obligatorios",
    #             "Por favor completa los campos obligatorios: Nombre, Cédula y Fecha de nacimiento."
    #         )
    #         return

    #     conn = None
    #     try:
    #         conn, db_type = self.get_selected_connection()
    #         cursor = conn.cursor()

    #         if DEBUG_MODE:
    #             forced_id = (random.randint(1, 10))
    #             prefix = "REPLACE"
    #             id_field = "paciente_id,"
    #             placeholders = ",".join(
    #                 ["?"] * 15) if db_type == "sqlite" else ",".join(["%s"] * 15)
    #             values = [forced_id]
    #         else:
    #             forced_id = None
    #             prefix = "INSERT"
    #             id_field = ""
    #             placeholders = ",".join(
    #                 ["?"] * 14) if db_type == "sqlite" else ",".join(["%s"] * 14)
    #             values = []

    #         values += [
    #             self.inputCedula.text(),
    #             self.inputApellido1.text(),
    #             self.inputApellido2.text(),
    #             self.inputNombre.text(),
    #             self.inputFechaNacimiento.date().toString("yyyy-MM-dd"),
    #             self.inputGenero.currentText(),
    #             self.inputCorreo.text(),
    #             self.inputTelefono.text(),
    #             self.inputDireccion.text(),
    #             self.inputMunicipio.text(),
    #             self.inputCiudad.text(),
    #             int(self.checkConsent.isChecked()),
    #             self.inputBarrio.currentText(),
    #             self.inputComuna.currentText(),
    #         ]

    #         insert_query = f"""
    #             {prefix} INTO Pacientes (
    #                 {id_field}
    #                 cedula, apellido_1, apellido_2, nombre,
    #                 fecha_de_nacimiento, genero, correo_electronico,
    #                 telefono, direccion, municipio, cuidad,
    #                 consentimiento_informado, barrio, comuna
    #             ) VALUES ({placeholders})
    #         """

    #         cursor.execute(insert_query, values)
    #         conn.commit()

    #         if not DEBUG_MODE:
    #             forced_id = cursor.lastrowid

    #         # 🧠 NOW create the patient directory
    #         self.create_patient_folder(forced_id)

    #         msg = QMessageBox(self)
    #         msg.setWindowTitle("Paciente agregado")
    #         msg.setText(
    #             f"✅ Nuevo paciente agregado con ID de paciente: {forced_id}")
    #         font = QFont()
    #         font.setPointSize(12)
    #         msg.setFont(font)
    #         msg.exec_()

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar el paciente:\n{str(e)}")
    #     finally:
    #         if conn:
    #             try:
    #                 conn.close()
    #             except:
    #                 pass

    # def save_patient(self):
    #     nombre = self.lineEditNombre.text().strip()
    #     cedula = self.lineEditCedula.text().strip()
    #     fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not (nombre and cedula and fecha_nacimiento):
    #         QMessageBox.critical(
    #             self,
    #             "Faltan datos obligatorios",
    #             "Por favor completa los campos obligatorios: Nombre, Cédula y Fecha de nacimiento."
    #         )
    #         return

    #     conn = None
    #     try:
    #         conn, db_type = self.get_selected_connection()
    #         cursor = conn.cursor()

    #         values = [
    #             self.lineEditCedula.text(),
    #             self.lineEditApellido1.text(),
    #             self.lineEditApellido2.text(),
    #             self.lineEditNombre.text(),
    #             self.inputFechaNacimiento.date().toString("yyyy-MM-dd"),
    #             self.inputGenero.currentText(),
    #             self.lineEditCorreo.text(),
    #             self.lineEditTelefono.text(),
    #             self.lineEditDireccion.text(),
    #             self.lineEditMunicipio.text(),
    #             self.lineEditCiudad.text(),
    #             int(self.checkConsent.isChecked()),
    #             self.inputBarrio.currentText(),
    #             self.inputComuna.currentText(),
    #         ]

    #         if self.edit_mode:
    #             # UPDATE
    #             update_query = f"""
    #                 UPDATE Pacientes SET
    #                     cedula = ?, apellido_1 = ?, apellido_2 = ?, nombre = ?,
    #                     fecha_de_nacimiento = ?, genero = ?, correo_electronico = ?,
    #                     telefono = ?, direccion = ?, municipio = ?, cuidad = ?,
    #                     consentimiento_informado = ?, barrio = ?, comuna = ?
    #                 WHERE paciente_id = ?
    #             """
    #             values.append(self.paciente_id)
    #             cursor.execute(update_query, values)
    #             conn.commit()

    #             QMessageBox.information(
    #                 self, "Paciente actualizado", "✅ Datos del paciente actualizados correctamente.")
    #         else:
    #             # INSERT
    #             placeholders = ",".join(["?"] * len(values))
    #             insert_query = f"""
    #                 INSERT INTO Pacientes (
    #                     cedula, apellido_1, apellido_2, nombre,
    #                     fecha_de_nacimiento, genero, correo_electronico,
    #                     telefono, direccion, municipio, cuidad,
    #                     consentimiento_informado, barrio, comuna
    #                 ) VALUES ({placeholders})
    #             """
    #             cursor.execute(insert_query, values)
    #             conn.commit()
    #             # self.paciente_id = cursor.lastrowid

    #             if db_type == "mysql":
    #                 cursor.execute("SELECT LAST_INSERT_ID()")
    #                 self.paciente_id = cursor.fetchone()[0]
    #             else:
    #                 self.paciente_id = cursor.lastrowid

    #             self.create_patient_folder(self.paciente_id)

    #             QMessageBox.information(
    #                 self, "Paciente agregado", f"✅ Nuevo paciente creado con ID: {self.paciente_id}")

    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo registrar el paciente:\n{str(e)}")
    #     finally:
    #         if conn:
    #             try:
    #                 conn.close()
    #             except:
    #                 pass

    # def simulate_data(self):
    #     nombres = [
    #         "Laura", "Carlos", "María", "Andrés", "Luisa",
    #         "Juan", "Sofía", "Pedro", "Valentina", "Miguel",
    #         "Camila", "Diego", "Isabella", "Daniel", "Antonella",
    #         "Mateo", "Gabriela", "Julián", "Manuela", "Sebastián"
    #     ]
    #     apellidos = ["Gómez", "Rodríguez", "Pérez", "Martínez", "Torres"]
    #     municipios = ["Medellín", "Envigado", "Bello"]
    #     ciudades = ["Medellín", "Itagüí", "Sabaneta"]
    #     generos = ["Hombre", "Mujer", "Otro"]

    #     barrio_comuna_map = {
    #         "Laureles": "Laureles-Estadio",
    #         "El Poblado": "El Poblado",
    #         "Belén": "Belén",
    #         "Robledo": "Castilla",
    #         "Buenos Aires": "Buenos Aires",
    #     }

    #     barrio = choice(list(barrio_comuna_map.keys()))
    #     comuna = barrio_comuna_map[barrio]

    #     cedula_body = str(randint(1000000, 9999999))
    #     self.lineEditCedula.setText(f"99{cedula_body}")
    #     self.lineEditNombre.setText(choice(nombres))
    #     self.lineEditApellido1.setText(choice(apellidos))
    #     self.lineEditApellido2.setText(choice(apellidos))

    #     birthdate = date(1980, 1, 1) + timedelta(days=randint(0, 14000))
    #     self.inputFechaNacimiento.setDate(
    #         QDate(birthdate.year, birthdate.month, birthdate.day))

    #     genero = choice(generos)
    #     if self.inputGenero.findText(genero) == -1:
    #         self.inputGenero.addItem(genero)
    #     self.inputGenero.setCurrentText(genero)

    #     self.lineEditCorreo.setText(
    #         f"{self.lineEditNombre.text().lower()}.{self.lineEditApellido1.text().lower()}@example.com")
    #     self.lineEditTelefono.setText(
    #         f"3{randint(10,99)}{randint(1000000,9999999)}")
    #     self.lineEditDireccion.setText(
    #         f"Calle {randint(10,90)} #{randint(1,50)}-{randint(1,30)}")
    #     self.lineEditMunicipio.setText(choice(municipios))
    #     self.lineEditCiudad.setText(choice(ciudades))

    #     if self.inputBarrio.findText(barrio) == -1:
    #         self.inputBarrio.addItem(barrio)
    #     self.inputBarrio.setCurrentText(barrio)

    #     if self.inputComuna.findText(comuna) == -1:
    #         self.inputComuna.addItem(comuna)
    #     self.inputComuna.setCurrentText(comuna)
    #     self.checkConsent.setChecked(True)

    # def save_patient(self):
    #     import sqlite3
    #     from PyQt5.QtWidgets import QMessageBox

    #     nombre = self.lineEditNombre.text().strip()
    #     cedula = self.lineEditCedula.text().strip()
    #     fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not (nombre and cedula and fecha_nacimiento):
    #         QMessageBox.critical(
    #             self,
    #             "Faltan datos obligatorios",
    #             "Por favor completa los campos obligatorios: Nombre, Cédula y Fecha de nacimiento."
    #         )
    #         return

    #     conn = None
    #     try:
    #         conn, db_type = self.get_selected_connection()
    #         cursor = conn.cursor()

    #         values = [
    #             self.lineEditCedula.text(),
    #             self.lineEditApellido1.text(),
    #             self.lineEditApellido2.text(),
    #             self.lineEditNombre.text(),
    #             self.inputFechaNacimiento.date().toString("yyyy-MM-dd"),
    #             self.inputGenero.currentText(),
    #             self.lineEditCorreo.text(),
    #             self.lineEditTelefono.text(),
    #             self.lineEditDireccion.text(),
    #             self.lineEditMunicipio.text(),
    #             self.lineEditCiudad.text(),
    #             int(self.checkConsent.isChecked()),
    #             self.inputBarrio.currentText(),
    #             self.inputComuna.currentText(),
    #         ]

    #         if self.edit_mode:
    #             # UPDATE existing patient
    #             update_query = f"""
    #                 UPDATE Pacientes SET
    #                     cedula = ?, apellido_1 = ?, apellido_2 = ?, nombre = ?,
    #                     fecha_de_nacimiento = ?, genero = ?, correo_electronico = ?,
    #                     telefono = ?, direccion = ?, municipio = ?, cuidad = ?,
    #                     consentimiento_informado = ?, barrio = ?, comuna = ?
    #                 WHERE paciente_id = ?
    #             """
    #             values.append(self.paciente_id)
    #             cursor.execute(update_query, values)

    #         else:
    #             if getattr(self, "forced_patient_id", None) is not None:
    #                 # DEBUG_MODE = True → force ID between 1–10
    #                 insert_query = f"""
    #                     REPLACE INTO Pacientes (
    #                         paciente_id, cedula, apellido_1, apellido_2, nombre,
    #                         fecha_de_nacimiento, genero, correo_electronico,
    #                         telefono, direccion, municipio, cuidad,
    #                         consentimiento_informado, barrio, comuna
    #                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    #                 """
    #                 values = [self.forced_patient_id] + values
    #                 cursor.execute(insert_query, values)
    #                 self.paciente_id = self.forced_patient_id
    #             else:
    #                 # Normal insert with auto-increment
    #                 insert_query = f"""
    #                     INSERT INTO Pacientes (
    #                         cedula, apellido_1, apellido_2, nombre,
    #                         fecha_de_nacimiento, genero, correo_electronico,
    #                         telefono, direccion, municipio, cuidad,
    #                         consentimiento_informado, barrio, comuna
    #                     ) VALUES ({','.join(['?'] * len(values))})
    #                 """
    #                 cursor.execute(insert_query, values)
    #                 self.paciente_id = cursor.lastrowid

    #         conn.commit()
    #         # self.create_patient_folder(self.paciente_id) #################### THIS CAN YOU BACK IN AT SOME POINT

    #         QMessageBox.information(
    #             self, "Paciente guardado",
    #             f"✅ Paciente guardado con ID: {self.paciente_id}"
    #         )
    #         self.accept()

    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"❌ No se pudo guardar el paciente:\n{str(e)}"
    #         )
    #     finally:
    #         if conn:
    #             try:
    #                 conn.close()
    #             except:
    #                 pass

    def save_patient(self):
        # import sqlite3
        from PyQt5.QtWidgets import QMessageBox
        from datetime import datetime

        nombre = self.lineEditNombre.text().strip()
        cedula = self.lineEditCedula.text().strip()
        fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

        if not (nombre and cedula and fecha_nacimiento):
            QMessageBox.critical(
                self,
                "Faltan datos obligatorios",
                "Por favor completa los campos obligatorios: Nombre, Cédula y Fecha de nacimiento."
            )
            return

        conn = None
        try:
            # conn, db_type = self.get_selected_connection()
            # cursor = conn.cursor()
            conn = get_connection()
            cursor = conn.cursor()

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            base_values = [
                self.lineEditCedula.text(),
                self.lineEditApellido1.text(),
                self.lineEditApellido2.text(),
                self.lineEditNombre.text(),
                self.inputFechaNacimiento.date().toString("yyyy-MM-dd"),
                self.inputGenero.currentText(),
                self.lineEditCorreo.text(),
                self.lineEditTelefono.text(),
                self.lineEditDireccion.text(),
                self.lineEditMunicipio.text(),
                self.lineEditCiudad.text(),
                int(self.checkConsent.isChecked()),
                self.inputBarrio.currentText(),
                self.inputComuna.currentText(),
            ]

            if self.edit_mode:
                # UPDATE existing patient
                update_query = f"""
                    UPDATE Pacientes SET
                        cedula = ?, apellido_1 = ?, apellido_2 = ?, nombre = ?,
                        fecha_de_nacimiento = ?, genero = ?, correo_electronico = ?,
                        telefono = ?, direccion = ?, municipio = ?, cuidad = ?,
                        consentimiento_informado = ?, barrio = ?, comuna = ?,
                        actualizado = ?
                    WHERE paciente_id = ?
                """
                values = base_values + [now, self.paciente_id]
                cursor.execute(update_query, values)

            else:
                # INSERT new patient
                if getattr(self, "forced_patient_id", None) is not None:
                    insert_query = f"""
                        REPLACE INTO Pacientes (
                            paciente_id, cedula, apellido_1, apellido_2, nombre,
                            fecha_de_nacimiento, genero, correo_electronico,
                            telefono, direccion, municipio, cuidad,
                            consentimiento_informado, barrio, comuna,
                            creado, actualizado
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    values = [self.forced_patient_id] + \
                        base_values + [now, now]
                    cursor.execute(insert_query, values)
                    self.paciente_id = self.forced_patient_id
                else:
                    insert_query = f"""
                        INSERT INTO Pacientes (
                            cedula, apellido_1, apellido_2, nombre,
                            fecha_de_nacimiento, genero, correo_electronico,
                            telefono, direccion, municipio, cuidad,
                            consentimiento_informado, barrio, comuna,
                            creado, actualizado
                        ) VALUES ({','.join(['?'] * (len(base_values) + 2))})
                    """
                    values = base_values + [now, now]
                    cursor.execute(insert_query, values)
                    self.paciente_id = cursor.lastrowid

                # self.create_patient_folder(self.paciente_id)
                # folder_path = self.create_patient_folder(self.paciente_id)

                self.patient_folder_path = self.create_patient_folder(
                    self.paciente_id)

                cursor.execute(
                    "UPDATE Pacientes SET folder_path = ? WHERE paciente_id = ?",
                    (self.patient_folder_path, self.paciente_id)
                )
                print(f"In save_patient() AFTER create_patient_folder()")
                if self.patient_folder_path:
                    QMessageBox.information(
                        self,
                        "Paciente creado",
                        f"✅ Paciente guardado con ID: {self.paciente_id}\n📁 Carpeta creada:\n{self.patient_folder_path}"
                    )

            conn.commit()
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo guardar el paciente:\n{str(e)}"
            )
        finally:
            if conn:
                try:
                    conn.close()
                except:
                    pass

    # def simulate_data(self):
    #     # from random import choice, randint
    #     # from PyQt5.QtCore import QDate

    #     nombres = ["Laura", "Carlos", "María",
    #                "Andrés", "Luisa", "Juan", "Sofía"]
    #     apellidos = ["Pérez", "Gómez", "Rodríguez", "López", "Martínez"]

    #     self.lineEditCedula.setText(str(randint(100000000, 999999999)))
    #     self.lineEditNombre.setText(choice(nombres))
    #     self.lineEditApellido1.setText(choice(apellidos))
    #     self.lineEditApellido2.setText(choice(apellidos))
    #     self.lineEditCorreo.setText("demo@example.com")
    #     self.lineEditTelefono.setText(str(randint(3000000000, 3999999999)))
    #     self.lineEditDireccion.setText("Calle Falsa 123")
    #     self.lineEditMunicipio.setText("Medellín")
    #     self.lineEditCiudad.setText("Medellín")
    #     self.inputGenero.setCurrentText("Mujer")
    #     self.inputBarrio.setCurrentText("Belén")
    #     self.inputComuna.setCurrentText("Belén")
    #     self.inputFechaNacimiento.setDate(QDate(1990, 1, 1))
    #     self.checkConsent.setChecked(True)

    #     if DEBUG_MODE:
    #         self.forced_patient_id = randint(1, 10)
    #     else:
    #         self.forced_patient_id = None

    # def simulate_data(self):

    #     from random import choice, randint
    #     from PyQt5.QtCore import QDate
    #     from datetime import datetime, timedelta

    #     nombres = ["Laura", "Carlos", "María",
    #                "Andrés", "Luisa", "Juan", "Sofía"]
    #     apellidos = ["Pérez", "Gómez", "Rodríguez", "López", "Martínez"]
    #     barrios = ["Belén", "Laureles", "El Poblado", "Robledo", "Castilla"]
    #     comunas = ["Comuna 1", "Comuna 2", "Comuna 3", "Comuna 4"]
    #     municipios = ["Medellín", "Envigado", "Itagüí", "Bello"]
    #     ciudades = ["Medellín", "Bogotá", "Cali"]
    #     generos = ["Mujer", "Hombre", "Otro"]

    #     nombre = choice(nombres)
    #     apellido1 = choice(apellidos)
    #     apellido2 = choice(apellidos)

    #     # Random birth date between 18 and 80 years ago
    #     random_days = randint(18 * 365, 80 * 365)
    #     fecha_nacimiento = datetime.today() - timedelta(days=random_days)
    #     qdate_nacimiento = QDate(
    #         fecha_nacimiento.year, fecha_nacimiento.month, fecha_nacimiento.day)

    #     self.lineEditCedula.setText(str(randint(100000000, 999999999)))
    #     self.lineEditNombre.setText(nombre)
    #     self.lineEditApellido1.setText(apellido1)
    #     self.lineEditApellido2.setText(apellido2)
    #     self.lineEditCorreo.setText(
    #         f"{nombre.lower()}.{apellido1.lower()}@example.com")
    #     self.lineEditTelefono.setText(str(randint(3000000000, 3999999999)))
    #     self.lineEditDireccion.setText(
    #         f"Calle {randint(1, 100)} #{randint(1, 100)}")
    #     self.lineEditMunicipio.setText(choice(municipios))
    #     self.lineEditCiudad.setText(choice(ciudades))
    #     self.inputGenero.setCurrentText(choice(generos))
    #     self.inputBarrio.setCurrentText(choice(barrios))
    #     self.inputComuna.setCurrentText(choice(comunas))
    #     self.inputFechaNacimiento.setDate(qdate_nacimiento)
    #     self.checkConsent.setChecked(True)

    #     if DEBUG_MODE:
    #         self.forced_patient_id = randint(1, 10)
    #     else:
    #         self.forced_patient_id = None

    def simulate_data(self):
        from random import choice, randint
        from PyQt5.QtCore import QDate
        from datetime import datetime, timedelta, date

        nombres = ["Laura", "Carlos", "María",
                   "Andrés", "Luisa", "Juan", "Sofía"]
        apellidos = ["Pérez", "Gómez", "Rodríguez", "López", "Martínez"]
        municipios = ["Medellín", "Envigado", "Itagüí", "Bello"]
        ciudades = ["Medellín", "Bogotá", "Cali"]
        generos = ["Mujer", "Hombre", "Otro"]

        barrio_comuna_map = {
            "Laureles": "Laureles-Estadio",
            "El Poblado": "El Poblado",
            "Belén": "Belén",
            "Robledo": "Castilla",
            "Buenos Aires": "Buenos Aires"
        }

        nombre = choice(nombres)
        apellido1 = choice(apellidos)
        apellido2 = choice(apellidos)

        # Random DOB (18–80 yrs ago)
        random_days = randint(18 * 365, 80 * 365)
        birthdate = datetime.today() - timedelta(days=random_days)
        qdate_nacimiento = QDate(
            birthdate.year, birthdate.month, birthdate.day)

        barrio = choice(list(barrio_comuna_map.keys()))
        comuna = barrio_comuna_map[barrio]

        self.lineEditCedula.setText(str(randint(100000000, 999999999)))
        self.lineEditNombre.setText(nombre)
        self.lineEditApellido1.setText(apellido1)
        self.lineEditApellido2.setText(apellido2)
        self.inputFechaNacimiento.setDate(qdate_nacimiento)

        genero = choice(generos)
        if self.inputGenero.findText(genero) == -1:
            self.inputGenero.addItem(genero)
        self.inputGenero.setCurrentText(genero)

        self.lineEditCorreo.setText(
            f"{nombre.lower()}.{apellido1.lower()}@example.com")
        self.lineEditTelefono.setText(str(randint(3000000000, 3999999999)))
        self.lineEditDireccion.setText(
            f"Calle {randint(1, 100)} #{randint(1, 100)}")
        self.lineEditMunicipio.setText(choice(municipios))
        self.lineEditCiudad.setText(choice(ciudades))

        if self.inputBarrio.findText(barrio) == -1:
            self.inputBarrio.addItem(barrio)
        self.inputBarrio.setCurrentText(barrio)

        if self.inputComuna.findText(comuna) == -1:
            self.inputComuna.addItem(comuna)
        self.inputComuna.setCurrentText(comuna)

        self.checkConsent.setChecked(True)

        if DEBUG_MODE:
            self.forced_patient_id = randint(1, 10)
        else:
            self.forced_patient_id = None

    def create_patient_folder(self, paciente_id):
        if not paciente_id:
            return

        cedula = self.lineEditCedula.text().strip()
        fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

        if not (cedula and fecha_nacimiento):
            QMessageBox.warning(
                self,
                "Datos faltantes",
                "No se puede crear la carpeta del paciente. Falta la cédula o la fecha de nacimiento."
            )
            return

        from datetime import datetime
        now_str = datetime.now().strftime("%Y%m%dT%H%M%S")  # Formato militar

        fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
        folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}_{now_str}"

        print(f"1) IN create_patient_folder()::folder_name={folder_name}")

        pacientes_dir = os.path.join(".", "pacientes")
        print(f"2) IN create_patient_folder()::pacientes_dir={pacientes_dir}")
        os.makedirs(pacientes_dir, exist_ok=True)

        folder_path = os.path.join(pacientes_dir, folder_name)

        try:
            os.makedirs(folder_path, exist_ok=True)
            print(f"3) IN create_patient_folder()::folder_path={folder_path}")
            return folder_path
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo crear la carpeta del paciente:\n{e}"
            )

    # def create_patient_folder(self, paciente_id):

    #     if not paciente_id:
    #         return

    #     cedula = self.lineEditCedula.text().strip()
    #     fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not (cedula and fecha_nacimiento):
    #         QMessageBox.warning(
    #             self, "Missing Data", "Cannot create patient folder. Cedula or birthdate missing.")
    #         return

    #     fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #     folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
    #     pacientes_dir = os.path.join(".", "pacientes")
    #     os.makedirs(pacientes_dir, exist_ok=True)
    #     folder_path = os.path.join(pacientes_dir, folder_name)

    #     # 🔎 Check if any folder already exists for the same Cedula + DOB (regardless of ID)
    #     match_suffix = f"{cedula}_{fecha_nacimiento_clean}"
    #     for existing in os.listdir(pacientes_dir):
    #         if existing.endswith(match_suffix):
    #             if SHOW_OVERWRITE_WARNING:
    #                 confirm = QMessageBox.question(
    #                     self,
    #                     "Overwrite Existing Patient?",
    #                     f"A folder already exists for this Cedula and Birthdate.\nDo you want to overwrite it?",
    #                     QMessageBox.Yes | QMessageBox.No
    #                 )
    #                 if confirm != QMessageBox.Yes:
    #                     return
    #             break  # Proceed only if confirmed

    #     try:
    #         os.makedirs(folder_path, exist_ok=True)
    #     except Exception as e:
    #         QMessageBox.critical(
    #             self, "Error", f"Could not create patient folder:\n{e}")

    def populate_fields(self):
        self.lineEditCedula.setText(str(self.patient_data.get("cedula", "")))
        self.lineEditNombre.setText(str(self.patient_data.get("nombre", "")))
        self.lineEditApellido1.setText(
            str(self.patient_data.get("apellido_1", "")))
        self.lineEditApellido2.setText(
            str(self.patient_data.get("apellido_2", "")))
        self.inputGenero.setCurrentText(
            str(self.patient_data.get("genero", "")))
        self.lineEditCorreo.setText(
            str(self.patient_data.get("correo_electronico", "")))
        self.lineEditDireccion.setText(
            str(self.patient_data.get("direccion", "")))
        self.lineEditMunicipio.setText(
            str(self.patient_data.get("municipio", "")))
        self.lineEditCiudad.setText(str(self.patient_data.get("cuidad", "")))
        self.inputBarrio.setCurrentText(
            str(self.patient_data.get("barrio", "")))
        self.inputComuna.setCurrentText(
            str(self.patient_data.get("comuna", "")))
        self.lineEditTelefono.setText(
            str(self.patient_data.get("telefono", "")))

        fecha_str = self.patient_data.get("fecha_de_nacimiento", "")
        if fecha_str:
            self.inputFechaNacimiento.setDate(
                QDate.fromString(fecha_str, "yyyy-MM-dd"))

        self.checkConsent.setChecked(
            bool(self.patient_data.get("consentimiento_informado", 0)))

        self.paciente_id = self.patient_data.get("paciente_id")

    # def populate_fields(self):
    #     self.lineEditCedula.setText(self.patient_data.get("cedula", ""))
    #     self.lineEditNombre.setText(self.patient_data.get("nombre", ""))
    #     self.lineEditApellido1.setText(self.patient_data.get("apellido_1", ""))
    #     self.lineEditApellido2.setText(self.patient_data.get("apellido_2", ""))
    #     self.inputGenero.setCurrentText(self.patient_data.get("genero", ""))
    #     self.lineEditCorreo.setText(
    #         self.patient_data.get("correo_electronico", ""))
    #     self.lineEditDireccion.setText(self.patient_data.get("direccion", ""))
    #     self.lineEditMunicipio.setText(self.patient_data.get("municipio", ""))
    #     self.lineEditCiudad.setText(self.patient_data.get("cuidad", ""))
    #     self.inputBarrio.setCurrentText(self.patient_data.get("barrio", ""))
    #     self.inputComuna.setCurrentText(self.patient_data.get("comuna", ""))
    #     self.lineEditTelefono.setText(self.patient_data.get("telefono", ""))

    #     fecha_str = self.patient_data.get("fecha_nacimiento", "")
    #     if fecha_str:
    #         self.inputFechaNacimiento.setDate(
    #             QDate.fromString(fecha_str, "yyyy-MM-dd"))

    #     self.paciente_id = self.patient_data.get("paciente_id")
