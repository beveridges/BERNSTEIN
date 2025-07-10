import os
import numpy as np
import pandas as pd
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox, QApplication
from PyQt5.QtCore import QMetaObject, Qt
from PyQt5.QtGui import QIcon
from PyQt5 import uic

from dialogs.csv_convert_dialog import CsvConvertDialog
from utilities.workers import Worker
from opensense.opensense_calibrate_model import opensense_calibrate_model
# from opensense.opensense_orientation_tracking import opensense_orientation_tracking

from utilities.path_utils import base_path
from utilities.path_utils import resource_path


class InputDialogONECLICK(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "OneClickDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'movella_M_bold.png')))

        self.prnt_thrdpl = getattr(parent, "threadpool", None)
        self.model_name_path = None
        self.input_still_directory = None
        self.input_move_directory = None
        self.output_directory = None

        # Connect buttons
        self.button_still_dir.clicked.connect(
            lambda: self.select_directory("still"))
        self.button_move_dir.clicked.connect(
            lambda: self.select_directory("move"))
        self.button_output.clicked.connect(
            lambda: self.select_directory("output"))
        self.orient_button.clicked.connect(self.select_model_file)
        self.btnEjecutar.clicked.connect(self.run_one_click)
        self.btnCerrar.clicked.connect(self.close)

        self.checkStillFromMain.toggled.connect(self.toggle_still_fields)

        # Defaults
        self.lineTiempoInicio.setText("-1")
        self.lineTiempoFin.setText("1")
        self.checkVisualizar.hide()
        self.cancel_requested = False

    def select_directory(self, tag):
        path = QFileDialog.getExistingDirectory(
            self, "Seleccionar directorio", "./datos/ejemplos/")
        if tag == "still":
            self.lineQuietDir.setText(path)
            self.input_still_directory = path
        elif tag == "move":
            self.lineMoveDir.setText(path)
            self.input_move_directory = path
        elif tag == "output":
            self.lineSalida.setText(path)
            self.output_directory = path

    def select_model_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar modelo .osim", "./datos/ejemplos/", "OpenSim (*.osim)")
        if path:
            self.model_name_path = path
            self.lineModeloEntrada.setText(path)

    # def run_one_click(self):
    #     print("▶️ run_one_click triggered")
    #     if not all([self.input_still_directory, self.input_move_directory, self.output_directory, self.model_name_path]):
    #         QMessageBox.critical(self, "Error", "Faltan campos requeridos.")
    #         return

    #     try:
    #         self.create_sto("quieto", self.input_still_directory)
    #         self.create_sto("movimiento", self.input_move_directory)
    #         self.run_calibrate()
    #     except Exception as e:
    #         print(f"❌ Error en run_one_click: {e}")
    #         QMessageBox.critical(self, "Error", str(e))

    # def run_one_click(self):
    #     print("▶️ run_one_click triggered")
    #     if not all([self.input_still_directory, self.input_move_directory, self.output_directory, self.model_name_path]):
    #         QMessageBox.critical(self, "Error", "Faltan campos requeridos.")
    #         return

    #     try:
    #         self.create_sto("quieto", self.input_still_directory)
    #         self.create_sto("movimiento", self.input_move_directory)
    #         self.run_calibrate()
    #     except Exception as e:
    #         print(f"❌ Error en run_one_click: {e}")
    #         QMessageBox.critical(self, "Error", str(e))

    def run_one_click(self):
        print("▶️ run_one_click triggered")

        if self.checkStillFromMain.isChecked():
            if not all([self.input_move_directory, self.output_directory, self.model_name_path]):
                QMessageBox.critical(
                    self, "Error", "Faltan campos requeridos.")
                return
        else:
            if not all([self.input_still_directory, self.input_move_directory, self.output_directory, self.model_name_path]):
                QMessageBox.critical(
                    self, "Error", "Faltan campos requeridos.")
                return

        try:
            if self.checkStillFromMain.isChecked():
                print(
                    "🔄 Checkbox is CHECKED: generating quieto.sto and movimiento.sto from movement directory (5s split)")
                self.create_quieto_and_movimiento_from_movement_csvs()
            else:
                print(
                    "🔄 Checkbox is NOT checked: creating quieto.sto and movimiento.sto from separate directories")
                self.create_sto("quieto", self.input_still_directory)
                self.create_sto("movimiento", self.input_move_directory)

            self.run_calibrate()

        except Exception as e:
            print(f"❌ Error en run_one_click: {e}")
            QMessageBox.critical(self, "Error", str(e))

    def create_sto(self, tag, input_dir):
        print(f"🔧 Creating .sto for {tag}")
        sto_path = os.path.join(self.output_directory, f"{tag}.sto")
        filelist = [os.path.join(input_dir, f)
                    for f in os.listdir(input_dir) if f.endswith('.csv')]
        minRows = min(len(pd.read_csv(f, skiprows=11)) for f in filelist)

        total_data = []
        for f in filelist:
            df = pd.read_csv(f, header=10)
            total_data.append(
                df.loc[0:minRows][['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']])

        combined_df = pd.concat(total_data, axis=1)
        time_vector = np.arange(0, minRows) / 60.0
        final_df = pd.concat(
            [pd.DataFrame(time_vector, columns=["time"]), combined_df], axis=1)

        csv_writer = CsvConvertDialog()
        imu_labels = [csv_writer.get_imu_label(f) for f in filelist]
        column_names = ["time"] + imu_labels
        csv_writer.write_sto_file(sto_path, final_df, column_names)

        print(f"✅ Saved {tag}.sto to: {sto_path}")

    def create_quieto_and_movimiento_from_movement_csvs(self):
        filelist = [os.path.join(self.input_move_directory, f) for f in os.listdir(
            self.input_move_directory) if f.endswith('.csv')]
        if not filelist:
            raise ValueError(
                "No se encontraron archivos CSV en el directorio de movimiento.")

        minRows = min(len(pd.read_csv(f, skiprows=11)) for f in filelist)

        total_data = []
        for f in filelist:
            df = pd.read_csv(f, header=10)
            total_data.append(
                df.loc[0:minRows][['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']])

        combined_df = pd.concat(total_data, axis=1)
        time_vector = np.arange(0, minRows) / 60.0
        final_df = pd.concat(
            [pd.DataFrame(time_vector, columns=["time"]), combined_df], axis=1)

        from dialogs.csv_convert_dialog import CsvConvertDialog
        csv_writer = CsvConvertDialog()
        imu_labels = [csv_writer.get_imu_label(f) for f in filelist]
        column_names = ["time"] + imu_labels

        movimiento_sto_path = os.path.join(
            self.output_directory, "movimiento.sto")
        quieto_sto_path = os.path.join(self.output_directory, "quieto.sto")

        df_quieto = final_df[final_df['time'] <= 5.0]
        df_movimiento = final_df[final_df['time'] > 5.0]

        if df_quieto.empty:
            raise ValueError(
                "No hay datos en los primeros 5 segundos del movimiento.")

        csv_writer.write_sto_file(quieto_sto_path, df_quieto, column_names)
        csv_writer.write_sto_file(
            movimiento_sto_path, df_movimiento, column_names)

        print(
            f"✅ quieto.sto and movimiento.sto saved to {self.output_directory}")

    def run_calibrate(self):
        quieto_path = os.path.join(self.output_directory, "quieto.sto")
        self.output_model_path = os.path.join(
            self.output_directory, "modelo_calibrado.osim")
        params = {
            "model_path": self.model_name_path,
            "orientation_path": quieto_path,
            "output_model_path": self.output_model_path,
            "rotations": ["-90", "0", "0"],
            "placement": {
                "name": "torso_imu",
                "axis": "z"
            }
        }
        print("⚙️ Starting calibration worker")
        self.progressBarIK.setValue(10)  # Added progress bar update
        self.btnEjecutar.setEnabled(False)
        self.thread_worker = Worker(lambda: opensense_calibrate_model(params))
        self.prnt_thrdpl.start(self.thread_worker)
        self.thread_worker.signals.result.connect(self.calibration_done)

    def calibration_done(self, model):
        print("📶 calibration_done triggered")
        if not model:
            QMessageBox.critical(self, "Error", "Error en calibración.")
            self.btnEjecutar.setEnabled(True)
            return

        model.printToXML(self.output_model_path)
        print(f"✅ Saved calibrated model: {self.output_model_path}")
        self.progressBarIK.setValue(60)
        self.runIK()  # Added progress bar update

    def runIK(self):
        print("▶️ Ejecutar IK (subprocess method)")

        if not hasattr(self, "output_model_path") or not self.output_model_path:
            QMessageBox.critical(
                self, "Error", "Modelo calibrado no encontrado.")
            self.btnEjecutar.setEnabled(True)
            return

        movimiento_sto = os.path.join(self.output_directory, "movimiento.sto")
        output_mot = os.path.join(
            self.output_directory, "archivo_de_movimiento.mot")

        if not os.path.exists(movimiento_sto):
            QMessageBox.critical(
                self, "Error", "Archivo de movimiento .sto no encontrado.")
            self.btnEjecutar.setEnabled(True)
            return

        script_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "run_tracking_wrapper_progress.py"))

        self.ik_cmd = [
            "python", script_path,
            "--model", self.output_model_path,
            "--orientation", movimiento_sto,
            "--start", self.lineTiempoInicio.text(),
            "--end", self.lineTiempoFin.text(),
            "--output", "archivo_de_movimiento.mot",
            "--rotX", "-90",
            "--rotY", "0",
            "--rotZ", "0",
            "--range", "36.0",  # dummy or real maximum range
            "--output_dir", self.output_directory
        ]

        try:
            self.progressBarIK.setValue(60)
            self.btnEjecutar.setEnabled(False)
            QApplication.processEvents()

            self.thread_worker = Worker(self.monitor_tracking_output)
            self.thread_worker.signals.progress.connect(
                self.progressBarIK.setValue)
            self.thread_worker.signals.result.connect(self.tracking_done)
            self.thread_worker.signals.error.connect(self.tracking_error)
            self.prnt_thrdpl.start(self.thread_worker)

            self.labelRangoMax.setText("⏳ Ejecutando orientación IK...")

        except Exception as e:
            QMessageBox.critical(
                self, "Error IK", f"❌ Error lanzando subprocess:\n{e}")
            self.btnEjecutar.setEnabled(True)

    def monitor_tracking_output(self):
        """
        Monitors the IK subprocess output line by line and updates progress bar.
        """
        print("🛰️ monitor_tracking_output iniciado")
        import subprocess
        import re

        self.tracking_process = subprocess.Popen(
            self.ik_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        full_range = 36.0  # or your real range if known

        for line in self.tracking_process.stdout:
            line = line.strip()
            print(line)

            try:
                match = re.search(r"Solved at time:\s*([0-9.]+)", line)
                if match and full_range > 0:
                    current_time = float(match.group(1))
                    progress = int((current_time / full_range)
                                   * 40) + 60  # 60–100%
                    self.thread_worker.signals.progress.emit(
                        min(progress, 100))

                elif line.startswith("PROGRESS:"):
                    value = int(line.split(":")[1])
                    self.thread_worker.signals.progress.emit(value)

            except Exception as e:
                print(f"⚠️ Error parsing progress line: {line}\n{e}")

        stderr = self.tracking_process.stderr.read()
        retcode = self.tracking_process.wait()

        if self.cancel_requested or retcode in (-15, 1):
            print("ℹ️ Subprocess was terminated — likely by user.")
            return "Terminated by user"

        if retcode != 0:
            print("❌ IK subprocess returned an error. Logging stderr...")
            with open("ik_error_log.txt", "w", encoding="utf-8") as f:
                f.write(stderr)
            raise RuntimeError(f"❌ IK subprocess failed:\n{stderr}")

        return "IK terminado"

    def tracking_done(self, _):
        print("✅ tracking_done llamado")
        self.progressBarIK.setValue(100)
        self.labelRangoMax.setText("✅ IK ejecutado correctamente.")
        QMessageBox.information(
            self, "Completado", "✅ IK ejecutado correctamente.")
        self.btnEjecutar.setEnabled(True)
        # ✨ Added: close dialog safely
        QMetaObject.invokeMethod(self, "accept", Qt.QueuedConnection)

    def tracking_error(self, exception):
        print(f"🟥 Error durante IK: {exception}")
        self.progressBarIK.setValue(0)
        self.btnEjecutar.setEnabled(True)

        if self.cancel_requested or "Terminated by user" in str(exception):
            print("ℹ️ Suppressing popup: cancelled by user.")
            return

        QMessageBox.critical(
            self, "Error IK", f"❌ Error durante IK:\n\n{exception}")

    # def tracking_error(self, exception):
    #     print(f"🟥 Error durante IK: {exception}")
    #     self.progressBarIK.setValue(0)
    #     QMessageBox.critical(
    #         self, "Error IK", f"❌ Error durante IK:\n\n{exception}")
    #     self.btnEjecutar.setEnabled(True)

    def closeEvent(self, event):
        try:
            if hasattr(self, "tracking_process") and self.tracking_process and self.tracking_process.poll() is None:
                reply = QMessageBox.question(
                    self,
                    "Cancelar orientación IK",
                    "La orientación IK todavía se está ejecutando.\n¿Quieres cancelar el proceso?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    print("🛑 Closing dialog: terminating IK subprocess...")
                    self.cancel_requested = True  # Flag to suppress error popup
                    self.tracking_process.terminate()
                    self.tracking_process.wait(timeout=5)
                    event.accept()
                else:
                    event.ignore()
                    return
        except Exception as e:
            print(f"⚠️ Error trying to terminate subprocess: {e}")
        event.accept()

    def toggle_still_fields(self, checked):

        enabled = not checked

        self.lineQuietDir.setEnabled(enabled)
        self.label_lineQuietDir.setEnabled(enabled)
        self.button_still_dir.setEnabled(enabled)

        # 🆕 Force Qt to fully update the widget style
        self.lineQuietDir.style().unpolish(self.lineQuietDir)
        self.lineQuietDir.style().polish(self.lineQuietDir)

        self.label_lineQuietDir.style().unpolish(self.label_lineQuietDir)
        self.label_lineQuietDir.style().polish(self.label_lineQuietDir)

        self.button_still_dir.style().unpolish(self.button_still_dir)
        self.button_still_dir.style().polish(self.button_still_dir)

        self.lineQuietDir.update()
        self.label_lineQuietDir.update()
        self.button_still_dir.update()

        # self.lineQuietDir.setEnabled(not checked)
        # self.label_lineQuietDir.setEnabled(not checked)
        # self.button_still_dir.setEnabled(not checked)

        # # 🆕 Force repaint to avoid "hover glitch"
        # self.lineQuietDir.repaint()
        # self.label_lineQuietDir.repaint()
        # self.button_still_dir.repaint()
