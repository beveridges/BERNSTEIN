
from PyQt5.QtWidgets import (
    QDialog, QFileDialog, QMessageBox
)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from PyQt5 import uic
from PyQt5.QtCore import QMetaObject, Qt, Q_ARG
import os
import logging
import pandas as pd
import subprocess
import os
import re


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

        # === Default values set via Python ===
        self.comboRotX.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.comboRotY.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.comboRotZ.addItems(
            ["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.comboRotX.setCurrentText("-90")
        self.comboRotY.setCurrentText("0")
        self.comboRotZ.setCurrentText("0")

        self.lineEditTiempoInicio.setText("-1")
        self.lineEditTiempoFin.setText("1")
        # self.checkBoxVisualizar.hide()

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

            # Try to read the duration from the STO file
            try:
                with open(file_path, 'r') as f:
                    for i, line in enumerate(f):
                        if 'endheader' in line:
                            break
                    header_row = i + 1

                df = pd.read_csv(file_path, sep='\t', skiprows=header_row)
                if "time" in df.columns:
                    max_time = float(df["time"].max())
                    self.labelRango.setText(
                        f"Rango de tiempo máximo: {max_time:.2f}")
                else:
                    self.labelRango.setText(
                        "Rango de tiempo máximo: no encontrado")
            except Exception as e:
                print(f"⚠️ Error al leer el archivo .sto: {e}")
                self.labelRango.setText("Rango de tiempo máximo: error")

    def select_output_directory(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta de salida")
        if dir_path:
            self.lineEditSalida.setText(dir_path)

    # def run_and_save(self):
    #     if not all([
    #         self.lineEditModelo.text().strip(),
    #         self.lineEditArchivoIK.text().strip(),
    #         self.lineEditSalida.text().strip()
    #     ]):
    #         QMessageBox.warning(
    #             self, "Faltan campos", "Por favor completa todos los campos antes de ejecutar.")
    #         return

    #     model_path = self.lineEditModelo.text()
    #     orientation_path = self.lineEditArchivoIK.text()
    #     output_directory = self.lineEditSalida.text()
    #     output_model_file_name = os.path.basename(model_path)

    #     rotX = self.comboRotX.currentText()
    #     rotY = self.comboRotY.currentText()
    #     rotZ = self.comboRotZ.currentText()

    #     time_start = self.lineEditTiempoInicio.text()
    #     time_end = self.lineEditTiempoFin.text()

    #     visualize_flag = self.checkBoxVisualizar.isChecked()

    #     range_label = self.labelRango.text()
    #     try:
    #         range_full = float(range_label.split(":")[-1].strip())
    #     except Exception as e:
    #         print(f"⚠️ No se pudo extraer el rango máximo de tiempo: {e}")
    #         range_full = 10.0

    #     def run_tracking_subprocess_with_progress():
    #         script_path = os.path.abspath(os.path.join(os.path.dirname(
    #             __file__), "..", "run_tracking_wrapper_progress.py"))

    #         cmd = [
    #             "python", script_path,
    #             "--model", model_path,
    #             "--orientation", orientation_path,
    #             "--start", str(time_start),
    #             "--end", str(time_end),
    #             "--output", output_model_file_name,
    #             "--rotX", str(rotX),
    #             "--rotY", str(rotY),
    #             "--rotZ", str(rotZ),
    #             "--range", str(range_full),
    #             "--output_dir", output_directory
    #         ]
    #         if visualize_flag:
    #             cmd.append("--visualize")

    #         process = subprocess.Popen(
    #             cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    #         for line in process.stdout:
    #             line = line.strip()
    #             if line.startswith("PROGRESS:"):
    #                 value = int(line.split(":")[1])
    #                 self.progressBarIK.setValue(value)
    #             print(line)

    #         stderr = process.stderr.read()
    #         if process.wait() != 0:
    #             raise RuntimeError(f"Subprocess failed:{stderr}")

    #         return output_model_file_name

    #     self.labelRango.setText("⏳ Ejecutando orientación IK...")
    #     self.progressBarIK.setValue(0)
    #     QApplication.processEvents()

    #     self.thread_worker = Worker(run_tracking_subprocess_with_progress)
    #     self.thread_worker.signals.result.connect(self.on_finished)
    #     self.thread_worker.signals.error.connect(self.on_error)
    #     self.prnt_thrdpl.start(self.thread_worker)

    def run_and_save(self):
        if not all([
            self.lineEditModelo.text().strip(),
            self.lineEditArchivoIK.text().strip(),
            self.lineEditSalida.text().strip()
        ]):
            QMessageBox.warning(
                self, "Faltan campos", "Por favor completa todos los campos antes de ejecutar.")
            return

        model_path = self.lineEditModelo.text()
        orientation_path = self.lineEditArchivoIK.text()
        output_directory = self.lineEditSalida.text()
        output_model_file_name = os.path.basename(model_path)

        rotX = self.comboRotX.currentText()
        rotY = self.comboRotY.currentText()
        rotZ = self.comboRotZ.currentText()

        time_start = self.lineEditTiempoInicio.text()
        time_end = self.lineEditTiempoFin.text()

        visualize_flag = self.checkBoxVisualizar.isChecked()

        range_label = self.labelRango.text()
        try:
            range_full = float(range_label.split(":")[-1].strip())
        except Exception as e:
            print(f"⚠️ No se pudo extraer el rango máximo de tiempo: {e}")
            range_full = 10.0

        # def run_tracking_subprocess_with_progress():
        #     script_path = os.path.abspath(os.path.join(os.path.dirname(
        #         __file__), "..", "run_tracking_wrapper_progress.py"))

        #     cmd = [
        #         "python", script_path,
        #         "--model", model_path,
        #         "--orientation", orientation_path,
        #         "--start", str(time_start),
        #         "--end", str(time_end),
        #         "--output", output_model_file_name,
        #         "--rotX", str(rotX),
        #         "--rotY", str(rotY),
        #         "--rotZ", str(rotZ),
        #         "--range", str(range_full),
        #         "--output_dir", output_directory
        #     ]
        #     if visualize_flag:
        #         cmd.append("--visualize")

        #     process = subprocess.Popen(
        #         cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        #     for line in process.stdout:
        #         line = line.strip()
        #         print(line)

        #         match = re.search(r"Solved at time:\s*([0-9.]+)", line)
        #         if match:
        #             current_time = float(match.group(1))
        #             progress = int((current_time / range_full) * 100)
        #             self.progressBarIK.setValue(min(progress, 100))

        #         elif line.startswith("PROGRESS:"):
        #             value = int(line.split(":")[1])
        #             self.progressBarIK.setValue(value)

        #     stderr = process.stderr.read()
        #     if process.wait() != 0:
        #         raise RuntimeError(f"Subprocess failed:{stderr}")

        #     return output_model_file_name

        def run_tracking_subprocess_with_progress():
            import re

            script_path = os.path.abspath(os.path.join(os.path.dirname(
                __file__), "..", "run_tracking_wrapper_progress.py"))

            cmd = [
                "python", script_path,
                "--model", model_path,
                "--orientation", orientation_path,
                "--start", str(time_start),
                "--end", str(time_end),
                "--output", output_model_file_name,
                "--rotX", str(rotX),
                "--rotY", str(rotY),
                "--rotZ", str(rotZ),
                "--range", str(range_full),
                "--output_dir", output_directory
            ]
            if visualize_flag:
                cmd.append("--visualize")

            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            for line in process.stdout:
                line = line.strip()
                print(line)

                try:
                    match = re.search(r"Solved at time:\s*([0-9.]+)", line)
                    if match and range_full > 0:
                        current_time = float(match.group(1))
                        progress = int((current_time / range_full) * 100)
                        # self.progressBarIK.setValue(min(progress, 100))
                        self.thread_worker.signals.progress.emit(
                            min(progress, 100))

                    elif line.startswith("PROGRESS:"):
                        value = int(line.split(":")[1])
                        # self.progressBarIK.setValue(value)
                        self.thread_worker.signals.progress.emit(value)

                except Exception as e:
                    print(f"⚠️ Error parsing progress line: {line}\n{e}")

            stderr = process.stderr.read()
            if process.wait() != 0:
                raise RuntimeError(f"Subprocess failed:\n{stderr}")

            return output_model_file_name

        self.labelRango.setText("⏳ Ejecutando orientación IK...")
        # self.progressBarIK.setValue(0)
        # self.thread_worker.signals.progress.emit(0)
        QApplication.processEvents()

        self.thread_worker = Worker(run_tracking_subprocess_with_progress)
        self.thread_worker.signals.result.connect(self.on_finished)
        self.thread_worker.signals.error.connect(self.on_error)
        self.thread_worker.signals.progress.connect(
            self.progressBarIK.setValue)

        self.prnt_thrdpl.start(self.thread_worker)
        self.thread_worker.signals.progress.emit(0)

    def on_error(self, exception):
        print(f"🟥 Worker threw an error: {exception}")
        self.labelRango.setText("❌ Error durante IK")
        QMessageBox.critical(
            self, "Error", f"Ocurrió un error inesperado:\n\n{exception}")

    # def on_finished(self):
    #     output_path = self.lineEditSalida.text()
    #     self.labelRango.setText("✅ IK finalizado")
    #     QMessageBox.information(
    #         self, "Completado", f"✅ La orientación ha sido procesada exitosamente.\n\nDirectorio: {output_path}")
    #     # self.accept()
    #     self.done(QDialog.Accepted)

    # def on_finished(self):
    #     output_path = self.lineEditSalida.text()
    #     self.labelRango.setText("✅ IK finalizado")
    #     QMessageBox.information(
    #         self, "Completado", f"✅ La orientación ha sido procesada exitosamente.\n\nDirectorio: {output_path}"
    #     )
    #     # Use Qt-safe close
    #     QMetaObject.invokeMethod(self, "accept", Qt.QueuedConnection)

    def on_finished(self):
        try:
            output_path = self.lineEditSalida.text()
            self.labelRango.setText("✅ IK finalizado")
            QMessageBox.information(
                self, "Completado", f"✅ La orientación ha sido procesada exitosamente.\n\nDirectorio: {output_path}"
            )
            QMetaObject.invokeMethod(self, "accept", Qt.QueuedConnection)
        except Exception as e:
            print(f"❌ Error in on_finished: {e}")

    def closeEvent(self, event):
        try:
            if hasattr(self, "thread_worker"):
                self.thread_worker.signals.result.disconnect(self.on_finished)
                self.thread_worker.signals.error.disconnect(self.on_error)
        except Exception as e:
            print(f"🔁 Warning: Failed to disconnect signals cleanly: {e}")
        event.accept()
