from PyQt5.QtGui import QFont
import random
from database.db import get_connection  # use your connection setup
from PyQt5.QtCore import QDate
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QMessageBox
import os
from random import choice, randint
from datetime import date, timedelta

'''
- Minumum information to create patient
- DEBUG mode environment variable

'''


DEBUG_MODE = True  # Set to False in production


class NewPatientDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/NewPatientDialog.ui")
        uic.loadUi(ui_path, self)

        if hasattr(self, "btnSimulate"):
            if DEBUG_MODE:
                self.btnSimulate.clicked.connect(self.simulate_data)
                self.btnSimulate.setShortcut("Ctrl+R")
            else:
                self.btnSimulate.hide()

        self.btnGuardar.clicked.connect(self.insert_patient)
        self.btnCancelar.clicked.connect(self.close)

    def insert_patient(self):
        try:
            conn = get_connection()
            cursor = conn.cursor()

            if DEBUG_MODE:
                # Force a reusable ID 1–10 for testing
                forced_id = (random.randint(1, 10))
                insert_query = """
                    REPLACE INTO Pacientes (
                        paciente_id, cedula, apellido_1, apellido_2, nombre,
                        fecha_de_nacimiento, genero, correo_electronico,
                        telefono, direccion, municipio, cuidad,
                        consentimiento_informado, barrio, comuna
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
            else:
                # Production: let MySQL assign an auto-increment ID
                forced_id = None
                insert_query = """
                    INSERT INTO Pacientes (
                        cedula, apellido_1, apellido_2, nombre,
                        fecha_de_nacimiento, genero, correo_electronico,
                        telefono, direccion, municipio, cuidad,
                        consentimiento_informado, barrio, comuna
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

            values = [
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

            if DEBUG_MODE:
                values = [forced_id] + values

            cursor.execute(insert_query, values)
            conn.commit()

            if not DEBUG_MODE:
                forced_id = cursor.lastrowid

            # Success message with large font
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
            if conn and conn.is_connected():
                cursor.close()
                conn.close()

    def simulate_data(self):
        nombres = ["Laura", "Carlos", "María", "Andrés", "Luisa"]
        apellidos = ["Gómez", "Rodríguez", "Pérez", "Martínez", "Torres"]
        municipios = ["Medellín", "Envigado", "Bello"]
        ciudades = ["Medellín", "Itagüí", "Sabaneta"]
        generos = ["Hombre", "Mujer", "Otro"]

        # Barrio↔Comuna mapping
        barrio_comuna_map = {
            "Laureles": "Laureles-Estadio",
            "El Poblado": "El Poblado",
            "Belén": "Belén",
            "Robledo": "Castilla",
            "Buenos Aires": "Buenos Aires",
        }

        barrio = choice(list(barrio_comuna_map.keys()))
        comuna = barrio_comuna_map[barrio]

        # Cédula must start with 00
        cedula_body = str(randint(1000000, 9999999))
        self.inputCedula.setText(f"99{cedula_body}")
        self.inputNombre.setText(choice(nombres))
        self.inputApellido1.setText(choice(apellidos))
        self.inputApellido2.setText(choice(apellidos))

        birthdate = date(1980, 1, 1) + timedelta(days=randint(0, 14000))
        self.inputFechaNacimiento.setDate(birthdate)

        genero = choice(generos)
        for option in generos:
            if self.inputGenero.findText(option) == -1:
                self.inputGenero.addItem(option)
        self.inputGenero.setCurrentText(genero)

        self.inputCorreo.setText(
            f"{self.inputNombre.text().lower()}.{self.inputApellido1.text().lower()}@example.com")
        self.inputTelefono.setText(
            f"3{randint(10,99)}{randint(1000000,9999999)}")
        self.inputDireccion.setText(
            f"Calle {randint(10,90)} #{randint(1,50)}-{randint(1,30)}")
        self.inputMunicipio.setText(choice(municipios))
        self.inputCiudad.setText(choice(ciudades))
        # Barrio/Comuna mapping
        barrio = choice(list(barrio_comuna_map.keys()))
        comuna = barrio_comuna_map[barrio]

        if self.inputBarrio.findText(barrio) == -1:
            self.inputBarrio.addItem(barrio)
        self.inputBarrio.setCurrentText(barrio)

        if self.inputComuna.findText(comuna) == -1:
            self.inputComuna.addItem(comuna)
        self.inputComuna.setCurrentText(comuna)
        self.checkConsent.setChecked(True)
