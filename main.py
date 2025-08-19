# -*- coding: utf-8 -*-
# main.py

from __future__ import print_function
import win32com.client

from time import sleep
from threading import Event

import traceback

import platform
import sys

from typing import *
import sys
import os

import cv2


# import win32com.client

# -- PYQT  -----------------------
from PyQt5.QtWidgets import *
from PyQt5.QtWidgets import QFileDialog, QLabel, QSplashScreen


from PyQt5.QtCore import Qt, QThread, QTimer, QElapsedTimer, pyqtSignal, QRunnable, pyqtSlot, QObject, QThreadPool, QSize
# QKeySequence, QIcon  ## QKeySequence encapsulates a key sequence as used by shortcuts.
from PyQt5.QtGui import *
from PyQt5.QtGui import QIcon
from PyQt5 import QtGui, QtCore, QtWidgets
from PyQt5 import uic

from PyQt5.QtGui import QFont, QIcon, QPixmap

import pythoncom
from pygrabber.dshow_graph import FilterGraph


# from time import sleep
from threading import Event
from sys import argv
import math
import logging

# -- GUI -----------------------
# from mainWindowGUITemplate import Ui_MainWindow
from matplotlib.backends.backend_qt5agg import FigureCanvas
import matplotlib.figure as mpl_fig
# import matplotlib.animation as anim
import matplotlib.patches as patches
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg, NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from datetime import datetime
import time

# -- DATA HANDLING --------------
import csv
import pandas as pd

# -- MATH -----------------------
import numpy as np
from math import pi  # for opensim

# -- OPENSIM -----------------------
import opensim as osim

# -- CUSTOM ---------------------
from camera import Camera
from dialogs.csv_convert_dialog import CsvConvertDialog
from dialogs.imu_positioning_dialog import ImuPositioningDialog
from dialogs.ik_dialog import IkDialog
from dialogs.one_click_dialog import InputDialogONECLICK
from dialogs.patient_dialog import PatientDialog
from dialogs.help_topic_dialog import HelpTopicDialog
from dialogs.excel_dialog import ExcelDialog
from dialogs.preferences_dialog import PreferencesDialog
from utilities.preferences import Preferences
import ui_initializer as gui

from utilities.version_info import (
    GITREVHEAD,
    BUILDNUMBER,
    VERSIONNUMBER,
    VERSIONNAME,
    COMPANYNAME,
    FRIENDLYVERSIONNAME
)

from dialogs.about_dialog import AboutDialog
from utilities.path_utils import resource_path
from utilities.path_utils import base_path
from utilities.plot_controller import PlotController


# -- REPORT GENERATION -------
from docx import Document
from docx.shared import Inches
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement


sys.path.append(os.path.join(os.path.dirname(
    __file__), 'dialogs'))  # CHECK THIS


class WorkerSignals(QObject):
    '''
    Defines the signals available from a running worker thread.

    Supported signals are:

    finished
        No data

    error
        `tuple` (exctype, value, traceback.format_exc() )

    result
        `object` data returned from processing, anything

    progress
        `int` indicating % progress

    '''
    finished = pyqtSignal()
    error = pyqtSignal(tuple)
    result = pyqtSignal(object)
    progress = pyqtSignal(int)


class Worker(QRunnable):
    '''
    Worker thread

    Inherits from QRunnable to handler worker thread setup, signals and wrap-up.

    :param callback: The function callback to run on this worker thread. Supplied args and
                     kwargs will be passed through to the runner.
    :type callback: function
    :param args: Arguments to pass to the callback function
    :param kwargs: Keywords to pass to the callback function

    '''

    def __init__(self, fn, *args, **kwargs):
        super(Worker, self).__init__()
        # Store constructor arguments (re-used for processing)
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

        # Add the callback to our kwargs
        # self.kwargs['progress_callback'] = self.signals.progress

    @pyqtSlot()
    def run(self):
        '''
        Initialise the runner function with passed args, kwargs.
        '''

        # Retrieve args/kwargs here; and fire processing using them
        try:
            result = self.fn(*self.args, **self.kwargs)
        except:
            traceback.print_exc()
            exctype, value = sys.exc_info()[:2]
            self.signals.error.emit((exctype, value, traceback.format_exc()))
        else:
            # Return the result of the processing
            self.signals.result.emit(result)
        finally:
            self.signals.finished.emit()


