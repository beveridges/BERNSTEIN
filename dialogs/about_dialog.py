from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
import os

# Optional: import your version variables
from utilities.version_info import GITREVHEAD, BUILDNUMBER, VERSIONNUMBER, VERSIONNAME
from utilities.path_utils import base_path


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(
            __file__), "../uis/AboutDialog.ui")
        uic.loadUi(ui_path, self)

        logo_path = base_path('resources/icons', 'img_about.png')
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            scaled = pixmap.scaled(
                200,
                200,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.logoLabel.setPixmap(scaled)
            self.logoLabel.setAlignment(Qt.AlignCenter)
        else:
            print(f"⚠️ Logo not found at: {logo_path}")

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
