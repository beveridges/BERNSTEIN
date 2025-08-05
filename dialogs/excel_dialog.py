import os
from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
# from PyQt5.QtGui import QPi
from PyQt5.QtGui import QPixmap, QIcon
import re
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


from PyQt5.QtCore import Qt, QSize
from PyQt5.QtWidgets import QFileDialog, QVBoxLayout
from PyQt5.QtWidgets import QWidget, QLabel, QPushButton, QComboBox, QLineEdit
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5.QtGui import QIcon

import re
import numpy as np
import pandas as pd

from utilities.mot_file_utils import load_mot_file_to_df


# -- CUSTOM ---------------------
from utilities.path_utils import resource_path
from utilities.path_utils import base_path


def apply_excel_expression(df, formula_str):
    """
    Custom mini-translator for Excel-like formulas.
    Supported:
    - =AVERAGE(column[-n:])
    - =SMOOTH(column, window=n)
    """
    try:
        if formula_str.startswith("="):
            formula_str = formula_str[1:]

        # AVERAGE(column[-n:])
        avg_match = re.match(
            r"AVERAGE\((\w+)\[(-?\d*):(-?\d*)\]\)", formula_str)
        if avg_match:
            col = avg_match.group(1)
            start = int(avg_match.group(
                2)) if avg_match.group(2) else None
            end = int(avg_match.group(
                3)) if avg_match.group(3) else None
            return [df[col].iloc[start:end].mean()] * len(df)

        # SMOOTH(column, window=n)
        smooth_match = re.match(
            r"SMOOTH\((\w+),\s*window=(\d+)\)", formula_str)
        if smooth_match:
            col = smooth_match.group(1)
            window = int(smooth_match.group(2))
            return df[col].rolling(window=window, min_periods=1).mean()

            raise ValueError("Unsupported formula format.")

    except Exception as e:
        print(f"❌ Formula error: {e}")
        return None


class ExcelDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "ExcelDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'icn_excel.png')))

        self.pushButtonLoadData.clicked.connect(self.on_load_data_clicked)
        self.pushButtonLoadData.setIcon(
            QIcon(base_path('resources/icons', 'folder.png')))
        self.pushButtonLoadData.setIconSize(QSize(24, 24))
        # self.btn_expresion_de_excel.clicked.connect(self.apply_excel_formula)
        self.comboBoxColumnSelect.currentIndexChanged.connect(
            self.plot_original)

        self.btn_expresion_de_excel.clicked.connect(
            self.on_formula_button_clicked)

        self.btnGuardarSalida.clicked.connect(self.guardar_la_salida)
        self.btnClose.clicked.connect(self.close)
        self.btnSelectFiles.clicked.connect(self.export_mot_to_file)

    def apply_excel_formula(self):
        y_col = self.comboBoxColumnSelect.currentText()
        formula = self.le_expresion_de_excel.text()

        if not y_col or y_col not in self.df or not formula:
            return

        try:
            # Example: user enters 'rolling(window=10).mean()'
            result = self.df[y_col].rolling(window=10).mean(
            ) if "rolling" in formula else eval(f"self.df[y_col].{formula}")
            self.figure.axes[0].plot(self.df["time"], result, label="Smoothed")
            self.figure.axes[0].legend()

            self.canvas.draw()
        except Exception as e:
            print(f"❌ Formula error: {e}")

    def export_mot_to_file(self):
        if self.df is None:
            print("⚠️ No data loaded to export.")
            return

        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar archivo MOT como...",
            "",
            "CSV (*.csv);;Excel (*.xlsx)",
            options=options
        )

        if not file_path:
            return

        try:
            if file_path.endswith(".csv"):
                self.df.to_csv(file_path, index=False)
            elif file_path.endswith(".xlsx"):
                self.df.to_excel(file_path, index=False)
            else:
                print("⚠️ Formato no soportado. Usa .csv o .xlsx")
                return

            print(f"✅ Archivo exportado: {file_path}")
        except Exception as e:
            print(f"❌ Error al exportar archivo: {e}")

    def guardar_la_salida(self):
        if self.df is None:
            print("⚠️ No data loaded.")
            return

        formula = self.le_expresion_de_excel.text().strip()
        y_col = self.comboBoxColumnSelect.currentText()
        if not y_col or y_col not in self.df.columns:
            print("⚠️ Invalid Y column.")
            return

        result = apply_excel_expression(self.df, formula)
        if result is None:
            return

        # Append the result to a copy of df
        df_out = self.df.copy()
        df_out["Result"] = result

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Result",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx);;MOT Files (*.mot)"
        )
        if not file_path:
            return

        try:
            if file_path.endswith(".csv"):
                df_out.to_csv(file_path, index=False)
            elif file_path.endswith(".xlsx"):
                df_out.to_excel(file_path, index=False)
            elif file_path.endswith(".mot"):
                df_out.to_csv(file_path, sep="\t", index=False)
            else:
                print("⚠️ Unsupported file type. Please use .csv, .xlsx, or .mot.")
        except Exception as e:
            print(f"❌ Error saving file: {e}")

    def load_mot_file_to_df(file_path):
        df = pd.read_csv(file_path, sep="\t", comment="#",
                         skip_blank_lines=True)
        return df

    def on_formula_button_clicked(self):
        if self.df is None:
            print("⚠️ No data loaded.")
            return

        formula = self.le_expresion_de_excel.text().strip()
        y_col = self.comboBoxColumnSelect.currentText()
        if not y_col or y_col not in self.df.columns:
            print("⚠️ Invalid Y column.")
            return

        result = apply_excel_expression(self.df, formula)
        if result is None:
            return

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.plot(self.df['time'], self.df[y_col], label='Original')
        ax.plot(self.df['time'], result, label='Result', linestyle='--')
        self.figure.tight_layout()
        ax.legend(loc="upper right")
        ax.set_title("Formula Output")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def on_load_data_clicked(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select .mot file", "", "MOT Files (*.mot);;All Files (*)")
        if not file_path:
            return

        self.df = load_mot_file_to_df(file_path)
        self.le_selected_file.setText(file_path)
        self.comboBoxColumnSelect.clear()
        self.comboBoxColumnSelect.addItems(
            self.df.columns.drop("time", errors="ignore"))

        # Auto-update formula if it's =SMOOTH(...)
        selected_col = self.comboBoxColumnSelect.currentText()
        formula = self.le_expresion_de_excel.text().strip()
        if formula.startswith("=SMOOTH("):
            # Replace column inside formula with selected_col
            formula = f"=SMOOTH({selected_col}, window=10)"
            self.le_expresion_de_excel.setText(formula)

        self.plot_original()

    # def on_load_data_clicked(self):
    #     file_path, _ = QFileDialog.getOpenFileName(
    #         self, "Load .mot file", "", "MOT files (*.mot)")
    #     if not file_path:
    #         return

    #     self.le_selected_file.setText(file_path)

    #     self.df = load_mot_file_to_df(file_path)
    #     self.comboBoxColumnSelect.clear()
    #     for col in self.df.columns:
    #         if col != "time":
    #             self.comboBoxColumnSelect.addItem(col)

    #     self.plot_original()

    def plot_original(self):

        if not hasattr(self, 'canvas'):
            self.figure = Figure()
            self.canvas = FigureCanvas(self.figure)
            layout = QVBoxLayout(self.lbl_main_form)
            layout.addWidget(self.canvas)

        self.figure.clear()
        ax = self.figure.add_subplot(111)

        y_col = self.comboBoxColumnSelect.currentText()
        if y_col and y_col in self.df:
            ax.plot(self.df["time"], self.df[y_col], label="Original")

        ax.legend()
        self.canvas.draw()

    # def on_formula_button_clicked(self):
    #     if self.df is None:
    #         print("⚠️ No data loaded.")
    #         return

    #     formula = self.le_expresion_de_excel.text().strip()
    #     y_col = self.comboBoxColumnSelect.currentText()
    #     if not y_col or y_col not in self.df.columns:
    #         print("⚠️ Invalid Y column.")
    #         return

    #     result = apply_excel_expression(self.df, formula)
    #     if result is None:
    #         return

    #     # self.ax.clear()
    #     ax = self.figure.add_subplot(111)
    #     # self.df.plot(ax=self.ax, x='time', y=y_col, label='Original')
    #     # self.ax.plot(self.df['time'], result,
    #     #              label='Result', linestyle='--')
    #     # self.ax.legend()

    #     ax = self.figure.add_subplot(111)
    #     self.df.plot(ax=ax, x='time', y=y_col, label='Original')
    #     ax.plot(self.df['time'], result, label='Result', linestyle='--')
    #     ax.legend()

    #     self.ax.legend(loc="upper right")
    #     self.ax.set_title("Formula Output")

    #     self.canvas.draw_idle()

    # def apply_excel_formula_to_column(self, mot_file_path, formula_template, output_excel_path):
    #     """
    #     Loads a .mot file, writes it to Excel, and applies a formula to a new column.

    #     Parameters:
    #         mot_file_path (str): Path to the input .mot file.
    #         formula_template (str): Excel formula using Excel cell syntax (e.g., '=A2*2').
    #         output_excel_path (str): Path to save the resulting Excel file.
    #     """

    #     # Step 1: Load .mot file into DataFrame
    #     df = pd.read_csv(mot_file_path, sep="\t",
    #                      comment="#", skip_blank_lines=True)

    #     # Step 2: Save to Excel
    #     temp_excel_path = output_excel_path.replace(".xlsx", "_temp.xlsx")
    #     df.to_excel(temp_excel_path, index=False)

    #     # Step 3: Open with openpyxl to insert formulas
    #     wb = load_workbook(temp_excel_path)
    #     ws = wb.active

    #     # Step 4: Insert formula into new column (next to last column)
    #     new_col_idx = ws.max_column + 1
    #     col_letter = get_column_letter(new_col_idx)
    #     ws.cell(row=1, column=new_col_idx, value="Formula")

    #     for row in range(2, ws.max_row + 1):
    #         # Replace {row} in formula template with actual row number
    #         formula = formula_template.format(row=row)
    #         ws[f"{col_letter}{row}"] = formula

    #     # Step 5: Save final file
    #     wb.save(output_excel_path)
    #     os.remove(temp_excel_path)
