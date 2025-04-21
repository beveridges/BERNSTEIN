from PyQt5.QtWidgets import (
    QDialog, QFileDialog, QMessageBox
)
from PyQt5.QtGui import QIcon
from PyQt5 import uic
import os
import logging

from opensense.opensense_orientation_tracking import opensense_orientation_tracking
from utilities.workers import Worker


class IkDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        uic.loadUi(os.path.join(os.path.dirname(
            __file__), "../uis/IkDialog.ui"), self)
        self.setWindowTitle("Rastreo de orientación IK")
        self.setWindowIcon(QIcon('./resources/images/dot.png'))

        self.prnt_thrdpl = getattr(parent, "threadpool", None)

        # Connect buttons
        self.btnModelo.clicked.connect(self.load_model_file)
        self.btnArchivoIK.clicked.connect(self.load_ik_file)
        self.btnSeleccionarDirectorio.clicked.connect(
            self.select_output_directory)
        self.btnRunIK.clicked.connect(self.run_and_save)
        self.btnClose.clicked.connect(self.close)

    def load_model_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Abrir modelo", "", "Modelos OpenSim (*.osim)")
        if file_path:
            self.lineEditModelo.setText(file_path)

    def load_ik_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Abrir archivo quieto", "", "Orientación OpenSim (*.sto)")
        if file_path:
            self.lineEditArchivoIK.setText(file_path)

    def select_output_directory(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta de salida")
        if dir_path:
            self.lineEditDirectorio.setText(dir_path)

    def run_and_save(self):
        if not all([
            self.lineEditModelo.text().strip(),
            self.lineEditArchivoIK.text().strip(),
            self.lineEditDirectorio.text().strip()
        ]):
            QMessageBox.warning(
                self, "Faltan campos", "Por favor completa todos los campos antes de ejecutar.")
            return

        paths = {
            "model_path": self.lineEditModelo.text(),
            "orientation_path": self.lineEditArchivoIK.text(),
            "output_directory": self.lineEditDirectorio.text()
        }

        logging.info("Lanzando orientación IK...")
        self.thread_worker = Worker(
            lambda: opensense_orientation_tracking(paths))
        self.thread_worker.signals.finished.connect(self.on_finished)
        if self.prnt_thrdpl:
            self.prnt_thrdpl.start(self.thread_worker)

    def on_finished(self):
        output_path = self.lineEditDirectorio.text()
        QMessageBox.information(
            self, "Completado", f"✅ La orientación ha sido procesada exitosamente.\n\nDirectorio: {output_path}")
        self.accept()
