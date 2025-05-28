from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
import os

# Optional: import your version variables
from utilities.version_info import GITREVHEAD, BUILDNUMBER, VERSIONNUMBER, VERSIONNAME


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/AboutDialog.ui")
        uic.loadUi(ui_path, self)

        try:
            self.versionNameLabel.setText(f"Nombre de versión: {VERSIONNAME}")
            self.versionNumberLabel.setText(
                f"Número de versión: {VERSIONNUMBER}")
            self.buildNumberLabel.setText(
                f"Número de compilación: {BUILDNUMBER}")
            self.gitNumberLabel.setText(f"Control de versiones: {GITREVHEAD}")
            self.empresaLabel.setText("Beveridge Industries")
        except Exception as e:
            print(f"⚠️ Could not set version info: {e}")
