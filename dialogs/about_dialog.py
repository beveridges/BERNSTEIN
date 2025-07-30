# /dialogs/about_dialog.py
import os
from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt

# -- CUSTOM ---------------------
from utilities.path_utils import resource_path
from utilities.path_utils import base_path
from utilities.version_info import GITREVHEAD, BUILDNUMBER, VERSIONNUMBER, VERSIONNAME


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "AboutDialog.ui"))
        uic.loadUi(ui_path, self)

        self.setWindowIcon(QIcon(resource_path('icons', 'icn_b.png')))
        logo_path = resource_path('icons', 'img_about.png')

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
            self.empresaLabel.setText("Beveridge Industries ⚙️")
        except Exception as e:
            print(f"⚠️ Could not set version info: {e}")
