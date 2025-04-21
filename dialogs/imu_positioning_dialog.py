from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtGui import QIcon
from PyQt5 import uic
import os
import logging
import pandas as pd


from opensense.opensense_calibrate_model import opensense_calibrate_model
from utilities.workers import Worker


class ApplicationWindow:
    @staticmethod
    def read_sto_header(path):
        try:
            with open(path, 'r') as f:
                for i, line in enumerate(f):
                    if 'endheader' in line:
                        break
                header_row = i + 1
            df = pd.read_csv(path, sep='\t', skiprows=header_row)
            columns = list(df.columns)
            return [col for col in columns if col.lower() != "time"]
        except Exception as e:
            print(f"Error reading STO header: {e}")
            return []


class ImuPositioningDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        uic.loadUi(os.path.join(os.path.dirname(__file__),
                   "../uis/IMUPositioningDialog.ui"), self)
        self.setWindowTitle("Posicionamiento de IMU")
        self.setWindowIcon(QIcon('./resources/images/dot.png'))

        self.model_name_path = None
        self.orientation_file_path = None
        self.paths = {}
        self.prnt_thrdpl = getattr(parent, "threadpool", None)

        # Clear all dropdowns
        self.comboBoxAlign.clear()
        self.comboBoxAxis.clear()
        self.comboBoxX.clear()
        self.comboBoxY.clear()
        self.comboBoxZ.clear()

        # Button connections
        self.btnRunAndSave.clicked.connect(self.run_and_save)
        self.btnClose.clicked.connect(self.close)
        self.pushButtonModel.clicked.connect(
            lambda: self.select_file("*.osim"))
        self.pushButton.clicked.connect(self.select_orientation_file)

    def select_file(self, ext):
        file_filter = f"{ext} files ({ext})"
        caption = "abrir modelo" if ext == "*.osim" else "abrir archivo quieto"
        path, _ = QFileDialog.getOpenFileName(self, caption, "", file_filter)
        if path:
            self.lineEditModelPath.setText(path)
            self.model_name_path = path

    def select_orientation_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "abrir archivo quieto de orientación", "", "*.sto files (*.sto)")
        if path:
            self.lineEditPosePath.setText(path)
            self.orientation_file_path = path

            # Populate comboBoxAlign
            imu_labels = ApplicationWindow.read_sto_header(path)
            self.comboBoxAlign.clear()
            self.comboBoxAlign.addItems(imu_labels)

            if "torso_imu" in imu_labels:
                self.comboBoxAlign.setCurrentText("torso_imu")

            # Set axis and rotations
            self.comboBoxAxis.clear()
            self.comboBoxAxis.addItems(["x", "y", "z"])
            self.comboBoxAxis.setCurrentText("z")

            self.comboBoxX.clear()
            self.comboBoxX.addItems(["-90", "-45", "0", "45", "90"])
            self.comboBoxY.clear()
            self.comboBoxY.addItems(["-90", "-45", "0", "45", "90"])
            self.comboBoxZ.clear()
            self.comboBoxZ.addItems(["-90", "-45", "0", "45", "90"])
            self.comboBoxX.setCurrentText("-90")
            self.comboBoxY.setCurrentText("0")
            self.comboBoxZ.setCurrentText("0")

    def run_and_save(self):
        if not self.lineEditModelPath.text() or not self.lineEditPosePath.text():
            QMessageBox.warning(
                self, "Faltan archivos", "Selecciona el modelo y el archivo de orientación.")
            return

        input_model = self.lineEditModelPath.text()
        base_name = os.path.splitext(os.path.basename(input_model))[0]
        default_name = base_name + "_calibrado.osim"
        default_path = os.path.join(os.path.dirname(input_model), default_name)

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar modelo calibrado", default_path, "Modelos OpenSim (*.osim)")
        if not save_path:
            return

        self.paths = {
            "model_path": self.lineEditModelPath.text(),
            "orientation_path": self.lineEditPosePath.text(),
            "output_model_path": save_path,
            "placement": {
                "name": self.comboBoxAlign.currentText(),
                "axis": self.comboBoxAxis.currentText()
            },
            "rotations": [
                self.comboBoxX.currentText(),
                self.comboBoxY.currentText(),
                self.comboBoxZ.currentText()
            ]
        }

        logging.info("Lanzando calibración de modelo IMU...")
        self.thread_worker = Worker(
            lambda: opensense_calibrate_model(self.paths))
        if self.prnt_thrdpl:
            self.prnt_thrdpl.start(self.thread_worker)