def main():
    QtWidgets.QApplication.setAttribute(
        QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

    app = QtWidgets.QApplication(sys.argv)

    pixmap = QPixmap(base_path('resources/icons', 'bmc_logo_splash.png'))
    splash = QSplashScreen(pixmap)
    splash.show()
    font = QFont("Helvetica", 10)
    splash.setFont(font)

    delay = 0.1

    # === Simulate loading steps ===
    update_splash(splash, "Cargando recursos", 10)
    time.sleep(delay)

    update_splash(splash, "Inicializando componentes", 30)
    time.sleep(delay)

    update_splash(splash, "Conectando base de datos", 60)
    time.sleep(delay)

    update_splash(splash, "Iniciando interfaz", 90)
    time.sleep(delay)

    update_splash(splash, "Detectando cámaras...", 95)
    time.sleep(delay)

    update_splash(splash, "Listo!", 100)
    time.sleep(delay)

    splash.close()
    window = ApplicationWindow(splash=splash)
    window.show()

    sys.exit(app.exec_())


def scan_webcams():
    pythoncom.CoInitialize()
    graph = FilterGraph()
    devices = graph.get_input_devices()
    # print("🔍 Scanning for video devices...\n")
    for idx, name in enumerate(devices):
        status = "Ready" if test_device(idx) else "❌ Not accessible"
    pythoncom.CoUninitialize()
    return devices


def test_device(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if cap is not None and cap.isOpened():
        cap.release()
        return True
    return False


def update_splash(splash, message, percent):
    splash.showMessage(f"{message}... {percent}%",
                       QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.black)
    QtWidgets.qApp.processEvents()  # Allow UI to update


class ApplicationWindow(QtWidgets.QMainWindow):

    try:

        def __init__(self, splash=None):
            super(ApplicationWindow, self).__init__()
            self.splash = splash

            # Load the UI6
            self.ui_initializer = gui.setup(self, None)

            # Now the UI is loaded, widgets like form_btm_graph exist
            self.form_btm_graph = self.findChild(QFrame, "form_btm_graph")
            self.placeholder_image = self.findChild(
                QLabel, "placeholder_image")

            if self.form_btm_graph is None:
                print("❌ form_btm_graph not found!")
            # if self.placeholder_image is None:
            #     print("❌ placeholder_image not found!")

            # Instantiate PlotController once
            self.plot_controller = PlotController(
                parent=self,
                container=self.lbl_background,
                main_window=self)

            # 3. Share plot_controller back into initializer + main_window
            self.ui_initializer.plot_controller = self.plot_controller
            # (optional: if PlotController expects mw reference)
            # self.plot_controller.mw = self
            self.plot_controller.main_window = self  # (if needed)
            self.main_window = self  # (optional, to keep naming consistent)
            self.main_window.plot_controller = self.plot_controller

            # 4. Safe to bind UI controls
            self.plot_controller.bind_ui_controls()

            self.activateWindow()

            print("----------------------------------")
            print('VERSION NUMBER:  ' + VERSIONNUMBER)
            print('BUILD NUMBER:  ' + BUILDNUMBER)
            print('GITREVHEAD:  ' + GITREVHEAD)
            print('VERSION NAME:  ' + VERSIONNAME)
            print('FRIENDLY VERSION NAME:  ' + FRIENDLYVERSIONNAME)
            print("----------------------------------")

            self.threadpool = QThreadPool()
            print('Multithreading with maximum %d threads' %
                  self.threadpool.maxThreadCount())

            logging.basicConfig(
                level=logging.INFO,
                filename="motus.log",
                encoding="utf-8",
                filemode="a",
                format="[{asctime}]:{levelname}:{filename}:[{lineno}]:{message}",
                style="{",
                datefmt="%Y-%m-%d %H:%M:%S",
            )

            logging.info("----------------------------------")
            logging.info('VERSION NUMBER:  ' + VERSIONNUMBER)
            logging.info('BUILD NUMBER:  ' + BUILDNUMBER)
            logging.info('GITREVHEAD:  ' + GITREVHEAD)
            logging.info('VERSION NAME:  ' + VERSIONNAME)
            logging.info('FRIENDLY VERSION NAME:  ' + FRIENDLYVERSIONNAME)
            logging.info("----------------------------------")
            logging.info("Multithreading with maximum %d threads" %
                         self.threadpool.maxThreadCount())

            self.setWindowFlag(Qt.WindowMaximizeButtonHint)
            self.setWindowFlag(Qt.WindowMinimizeButtonHint)
            self.setWindowTitle(FRIENDLYVERSIONNAME)
            self.setWindowIcon(
                QIcon(base_path('resources/icons', 'icn_b.png')))

            self.showMaximized()

            self.prefs = Preferences()
            # self.load_preferences()

            self.file_path = None

            self.btn_one_button.setIcon(
                QIcon(base_path('resources/icons', 'icn_movella_to_joint_angle.png')))
            self.btn_one_button.setIconSize(QSize(256, 95))
            self.btn_pmsystem.setIcon(
                QIcon(base_path('resources/icons', 'icn_patient_db_thin.png')))
            self.btn_pmsystem.setIconSize(QSize(240, 55))

            with QtCore.QSignalBlocker(self.tgl_arriba_rDa):
                self.tgl_arriba_rDa.setChecked(True)
            with QtCore.QSignalBlocker(self.tgl_abajo_rDa):
                self.tgl_abajo_rDa.setChecked(True)

            if not os.path.isdir('./datos/'):
                os.mkdir('./datos/')
                print("./datos/ directory does not exist. Creating it ... ")
            self.fullFilePath = './datos/'

            self._graficando_variables_.setEnabled(False)
            self._graficando_variables_.setStyleSheet(
                "QGroupBox::title{ color: gray }")
            self._graficando_tab_.setEnabled(False)
            self._limites_de_eje_.setEnabled(False)
            self._limites_de_eje_.setStyleSheet(
                "QGroupBox::title{ color: gray }")
            self._limites_de_rango_.setEnabled(False)
            self._limites_de_rango_.setStyleSheet(
                "QGroupBox::title{ color: gray }")

            # self.toggle_graficando_anotaciones(False)

            self.setup_camera_dropdown()
            self.setup_fps_dropdown()

            self.webcam_started = False
            self.labelWebcamFeed.mousePressEvent = self.label_webcam_clicked

            self.pushButtonRecord.clicked.connect(
                self.on_record_button_clicked)
            self.pushButtonStop.clicked.connect(self.on_stop_button_clicked)

            # In your constructor:
            self.elapsed_timer = QElapsedTimer()
            self.update_timer = QTimer(self)
            self.update_timer.setInterval(1000)  # update every second

            # Connect the QTimer to the update method
            self.update_timer.timeout.connect(self.update_elapsed_label)

            # Make sure label starts at 00:00:00
            self.labelElapsedTime.setText("00:00:00")

            self.recordings_dir = base_path("video")
            os.makedirs(self.recordings_dir, exist_ok=True)
            # self.pushButtonStop.setEnabled(False)

            self.is_recording = False
            self.camera_ready = False

            self.camera = None  # ✅ Prevent AttributeError

            # self.btn_desactivar_la_camera.clicked.connect(
            #     self.on_camera_deactivate_clicked)

            self.btn_desactivar_la_camera.clicked.connect(
                self.toggle_camera)

            webcam_deactivated_icon_path = resource_path(
                "icons", "camera_deactivated.png")
            tab_index = self.tabWidgetRight.indexOf(self.tabWebcam)
            self.tabWidgetRight.setTabIcon(
                tab_index, QIcon(webcam_deactivated_icon_path))

            self.btn_one_button.clicked.connect(self.one_button_click)
            self.btn_pmsystem.clicked.connect(self.btn_pmsystem_click)

        def btn_pmsystem_click(self):
            # self.one_click()
            self.dialog = PatientDialog(self, prefs=self.prefs)
            self.dialog.exec_()

        def change_camera_device(self, index):
            device_id = self.comboBoxCameraDevices.itemData(index)
            if device_id is not None:
                print(f"Switching to camera {device_id}")
                self.camera.stop()
                self.camera = Camera(cam_num=device_id)
                self.camera.image_data.connect(self.update_video_frame)
                self.camera.start()
                self.update_camera_toggle_button_text()

        def csv_converter(self):
            self.dialog = CsvConvertDialog(self)
            self.dialog.show()

        def imu_ik(self):
            dialog = InputDialogIK(self)
            dialog.setWindowTitle("IMU Cinemática inversa")
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.resize(400, 330)
            dialog.exec()

        def imu_placer_imu_ik(self):
            dialog = InputDialogALL(self)
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setWindowTitle(
                "Cinemática inversa y de posicionamiento de IMU")
            dialog.resize(500, 430)
            dialog.exec()

        def label_webcam_clicked(self, event):
            if self.camera and self.camera.running:
                print("[INFO] Camera already running.")
                return

            self.camera_ready = True
            self.pushButtonRecord.setEnabled(True)
            self.pushButtonStop.setEnabled(False)
            self.is_recording = False

            # Use default webcam index (e.g., 0) if nothing selected
            default_index = 0
            selected_index = self.comboBoxCameraDevices.currentData()
            if selected_index is None:
                selected_index = default_index
                print(f"Using default camera index: {default_index}")

            # Read frequency preference
            freq = self.prefs.get(
                "General", "frecuencia_de_imagen_pref", fallback="24")
            print(f" Starting webcam with frame rate: {freq} fps")

            # Start webcam
            self.camera = Camera(cam_num=selected_index)
            self.camera.image_data.connect(self.update_video_frame)
            self.camera.start()

            # ✅ Only set if it actually started
            if self.camera.running:
                self.webcam_started = True
                self.update_camera_toggle_button_text()

                webcam_activated_icon_path = resource_path(
                    "icons", "camera.png")
                tab_index = self.tabWidgetRight.indexOf(self.tabWebcam)
                self.tabWidgetRight.setTabIcon(
                    tab_index, QIcon(webcam_activated_icon_path))
            else:
                print("[ERROR] Camera failed to start.")
                self.camera = None

        # def label_webcam_clicked(self, event):
        #     # if hasattr(self, "webcam_started") and self.webcam_started:
        #     #     return

        #     if self.webcam_started:
        #         return
        #     self.webcam_started = True
        #     self.camera_ready = True
        #     self.pushButtonRecord.setEnabled(True)
        #     self.pushButtonStop.setEnabled(False)
        #     self.is_recording = False

        #     # Use default webcam index (e.g., 0) if nothing selected
        #     default_index = 0
        #     # selected_index = self.comboBoxCameraDevices.currentData()
        #     selected_index = self.comboBoxCameraDevices.currentData()
        #     if selected_index is None:
        #         selected_index = default_index
        #         print(f"Using default camera index: {default_index}")

        #     # Read frequency preference (if needed later for capture config)
        #     freq = self.prefs.get(
        #         "General", "frecuencia_de_imagen_pref", fallback="24")
        #     print(f" Starting webcam with frame rate: {freq} fps")

        #     # Start webcam with selected index
        #     self.camera = Camera(cam_num=selected_index)
        #     self.camera.image_data.connect(self.update_video_frame)
        #     self.camera.start()
        #     self.update_camera_toggle_button_text()

        #     webcam_activated_icon_path = resource_path(
        #         "icons", "camera.png")
        #     tab_index = self.tabWidgetRight.indexOf(self.tabWebcam)
        #     self.tabWidgetRight.setTabIcon(
        #         tab_index, QIcon(webcam_activated_icon_path))

            # Set the FPS if your Camera class supports it
            # self.camera.set_fps(int(freq))  # only if supported

        def load_preferences(self):
            dialog = PreferencesDialog(self)
            dialog.setWindowTitle(
                "Preferencias")
            dialog.exec_()

        def on_camera_deactivate_clicked(self):
            if not hasattr(self, "camera") or not self.webcam_started:
                print("⚠️ Camera not started. Nothing to deactivate.")
                return

            if self.is_recording:
                print("⚠️ Cannot deactivate camera while recording is in progress.")
                QtWidgets.QMessageBox.warning(self, "Cámara activa",
                                              "Detén la grabación antes de desactivar la cámara.")
                return

            print("[INFO] Deactivating camera...")
            self.camera.stop()
            self.webcam_started = False
            self.camera_ready = False
            self.labelWebcamFeed.clear()
            self.labelWebcamFeed.setText("Cámara desactivada.")
            self.pushButtonRecord.setEnabled(False)
            self.pushButtonStop.setEnabled(False)

            print("[INFO] Camera deactivated.")

            webcam_deactivated_icon_path = resource_path(
                "icons", "camera_deactivated.png")
            tab_index = self.tabWidgetRight.indexOf(self.tabWebcam)
            self.tabWidgetRight.setTabIcon(
                tab_index, QIcon(webcam_deactivated_icon_path))

        def on_devices_enumerated(self, device_list):
            self.comboBoxCameraDevices.clear()
            for index, name in enumerate(device_list):
                self.comboBoxCameraDevices.addItem(
                    name, index)  # Set the index as itemData

            if device_list:
                self.labelWebcamFeed.setEnabled(True)
                self.labelWebcamFeed.setText(
                    "Haz clic aquí para iniciar la cámara")
            else:
                self.labelWebcamFeed.setText("No se detectaron cámaras")

        def one_button_click(self):
            dialog = InputDialogONECLICK(self)
            dialog.exec_()

        def on_record_button_clicked(self):
            if not self.camera_ready or not hasattr(self, "camera"):
                self.labelWebcamFeed.setText(
                    "❌ La cámara no está lista. Haz clic en la cámara para iniciarla.")
                return

            if self.is_recording:
                print("⚠️ Already recording. Ignoring repeated click.")
                return

            # Don't rely on isChecked() to trigger logic
            self.elapsed_timer.start()
            self.update_timer.start()
            self.labelElapsedTime.setText("00:00:00")

            filename = datetime.now().strftime("recording_%Y-%m-%d_%H-%M-%S.avi")
            self.full_path = os.path.join(self.recordings_dir, filename)
            print(f"🎥 Recording started: {self.full_path}")

            self.camera.start_recording(self.full_path)

            self.is_recording = True  # ✅ Moved after actual start
            self.pushButtonRecord.setEnabled(False)
            self.pushButtonStop.setEnabled(True)

            self.pushButtonRecord.setIcon(
                QIcon(base_path('resources/icons', 'icn_dot_circle_red-01.png')))

            # self.labelWebcamFeed.setPixmap(
            #     QPixmap(base_path('resources/icons',
            #             'icn_dot_circle_red-01.png'))
            # )

        def on_stop_button_clicked(self):
            if not self.is_recording or not hasattr(self, "camera") or not self.webcam_started:
                print("⚠️ Stop called without an active recording.")
                return

            self.camera.stop_recording()
            self.update_timer.stop()
            self.labelElapsedTime.setText("00:00:00")

            self.pushButtonRecord.setEnabled(True)
            self.pushButtonRecord.setChecked(False)
            self.pushButtonRecord.setIcon(QIcon(base_path(
                'resources/icons', 'icn_dot_circle.png')))  #

            self.pushButtonStop.setEnabled(False)
            self.labelWebcamFeed.setPixmap(QPixmap())  # or a default image

            self.is_recording = False

            msg = QtWidgets.QMessageBox(self)
            msg.setWindowTitle("Vídeo guardado")
            msg.setIcon(QtWidgets.QMessageBox.Information)
            msg.setTextFormat(QtCore.Qt.RichText)
            msg.setText(f"""
                <p><b>🎬 Vídeo guardado exitosamente en:</b></p>
                <p><code>{self.full_path}</code></p>
            """)
            msg.exec_()

        def on_tab_changed(self, index):
            pass
            # tab_text = self.tabWidget.tabText(index)

            if index == 0:
                pass
                # self.groupBoxLeft.setVisible(True)
                # self.groupBoxSettings.setVisible(False)

            elif index == 1:

                self.groupBoxLeft.setVisible(True)
                # self.groupBoxWebcam.setVisible(False)
                # self.groupBoxSettings.setVisible(True)

            elif index == 2:
                self.groupBoxLeft.setVisible(False)
                # self.groupBoxSettings.setVisible(True)

        def open_imu_positioning_dialog(self):
            self.dialog = ImuPositioningDialog(self)
            self.dialog.show()

        def save_csv(self, savepath):
            try:
                # savepath = QFileDialog.getSaveFileName(self, "Guardar csv","","*.csv")[0]
                self.imported_MOT.to_csv(savepath, sep=',')
            except:
                pass

        def setup_camera_dropdown(self):
            worker = Worker(scan_webcams)
            worker.signals.result.connect(self.on_devices_enumerated)
            self.threadpool.start(worker)

        def setup_fps_dropdown(self):
            freq = self.prefs.get(
                "General", "frecuencia_de_imagen_pref", fallback="24")
            index = self.cbx_frequencia_de_imagen.findText(freq)
            print(index)
            if index >= 0:
                self.cbx_frequencia_de_imagen.setCurrentIndex(index)

        def show_ik_dialog(self):
            self.dialog = IkDialog(self)
            self.dialog.show()  # or dialog.show() for non-blocking

        def show_scanDOT_dialog(self):
            self.dialog = scanDOTDialog(self)
            self.dialog.show()  # or dialog.show() for non-blocking

        def show_about_dialog(self):
            dialog = AboutDialog(self)
            dialog.exec_()

        def show_help_dialog(self):
            dialog = HelpTopicDialog(self)
            dialog.setWindowTitle(
                "Ayuda")
            dialog.exec_()

        def show_excel_dialog(self):
            dialog = ExcelDialog(self)
            dialog.setWindowTitle(
                "EXCEL procesador de expresiones [experimental]")
            dialog.exec_()

        def toggle_camera(self):
            if hasattr(self, 'camera') and self.camera and self.camera.running:
                print("[INFO] Deactivating camera...")
                self.camera.stop()
                self.camera = None
                self.webcam_started = False
                self.update_camera_toggle_button_text()

                webcam_deactivated_icon_path = resource_path(
                    "icons", "camera_deactivated.png")
                tab_index = self.tabWidgetRight.indexOf(self.tabWebcam)
                self.tabWidgetRight.setTabIcon(
                    tab_index, QIcon(webcam_deactivated_icon_path))
                print("[INFO] Camera deactivated.")
            else:
                print("[INFO] Attempting to activate camera...")
                self.label_webcam_clicked(None)

        def update_camera_toggle_button_text(self):
            if self.camera and self.camera.running:
                self.btn_desactivar_la_camera.setText("Desactivar cámara")
            else:
                self.btn_desactivar_la_camera.setText("Activar cámara")

        def update_webcam_frame(self, pixmap):
            self.labelWebcamFeed.setPixmap(pixmap)

        def update_elapsed_label(self):
            ms = self.elapsed_timer.elapsed()
            total_seconds = ms // 1000
            h = total_seconds // 3600
            m = (total_seconds % 3600) // 60
            s = total_seconds % 60
            self.labelElapsedTime.setText(f"{h:02}:{m:02}:{s:02}")

    # Add more if you have more tabs

        # def plot_mot(self):
        #     if self.imported_MOT is None:
        #         print("⚠️ No MOT file loaded.")
        #         return

        #     y_col = self.cbx_imported_mot_y.currentText()
        #     if not y_col or y_col not in self.imported_MOT.columns:
        #         print(f"❌ Invalid or missing Y column: '{y_col}'")
        #         return

        #     y_data = self.imported_MOT[y_col].dropna()
        #     if y_data.empty:
        #         print(f"❌ Column '{y_col}' has no valid data.")
        #         return

        #     df = pd.DataFrame({
        #         'time': self.imported_MOT['time'],
        #         y_col: y_data
        #     })

        #     if hasattr(self, 'placeholder_image'):
        #         self.placeholder_image.hide()

        #     self.form_btm_graph.setStyleSheet("background-color: white;")

        #     # ✅ Call simarm_flex_rplified PlotController method
        #     limits = self.plot_controller.plot_mot(df, y_col)

        #     # Store limits for later overlay use
        #     self.minnX = limits['minnX']
        #     self.maxxX = limits['maxxX']
        #     self.minnY = limits['minnY']
        #     self.maxxY = limits['maxxY']

        #     # ✅ Sync spinboxes
        #     with QtCore.QSignalBlocker(self.dsb_y_axis_max):
        #         self.dsb_y_axis_max.setValue(limits['maxxY'])
        #     self.RdAa_max.setValue(limits['maxxY'])

        #     with QtCore.QSignalBlocker(self.dsb_y_axis_min):
        #         self.dsb_y_axis_min.setValue(limits['minnY'])

        #     self.dsb_x_axis_max.setValue(limits['maxxX'])
        #     self.dsb_x_axis_min.setValue(limits['minnX'])
        #     self.RdAaB_min.setValue(limits['minnY'])

        #     self.range_offset = round((limits['maxxY'] - limits['minnY']) / 5)

        #     # Pre-fill overlay values for upper/lower ranges
        #     self.led_titulo_text.setText(y_col)
        #     self.led_legend_text.setText(y_col)

        #     self.inital_upper_boundary = limits['maxxY'] - self.range_offset
        #     self.initial_rect2_bottom_limit = limits['maxxY'] - \
        #         2 * self.range_offset
        #     self.initial_rect3_top_limit = limits['minnY'] + \
        #         2 * self.range_offset
        #     self.initial_rect4_lower_boundary = limits['minnY'] + \
        #         self.range_offset

        #     self.RdAa_limite.setValue(self.inital_upper_boundary)
        #     self.RdAa_min.setValue(self.initial_rect2_bottom_limit)
        #     self.RdAaB_max.setValue(self.initial_rect3_top_limit)
        #     self.RdAaB_limite.setValue(self.initial_rect4_lower_boundary)

        #     # Cache for overlay toggling logic
        #     self.arriba_range_max = self.RdAa_max.value()
        #     self.arriba_range_limit = self.RdAa_limite.value()
        #     self.arriba_range_min = self.RdAa_min.value()
        #     self.abajo_range_max = self.RdAaB_max.value()
        #     self.abajo_range_limit = self.RdAaB_limite.value()
        #     self.abajo_range_min = self.RdAaB_min.value()

        #     self.plot_controller.update_overlay_from_ui(
        #         "arriba",
        #         y_upper=self.RdAa_max.value(),
        #         y_middle=self.RdAa_limite.value(),
        #         y_lower=self.RdAa_min.value()
        #     )

        #     self.plot_controller.y_min = self.RdAaB_min.value()
        #     self.plot_controller.y_max = self.RdAa_max.value()
        #     self.plot_controller.ax.set_ylim(
        #         self.plot_controller.y_min, self.plot_controller.y_max)

        #     self.plot_controller.canvas.draw_idle()

        # def load_dot_mot(self):
        #     pass
        #     # TODO: implement your logic here

        # def load_dot_mot(self):

        #     try:
        #         selected_paths = QFileDialog.getOpenFileNames(
        #             self,
        #             "Abrir",
        #             r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/renamed_dual_mot_files",
        #             "*.mot"
        #         )[0]
        #     except Exception as e:
        #         print(f"⚠️ File dialog failed: {e}")
        #         selected_paths = QFileDialog.getOpenFileNames(
        #             self,
        #             "Abrir",
        #             "./datos/ejemplos/modelos/ejemplo_de_salida/",
        #             "*.mot"
        #         )[0]

        #     if not selected_paths:
        #         logging.warning("No .mot file was selected.")
        #         return

        #     path = selected_paths[0]  # ✅ DEFINE path here

        #     # self.initialize_graph_sizes()
        #     # self.initialize_plotting_widgets()
        #     self.plot_controller.load_and_prepare_mot_file(
        #         path)  # ✅ Now this works

    # def load_dot_mot(self):
    #         self.plot_controller.load_and_prepare_mot_file(path)
    #         from PyQt5.QtWidgets import QFileDialog, QMessageBox
    #         import logging
    #         import pandas as pd

    #         # Select MOT file
    #         try:
    #             selected_paths = QFileDialog.getOpenFileNames(
    #                 self,
    #                 "Abrir",
    #                 r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/renamed_dual_mot_files",
    #                 "*.mot"
    #             )[0]
    #         except Exception as e:
    #             print(f"⚠️ File dialog failed: {e}")
    #             selected_paths = QFileDialog.getOpenFileNames(
    #                 self,
    #                 "Abrir",
    #                 "./datos/ejemplos/modelos/ejemplo_de_salida/",
    #                 "*.mot"
    #             )[0]

    #         if not selected_paths:
    #             print("⚠️ No file selected.")
    #             logging.warning("No .mot file was selected.")
    #             return

    #         path = selected_paths[0]

    #         # Read .mot file (skip 6-line OpenSim header)
    #         try:
    #             self.imported_MOT = pd.read_csv(path, skiprows=6, sep='\t')
    #         except Exception as e:
    #             QMessageBox.critical(
    #                 self, "Error", f"No se pudo leer el archivo:\n{e}")
    #             return

    #         # Initialize graph and widgets
    #         self.initialize_graph_sizes()
    #         self.initialize_plotting_widgets()

    #         # Filter for valid, non-empty columns
    #         columns = [
    #             col for col in self.imported_MOT.columns
    #             if col != "time" and self.imported_MOT[col].notna().sum() > 0
    #         ]

    #         if not columns:
    #             QMessageBox.warning(
    #                 self, "Archivo inválido", "El archivo MOT no contiene datos válidos para graficar.")
    #             return

    #         # Populate Y-axis combo box
    #         self.cbx_imported_mot_y.blockSignals(True)
    #         self.cbx_imported_mot_y.clear()
    #         self.cbx_imported_mot_y.addItems(sorted(columns))
    #         self.cbx_imported_mot_y.setCurrentIndex(0)
    #         self.cbx_imported_mot_y.blockSignals(False)

    #         # Plot the first available column
    #         # self.plot_mot()
    #         self.plot_controller.plot_mot(df, y_col)

        # def load_dot_mot(self):
        #     try:
        #         path = QFileDialog.getOpenFileNames(
        #             self, "Abrir", r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/renamed_dual_mot_files", "*.mot")[0]
        #     except:
        #         path = QFileDialog.getOpenFileNames(
        #             self, "Abrir", "./datos/ejemplos/modelos/ejemplo_de_salida/", "*.mot")[0]

        #     if not path:
        #         print("\tWARNING: object has no attribute 'path'")
        #         logging.warning("object has no attribute 'path'")
        #         return

        #     # Read .mot file
        #     self.imported_MOT = pd.read_csv(path, skiprows=6, sep='\t')

        #     # Initialize graph and UI widgets
        #     self.initialize_graph_sizes()
        #     self.initialize_plotting_widgets()

        #     # Filter out columns with only NaN
        #     columns = [
        #         col for col in self.imported_MOT.columns
        #         if col != "time" and self.imported_MOT[col].notna().sum() > 0
        #     ]

        #     if not columns:
        #         QMessageBox.warning(
        #             self, "Archivo inválido", "El archivo MOT no contiene datos válidos para graficar.")
        #         return

        #     self.ui.cbx_imported_mot_y.blockSignals(True)
        #     self.ui.cbx_imported_mot_y.clear()
        #     self.ui.cbx_imported_mot_y.addItems(sorted(columns))
        #     self.ui.cbx_imported_mot_y.setCurrentIndex(0)
        #     self.ui.cbx_imported_mot_y.blockSignals(False)

        #     # Trigger first plot
        #     self.plot_mot()

        # def load_dot_mot(self):

        #     try:
        #         # This import .mot file in for plotting
        #         path = QFileDialog.getOpenFileNames(
        #             self, "Abrir", r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/renamed_dual_mot_files", "*.mot")[0]
        #     except:
        #         path = QFileDialog.getOpenFileNames(
        #             self, "Abrir", "./datos/ejemplos/modelos/ejemplo_de_salida/", "*.mot")[0]
        #     # path = QFileDialog.getOpenFileNames(self, "Open", "./data/testdirs", "*.mot" )[0]
        #     if not path:
        #         print("\tWARNING: object has no attribute 'path'")
        #         logging.warning("object has no attribute 'path'")
        #         return

        #     # Read mot file
        #     self.imported_MOT = pd.read_csv(path[0], skiprows=6, sep='\t')

        #     # Initialize the plot size variables
        #     self.initialize_graph_sizes()

        #     # Initialize plotting widgets6
        #     self.initialize_plotting_widgets()

        #     columns = [
        #         col for col in self.imported_MOT.columns if col != "time"]
        #     self.ui.cbx_imported_mot_y.blockSignals(True)
        #     self.ui.cbx_imported_mot_y.clear()
        #     self.ui.cbx_imported_mot_y.addItems(sorted(columns))
        #     self.ui.cbx_imported_mot_y.setCurrentIndex(0)
        #     self.ui.cbx_imported_mot_y.blockSignals(False)

        #     # This is called the first time the combo box is loaded
        #     self.plot_mot()

        # def plot_spinbox_changed(self):
        #     # This is called the first time the combo box is loaded
        #     self.plot_controller.plot_mot()

        # def plot_mot(self):
        #     if self.imported_MOT is None:
        #         print("⚠️ No MOT file loaded.")
        #         return

        #     y_col = self.cbx_imported_mot_y.currentText()
        #     if not y_col or y_col not in self.imported_MOT.columns:
        #         print(f"❌ Invalid or missing Y column: '{y_col}'")
        #         return

        #     y_data = self.imported_MOT[y_col].dropna()
        #     if y_data.empty:
        #         print(f"❌ Column '{y_col}' has no valid data.")
        #         return

        #     df = pd.DataFrame({
        #         'time': self.imported_MOT['time'],
        #         y_col: y_data
        #     })

        #     # Hide placeholder image and show the plot canvas
        #     if self.placeholder_image:
        #         self.placeholder_image.hide()

        #     self.canvas.show()
        #     self.canvas.axes.clear()

        #     # Plot on the embedded canvas using PlotController
        #     # limits = self.plot_controller.plot_mot(
        #     #     df, y_col, ax=self.canvas.axes)

        #     limits = self.plot_controller.plot_mot(
        #         df, y_col,
        #         ax=self.canvas.axes,
        #         canvas=self.canvas,
        #         toolbar=self.toolbar,
        #         parent=self
        #     )

        #     self.canvas.draw()

        #     # Store limits
        #     self.minnX = limits['minnX']
        #     self.maxxX = limits['maxxX']
        #     self.minnY = limits['minnY']
        #     self.maxxY = limits['maxxY']

        #     self.form_btm_graph.setStyleSheet("background-color: white;")

        #     # Update UI controls based on new plot limits
        #     with QtCore.QSignalBlocker(self.dsb_y_axis_max):
        #         self.dsb_y_axis_max.setValue(limits['maxxY'])
        #     self.RdAa_max.setValue(limits['maxxY'])

        #     with QtCore.QSignalBlocker(self.dsb_y_axis_min):
        #         self.dsb_y_axis_min.setValue(limits['minnY'])
        #     self.RdAaB_min.setValue(limits['minnY'])

        #     self.dsb_x_axis_max.setValue(limits['maxxX'])
        #     self.dsb_x_axis_min.setValue(limits['minnX'])

        #     self.range_offset = round((limits['maxxY'] - limits['minnY']) / 5)

        #     # Optional overlays (range boxes)
        #     if self.tgl_arriba_rDa.isChecked():
        #         self.plot_controller.add_upper_range_overlay(
        #             limits['minnX'], limits['maxxX'], limits['maxxY'], self.range_offset)

        #     if self.tgl_abajo_rDa.isChecked():
        #         self.plot_controller.add_lower_range_overlay(
        #             limits['minnX'], limits['maxxX'], limits['minnY'], self.range_offset)

        #     # Update labels and range boundaries
        #     self.led_titulo_text.setText(y_col)
        #     self.led_legend_text.setText(y_col)

        #     self.inital_upper_boundary = limits['maxxY'] - self.range_offset
        #     self.initial_rect2_bottom_limit = limits['maxxY'] - \
        #         2 * self.range_offset
        #     self.initial_rect3_top_limit = limits['minnY'] + \
        #         2 * self.range_offset
        #     self.initial_rect4_lower_boundary = limits['minnY'] + \
        #         self.range_offset

        #     self.RdAa_limite.setValue(self.inital_upper_boundary)
        #     self.RdAa_min.setValue(self.initial_rect2_bottom_limit)
        #     self.RdAaB_max.setValue(self.initial_rect3_top_limit)
        #     self.RdAaB_limite.setValue(self.initial_rect4_lower_boundary)

        #     self.arriba_range_max = self.RdAa_max.value()
        #     self.arriba_range_limit = self.RdAa_limite.value()
        #     self.arriba_range_min = self.RdAa_min.value()

        #     self.abajo_range_max = self.RdAaB_max.value()
        #     self.abajo_range_limit = self.RdAaB_limite.value()
        #     self.abajo_range_min = self.RdAaB_min.value()

        #     # Reset axis visuals
        #     self.main_reset_y_axis()

        # def plot_mot(self):
        #     if self.imported_MOT is None:
        #         print("⚠️ No MOT file loaded.")
        #         return

        #     y_col = self.cbx_imported_mot_y.currentText()
        #     if not y_col or y_col not in self.imported_MOT.columns:
        #         print(f"❌ Invalid or missing Y column: '{y_col}'")
        #         return

        #     y_data = self.imported_MOT[y_col].dropna()
        #     if y_data.empty:
        #         print(f"❌ Column '{y_col}' has no valid data.")
        #         return

        #     df = pd.DataFrame({
        #         'time': self.imported_MOT['time'],
        #         y_col: y_data
        #     })

        #     axis_ranges = self.plot_controller.plot_mot(df, y_col)
        #     self.minnX = axis_ranges['minnX']
        #     self.maxxX = axis_ranges['maxxX']
        #     self.minnY = axis_ranges['minnY']
        #     self.maxxY = axis_ranges['maxxY']

        #     self.form_btm_graph.setStyleSheet("background-color: white;")

        #     # 📊 Delegate all plotting to PlotController
        #     limits = self.plot_controller.plot_mot(df, y_col)

        #     # 🟧 Now set UI spinbox values using limits
        #     with QtCore.QSignalBlocker(self.dsb_y_axis_max):
        #         self.dsb_y_axis_max.setValue(limits['maxxY'])
        #     self.RdAa_max.setValue(limits['maxxY'])
        #     with QtCore.QSignalBlocker(self.dsb_y_axis_min):
        #         self.dsb_y_axis_min.setValue(limits['minnY'])
        #     self.dsb_x_axis_max.setValue(limits['maxxX'])
        #     self.dsb_x_axis_min.setValue(limits['minnX'])
        #     self.RdAaB_min.setValue(limits['minnY'])

        #     self.range_offset = round((limits['maxxY'] - limits['minnY']) / 5)

        #     # ✅ Now that plot is visible, we can add overlays
        #     if self.tgl_arriba_rDa.isChecked():
        #         self.plot_controller.add_upper_range_overlay(
        #             limits['minnX'], limits['maxxX'], limits['maxxY'], self.range_offset)

        #     if self.tgl_abajo_rDa.isChecked():
        #         self.plot_controller.add_lower_range_overlay(
        #             limits['minnX'], limits['maxxX'], limits['minnY'], self.range_offset)

        #     self.led_titulo_text.setText(y_col)
        #     self.led_legend_text.setText(y_col)

        #     self.inital_upper_boundary = limits['maxxY'] - self.range_offset
        #     self.initial_rect2_bottom_limit = limits['maxxY'] - \
        #         2 * self.range_offset
        #     self.initial_rect3_top_limit = limits['minnY'] + \
        #         2 * self.range_offset
        #     self.initial_rect4_lower_boundary = limits['minnY'] + \
        #         self.range_offset

        #     self.RdAa_limite.setValue(self.inital_upper_boundary)
        #     self.RdAa_min.setValue(self.initial_rect2_bottom_limit)
        #     self.RdAaB_max.setValue(self.initial_rect3_top_limit)
        #     self.RdAaB_limite.setValue(self.initial_rect4_lower_boundary)

        #     self.arriba_range_max = self.RdAa_max.value()
        #     self.arriba_range_limit = self.RdAa_limite.value()
        #     self.arriba_range_min = self.RdAa_min.value()

        #     self.abajo_range_max = self.RdAaB_max.value()
        #     self.abajo_range_limit = self.RdAaB_limite.value()
        #     self.abajo_range_min = self.RdAaB_min.value()

        #     self.main_reset_y_axis()


# def plot_mot(self):
        #     if self.imported_MOT is None:
        #         print("⚠️ No MOT file loaded.")
        #         return

        #     x_plot_offset = 3
        #     self.form_btm_graph.setStyleSheet("background-color: white;")
        #     # self.ui.btn_reset_x_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
        #     # self.ui.btn_reset_y_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
        #     # self.ui.btn_reset_arriba.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
        #     # self.ui.btn_reset_abajo.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)

        #     self.toolbar.setVisible(True)
        #     self.myFigTop.setVisible(True)

        #     # Get selected Y-axis column from the combobox
        #     y_col = self.cbx_imported_mot_y.currentText()
        #     if not y_col or y_col not in self.imported_MOT.columns:
        #         print(f"❌ Invalid or missing Y column: '{y_col}'")
        #         return

        #     y_data = self.imported_MOT[y_col].dropna()
        #     if y_data.empty:
        #         print(f"❌ Column '{y_col}' has no valid data.")
        #         return

        #     df = pd.DataFrame({
        #         'time': self.imported_MOT['time'],
        #         y_col: y_data
        #     })

        #     self.maxxY = round(y_data.max() + x_plot_offset)
        #     self.minnY = round(y_data.min() - x_plot_offset)
        #     self.maxxX = df['time'].max() + x_plot_offset
        #     self.minnX = df['time'].min() - x_plot_offset

        #     self.myFigTop.axes.set_ylim(self.minnY, self.maxxY)
        #     self.myFigTop.axes.set_xlim(self.minnX, self.maxxX)

        #     with QtCore.QSignalBlocker(self.dsb_x_pos_arrow_top):
        #         self.dsb_x_pos_arrow_top.setValue(0.8)
        #     with QtCore.QSignalBlocker(self.dsb_y_pos_arrow_top):
        #         self.dsb_y_pos_arrow_top.setValue(0.75)
        #     with QtCore.QSignalBlocker(self.dsb_length_arrow_top):
        #         self.dsb_length_arrow_top.setValue(0.5)
        #     self.led_flecha_arriba.setText('Marcador de posición')
        #     self.cbx_show_flecha.setCheckState(False)

        #     with QtCore.QSignalBlocker(self.dsb_x_pos_arrow_bottom):
        #         self.dsb_x_pos_arrow_bottom.setValue(0.8)
        #     with QtCore.QSignalBlocker(self.dsb_y_pos_arrow_bottom):
        #         self.dsb_y_pos_arrow_bottom.setValue(0.25)
        #     with QtCore.QSignalBlocker(self.dsb_length_arrow_bottom):
        #         self.dsb_length_arrow_bottom.setValue(0.5)
        #     self.led_flecha_abajo.setText('Marcador de posición')
        #     self.cbx_show_flecha.setCheckState(False)

        #     with QtCore.QSignalBlocker(self.dsb_y_axis_max):
        #         self.dsb_y_axis_max.setValue(self.maxxY)
        #     self.RdAa_max.setValue(self.maxxY)
        #     with QtCore.QSignalBlocker(self.dsb_y_axis_min):
        #         self.dsb_y_axis_min.setValue(self.minnY)
        #     self.dsb_x_axis_max.setValue(self.maxxX)
        #     self.dsb_x_axis_min.setValue(self.minnX)
        #     self.RdAaB_min.setValue(self.minnY)

        #     self.myFigTop.axes.cla()
        #     self.de_plot = df.plot(ax=self.myFigTop.axes, x='time',
        #                            y=y_col, linewidth=self.spb_thickness_of_line.value())

        #     self.led_legend_text.setText(y_col)
        #     self.myFigTop.axes.legend(
        #         [y_col], fontsize=self.spb_legend_text_size.value(), loc='upper right')
        #     self.myFigTop.axes.grid(True)

        #     self.myFigTop.axes.set_xlabel(
        #         'Tiempo (s)', fontsize=self.spb_label_size.value())
        #     self.myFigTop.axes.set_ylabel(
        #         'Grados (°)', fontsize=self.spb_label_size.value())
        #     self.myFigTop.axes.tick_params(
        #         axis='both', labelsize=self.spb_tick_size.value())

        #     self.range_offset = round((self.maxxY - self.minnY) / 5)

        #     from matplotlib import patches
        #     self.rect = patches.Rectangle((self.minnX, self.maxxY), self.maxxX+10, -self.range_offset,
        #                                   linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
        #     self.rect2 = patches.Rectangle((self.minnX, self.maxxY - self.range_offset), self.maxxX+10, -self.range_offset,
        #                                    linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
        #     self.rect3 = patches.Rectangle((self.minnX, self.minnY + self.range_offset), self.maxxX+10, self.range_offset,
        #                                    linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
        #     self.rect4 = patches.Rectangle((self.minnX, self.minnY), self.maxxX+10, self.range_offset,
        #                                    linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)

        #     if self.tgl_arriba_rDa.isChecked():
        #         self.myFigTop.axes.add_patch(self.rect)
        #         self.boundary_line = self.myFigTop.axes.axhline(
        #             y=self.maxxY - self.range_offset, color='r', linestyle='-')
        #         self.myFigTop.axes.add_patch(self.rect2)

        #     if self.tgl_abajo_rDa.isChecked():
        #         self.myFigTop.axes.add_patch(self.rect3)
        #         self.boundary_line_lower = self.myFigTop.axes.axhline(
        #             y=self.minnY + self.range_offset, color='r', linestyle='-')
        #         self.myFigTop.axes.add_patch(self.rect4)

        #     self.show()

        #     self.inital_upper_boundary = self.maxxY - self.range_offset
        #     self.RdAa_limite.setValue(self.inital_upper_boundary)
        #     self.initial_rect2_bottom_limit = self.maxxY - 2 * self.range_offset
        #     self.RdAa_min.setValue(self.initial_rect2_bottom_limit)
        #     self.initial_rect3_top_limit = self.minnY + 2 * self.range_offset
        #     self.RdAaB_max.setValue(self.initial_rect3_top_limit)
        #     self.initial_rect4_lower_boundary = self.minnY + 1 * self.range_offset
        #     self.RdAaB_limite.setValue(self.initial_rect4_lower_boundary)

        #     self.led_titulo_text.setText(y_col)
        #     self.myFigTop.axes.set_title(
        #         y_col, fontsize=self.spb_titulo_text_size.value())

        #     self.arriba_range_max = self.RdAa_max.value()
        #     self.arriba_range_limit = self.RdAa_limite.value()
        #     self.arriba_range_min = self.RdAa_min.value()

        #     self.abajo_range_max = self.RdAaB_max.value()
        #     self.abajo_range_limit = self.RdAaB_limite.value()
        #     self.abajo_range_min = self.RdAaB_min.value()

        #     self.main_reset_y_axis()
        #     self.myFigTop.draw()

        # def initialize_graph_sizes(self):

        #     self.spb_thickness_of_line.setMaximum(6)
        #     self.spb_thickness_of_line.setMinimum(2)
        #     self.spb_thickness_of_line.setValue(2)
        #     # Set default number in item list
        #     self.cbx_imported_mot_y.setCurrentIndex(0)

        # def initialize_plotting_widgets(self):

        #     # ENABLE ALL WIDGETS ON MOT IMPORT
        #     self._graficando_variables_.setEnabled(True)
        #     self._graficando_variables_.setStyleSheet(
        #         "QGroupBox::title{ color: black}")
        #     self._graficando_tab_.setEnabled(True)
        #     self._limites_de_eje_.setEnabled(True)
        #     self._limites_de_eje_.setStyleSheet(
        #         "QGroupBox::title{ color: black}")
        #     self._limites_de_rango_.setEnabled(True)
        #     self._limites_de_rango_.setStyleSheet(
        #         "QGroupBox::title{ color: black}")

            # self.ui.btn_reset_x_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            # self.ui.btn_reset_y_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            # self.ui.btn_reset_arriba.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            # self.ui.btn_reset_abajo.setStyleSheet(
            #     GLOBAL_RESET_BUTTON_STYLE_DISABLED)


        def update_medio_top_state(self):
            if self.cbx_MEDIO.isChecked():
                # print('checked')
                pass
            else:
                pass
                # print('not checked')

        @QtCore.pyqtSlot(QtGui.QPixmap)
        def update_video_frame(self, pixmap):
            self.labelWebcamFeed.setPixmap(pixmap.scaled(
                self.labelWebcamFeed.size(),
                QtCore.Qt.KeepAspectRatio,
                QtCore.Qt.SmoothTransformation
            ))

        # def closeEvent(self, event):
        #     if hasattr(self, 'camera'):
        #         self.camera.stop()
        #     super().closeEvent(event)

# %% PROGRAM CLOSE

        def closeEvent(self, event):
            print("[INFO] Window is closing...")

            if hasattr(self, "camera") and self.camera:
                try:
                    self.camera.image_data.disconnect(self.update_video_frame)
                except TypeError:
                    pass
                self.camera.stop()
                self.camera = None

            # try:
            #     if hasattr(self, "camera"):
            #         self.camera.stop()
            #         self.update_camera_toggle_button_text()
            #         logging.info("Camera stopped via closeEvent.")
            # except Exception as e:
            #     print("Error stopping camera:", e)
            #     logging.warning("Error during camera stop.", exc_info=True)

            try:
                self.cleanUp()
            except Exception as e:
                print("Error during app cleanup:", e)
                logging.critical(
                    "Critical error during cleanUp()", exc_info=True)

            # Proceed with normal Qt cleanup
            super().closeEvent(event)

# %% PROGRAM CLEANUP

        def cleanUp(self):
            logging.info("Starting application cleanup...")
            logging.shutdown()

            # === Disconnect Bluetooth Socket ===
            try:
                self.socket.disconnectFromService()
                logging.info("Bluetooth disconnected.")
            except Exception as e:
                print("No Bluetooth connected. Closing...")
                logging.info(f"No Bluetooth connection to close: {e}")

            # === Close Video Device ===
            try:
                self.record_video.close_camera()
                logging.info("Video device closed.")
            except Exception as e:
                print("No video device connected. Closing...")
                logging.info(f"No video device to close: {e}")

            print("[INFO] Safe shutdown complete.")

    #  def cleanUp(self):
    #       logging.shutdown()
    #        try:
    #             self.socket.disconnectFromService()
    #         except:
    #             print("No bluetooth connected.      Closing...")
    #             logging.info("No bluetooth connected.      Closing...")

    #         try:
    #             self.record_video.close_camera()
    #         except:
    #             print("No video device connected.  Closing...")
    #             logging.info("No video device connected.  Closing...")

    #         try:
    #             if (os.path.exists(self.fullFilePath + self.participant_name + "_" + self.sessionSaveName + ".csv")):
    #                 print("IMU data was saved.  Closing...")
    #                 logging.info("IMU data was saved..  Closing...")
    #             else:
    #                 try:
    #                     self.write_btdata_csv()
    #                     # There is something to save - not just an empty file.
    #                     if (len(self.ax) > 1):
    #                         self.write_btdata_csv()
    #                         self.record_video.close_camera()
    #                 except:
    #                     print("No IMU data to save.  Closing...")
    #                     logging.info("No IMU data.  Closing...")
    #         except:
    #             print("No IMU data.  Closing...")
    #             logging.info("No IMU data.  Closing...")

    #         try:
    #             if (os.path.exists(self.fullFilePath + self.participant_name + "_" + self.sessionSaveName + "_videoWallTS.csv") or
    #                 os.path.exists(self.fullFilePath + self.participant_name + "_" + self.sessionSaveName + "_videoElapTS.csv") or
    #                     os.path.exists(self.fullFilePath + self.participant_name + "_" + self.sessionSaveName + "_videoLogfile.csv")):
    #                 print("Wallclock, elapsed, and log file data saved")
    #                 logging.info("Wallclock, elapsed, and log file data saved")
    #             else:
    #                 try:
    #                     if (len(self.record_video.videoTimestampsElapsed) > 1):
    #                         self.record_video.write_vTimestamps_csv()

    #                 except:
    #                     print("No timestamp data to save.  Closing...")
    #                     logging.info("No timestamp data to save.  Closing...")
    #         except:
    #             print("No timestamp data.  Closing...")
    #             logging.info("No timestamp data.  Closing...")

    except Exception as err:
        logging.critical(err)
        print(err)
        logging.shutdown()


if __name__ == "__main__":
    main()
