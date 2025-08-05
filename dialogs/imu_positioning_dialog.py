import os
import logging
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5 import uic
from PyQt5.QtCore import QSize
from PyQt5.QtGui import QIcon
import pandas as pd

from opensense.opensense_calibrate_model import opensense_calibrate_model
from utilities.workers import Worker

from utilities.path_utils import resource_path
from utilities.path_utils import base_path


class ImuPositioningDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "IMUPositioningDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'movella_M_bold.png')))

        # Populate dropdowns and set default values
        self.comboBoxAxis.addItems(["x", "y", "z", "-x", "-y", "-z"])
        self.comboBoxAxis.setCurrentText("x")
        self.comboBoxX.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.comboBoxY.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.comboBoxZ.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])

        self.comboBoxX.setCurrentText("-90")
        self.comboBoxY.setCurrentText("0")
        self.comboBoxZ.setCurrentText("0")

        # Get the parent's threadpool if available
        self.prnt_thrdpl = getattr(parent, "threadpool", None)

        # Connect buttons
        self.pushButtonModel.clicked.connect(self.browse_model)
        self.pushButtonModel.setIcon(
            QIcon(base_path('resources/icons', 'folder.png')))
        self.pushButtonOrientation.clicked.connect(self.browse_pose)
        self.pushButtonOrientation.setIcon(
            QIcon(base_path('resources/icons', 'folder.png')))
        self.pushButtonModel.setIconSize(QSize(24, 24))
        self.pushButtonOrientation.setIconSize(QSize(24, 24))

        self.btnRunAndSave.clicked.connect(self.run_and_save)
        self.btnClose.clicked.connect(self.close)

    @staticmethod
    def read_sto_header(path_to_sto):
        hr = pd.read_csv(path_to_sto, nrows=1, header=5, sep='\t')
        return hr.drop('time', axis=1)

    def browse_model(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo de modelo", "", "Archivos .osim (*.osim)")
        if file_path:
            self.lineEditModelPath.setText(file_path)

    def browse_pose(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo de orientación", "", "Archivos .sto (*.sto)")
        self.comboBoxAlign.addItems(self.read_sto_header(file_path))
        # Try to set current item to "torso_imu" if it exists
        index = self.comboBoxAlign.findText("torso_imu")
        if index != -1:
            self.comboBoxAlign.setCurrentIndex(index)
        if file_path:
            self.lineEditPosePath.setText(file_path)

    def run_and_save(self):
        self.progressBarPlacement.setValue(10)
        if not self.lineEditModelPath.text() or not self.lineEditPosePath.text():
            QMessageBox.warning(
                self, "Faltan archivos", "Selecciona el modelo y el archivo de orientación.")
            return

        input_model = self.lineEditModelPath.text()
        base_name = os.path.splitext(os.path.basename(input_model))[0]
        output_model_path = os.path.join(os.path.dirname(
            input_model), base_name + "_calibrated.osim")

        self.paths = {
            "model_path": input_model,
            "orientation_path": self.lineEditPosePath.text(),
            "output_model_path": output_model_path,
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

        logging.info("Lanzando calibración...")
        self.thread_worker = Worker(
            lambda: opensense_calibrate_model(self.paths))

        if self.prnt_thrdpl:
            self.thread_worker.signals.result.connect(self.calibration_done)
            self.thread_worker.signals.error.connect(self.calibration_error)
            self.prnt_thrdpl.start(self.thread_worker)
        else:
            result = opensense_calibrate_model(self.paths)
            self.calibration_done(result)

    def calibration_done(self, model):
        self.progressBarPlacement.setValue(90)
        if not model:
            self.progressBarPlacement.setValue(0)
            QMessageBox.critical(
                self, "Error", "❌ La calibración no generó ningún modelo.")
            return
        try:
            model.printToXML(self.paths["output_model_path"])
            self.progressBarPlacement.setValue(100)
            QMessageBox.information(
                self, "Completado", f"✅ Modelo calibrado guardado:{self.paths['output_model_path']}")
            self.accept()
        except Exception as e:
            self.progressBarPlacement.setValue(0)
            QMessageBox.critical(self, "Error al guardar", str(e))

    def calibration_error(self, exc):
        QMessageBox.critical(self, "Error de calibración", f"❌ Error:{exc}")
