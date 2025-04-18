from PyQt5.QtWidgets import QDialog, QFileDialog
from PyQt5 import uic, QtGui
import pandas as pd
import numpy as np
import math
import os

GLOBAL_BUTTON_STYLE = "font-size: 10pt; padding: 5px;"


class CsvConvertDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/CsvConvertDialog.ui")
        uic.loadUi(ui_path, self)

        self.paths = []
        self.minRows = None
        self.minRecordingLengthSecs = None

        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))

        # Connect buttons
        self.btnSelectFiles.clicked.connect(lambda: self.select_files("*.csv"))
        self.btnRun.clicked.connect(self.convert_csvs)
        self.btnClose.clicked.connect(self.close)
        self.btnSave.clicked.connect(lambda: self.export_opensim("sto"))

    def select_files(self, file_extension):
        # Try once: attempt with preferred start directory
        preferred_dirs = [
            "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/Still/",
            "./datos/"
        ]

        for path in preferred_dirs:
            files, _ = QFileDialog.getOpenFileNames(
                self, "Abrir", path, file_extension)
            if files:
                self.paths = files
                self.listFiles.clear()
                self.listFiles.addItems(self.paths)
                return  # ✅ done — don't fall through to next folder
            elif files == []:
                return  # ❌ user canceled — don't open another dialog

        print("⚠️ No files selected.")

    def convert_csvs(self):
        if not self.paths:
            print("⚠️ No files to convert.")
            return

        self.btnRun.setEnabled(False)
        self.readFiles = [len(pd.read_csv(p, skiprows=11)) for p in self.paths]
        self.minRows = min(self.readFiles)
        self.minRecordingLengthSecs = math.floor(self.minRows / 60)
        self.btnRun.setEnabled(True)

    def export_opensim(self, file_type="sto"):
        if not all([self.paths, self.minRows, self.minRecordingLengthSecs]):
            print("⚠️ Missing data to export.")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar", "", "Storage Files (*.sto)")
        if not save_path:
            return

        column_names = ["time"]
        total_data = []

        for file in self.paths:
            df = pd.read_csv(file, header=10)
            total_data.append(df.loc[0:self.minRows]
                              [['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']])
            column_names.append(self.get_imu_label(file))

        combined_df = pd.concat(total_data, axis=1)
        time_vector = np.arange(0, self.minRows, 0.0167)[:self.minRows]
        final_df = pd.concat(
            [pd.DataFrame(time_vector, columns=["time"]), combined_df], axis=1)

        self.write_sto_file(save_path, final_df, column_names)

    def get_imu_label(self, filepath):
        try:
            df_info = pd.read_csv(
                filepath, nrows=9, skiprows=1, on_bad_lines='skip')
            name = df_info.columns[1].replace(" ", "_").lower()
        except Exception:
            return "__error__"

        return {
            "ante_brazo_derec": "radius_r_imu",
            "ante_brazo_derecho": "radius_r_imu",
            "ante_brazo_izq": "radius_l_imu",
            "ante_brazo_izquierdo": "radius_l_imu",
            "brazo_derec": "humerus_r_imu",
            "brazo_derecho": "humerus_r_imu",
            "brazo_izq": "humerus_l_imu",
            "brazo_izquierdo": "humerus_l_imu",
            "pecho": "torso_imu"
        }.get(name, "__error__")

    def write_sto_file(self, path, df, columns):
        with open(path, "w") as file:
            file.write(
                "DataRate=60.00\nDataType=Quaternion\nversion=3\nOpenSimVersion=4.5\nendheader\n")
            file.write("\t".join(columns) + "\n")

            for _, row in df.iterrows():
                line_parts = []
                for i, val in enumerate(row):
                    if i % 4 == 0 or i == len(row) - 1:
                        line_parts.append(f"{val}")
                    else:
                        line_parts.append(f"{val},")
                file.write("".join(line_parts) + "\n")
