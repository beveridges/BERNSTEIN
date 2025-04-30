from PyQt5.QtGui import QFont
import random
from PyQt5.QtCore import QDate
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QMessageBox
import os
from random import choice, randint
from datetime import date, timedelta
import sqlite3

DEBUG_MODE = True  # Set to False in production
SHOW_OVERWRITE_WARNING = True


class NewPatientDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/NewPatientDialog.ui")
        uic.loadUi(ui_path, self)

        # Get database selection from parent dialog
        self.selected_db = parent.databaseComboBox.currentText(
        ) if parent and hasattr(parent, "databaseComboBox") else "SQLite"

        if hasattr(self, "btnSimulate"):
            if DEBUG_MODE:
                self.btnSimulate.clicked.connect(self.simulate_data)
                self.btnSimulate.setShortcut("Ctrl+R")
            else:
                self.btnSimulate.hide()

        self.btnGuardar.clicked.connect(self.insert_patient)
        self.btnCancelar.clicked.connect(self.close)

    def get_selected_connection(self):
        if self.selected_db == "MySQL":
            from database.db import get_connection
            return get_connection(), "mysql"
        else:
            db_path = os.path.join(os.path.dirname(
                __file__), ".././sqlite/bmcdatabase.db")
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            return conn, "sqlite"

    def insert_patient(self):

        nombre = self.inputNombre.text().strip()
        cedula = self.inputCedula.text().strip()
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
            conn, db_type = self.get_selected_connection()
            cursor = conn.cursor()

            if DEBUG_MODE:
                forced_id = (random.randint(1, 10))
                prefix = "REPLACE"
                id_field = "paciente_id,"
                placeholders = ",".join(
                    ["?"] * 15) if db_type == "sqlite" else ",".join(["%s"] * 15)
                values = [forced_id]
            else:
                forced_id = None
                prefix = "INSERT"
                id_field = ""
                placeholders = ",".join(
                    ["?"] * 14) if db_type == "sqlite" else ",".join(["%s"] * 14)
                values = []

            values += [
                self.inputCedula.text(),
                self.inputApellido1.text(),
                self.inputApellido2.text(),
                self.inputNombre.text(),
                self.inputFechaNacimiento.date().toString("yyyy-MM-dd"),
                self.inputGenero.currentText(),
                self.inputCorreo.text(),
                self.inputTelefono.text(),
                self.inputDireccion.text(),
                self.inputMunicipio.text(),
                self.inputCiudad.text(),
                int(self.checkConsent.isChecked()),
                self.inputBarrio.currentText(),
                self.inputComuna.currentText(),
            ]

            insert_query = f"""
                {prefix} INTO Pacientes (
                    {id_field}
                    cedula, apellido_1, apellido_2, nombre,
                    fecha_de_nacimiento, genero, correo_electronico,
                    telefono, direccion, municipio, cuidad,
                    consentimiento_informado, barrio, comuna
                ) VALUES ({placeholders})
            """

            cursor.execute(insert_query, values)
            conn.commit()

            if not DEBUG_MODE:
                forced_id = cursor.lastrowid

            # 🧠 NOW create the patient directory
            self.create_patient_folder(forced_id)

            msg = QMessageBox(self)
            msg.setWindowTitle("Paciente agregado")
            msg.setText(
                f"✅ Nuevo paciente agregado con ID de paciente: {forced_id}")
            font = QFont()
            font.setPointSize(12)
            msg.setFont(font)
            msg.exec_()

            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"❌ No se pudo registrar el paciente:\n{str(e)}")
        finally:
            if conn:
                try:
                    conn.close()
                except:
                    pass

    def simulate_data(self):
        nombres = ["Laura", "Carlos", "María", "Andrés", "Luisa"]
        apellidos = ["Gómez", "Rodríguez", "Pérez", "Martínez", "Torres"]
        municipios = ["Medellín", "Envigado", "Bello"]
        ciudades = ["Medellín", "Itagüí", "Sabaneta"]
        generos = ["Hombre", "Mujer", "Otro"]

        barrio_comuna_map = {
            "Laureles": "Laureles-Estadio",
            "El Poblado": "El Poblado",
            "Belén": "Belén",
            "Robledo": "Castilla",
            "Buenos Aires": "Buenos Aires",
        }

        barrio = choice(list(barrio_comuna_map.keys()))
        comuna = barrio_comuna_map[barrio]

        cedula_body = str(randint(1000000, 9999999))
        self.inputCedula.setText(f"99{cedula_body}")
        self.inputNombre.setText(choice(nombres))
        self.inputApellido1.setText(choice(apellidos))
        self.inputApellido2.setText(choice(apellidos))

        birthdate = date(1980, 1, 1) + timedelta(days=randint(0, 14000))
        self.inputFechaNacimiento.setDate(
            QDate(birthdate.year, birthdate.month, birthdate.day))

        genero = choice(generos)
        if self.inputGenero.findText(genero) == -1:
            self.inputGenero.addItem(genero)
        self.inputGenero.setCurrentText(genero)

        self.inputCorreo.setText(
            f"{self.inputNombre.text().lower()}.{self.inputApellido1.text().lower()}@example.com")
        self.inputTelefono.setText(
            f"3{randint(10,99)}{randint(1000000,9999999)}")
        self.inputDireccion.setText(
            f"Calle {randint(10,90)} #{randint(1,50)}-{randint(1,30)}")
        self.inputMunicipio.setText(choice(municipios))
        self.inputCiudad.setText(choice(ciudades))

        if self.inputBarrio.findText(barrio) == -1:
            self.inputBarrio.addItem(barrio)
        self.inputBarrio.setCurrentText(barrio)

        if self.inputComuna.findText(comuna) == -1:
            self.inputComuna.addItem(comuna)
        self.inputComuna.setCurrentText(comuna)
        self.checkConsent.setChecked(True)

    # def create_patient_folder(self, paciente_id):

    #     if not paciente_id:
    #         return

    #     cedula = self.inputCedula.text().strip()
    #     fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

    #     if not (cedula and fecha_nacimiento):
    #         QMessageBox.warning(self, "Missing Data", "Cannot create patient folder. Cedula or birthdate missing.")
    #         return

    #     fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
    #     folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"

    #     pacientes_dir = os.path.join(".", "pacientes")
    #     os.makedirs(pacientes_dir, exist_ok=True)

    #     folder_path = os.path.join(pacientes_dir, folder_name)

    #     if os.path.exists(folder_path):
    #         if SHOW_OVERWRITE_WARNING:
    #             confirm = QMessageBox.question(
    #                 self,
    #                 "Folder Exists",
    #                 f"The folder {folder_name} already exists.\nDo you want to overwrite?",
    #                 QMessageBox.Yes | QMessageBox.No
    #             )
    #             if confirm != QMessageBox.Yes:
    #                 return

    #     try:
    #         os.makedirs(folder_path, exist_ok=True)
    #     except Exception as e:
    #         QMessageBox.critical(self, "Error", f"Could not create patient folder:\n{e}")

    def create_patient_folder(self, paciente_id):

        if not paciente_id:
            return

        cedula = self.inputCedula.text().strip()
        fecha_nacimiento = self.inputFechaNacimiento.date().toString("yyyy-MM-dd")

        if not (cedula and fecha_nacimiento):
            QMessageBox.warning(
                self, "Missing Data", "Cannot create patient folder. Cedula or birthdate missing.")
            return

        fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
        folder_name = f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}"
        pacientes_dir = os.path.join(".", "pacientes")
        os.makedirs(pacientes_dir, exist_ok=True)
        folder_path = os.path.join(pacientes_dir, folder_name)

        # 🔎 Check if any folder already exists for the same Cedula + DOB (regardless of ID)
        match_suffix = f"{cedula}_{fecha_nacimiento_clean}"
        for existing in os.listdir(pacientes_dir):
            if existing.endswith(match_suffix):
                if SHOW_OVERWRITE_WARNING:
                    confirm = QMessageBox.question(
                        self,
                        "Overwrite Existing Patient?",
                        f"A folder already exists for this Cedula and Birthdate.\nDo you want to overwrite it?",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    if confirm != QMessageBox.Yes:
                        return
                break  # Proceed only if confirmed

        try:
            os.makedirs(folder_path, exist_ok=True)
        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Could not create patient folder:\n{e}")
