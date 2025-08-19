# /dialogs/csv_convert_dialog.py
import math
import numpy as np
import os
from PyQt5.QtWidgets import QDialog, QFileDialog, QListWidgetItem
from PyQt5 import uic
from PyQt5.QtGui import QIcon
import pandas as pd

# -- CUSTOM ---------------------
from utilities.path_utils import resource_path
from utilities.path_utils import base_path


class CsvConvertDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "CsvConvertDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'movella_M_bold.png')))

        self.paths = []
        self.minRows = None
        self.minRecordingLengthSecs = None

        # Connect buttons
        self.btnSelectFiles.clicked.connect(lambda: self.select_files("*.csv"))
        self.btnClose.clicked.connect(self.close)
        self.btnRunSave.clicked.connect(
            self.execute_and_save)  # Combined button

    def select_files(self, file_extension):
        # Try once: attempt with preferred start directory
        # preferred_dirs = [
        #     "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/Still/",
        #     "./datos/"
        # ]
        preferred_dirs = [os.path.join(base_path("data"))]

        for path in preferred_dirs:
            files, _ = QFileDialog.getOpenFileNames(
                self, "Abrir", path, file_extension)
            if files:
                self.paths = files
                self.listFiles.clear()
                for path in self.paths:
                    # filename = os.path.basename(path)
                    item = QListWidgetItem(path)
                    item.setToolTip(path)  # Show full path on hover
                    self.listFiles.addItem(item)

                # self.listFiles.addItems(self.paths)
                return  # done — don't fall through to next folder
            elif files == []:
                return  # user canceled — don't open another dialog

        print("No files selected.")

    def get_imu_label(self, filepath):
        try:
            df_info = pd.read_csv(
                filepath, nrows=9, skiprows=1, on_bad_lines='skip')
            name = df_info.columns[1].replace(" ", "_").lower()
            print(name)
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

            imu_count = len(columns) - 1  # minus time column
            for _, row in df.iterrows():
                line = [f"{row[0]}"]  # time
                for imu_idx in range(imu_count):
                    base = 1 + imu_idx * 4
                    imu_data = ",".join(str(row[base + j]) for j in range(4))
                    line.append(imu_data)
                file.write("\t".join(line) + "\n")

    def execute_and_save(self):
        if not self.paths:
            print("No files selected.")
            return

        # Step 1: Convert
        self.btnRunSave.setEnabled(False)
        self.readFiles = [len(pd.read_csv(p, skiprows=11)) for p in self.paths]
        self.minRows = min(self.readFiles)
        self.minRecordingLengthSecs = math.floor(self.minRows / 60)

        # Step 2: Prompt for save location
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar", "", "Storage Files (*.sto)")
        if not save_path:
            self.btnRunSave.setEnabled(True)
            return

        # Step 3: Prepare data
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

        # Step 4: Save
        self.write_sto_file(save_path, final_df, column_names)
        self.btnRunSave.setEnabled(True)
