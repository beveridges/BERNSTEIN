# /dialogs/help_topic_dialog.py
# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 16:47:17 2025

@author: Scott
"""

import os
from PyQt5.QtWidgets import QDialog
from PyQt5 import uic
from PyQt5.QtGui import QPixmap, QIcon, QDesktopServices
from PyQt5.QtCore import Qt, QUrl

# -- CUSTOM ---------------------
from utilities.path_utils import resource_path
from utilities.path_utils import base_path


class HelpTopicDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_path = os.path.join(base_path("uis", "HelpTopicDialog.ui"))
        uic.loadUi(ui_path, self)
        self.setWindowIcon(QIcon(resource_path('icons', 'icn_help.png')))

        logo_path = resource_path('icons', 'motus_hombro_ayudar.png')

        # Generate full path to video
        video_path = base_path("ayuda", "demo_un_clic.mkv")
        video_url = QUrl.fromLocalFile(video_path).toString()

        # Inject HTML into label
        self.lb_topic5_un_clic.setText(f'''
            <a href="{video_url}">
                <span style=" text-decoration: underline; color:#0078d4;">Un clic</span>
            </a>
        ''')
        self.lb_topic5_un_clic.setTextFormat(1)  # Qt.RichText
        self.lb_topic5_un_clic.setOpenExternalLinks(False)
        self.lb_topic5_un_clic.linkActivated.connect(
            lambda url: QDesktopServices.openUrl(QUrl(url)))

        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            scaled = pixmap.scaled(
                700,
                700,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.logoLabel.setPixmap(scaled)
            self.logoLabel.setAlignment(Qt.AlignCenter)
        else:
            print(f"⚠️ Logo not found at: {logo_path}")
