# ui_initializer.py

from PyQt5.QtWidgets import QAction
from PyQt5.QtGui import QKeySequence, QIcon
from PyQt5 import uic

# -- CUSTOM ---------------------
from utilities.plot_controller import PlotController
from utilities.path_utils import base_path


class UIInitializer:
    def __init__(self, main_window, plot_controller):
        self.main_window = main_window
        self.plot_controller = plot_controller
        self.main_window.plot_controller = plot_controller
        self.setup_ui()

    def setup_ui(self):
        uic.loadUi(base_path("uis", "mainWindowDialog.ui"), self.main_window)

        mw = self.main_window

        # Menus
        mw.file_menu = mw.menuBar().addMenu("&Archivo")
        mw.tools_menu = mw.menuBar().addMenu("&Herramientas")
        mw.help_menu = mw.menuBar().addMenu("&Ayuda")
        mw.menuBar().setStyleSheet("font-size: 10pt; font-family: 'Helvetica';")

        # File Actions
        mw.load_DOT_csv_action = QAction("&Convertir Movella DOT .csv")
        mw.importDOTmot_action = QAction("&Importar DOT .mot")
        mw.exitAction = QAction("&Salir")
        mw.file_menu.addActions(
            [mw.load_DOT_csv_action, mw.importDOTmot_action])
        mw.file_menu.addSeparator()
        mw.file_menu.addAction(mw.exitAction)

        mw.load_DOT_csv_action.setShortcut(QKeySequence("Ctrl+L"))
        mw.importDOTmot_action.setShortcut(QKeySequence("Ctrl+I"))
        mw.exitAction.setShortcut(QKeySequence("Ctrl+Q"))

        mw.load_DOT_csv_action.triggered.connect(mw.csv_converter)
        mw.exitAction.triggered.connect(mw.close)

        # Tools Menu
        mw.tools_menu.imuPlacer_action = QAction("&IMU Posicionamiento")
        mw.tools_menu.imuIK_action = QAction("&IMU Cinemática inversa")
        mw.tools_menu.scanDOT_action = QAction(QIcon(
            base_path('resources/icons', 'icn_experimental.png')), "&Scan Movella DOT")
        mw.tools_menu.preferences_action = QAction("&Preferencias")

        mw.tools_menu.EXCEL_expression_action = QAction(QIcon(
            base_path('resources/icons', 'icn_experimental.png')), "&EXCEL procesador de expresiones")

        # QIcon(base_path('resources/icons', 'icn_b.png')))

        mw.tools_menu.addActions(
            [mw.tools_menu.imuPlacer_action, mw.tools_menu.imuIK_action, mw.tools_menu.addSeparator(), mw.tools_menu.EXCEL_expression_action, mw.tools_menu.addSeparator(), mw.tools_menu.scanDOT_action, mw.tools_menu.addSeparator(), mw.tools_menu.preferences_action])

        mw.tools_menu.imuPlacer_action.triggered.connect(
            mw.open_imu_positioning_dialog)
        mw.tools_menu.imuIK_action.triggered.connect(mw.show_ik_dialog)
        mw.tools_menu.imuIK_action.triggered.connect(mw.show_scanDOT_dialog)
        mw.tools_menu.EXCEL_expression_action.triggered.connect(
            mw.show_excel_dialog)
        mw.tools_menu.preferences_action.triggered.connect(
            mw.load_preferences)

        # Help Menu
        mw.aboutAction = QAction("&Acerca MOTUS Hombro")
        mw.helpAction = QAction("&MOTUS Hombro Ayudar")

        mw.aboutAction.setShortcut(QKeySequence("Ctrl+A"))
        mw.helpAction.setShortcut(QKeySequence("Ctrl+H"))

        mw.help_menu.addAction(mw.aboutAction)
        mw.help_menu.addSeparator()
        mw.help_menu.addAction(mw.helpAction)

        mw.aboutAction.triggered.connect(mw.show_about_dialog)
        mw.helpAction.triggered.connect(mw.show_help_dialog)

        mw.importDOTmot_action.triggered.connect(
            lambda: mw.plot_controller.load_dot_mot())


def setup(main_window, plot_controller):
    ui = UIInitializer(main_window, plot_controller)
    return ui
