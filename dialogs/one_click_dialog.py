import os
import numpy as np
import pandas as pd
from PyQt5.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt5.QtGui import QIcon
from PyQt5 import uic

from dialogs.csv_convert_dialog import CsvConvertDialog
from utilities.workers import Worker
from opensense.opensense_calibrate_model import opensense_calibrate_model
from opensense.opensense_orientation_tracking import opensense_orientation_tracking


class InputDialogONECLICK(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        uic.loadUi(os.path.join(os.path.dirname(__file__),
                   "../uis/OneClickDialog.ui"), self)
        self.setWindowIcon(QIcon('./resources/images/dot.png'))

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

        # Defaults
        self.lineTiempoInicio.setText("-1")
        self.lineTiempoFin.setText("1")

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

    def run_one_click(self):
        print("▶️ run_one_click triggered")
        if not all([self.input_still_directory, self.input_move_directory, self.output_directory, self.model_name_path]):
            QMessageBox.critical(self, "Error", "Faltan campos requeridos.")
            return

        try:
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
        print("▶️ Ejecutar IK")
        output_mot = os.path.join(
            self.output_directory, "archivo_de_movimiento.mot")
        try:
            opensense_orientation_tracking(
                self,
                self.output_model_path,
                os.path.join(self.output_directory, "movimiento.sto"),
                ["-90", "0", "0"],
                self.lineTiempoInicio.text(),
                self.lineTiempoFin.text(),
                output_mot,
                True,
                "36.0",  # dummy
                self.output_directory
            )
            self.progressBarIK.setValue(100)
            QMessageBox.information(
                self, "Completado", "✅ IK ejecutado correctamente.")
        except Exception as e:
            QMessageBox.critical(self, "Error IK", f"❌ IK error:\n{e}")
        finally:
            self.btnEjecutar.setEnabled(True)
