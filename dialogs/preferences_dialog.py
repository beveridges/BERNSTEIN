import os
from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
from PyQt5.QtGui import QIcon
# from PyQt5.QtCore import Qt

# -- CUSTOM ---------------------
from utilities.path_utils import resource_path
from utilities.path_utils import base_path


class PreferencesDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "PreferencesDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(
            QIcon(resource_path('icons', 'icn_preferences.png')))

        self.prefs = parent.prefs  # pass prefs from main window

        suppress_report = self.prefs.get(
            "General", "suppress_warning", fallback="False") == "True"
        suppress_all = self.prefs.get(
            "General", "suppress_all", fallback="False") == "True"

        self.checkBoxSuppressReportDialog.setChecked(suppress_report)
        self.checkBoxSuppressAllDialogs.setChecked(suppress_all)

        freq_value = self.prefs.get(
            "General", "frecuencia_de_imagen", fallback="24")
        if freq_value in ["24", "30", "60"]:
            index = self.cbx_frequencia_de_imagen_pref.findText(freq_value)
            if index >= 0:
                self.cbx_frequencia_de_imagen_pref.setCurrentIndex(index)

        self.btnSaveandClose.clicked.connect(self.accept)

    def accept(self):
        suppress_report = self.checkBoxSuppressReportDialog.isChecked()
        suppress_all = self.checkBoxSuppressAllDialogs.isChecked()

        self.prefs.set("General", "suppress_warning", str(suppress_report))
        self.prefs.set("General", "suppress_all", str(suppress_all))

        selected_freq = self.cbx_frequencia_de_imagen_pref.currentText()
        self.prefs.set("General", "frecuencia_de_imagen_pref", selected_freq)

        self.prefs.save()
        self.close()
