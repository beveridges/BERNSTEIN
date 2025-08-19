
import os
import re
import numpy as np
import pandas as pd

from PyQt5.QtWidgets import QDialog, QFileDialog
from PyQt5.QtGui import QIcon
from PyQt5.uic import loadUi

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5 import uic

from utilities.path_utils import base_path
from utilities.path_utils import resource_path

from utilities.mot_file_utils import load_mot_file_to_df


class ExcelDialog(QDialog):

    from PyQt5 import uic
    from PyQt5.QtWidgets import QDialog, QVBoxLayout
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure

    class ExcelDialog(QDialog):
        def __init__(self, parent=None):
            super().__init__(parent)
            uic.loadUi("resources/ui/ExcelDialog.ui", self)

            # Create the matplotlib canvas
            self.figure = Figure()
            self.canvas = FigureCanvas(self.figure)
            self.ax = self.figure.add_subplot(111)

            # ✅ Insert the canvas inside the wdgt_main layout
            layout = self.wdgt_main.layout()  # <- assumes you applied a layout in Qt Designer
            if layout is not None:
                layout.addWidget(self.canvas)
            else:
                print("❌ wdgt_main has no layout! Please assign one in Qt Designer.")

    # def __init__(self, parent=None):
    #     super().__init__(parent)
    #     ui_path = os.path.join(base_path("uis", "ExcelDialog.ui"))
    #     uic.loadUi(ui_path, self)
    #     self.setWindowIcon(QIcon(resource_path('icons', 'icn_excel.png')))

    #     # self.setWindowIcon(QIcon(resource_path("icons", "excel.png")))
    #     self.figure = Figure()
    #     self.canvas = FigureCanvas(self.figure)
    #     # self.lbl_main_form.layout().addWidget(self.canvas)
    #     # self.wdgt_main.layout().addWidget(self.canvas)

    #     self.df = None
    #     self.ax = None

    #     self.pushButtonLoadData.clicked.connect(self.on_load_data_clicked)
    #     self.btn_expresion_de_excel.clicked.connect(
    #         self.on_formula_button_clicked)
    #     self.comboBoxColumnSelect.currentIndexChanged.connect(
    #         self.plot_original)

    def on_load_data_clicked(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open .mot File", "", "MOT Files (*.mot)")
        if not file_path:
            return

        self.df = load_mot_file_to_df(file_path)
        self.comboBoxColumnSelect.clear()
        for col in self.df.columns:
            if col != "time":
                self.comboBoxColumnSelect.addItem(col)

        self.plot_original()

    def plot_original(self):
        if self.df is None or self.comboBoxColumnSelect.currentIndex() == -1:
            return

        y_col = self.comboBoxColumnSelect.currentText()
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        self.df.plot(ax=self.ax, x='time', y=y_col, label='Original')
        self.ax.set_title("Original Data")
        self.ax.legend()
        self.canvas.draw_idle()

    def on_formula_button_clicked(self):
        if self.df is None:
            return

        y_col = self.comboBoxColumnSelect.currentText()
        formula = self.le_expresion_de_excel.text()
        try:
            result = self.apply_excel_expression(formula, self.df[y_col])
        except Exception as e:
            print(f"❌ Formula error: {e}")
            return

        self.ax.plot(self.df['time'], result,
                     label='Formula Output', linestyle='--')
        self.ax.legend()
        self.canvas.draw_idle()

    def apply_excel_expression(self, formula: str, series: pd.Series) -> pd.Series:
        """
        Translate a limited set of Excel-style formulas to Python.
        Supports formulas like =AVERAGE(column[-3:])
        """
        match = re.match(r"=([A-Z]+)\(([^)]+)\)", formula.strip().upper())
        if not match:
            raise ValueError("Unsupported formula format.")

        func_name, expr = match.groups()
        expr = expr.strip()

        # Extract slice and target column
        col_match = re.match(r"(\w+)\[(.*?)\]", expr)
        if not col_match:
            raise ValueError("Expected format: column[-3:]")

        _, slice_expr = col_match.groups()
        slice_obj = eval(f"slice({slice_expr})")

        window = series[slice_obj]

        if func_name == "AVERAGE":
            return pd.Series([np.mean(window)] * len(series), index=series.index)
        elif func_name == "SUM":
            return pd.Series([np.sum(window)] * len(series), index=series.index)
        elif func_name == "MAX":
            return pd.Series([np.max(window)] * len(series), index=series.index)
        elif func_name == "MIN":
            return pd.Series([np.min(window)] * len(series), index=series.index)
        else:
            raise ValueError(f"Unsupported function: {func_name}")
