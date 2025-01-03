from __future__ import print_function

from typing import *
import sys
import os

# -- PYQT  -----------------------
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QThread, QTimer, pyqtSignal, QRunnable, pyqtSlot, QObject, QThreadPool
from PyQt5.QtGui import *#QKeySequence, QIcon  ## QKeySequence encapsulates a key sequence as used by shortcuts.
from PyQt5.QtBluetooth import *
from PyQt5 import QtGui, QtCore, QtWidgets

# from time import sleep
from threading import Event
from sys import argv
import math

# -- GUI -----------------------
from  mainWindowGUITemplate import Ui_MainWindow
from matplotlib.backends.backend_qt5agg import FigureCanvas
import matplotlib.figure as mpl_fig
import matplotlib.animation as anim

from datetime import datetime
import time

# -- DATA HANDLING --------------
import csv
import pandas as pd

# -- MATH -----------------------
import numpy as np
from math import pi # para opensim

# -- OPENSIM -----------------------
import opensim as osim

# -- CUSTOM ---------------------
from models import Camera
import OpenSense_CalibrateModel
import set_up_gui as gui
import logging

# -- CUSTOM UTILITY FUNCTIONS ---
import utility as util


# -- OSC ---------------------
# from pythonosc.udp_client import SimpleUDPClient

# -- REPORT GENERATION -------
from docx import Document
from docx.shared import Inches
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement


# from mbientlab.metawear import MetaWear, libmetawear, parse_value
# from mbientlab.metawear.cbindings import *
from time import sleep
from threading import Event

import platform
import sys

# The openSIM/OpenSense stuff
from OpenSense_CalibrateModel import opensense_calibrate_model
from OpenSense_OrientationTracking import opensense_orientation_tracking


import matplotlib.patches as patches


# BMC version
VERSIONNUMBER = "24.12-alpha.01"
BUILDNUMBER = "24.12-alpha.01.30"
GITREVHEAD = "8941819" # last entry from 'git rev-parse --short HEAD'
VERSIONNAME = "MOTUS.24.12-alpha.01.30"
FRIENDLYVERSIONNAME = "MOTUS"





ONE_CLICK_BUTTON_STYLE = """
                        QPushButton {
                        border: 1px solid #E5E4E2;
                        background-image : url(./resources/images/one_clic_arm_large.png);
                        background-position: center;
                        background-repeat: no-repeat;
                        background-color: white;
                        }
                        QPushButton:hover {
                        background-color: #e0eef9;
                        border:1px solid #808080;
                        background-color: white;
                        }
                        QPushButton:pressed{
                        background-color: white;
                        border:1px solid #0078d4;
                            }
                        """
                        
GLOBAL_BUTTON_STYLE = """
                        QPushButton {
                        border: 1px solid black;
                        font-size:12px;
                        font-family:Helvetica;
                        }
                        QPushButton:hover {
                        background-color: #e0eef9; 
                        border:1px solid #0078d4;
                        }
                        QPushButton:pressed{
                        background-color: #cce4f7;
                        border:1px solid #0078d4;
                            }
                        MyQPushButton:disabled {
                            background-color: black;
                            }
                        """
# border-image : url(./artwork/icons/reset_g.png);
GLOBAL_RESET_BUTTON_STYLE = """
                        QPushButton {
                        border: 1px solid black;
                        border-image : url(./resources/images/reset_g.png);
                        background-position: center;
                        background-repeat: no-repeat;
                        }
                        QPushButton:hover {
                        background-color: #e0eef9; 
                        border:1px solid #0078d4;
                        }
                        QPushButton:pressed{
                        background-color: #cce4f7;
                        border:1px solid #0078d4;
                            }
                        """
# border-image : url(./artwork/icons/reset_g_disabled.png);
GLOBAL_RESET_BUTTON_STYLE_DISABLED = """
                        QPushButton {
                        border: 1px solid black;                        
                        border-image : url(./resources/images/reset_g_disabled.png);
                        background-position: center;
                        background-repeat: no-repeat;
                        }                           
                        """

# border-image : url(./artwork/icons/folder.png);                        
GLOBAL_BUTTON_DIRECTORY_STYLE = """
                        QPushButton {
                        border: 1px solid black;                        
                        border-image : url(./resources/images/folder.png);
                        padding:0; 
                        margin:0; 
                        border:none;
                        }
                        QPushButton:hover {
                        background-color: #e0eef9;
                        border:none;
                        }
                        QPushButton:pressed{
                        QPushButton:pressed{
                        background-color: #cce4f7;
                        border:none;
                            }
                        """


'''
    pyuic5 -x file.ui -o file.py
    
    pyinstaller -i ./artwork/icons/B_trans.png --hide-console minimize-early --name MOTUS22 --contents-directory build28 view.py
        
'''
# #https://stackoverflow.com/questions/31836104/pyinstaller-and-onefile-how-to-include-an-image-in-the-exe-file
# def resource_path(relative_path):
#     try:
#         base_path = sys._MEIPASS
#     except Exception:
#         base_path = os.path.abspath(".")

#     return os.path.join(base_path, relative_path)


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
            self.signals.result.emit(result)  # Return the result of the processing
        finally:
            self.signals.finished.emit()  # Done


# DEFINE INPUT DIALOG CLASS
class InputDialog(QDialog):
    # THIS IS 'IMU Posicionamiento'
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.model_name_path = None
        self.orientation_file_path = None
        self.model = None
        self.paths = None
        
        
        # self.setWindowIcon(QtGui.QIcon('./artwork/icons/dot.png'))
        
        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
        
        self.prnt_thrdpl = parent.threadpool
        
        #------------------------------------------------------------------------------
        #-- Define'Q' widgets
        self.model_label = QLabel("Modelo")
        self.model_input = QLineEdit()
        self.model_input_button = QPushButton()
        self.model_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE)
        self.model_input_button.setFixedSize(20,15) 
        self.model_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
        #-- Add them to a HORIZONTAL layout
        self.choose_model_file_layout_0 = QHBoxLayout() # Horizontal layout
        self.choose_model_file_layout_0.addWidget(self.model_label)
        self.choose_model_file_layout_0.addWidget(self.model_input)
        self.choose_model_file_layout_0.addWidget(self.model_input_button)
        #-- Create a groubox
        self.main_group_box0 = QGroupBox()
        # -- Name groupbox
        self.main_group_box0.setTitle("Archivo de modelo")
        #-- Add to layout to groupbox
        self.main_group_box0.setLayout(self.choose_model_file_layout_0)
           
    
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.orient_text = QLineEdit()
        self.orient_text.setReadOnly(True)
        self.orient_label = QLabel("Archivo de orientación en pose de colocación (quieto)")
        self.orient_label.setStyleSheet("QLabel {color : black}")
        self.orient_button = QPushButton()
        self.orient_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.orient_button.setFixedSize(20,15) 
        self.orient_button.clicked.connect(lambda: self.btn_select_file_pressed('*.sto'))
        # Add widgets to a HORIZONTAL layout
        self.orient_first_line_layout = QHBoxLayout()
        self.orient_first_line_layout.addWidget(self.orient_label)
        self.orient_first_line_layout.addWidget(self.orient_text)
        self.orient_first_line_layout.addWidget(self.orient_button)
       
        self.orient2_label = QLabel("Orden de ángulos de Euler fijos espaciados (XYZ) desde el espacio DOT IMU hasta el espacio openSIM")
        self.orient_second_line_layout = QHBoxLayout()
        self.orient_second_line_layout.addWidget(self.orient2_label)
  
        self.orient3_label = QLabel("Rotaciones X, Y, Z (grados)")
        self.orient3_combo_X = QComboBox()
        self.orient3_combo_Y = QComboBox()
        self.orient3_combo_Z = QComboBox()
        self.orient3_combo_X.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Y.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Z.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        
        self.orient3_combo_X.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Y.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Z.currentTextChanged.connect( self.text_changed )
        
        self.orient3_combo_X.setCurrentText("-90") 
        self.orient3_combo_Y.setCurrentText("0") 
        self.orient3_combo_Z.setCurrentText("0") 

                      
        self.orient_third_line_layout = QHBoxLayout()
        self.orient_third_line_layout.addWidget(self.orient3_label)
        self.orient_third_line_layout.addWidget(self.orient3_combo_X)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Y)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Z)

        self.orient_layout = QVBoxLayout()
        self.orient_layout.addLayout(self.orient_first_line_layout)
        self.orient_layout.addLayout(self.orient_second_line_layout)
        self.orient_layout.addLayout(self.orient_third_line_layout)

        # -- Create a groupbox
        self.main_group_box1 = QGroupBox()
        # -- Name groupbox
        self.main_group_box1.setTitle("Datos de orientación y transformación de la IMU")
        # -- Add layout to groupbox
        self.main_group_box1.setLayout(self.orient_layout)


        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.placement1_label = QLabel("Alinear IMU (nombre, eje)")
        self.placement1_combo_name = QComboBox()
        self.placement1_combo_axis = QComboBox()
        self.placement1_combo_axis.addItems(["x", "y", "z", "-x", "-y", "-z"])

        self.placement_first_line =  QHBoxLayout()
        self.placement_first_line.addWidget(self.placement1_label)                                         
        self.placement_first_line.addWidget(self.placement1_combo_name)                                         
        self.placement_first_line.addWidget(self.placement1_combo_axis)                                         

        
        self.main_layout2 = QVBoxLayout()
        self.main_layout2.addLayout(self.placement_first_line)
        
        # -- Create a groupbox
        self.main_group_box2 = QGroupBox()
        # -- Name groupbox
        self.main_group_box2.setTitle("Colocación de IMU/corrección de rumbo (opcional)")
        # -- Add layout to groupbox
        self.main_group_box2.setLayout(self.main_layout2)



        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.runbutt_button_run = QPushButton("Ejecutar")
        self.runbutt_button_close = QPushButton("Cerrar")
        self.runbutt_button_save = QPushButton("Guardar")
        
        self.runbutt_button_run.setStyleSheet(GLOBAL_BUTTON_STYLE) 
        self.runbutt_button_close.setStyleSheet(GLOBAL_BUTTON_STYLE)
        self.runbutt_button_save.setStyleSheet(GLOBAL_BUTTON_STYLE)
        
        self.runbutt_button_run.setFixedSize(100,25) 
        self.runbutt_button_close.setFixedSize(100,25) 
        self.runbutt_button_save.setFixedSize(100,25) 
        
        
        self.runbutt_button_run.clicked.connect(self.run_calibrate)
      
        
        self.runbutt_button_close.clicked.connect(self.close) 
        self.runbutt_button_save.clicked.connect(self.save) 
    
        self.runbutt_first_line =  QHBoxLayout()
        self.runbutt_first_line.addWidget(self.runbutt_button_run)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_close)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_save)   
                                      
          
        self.main_layout3 = QVBoxLayout()
        self.main_layout3.addLayout(self.runbutt_first_line)

        # -- Create groupbox
        self.main_group_box3 = QGroupBox()
        # -- Name groupbox
        self.main_group_box3.setStyleSheet("padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        # -- Add layout to groupbox
        self.main_group_box3.setLayout(self.main_layout3)
  
    
        # -- CREATE A VERTICAL LAYOUT TO ACCOMODATE ALL THE GROUPBOXES
        self.outer_main_layout = QVBoxLayout()
        self.outer_main_layout.addWidget(self.main_group_box0)
        self.outer_main_layout.addWidget(self.main_group_box1)
        self.outer_main_layout.addWidget(self.main_group_box2)
        self.outer_main_layout.addWidget(self.main_group_box3)
        
        # POST-AMBLE???!!!
        self.setLayout(self.outer_main_layout)
        layout = QHBoxLayout()
        widget = QWidget()
        widget.setLayout(layout)
    
    
    def calibrate_complete(self):
        self.thread.quit()
        self.thread.wait()
        self.runbutt_button_run.setEnabled(True)
        # print("Calibrate complete")
      
    def text_changed(self, s): # s is a str
        pass
        # print(s)
        # print("CHECK WHY THIS IS HERE")
    
    def btn_select_file_pressed(self, file_extension):
        try:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        except:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/", file_extension )[0]
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            logging.warning("empty list 'paths'")
            return
        
        self.filename = self.paths[0].split('/')[-1]
        
        # Here we're just reflecting the choice in the relevant text box
        if file_extension == "*.osim":
            # Name in open dialog
            self.model_input.setText(self.paths[0])
            # Set model path
            self.model_name_path = self.paths[0]
        else:
            self.orient_text.setText(self.paths[0])
            self.orientation_file_path = self.paths[0]
            # this should return a list that we can use to populate the 
            self.placement1_combo_name.addItems(ApplicationWindow.read_sto_header(self.paths[0]))
            
        # return self.filename
    

    def save(self):
        save_path = QFileDialog.getSaveFileName(self, "Save osim","","opensim (*.osim)")[0]
        if self.model is None:
            print("\tWARNING: Error: empty list 'model'")
            logging.warning("empty list 'model'")
            return
        self.model.printToXML(save_path)
           
    def run_calibrate(self): 
            worker = Worker(self.process_thread)
            self.prnt_thrdpl.start(worker)
            worker.signals.result.connect(self.thread_finished)
            self.runbutt_button_run.setEnabled(False)
       
    def process_thread(self):
        try:
            self.model = opensense_calibrate_model(self,  self.model_name_path, self.orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], self.placement1_combo_name.currentText(), self.placement1_combo_axis.currentText())
            # time.sleep(1)
            return self.model
        except Exception as err:
            logging.critical(err)
            print("\tWARNING: Error: traceback error.", err)
            self.runbutt_button_run.setEnabled(True)
            return
    
    def thread_finished(self,s):
        self.runbutt_button_run.setEnabled(True)
        # print("Calibrate complete")
    
#=================================================================================                                                                                                           
       
class InputDialogIK(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.model_name_file_path = None
        self.iktrial_orientation_file_path = None
        self.output_data_file_path = None
        self.output_directory = None
        self.paths = None


        
        self.prnt_thrdpl = parent.threadpool
        
        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
        
        #-----input model-----------------------------------------------------------------------------
        self.input_model_label = QLabel("Modelo calibrado")
        self.input_model_text_input = QLineEdit()
        self.input_model_button = QPushButton()
        self.input_model_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.input_model_button.setFixedSize(20,15) 
        self.input_model_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
                
        self.input_model_zero_line_layout = QHBoxLayout()
        self.input_model_zero_line_layout.addWidget(self.input_model_label)
        self.input_model_zero_line_layout.addWidget(self.input_model_text_input)
        self.input_model_zero_line_layout.addWidget(self.input_model_button)
           
        #-----transform-----------------------------------------------------------------------------
        self.transform_head_label = QLabel("Orden de ángulos de Euler fijos espaciados (XYZ) desde el espacio DOT IMU hasta el espacio openSIM")
        self.transform_zero_line_layout = QHBoxLayout()
        self.transform_zero_line_layout.addWidget(self.transform_head_label)
        #------------------------------------------------------------------------------------------
        #------------------------------------------------------------------------------------------
        self.transform_label = QLabel("Rotaciones X, Y, Z (grados)")
        self.transform_combo_X = QComboBox()
        self.transform_combo_Y = QComboBox()
        self.transform_combo_Z = QComboBox()
        self.transform_combo_X.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.transform_combo_Y.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.transform_combo_Z.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        
        self.transform_combo_X.currentTextChanged.connect( self.text_changed )
        self.transform_combo_Y.currentTextChanged.connect( self.text_changed )
        self.transform_combo_Z.currentTextChanged.connect( self.text_changed )
        
        self.transform_combo_X.setCurrentText("-90") 
        self.transform_combo_Y.setCurrentText("0") 
        self.transform_combo_Z.setCurrentText("0") 
                        
        self.transform_first_line_layout = QHBoxLayout()
        self.transform_first_line_layout.addWidget(self.transform_label)
        self.transform_first_line_layout.addWidget(self.transform_combo_X)
        self.transform_first_line_layout.addWidget(self.transform_combo_Y)
        self.transform_first_line_layout.addWidget(self.transform_combo_Z)
        #------------------------------------------------------------------------------------------
        #------------------------------------------------------------------------------------------
        
        
        self.iktrial_label = QLabel("Archivo de orientación del sensor (cuaterniones)")
        
        self.iktrial_zero_line_layout = QHBoxLayout()
        self.iktrial_zero_line_layout.addWidget(self.iktrial_label)
       
        
        self.iktrial_data_input = QLineEdit()
        self.iktrial_data_input_button = QPushButton()
        self.iktrial_data_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.iktrial_data_input_button.setFixedSize(20,15)
        self.iktrial_data_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.sto"))
        
        
        self.iktrial_visualize_checkbox = QCheckBox("¿Visualizar IK?")
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_data_input_button2 = QPushButton()
        # self.iktrial_data_input_button2.setFixedSize(110,25)
        # self.iktrial_data_input_button2.setText('Weights...')
        # self.iktrial_data_checkbox = QCheckBox()
        # self.iktrial_data_checkbox.setText('Report orientation errors')
        
        self.iktrial_label_time_range = QLabel("Intervalo de tiempo")
        self.iktrial_input_from = QLineEdit("-1")
        self.iktrial_label_to = QLabel("to")
        self.iktrial_input_to = QLineEdit("-1")
        self.iktrial_max_length = QLabel("Rango de tiempo máximo:")
        
        
        self.output_label = QLabel("Archivo de movimiento")  
        self.output_data_input = QLineEdit()
        self.output_data_input_button = QPushButton()
        self.output_data_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.output_data_input_button.setFixedSize(20,15)
        self.output_data_input_button.clicked.connect(lambda: self.btn_create_file_pressed("*.mot"))
        # self.output_label = QLabel("0")
        # self.output_label = QLabel("Motion file") 
        
        self.iktrial_first_line_layout = QHBoxLayout()
        self.iktrial_first_line_layout.addWidget(self.iktrial_data_input)
        self.iktrial_first_line_layout.addWidget(self.iktrial_data_input_button)
        
        self.iktrial_first_and_a_half_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_max_length)
        self.iktrial_first_and_a_half_line_layout.addStretch()
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_visualize_checkbox)
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_second_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        # self.iktrial_second_line_layout.addStretch()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_checkbox)
        
        self.iktrial_third_line_layout = QHBoxLayout()
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_time_range)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_from)
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_to)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_to)
        # self.iktrial_third_line_layout.addWidget(self.iktrial_max_length)
        
        self.output_first_line_layout = QHBoxLayout()
        self.output_first_line_layout.addWidget(self.output_label)
        self.output_first_line_layout.addWidget(self.output_data_input)
        self.output_first_line_layout.addWidget(self.output_data_input_button)
        
        
        
        
        # self.data_transform_input = QLineEdit()
        # self.model_input_button = QPushButton()
        # self.model_input_button.setStyleSheet("border-image : url(./artwork/icons/folder.png);padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        # self.model_input_button.setFixedSize(20,15) 
        
        # self.model_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
        
        
        
        
        
        # self.choose_model_file_layout_0 = QVBoxLayout()
        # self.choose_model_file_layout_0.addWidget(self.transform_first_line_layout)
        # self.choose_model_file_layout_0.addWidget(self.model_input)
        # self.choose_model_file_layout_0.addWidget(self.model_input_button)
        
        
        self.input_model_layout_00 = QVBoxLayout()
        self.input_model_layout_00.addLayout(self.input_model_zero_line_layout)
        
        self.choose_model_file_layout_0 = QVBoxLayout()
        self.choose_model_file_layout_0.addLayout(self.transform_zero_line_layout)
        self.choose_model_file_layout_0.addLayout(self.transform_first_line_layout)
        
        self.choose_model_file_layout_1 = QVBoxLayout()
        self.choose_model_file_layout_1.addLayout(self.iktrial_zero_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_line_layout)

        # TO BE ADDED AT A LATER DATE
        # self.choose_model_file_layout_1.addLayout(self.iktrial_second_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_third_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_and_a_half_line_layout)
        
        
        
        self.main_group_box00 = QGroupBox()
        # self.main_group_box00.setTitle("Input")
        # self.main_group_box00.setStyleSheet("border: 1px solid red;");
        self.main_group_box00.setLayout(self.input_model_layout_00)
        
        
        self.main_group_box0 = QGroupBox()
        self.main_group_box0.setTitle("Transformación de datos")
        self.main_group_box0.setLayout(self.choose_model_file_layout_0)
            
        self.main_group_box1 = QGroupBox()
        # self.main_group_box.setStyleSheet("QGroupBox{font-size: 12px}")
        self.main_group_box1.setTitle("Prueba de IK")
        self.main_group_box1.setLayout(self.choose_model_file_layout_1)
      
        # self.main_group_box2 = QGroupBox()
        # # self.main_group_box.setStyleSheet("QGroupBox{font-size: 12px}")
        # self.main_group_box2.setTitle("Output")
        # self.main_group_box2.setLayout(self.output_first_line_layout)
    
    
    
    
    
        #------------------------------------------------------------------------------
        # STEP1 create required widgets
        # self.orient_input_text = QLineEdit()
        # self.orient_input_text.setReadOnly(True)
        # self.orient_label = QLabel("Orientation file at placement pose")
        # self.orient_label.setStyleSheet("QLabel {color : black}")
        # self.orient_button = QPushButton()
        # self.orient_button.setStyleSheet("border-image : url(./artwork/icons/folder.png);padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        # self.orient_button.setFixedSize(20,15) 
        # self.orient_button.clicked.connect(lambda: self.btn_select_file_pressed('*.sto'))
        
        # # STEP2 add widgets to a layout                                                                                                                                                                                                                                                                                      layout
        # self.orient_first_line_layout = QHBoxLayout()
        # self.orient_first_line_layout.addWidget(self.orient_label)
        # self.orient_first_line_layout.addWidget(self.orient_input_text)
        # self.orient_first_line_layout.addWidget(self.orient_button)
        #------------------------------------------------------------------------------
        
        
        #------------------------------------------------------------------------------
        self.orient2_label = QLabel("Orden de ángulos de Euler fijos espaciados (XYZ) desde el espacio DOT IMU hasta el espacio openSIM")
        self.orient_second_line_layout = QHBoxLayout()
        self.orient_second_line_layout.addWidget(self.orient2_label)
        #------------------------------------------------------------------------------
        
        
        #------------------------------------------------------------------------------
        self.orient3_label = QLabel("Rotaciones X, Y, Z (grados)")
        self.orient3_combo_X = QComboBox()
        self.orient3_combo_Y = QComboBox()
        self.orient3_combo_Z = QComboBox()
        self.orient3_combo_X.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Y.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Z.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        
        self.orient3_combo_X.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Y.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Z.currentTextChanged.connect( self.text_changed )
        
        self.orient3_combo_X.setCurrentText("-90") 
        self.orient3_combo_Y.setCurrentText("0") 
        self.orient3_combo_Z.setCurrentText("0") 

                        
        self.orient_third_line_layout = QHBoxLayout()
        self.orient_third_line_layout.addWidget(self.orient3_label)
        self.orient_third_line_layout.addWidget(self.orient3_combo_X)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Y)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Z)


        self.placement1_label = QLabel("Alinear IMU (nombre, eje)")
        self.placement1_combo_name = QComboBox()
        self.placement1_combo_axis = QComboBox()
        self.placement1_combo_axis.addItems(["x", "y", "z", "-x", "-y", "-z"])
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.output_motion_text = QLineEdit()
        self.output_motion_text.setReadOnly(True)
        self.orient_label = QLabel("Directorio de salida")
        self.orient_label.setStyleSheet("QLabel {color : black}")
        self.orient_button = QPushButton()
        self.orient_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.orient_button.setFixedSize(20,15) 
        self.orient_button.clicked.connect(lambda: self.btn_select_directory_pressed('output'))
        # Add widgets to a HORIZONTAL layout
        self.orient_first_line_layout = QHBoxLayout()
        self.orient_first_line_layout.addWidget(self.orient_label)
        self.orient_first_line_layout.addWidget(self.output_motion_text)
        self.orient_first_line_layout.addWidget(self.orient_button)
       
        self.orient_layout = QVBoxLayout()
        self.orient_layout.addLayout(self.orient_first_line_layout)
        # self.orient_layout.addLayout(self.orient_second_line_layout)
        # self.orient_layout.addLayout(self.orient_third_line_layout)

        # -- Create a groupbox
        self.main_group_box33 = QGroupBox()
        # -- Name groupbox
        self.main_group_box33.setTitle("Salir")
        # -- Add layout to groupbox
        self.main_group_box33.setLayout(self.orient_layout)
        
        
        
        #------------------------------------------------------------------------------
        self.placement_first_line =  QHBoxLayout()
        self.placement_first_line.addWidget(self.placement1_label)                                         
        self.placement_first_line.addWidget(self.placement1_combo_name)                                         
        self.placement_first_line.addWidget(self.placement1_combo_axis)                                         

        
        self.runbutt_button_run_IK = QPushButton("Ejecutar")
        self.runbutt_button_close = QPushButton("Cerrar")
        ## ADD LATER
        # self.runbutt_button_save = QPushButton("Save")
        
        self.runbutt_button_run_IK.setStyleSheet(GLOBAL_BUTTON_STYLE) # width: 20px;height: 20px;
        self.runbutt_button_close.setStyleSheet(GLOBAL_BUTTON_STYLE)
        # self.runbutt_button_save.setStyleSheet(GLOBAL_BUTTON_STYLE)
        
        self.runbutt_button_run_IK.setFixedSize(100,25) 
        self.runbutt_button_close.setFixedSize(100,25) 
        # self.runbutt_button_save.setFixedSize(100,25) 
        
        self.runbutt_button_run_IK.clicked.connect(self.runIK) 
        # self.thread = QtCore.QThread(self)
        # self.worker = myworker()
        # self.worker.moveToThread(self.thread)
        # self.thread.started.connect(self.worker.run)
        # self.worker.finished.connect(self.ik_complete)
        
        self.runbutt_button_close.clicked.connect(self.close) 
        # self.runbutt_button_save.clicked.connect(self.save) 
        #------------------------------------------------------------------------------
    
        self.runbutt_first_line =  QHBoxLayout()
        self.runbutt_first_line.addWidget(self.runbutt_button_run_IK)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_close)                                         
        # self.runbutt_first_line.addWidget(self.runbutt_button_save)   
                                      
        #------------------------------------------------------------------------------

        self.main_layout = QVBoxLayout()
        self.main_layout.addLayout(self.transform_first_line_layout)
        # self.main_layout.addLayout(self.orient_second_line_layout)
        # self.main_layout.addLayout(self.orient_third_line_layout)
       
        #Main group box
        self.main_group_box = QGroupBox()
        # self.main_group_box.setStyleSheet("QGroupBox{font-size: 12px}")
        self.main_group_box.setTitle("Datos de orientación y transformación de la IMU")
        self.main_group_box.setLayout(self.main_layout)

            

        self.main_layout2 = QVBoxLayout()
        self.main_layout2.addLayout(self.placement_first_line)
    
        self.main_layout3 = QVBoxLayout()
        self.main_layout3.addLayout(self.runbutt_first_line)



        # self.main_group_box2 = QGroupBox()
        # # self.main_group_box.setStyleSheet("QGroupBox{font-size: 12px}")
        # self.main_group_box2.setTitle("Output")
        # self.main_group_box2.setLayout(self.main_layout2)


        self.main_group_box3 = QGroupBox()
        self.main_group_box3.setStyleSheet("padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        self.main_group_box3.setLayout(self.main_layout3)
  
        #Outer main layout to accomodate the group box
        self.outer_main_layout = QVBoxLayout()
        self.outer_main_layout.addWidget(self.main_group_box00)
        self.outer_main_layout.addWidget(self.main_group_box0)
        self.outer_main_layout.addWidget(self.main_group_box1)
        self.outer_main_layout.addWidget(self.main_group_box33)
        self.outer_main_layout.addWidget(self.main_group_box3)

              
        self.setLayout(self.outer_main_layout)

        layout = QHBoxLayout()

        widget = QWidget()
        widget.setLayout(layout)
        
    def ik_complete(self):
        pass
        # print("boo")
        # self.thread.quit()
        # self.thread.wait()
        # self.runbutt_button_run_IK.setEnabled(True)
        # print("ik complete")
        
    
    def text_changed(self, s): # s is a str
        # print(s)
        pass
    
    def convert_cvss(self):
       
        if self.paths is None:
            print("\tWARNING: AttributeError: object has no attribute 'paths'")
            logging.warning("AttributeError: object has no attribute 'paths'")
            return
        # Long-winded way of finding minimum number of rows
        readFiles = []
        for z in self.paths:
            try:
                readFiles.append(len(pd.read_csv(z,skiprows=11)));  
            except Exception as err:
                print(Exception, err)
                print("\tWARNING: ParserError:  pandas._libs.parsers.TextReader.read_low_memory.")
                logging.critical(err)
                return                
            # readFiles.append(len(pd.read_csv(z,skiprows=11)));
            minRows = min(readFiles)
          
            # print("combined data frame shape", minRows)
        
        # self.ui.txt_debugText.insertPlainText("\r" + "Loaded files:" )
        
        for i in self.paths:   
            # Retrieve filename
            filename = i.split('/')[-1].replace(" ","_")
            # print(i.split('/')[-1])
            # print(filename)
            # self.ui.txt_debugText.insertPlainText("\r" + filename )
        
            ## MAKING EVERYTHING GLOBAL --- FIX ---
            # self.paths = paths
            self.readFiles = readFiles
            self.minRows = minRows
            # self.minRecordingLengthSecs = math.floor((minRows/60.00))
            self.minRecordingLengthSecs = minRows/60.00
            # print(self.minRecordingLengthSecs)
            self.iktrial_max_length.setText("Rango de tiempo máximo:   " + str(round(self.minRecordingLengthSecs,2)) + 's')
            # print("min rec len", self.minRecordingLengthSecs)

    # def getInputs(self):
    #     return (self.first.text())
    
    def btn_select_file_pressed(self, file_extension):
        
        try:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        except:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/", file_extension )[0]
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            return
        
        # self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        # print('before1')
        self.filename = self.paths[0].split('/')[-1]
        # Sanity check
        # print(self.paths[0])
        # print('after1')
        # Here we're just reflecting the choice in the relevant text box
        if file_extension == "*.osim":
            self.input_model_text_input.setText(self.paths[0])
            self.model_name_file_path = self.paths[0]
        if file_extension == "*.sto":
            self.iktrial_data_input.setText(self.paths[0])
            self.iktrial_orientation_file_path = self.paths[0]
            self.convert_cvss()
        # else:
        #     self.output_data_input.setText(self.paths[0])
        #     self.output_data_file_path = self.paths[0]
           
        # return self.filename
    def btn_select_directory_pressed(self, sendingtag):
        
        options = QFileDialog.Options()
        options |= QFileDialog.DontUseNativeDialog
        
        path = QFileDialog.getExistingDirectory(self, "Seleccionar directorio", './datos/ejemplos/', options=options)
        
        if self.paths is None:
            print("\tWARNING: Error: 'NoneType' object is not subscriptable -> paths error")
            return
        
        if sendingtag == 'output':
            self.output_directory = path
            # print(self.output_directory)
            self.output_motion_text.setText(self.output_directory)
            if self.paths is None:
                # print('inner' + self.paths)
                print("\tWARNING: Error: 'NoneType' object is not subscriptable -> paths error")
                return
            if type(self.paths) is list:
                print("\tWARNING: Error: TypeError: can only concatenate str (not 'list') to str")
                return
            self.output_data_file_path = self.paths[0]
          
    def btn_create_file_pressed(self, file_extension):
        # self.paths = QFileDialog.getSaveFileName(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/", file_extension )[0]
        self.filename = self.paths[0].split('/')[-1]
        self.output_data_file_path = self.paths
        self.output_data_input.setText(self.paths)

    def save(self):
        save_path = QFileDialog.getSaveFileName(self, "Guardar osim","","opensim (*.osim)")[0]
        self.model.printToXML(save_path)
           
    def runIK(self):
        if self.output_directory is None:
            print("\tWARNING: Error: missing results directory")
            return
        # try:
        #     self.paths   
        # except Exception as err:
        #     print(Exception, err)
        #     print("\tWARNING: Error: missing paths directory")
        #     self.runbutt_button_run_IK.setEnabled(True)
        #     return    
        
        if self.paths is None:
            print("\tWARNING: Error: Missing ''paths'")
            return
        
        self.runbutt_button_run_IK.setEnabled(False)
        self.convert_cvss()
        worker = Worker(self.process_thread)
        self.prnt_thrdpl.start(worker)
        worker.signals.result.connect(self.thread_finished)
        
        # self.thread.start()   
        # self.model = opensense_orientation_tracking(self, self.model_name_file_path, self.iktrial_orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], str(self.iktrial_input_from.text()), str(self.iktrial_input_to.text()),self.output_data_file_path, self.iktrial_visualize_checkbox.isChecked()) 
    
    def process_thread(self):
        # print('process_thread')
        try:
            opensense_orientation_tracking(self, self.model_name_file_path, self.iktrial_orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], str(self.iktrial_input_from.text()), str(self.iktrial_input_to.text()), self.output_data_file_path, self.iktrial_visualize_checkbox.isChecked(), str(round(self.minRecordingLengthSecs,2)), self.output_directory)  
        except Exception as err:
            print(Exception, err)
            print("\tWARNING: Error: traceback errors")
            self.runbutt_button_run_IK.setEnabled(True)
            return    
        
    def thread_finished(self, s):
        self.runbutt_button_run_IK.setEnabled(True)
        

class InputDialogALL(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.model_name_path = None
        self.orientation_file_path = None
        self.model = None
                
        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
        
        self.prnt_thrdpl = parent.threadpool
        
        #------------------------------------------------------------------------------
        #-- Define'Q' widgets
        self.model_label = QLabel("Modelo")
        self.model_input = QLineEdit()
        self.model_input_button = QPushButton()
        self.model_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE)
        self.model_input_button.setFixedSize(20,15) 
        self.model_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
        #-- Add them to a HORIZONTAL layout
        self.choose_model_file_layout_0 = QHBoxLayout() # Horizontal layout
        self.choose_model_file_layout_0.addWidget(self.model_label)
        self.choose_model_file_layout_0.addWidget(self.model_input)
        self.choose_model_file_layout_0.addWidget(self.model_input_button)
        #-- Create a groubox
        self.main_group_box0 = QGroupBox()
        # -- Name groupbox
        self.main_group_box0.setTitle("Archivo de modelo")
        #-- Add to layout to groupbox
        self.main_group_box0.setLayout(self.choose_model_file_layout_0)
           
    
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.orient_text = QLineEdit()
        self.orient_text.setReadOnly(True)
        self.orient_label = QLabel("Archivo de orientación en la pose de posicionamiento")
        self.orient_label.setStyleSheet("QLabel {color : black}")
        self.orient_button = QPushButton()
        self.orient_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.orient_button.setFixedSize(20,15) 
        self.orient_button.clicked.connect(lambda: self.btn_select_file_pressed('*.sto'))
        # Add widgets to a HORIZONTAL layout
        self.orient_first_line_layout = QHBoxLayout()
        self.orient_first_line_layout.addWidget(self.orient_label)
        self.orient_first_line_layout.addWidget(self.orient_text)
        self.orient_first_line_layout.addWidget(self.orient_button)
       
        self.orient2_label = QLabel("Orden de ángulos de Euler fijos espaciados (XYZ) desde el espacio DOT IMU hasta el espacio openSIM")
        self.orient_second_line_layout = QHBoxLayout()
        self.orient_second_line_layout.addWidget(self.orient2_label)
  
        self.orient3_label = QLabel("Rotaciones X, Y, Z (grados)")
        self.orient3_combo_X = QComboBox()
        self.orient3_combo_Y = QComboBox()
        self.orient3_combo_Z = QComboBox()
        self.orient3_combo_X.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Y.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        self.orient3_combo_Z.addItems(["-270", "-180", "-90", "0", "90", "180", "270", "360"])
        
        self.orient3_combo_X.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Y.currentTextChanged.connect( self.text_changed )
        self.orient3_combo_Z.currentTextChanged.connect( self.text_changed )
        
        self.orient3_combo_X.setCurrentText("-90") 
        self.orient3_combo_Y.setCurrentText("0") 
        self.orient3_combo_Z.setCurrentText("0") 

                      
        self.orient_third_line_layout = QHBoxLayout()
        self.orient_third_line_layout.addWidget(self.orient3_label)
        self.orient_third_line_layout.addWidget(self.orient3_combo_X)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Y)
        self.orient_third_line_layout.addWidget(self.orient3_combo_Z)

        self.orient_layout = QVBoxLayout()
        self.orient_layout.addLayout(self.orient_first_line_layout)
        self.orient_layout.addLayout(self.orient_second_line_layout)
        self.orient_layout.addLayout(self.orient_third_line_layout)

        # -- Create a groupbox
        self.main_group_box1 = QGroupBox()
        # -- Name groupbox
        self.main_group_box1.setTitle("Datos de orientación y transformación de la IMU")
        # -- Add layout to groupbox
        self.main_group_box1.setLayout(self.orient_layout)


        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.placement1_label = QLabel("Alinear IMU (nombre, eje)")
        self.placement1_combo_name = QComboBox()
        self.placement1_combo_axis = QComboBox()
        self.placement1_combo_axis.addItems(["x", "y", "z", "-x", "-y", "-z"])

        self.placement_first_line =  QHBoxLayout()
        self.placement_first_line.addWidget(self.placement1_label)                                         
        self.placement_first_line.addWidget(self.placement1_combo_name)                                         
        self.placement_first_line.addWidget(self.placement1_combo_axis)                                         

        
        self.main_layout2 = QVBoxLayout()
        self.main_layout2.addLayout(self.placement_first_line)
        
        # -- Create a groupbox
        self.main_group_box2 = QGroupBox()
        # -- Name groupbox
        self.main_group_box2.setTitle("Colocación de IMU/corrección de rumbo")
        # -- Add layout to groupbox
        self.main_group_box2.setLayout(self.main_layout2)



        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.runbutt_button_run = QPushButton("Ejecutar")
        self.runbutt_button_close = QPushButton("Cerrar")
        self.runbutt_button_save = QPushButton("Guardar")
        
        self.runbutt_button_run.setStyleSheet(GLOBAL_BUTTON_STYLE) 
        self.runbutt_button_close.setStyleSheet(GLOBAL_BUTTON_STYLE)
        self.runbutt_button_save.setStyleSheet(GLOBAL_BUTTON_STYLE)
        
        self.runbutt_button_run.setFixedSize(100,25) 
        self.runbutt_button_close.setFixedSize(100,25) 
        self.runbutt_button_save.setFixedSize(100,25) 
        
        
        self.runbutt_button_run.clicked.connect(self.run_calibrate)
      
        
        self.runbutt_button_close.clicked.connect(self.close) 
        self.runbutt_button_save.clicked.connect(self.save) 
    
        self.runbutt_first_line =  QHBoxLayout()
        self.runbutt_first_line.addWidget(self.runbutt_button_run)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_close)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_save)   
                                      
          
        self.main_layout3 = QVBoxLayout()
        self.main_layout3.addLayout(self.runbutt_first_line)

        # -- Create groupbox
        self.main_group_box3 = QGroupBox()
        # -- Name groupbox
        self.main_group_box3.setStyleSheet("padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        # -- Add layout to groupbox
        self.main_group_box3.setLayout(self.main_layout3)
        
        
        
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.input_model_label = QLabel("Modelo calibrado")
        self.input_model_text_input = QLineEdit()
        self.input_model_button = QPushButton()
        self.input_model_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.input_model_button.setFixedSize(20,15) 
        self.input_model_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
                
        self.input_model_zero_line_layout = QHBoxLayout()
        self.input_model_zero_line_layout.addWidget(self.input_model_label)
        self.input_model_zero_line_layout.addWidget(self.input_model_text_input)
        self.input_model_zero_line_layout.addWidget(self.input_model_button)
  
        self.input_model_layout_00 = QVBoxLayout()
        self.input_model_layout_00.addLayout(self.input_model_zero_line_layout)
       
        # -- Create a groupbox
        self.main_group_box00 = QGroupBox()
        # -- Add layout to groupbox
        self.main_group_box00.setLayout(self.input_model_layout_00)
  
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.iktrial_label = QLabel("Archivo de orientación del sensor (cuaterniones)")
        
        self.iktrial_zero_line_layout = QHBoxLayout()
        self.iktrial_zero_line_layout.addWidget(self.iktrial_label)
       
        
        self.iktrial_data_input = QLineEdit()
        self.iktrial_data_input_button = QPushButton()
        self.iktrial_data_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.iktrial_data_input_button.setFixedSize(20,15)
        self.iktrial_data_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.sto"))
        
        
        self.iktrial_visualize_checkbox = QCheckBox("¿Visualizar IK?")
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_data_input_button2 = QPushButton()
        # self.iktrial_data_input_button2.setFixedSize(110,25)
        # self.iktrial_data_input_button2.setText('Weights...')
        # self.iktrial_data_checkbox = QCheckBox()
        # self.iktrial_data_checkbox.setText('Report orientation errors')
        
        self.iktrial_label_time_range = QLabel("Intervalo de tiempo")
        self.iktrial_input_from = QLineEdit("-1")
        self.iktrial_label_to = QLabel("to")
        self.iktrial_input_to = QLineEdit("-1")
        self.iktrial_max_length = QLabel("Rango de tiempo máximo:")
    
        self.iktrial_first_line_layout = QHBoxLayout()
        self.iktrial_first_line_layout.addWidget(self.iktrial_data_input)
        self.iktrial_first_line_layout.addWidget(self.iktrial_data_input_button)
        
        self.iktrial_first_and_a_half_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_max_length)
        self.iktrial_first_and_a_half_line_layout.addStretch()
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_visualize_checkbox)
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_second_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        # self.iktrial_second_line_layout.addStretch()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_checkbox)
        
        self.iktrial_third_line_layout = QHBoxLayout()
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_time_range)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_from)
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_to)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_to)
        # self.iktrial_third_line_layout.addWidget(self.iktrial_max_length)
        
        self.choose_model_file_layout_1 = QVBoxLayout()
        self.choose_model_file_layout_1.addLayout(self.iktrial_zero_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_line_layout)

        # TO BE ADDED AT A LATER DATE
        # self.choose_model_file_layout_1.addLayout(self.iktrial_second_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_third_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_and_a_half_line_layout)
  
        # -- Create a groupbox
        self.main_group_box11 = QGroupBox()
        # -- Name groupbox
        self.main_group_box11.setTitle("Prueba de IK")
        # -- Add layout to groupbox
        self.main_group_box11.setLayout(self.choose_model_file_layout_1)
  
    
  
    
  
    
  
    
  
    
        # -- CREATE A VERTICAL LAYOUT TO ACCOMODATE ALL THE GROUPBOXES
        self.outer_main_layout = QVBoxLayout()
        self.outer_main_layout.addWidget(self.main_group_box0)
        self.outer_main_layout.addWidget(self.main_group_box1)

        self.outer_main_layout.addWidget(self.main_group_box2)
        self.outer_main_layout.addWidget(self.main_group_box00)
        self.outer_main_layout.addWidget(self.main_group_box11)
        self.outer_main_layout.addWidget(self.main_group_box3)
        
        
        # POST-AMBLE???!!!
        self.setLayout(self.outer_main_layout)
        layout = QHBoxLayout()
        widget = QWidget()
        widget.setLayout(layout)
    
    
    def calibrate_complete(self):
        self.thread.quit()
        self.thread.wait()
        self.runbutt_button_run.setEnabled(True)
        # print("calibrate complete")
      
    def text_changed(self, s): # s is a str
        # print(s)
        # print("CHECK WHY THIS IS HERE")
        pass
    
    def btn_select_file_pressed(self, file_extension):
       
        # self.paths = QFileDialog.getOpenFileNames(self, "Open", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        
        try:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots/", file_extension )[0]
        except:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/", file_extension )[0]
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            return        
        
        self.filename = self.paths[0].split('/')[-1]
        # Sanity check
        # print(self.paths[0])
        
        # Here we're just reflecting the choice in the relevant text box
        if file_extension == "*.osim":
            # Name in open dialog
            self.model_input.setText(self.paths[0])
            # Set model path
            self.model_name_path = self.paths[0]
        else:
            self.orient_text.setText(self.paths[0])
            self.orientation_file_path = self.paths[0]
            # this should return a list that we can use to populate the 
            self.placement1_combo_name.addItems(ApplicationWindow.read_sto_header(self.paths[0]))
            
        # return self.filename
    

    def save(self):
        if self.model is None:
            print("\tWARNING: Error: empty list 'model'")
            return
        save_path = QFileDialog.getSaveFileName(self, "Save osim","","opensim (*.osim)")[0]
        self.model.printToXML(save_path)
           
    def run_calibrate(self): 
        self.runbutt_button_run.setEnabled(False)
        # self.thread.start()
        # self.runbutt_button_run.setEnabled(False)
        worker = Worker(self.process_thread)
        self.prnt_thrdpl.start(worker)
        worker.signals.result.connect(self.thread_finished)
        # print(self.prnt_thrdpl)
        
        
        # self.model = opensense_calibrate_model(self,  self.model_name_path, self.orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], self.placement1_combo_name.currentText(), self.placement1_combo_axis.currentText()) 
        # print("RUN CALIBRATE ENDED")
        
    def process_thread(self):
        try:
            self.model = opensense_calibrate_model(self,  self.model_name_path, self.orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], self.placement1_combo_name.currentText(), self.placement1_combo_axis.currentText())
            # time.sleep(1)
            return self.model
        except Exception as err:
            print(Exception, err)
            print("\tWARNING: Error: traceback error")
            self.runbutt_button_run.setEnabled(True)
            return  
    
    def thread_finished(self,s):
        self.runbutt_button_run.setEnabled(True)
    

class InputDialogCSVCONVERT(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.paths = None
        self.minRows = None
        self.minRecordingLengthSecs = None
        
        # self.setWindowIcon(QtGui.QIcon('./artwork/icons/dot.png'))C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/artwork/icons/folder.png
        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
        
        self.input_model_button = QPushButton("Seleccionar archivos ...")
        self.input_model_button.setStyleSheet(GLOBAL_BUTTON_STYLE) # width: 20px;height: 20px;
        self.input_model_button.setFixedSize(150,30) 
        self.input_model_button.clicked.connect(lambda: self.btn_select_file_pressed("*.csv"))
        
        self.input_model_file_view = QListWidget()
               
        
        self.button_column = QVBoxLayout()
        self.button_column.addWidget(self.input_model_button) 
        self.button_column.addStretch()
        
        self.main_group_box2 = QGroupBox()
        self.main_group_box2.setStyleSheet("padding:0; margin:0; border:none")
        self.main_group_box2.setLayout(self.button_column)
        
        self.select_csvs_layout = QHBoxLayout()
        self.select_csvs_layout.addWidget(self.main_group_box2)
        # self.select_csvs_layout.addStretch()
        self.select_csvs_layout.addWidget(self.input_model_file_view)
        # self.select_csvs_layout.addWidget(self.input_model_label)
        # self.select_csvs_layout.addWidget(self.input_model_text_input)
        
        
        self.main_group_box00 = QGroupBox("Archivos")
        self.main_group_box00.setLayout(self.select_csvs_layout)
        
        
        ##------------------------------------------------------------
        
        self.runbutt_button_run = QPushButton("Ejecutar")
        self.runbutt_button_close = QPushButton("Cerrar")
        self.runbutt_button_save = QPushButton("Guadar")
        
        # self.runbutt_button_run.setCheckable(True) 
        # self.runbutt_button_run.toggle()
        
        self.runbutt_button_run.setStyleSheet(GLOBAL_BUTTON_STYLE) # width: 20px;height: 20px;
        self.runbutt_button_close.setStyleSheet(GLOBAL_BUTTON_STYLE)
        self.runbutt_button_save.setStyleSheet(GLOBAL_BUTTON_STYLE)
        
        self.runbutt_button_run.setFixedSize(100,25) 
        self.runbutt_button_close.setFixedSize(100,25) 
        self.runbutt_button_save.setFixedSize(100,25) 
        
        self.runbutt_button_run.clicked.connect(self.convert_cvss)
        self.runbutt_button_close.clicked.connect(self.close)
        self.runbutt_button_save.clicked.connect(self.create_opensim)
      
        # self.thread = QtCore.QThread(self)
        
        # ApplicationWindow.threadpool.start(self.worker_calibrate)
        # self.worker.moveToThread(self.thread)
        # self.thread.started.connect(self.worker.run)
        # self.worker.finished.connect(self.calibrate_complete)
        '''
        self.worker_calibrate = Worker(self.run_calibrate)
        self.runbutt_button_close.clicked.connect(self.close) 
        self.runbutt_button_save.clicked.connect(self.save) 
        '''
        #------------------------------------------------------------------------------
    
        self.runbutt_first_line =  QHBoxLayout()
        self.runbutt_first_line.addWidget(self.runbutt_button_run)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_close)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_save) 
        
        self.main_group_box3 = QGroupBox()
        self.main_group_box3.setStyleSheet("padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        self.main_group_box3.setLayout(self.runbutt_first_line)
  
        
        
        self.outer_main_layout = QVBoxLayout()
        self.outer_main_layout.addWidget(self.main_group_box00)
        self.outer_main_layout.addWidget(self.main_group_box3)
        
        self.setLayout(self.outer_main_layout)

        layout = QHBoxLayout()

        widget = QWidget()
        widget.setLayout(layout)

    def btn_select_file_pressed(self, file_extension):
        
        # self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/Still/", file_extension )[0]
        
        try:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/data/Still/", file_extension )[0]
        except:
            self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/", file_extension )[0]
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            return        
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            return
                
        self.filename = self.paths[0].split('/')[-1]
        # Sanity check
        # print(self.paths[0])
        
        # Here we're just reflecting the choice in the relevant text box
        if file_extension == "*.osim":
            # Name in open dialog
            self.model_input.setText(self.paths[0])
            # Set model path
            self.model_name_path = self.paths[0]
        else:
            # print(self.paths)
            self.input_model_file_view.clear()
            self.input_model_file_view.addItems(self.paths)
            # self.orient_text.setText(self.paths[0])
            # self.orientation_file_path = self.paths[0]
            # this should return a list that we can use to populate the 
            # self.placement1_combo_name.addItems(ApplicationWindow.read_sto_header(self.paths[0]))
            
    def convert_cvss(self):
       
        if self.paths is None:
            print("\tWARNING: AttributeError: object has no attribute 'paths'")
            return
        
        self.runbutt_button_run.setEnabled(False)
        
        
        # Long-winded way of finding minimum number of rows
        readFiles = []
        for z in self.paths:
            readFiles.append(len(pd.read_csv(z,skiprows=11)));
            minRows = min(readFiles)
            # print("combined data frame shape", minRows)
        
        # self.ui.txt_debugText.insertPlainText("\r" + "Loaded files:" )
        
        for i in self.paths:   
            # Retrieve filename
            filename = i.split('/')[-1].replace(" ","_")
            # print(i.split('/')[-1])
            # print(filename)
            # self.ui.txt_debugText.insertPlainText("\r" + filename )
        
            ## MAKING EVERYTHING GLOBAL --- FIX ---
            # self.paths = paths
            self.readFiles = readFiles
            self.minRows = minRows
            self.minRecordingLengthSecs = math.floor((minRows/60.00))
            # print(self.minRecordingLengthSecs)
            # print("min rec len", self.minRecordingLengthSecs)
        # time.sleep(2) 
        self.runbutt_button_run.setEnabled(True)
    
    def create_opensim(self, file_type):
        
        if self.paths is None:
            print("\tWARNING: AttributeError: object has no attribute 'paths'")
            return
        if self.minRows is None:
            print("\tWARNING: AttributeError: object has no attribute 'minRows'")
            return                                                                                               
        if self.minRecordingLengthSecs is None:
            print("\tWARNING: AttributeError: object has no attribute 'minRecordingLengthSecs'")
            return                                                                                               
        
        paths = self.paths
        minRows = self.minRows
        minRecordingLengthSecs = self.minRecordingLengthSecs
       
        # print(paths)
        save_path = QFileDialog.getSaveFileName(self, "Exportar","","Storage Files (*.sto)")[0]
        
        
        if save_path:
            
            # Initialize the values
            column_names = ["time"]
            total_data = []
            
            # Find file names        
            for i in paths:   
                     
                # Retrieve filename
                filename = i.split('/')[-1].replace(" ","_")
                # print(i.split('/')[-1])
                # print(filename)
                # self.ui.txt_debugText.insertPlainText("\r" + filename )
                
                df = pd.read_csv(i,header=10)
                data = df.loc[0:minRows][['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']]
             
                total_data.append(data)    
                # print(data.head)
                # paths(i).split('_')[0]
                
                # Extract data rate
                df1 = pd.read_csv(i, nrows=9,skiprows = 1,on_bad_lines='skip')
                fs = df1.iloc[[3],[1]].to_string()[-4:-2]
                # print(fs)
                
                original_imu_name =df1.columns[1].replace(" ","_").lower()
                # print(" --- original name from csv:", original_imu_name)
                           
                match original_imu_name:
                    case "ante_brazo_derec" | "ante_brazo_derecho":
                        new_imu_name = 'radius_r_imu'   
                        column_names.append(new_imu_name)
                        # print("radius_r_imu")
                    case "ante_brazo_izq" | "ante_brazo_izquierdo":
                        new_imu_name = 'radius_l_imu'
                        column_names.append(new_imu_name)
                        # print("radius_l_imu")
                    case "brazo_derec" | "brazo_derecho":
                        new_imu_name = 'humerus_r_imu'
                        column_names.append(new_imu_name)
                        # print("humerus_r_imu")
                    case "brazo_izq" | "brazo_izquierdo":
                        new_imu_name = 'humerus_l_imu'
                        column_names.append(new_imu_name)
                        # print("humerus_l_imu")
                    case "pecho":
                        new_imu_name = 'torso_imu'
                        column_names.append(new_imu_name)
                        # print("torso_imu")
                    case     _:
                        new_ime_name =  '__error__'
                        print("__error__")
                            
                                     
                        
                # print(" --- new name for .sto file", new_imu_name)
                # print(column_names)
                
            
            combined_df = pd.concat(total_data, axis=1) 
            # print("Combined data frame shape", combined_df.shape)  
                    
            # Create time vector - this is a bit of a bodge at the moment
            tmp_time = np.arange(0, minRows, 0.0167)
            time = tmp_time[0:minRows]
            timedf = pd.DataFrame(time, columns=['time'])
            DF = pd.concat([timedf,combined_df],axis=1)
                 
           
            # Write file
            fnmae  = open(save_path, "w")
            fnmae.write("DataRate=60.00\n")
            fnmae.write("DataType=Quaternion\n")
            fnmae.write("version=3\n")
            fnmae.write("OpenSimVersion=4.5\n")
            fnmae.write("endheader\n")
            separator = "\t"
            column_names = separator.join(column_names)
            fnmae.write(column_names)
            fnmae.write("\n")
            
        # For each row minus 1
        for i in range (len(DF) - 1):
            for z in range (0, (len(paths)*4) + 1):
                if z % 4 == 0 and z < len(paths)*4:
                    fnmae.write(str(DF.iloc[i,z]) + "\t")
                elif z == len(paths*4):
                    fnmae.write(str(DF.iloc[i,z]) + "")
                else:
                    fnmae.write(str(DF.iloc[i,z]) + ",")
            # fnmae.seek(-1, os.SEEK_END)
            # fnmae.truncate()
            fnmae.write("\n")
                
        fnmae.close()   
        
        

class InputDialogONECLICK(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.orientation_file_path = None
        self.input_still_directory = None
        self.input_move_directory = None
        self.output_directory = None
                
        # self.setWindowIcon(QtGui.QIcon('./artwork/icons/dot.png'))
        self.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
        
        self.prnt_thrdpl = parent.threadpool
        
        #------------------------------------------------------------------------------
        #-- Define'Q' widgets
        self.label_still_dir = QLabel("Directorio quieto")
        # self.label_still_dir.setToolTip("El directorio solo puede contener 5 archivos que corresponden a la parte superior del cuerpo. Estos archivos son para la medición fija.")
        # self.label_still_dir.setToolTipDuration(5000)
        self.input_still_dir = QLineEdit()
        self.button_still_dir = QPushButton()
        self.button_still_dir.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE)
        self.button_still_dir.setFixedSize(20,15) 
        self.button_still_dir.clicked.connect(lambda: self.btn_select_directory_pressed('still'))
                 

        self.label_move_dir = QLabel("Directorio movimiento")
        self.input_move_dir = QLineEdit()
        self.button_move_dir = QPushButton()
        self.button_move_dir.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE)
        self.button_move_dir.setFixedSize(20,15) 
        self.button_move_dir.clicked.connect(lambda: self.btn_select_directory_pressed('move'))
       
        
        #-- Add them to a HORIZONTAL layout
        self.layout_still_dir = QHBoxLayout() # Horizontal layout
        self.layout_still_dir.addWidget(self.label_still_dir)
        self.layout_still_dir.addWidget(self.input_still_dir)
        self.layout_still_dir.addWidget(self.button_still_dir)
       
        #-- Add them to a HORIZONTAL layout
        self.layout_move_dir = QHBoxLayout() # Horizontal layout
        self.layout_move_dir.addWidget(self.label_move_dir)
        self.layout_move_dir.addWidget(self.input_move_dir)
        self.layout_move_dir.addWidget(self.button_move_dir)
       
        self.csv_conversion = QVBoxLayout()
        self.csv_conversion.addLayout(self.layout_still_dir)
        self.csv_conversion.addLayout(self.layout_move_dir)
        
        #-- Create a groubox
        self.main_group_box0 = QGroupBox()
        # -- Name groupbox
        self.main_group_box0.setTitle("Conversión csv")
        #-- Add to layout to groupbox
        self.main_group_box0.setLayout(self.csv_conversion)
        # self.main_group_box0.setLayout(self.layout_move_dir)
           
    
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.modello_text = QLineEdit()
        self.modello_text.setReadOnly(True)
        self.orient_label = QLabel("Modelo osim de entrada")
        self.orient_label.setStyleSheet("QLabel {color : black}")
        self.orient_button = QPushButton()
        self.orient_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.orient_button.setFixedSize(20,15) 
        self.orient_button.clicked.connect(lambda: self.btn_select_file_pressed('*.osim'))
        # Add widgets to a HORIZONTAL layout
        self.orient_first_line_layout = QHBoxLayout()
        self.orient_first_line_layout.addWidget(self.orient_label)
        self.orient_first_line_layout.addWidget(self.modello_text)
        self.orient_first_line_layout.addWidget(self.orient_button)
       
        self.orient_layout = QVBoxLayout()
        self.orient_layout.addLayout(self.orient_first_line_layout)
        # self.orient_layout.addLayout(self.orient_second_line_layout)
        # self.orient_layout.addLayout(self.orient_third_line_layout)

        # -- Create a groupbox
        self.main_group_box1 = QGroupBox()
        # -- Name groupbox
        self.main_group_box1.setTitle("Posicionamiento")
        # -- Add layout to groupbox
        self.main_group_box1.setLayout(self.orient_layout)


        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.placement1_label = QLabel("Align IMU (name, axis)")
        self.placement1_combo_name = QComboBox()
        self.placement1_combo_axis = QComboBox()
        self.placement1_combo_axis.addItems(["x", "y", "z", "-x", "-y", "-z"])

        self.placement_first_line =  QHBoxLayout()
        self.placement_first_line.addWidget(self.placement1_label)                                         
        self.placement_first_line.addWidget(self.placement1_combo_name)                                         
        self.placement_first_line.addWidget(self.placement1_combo_axis)                                         

        
        self.main_layout2 = QVBoxLayout()
        self.main_layout2.addLayout(self.placement_first_line)
        
        # -- Create a groupbox
        self.main_group_box2 = QGroupBox()
        # -- Name groupbox
        self.main_group_box2.setTitle("IMU Placement/Heading Correction (Optional)")
        # -- Add layout to groupbox
        self.main_group_box2.setLayout(self.main_layout2)



        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.runbutt_button_run = QPushButton("Ejecutar")
        self.runbutt_button_close = QPushButton("Cerrar")
        # self.runbutt_button_save = QPushButton("Save")
        
        self.runbutt_button_run.setStyleSheet(GLOBAL_BUTTON_STYLE) 
        self.runbutt_button_close.setStyleSheet(GLOBAL_BUTTON_STYLE)
        # self.runbutt_button_save.setStyleSheet(GLOBAL_BUTTON_STYLE)
        
        self.runbutt_button_run.setFixedSize(100,25) 
        self.runbutt_button_close.setFixedSize(100,25) 
        # self.runbutt_button_save.setFixedSize(100,25) 
        
        
        self.runbutt_button_run.clicked.connect(self.run_one_click)
      
        
        self.runbutt_button_close.clicked.connect(self.close) 
        # self.runbutt_button_save.clicked.connect(self.save) 
    
        self.runbutt_first_line =  QHBoxLayout()
        self.runbutt_first_line.addWidget(self.runbutt_button_run)                                         
        self.runbutt_first_line.addWidget(self.runbutt_button_close)                                         
        # self.runbutt_first_line.addWidget(self.runbutt_button_save)   
                                      
          
        self.main_layout3 = QVBoxLayout()
        self.main_layout3.addLayout(self.runbutt_first_line)

        # -- Create groupbox
        self.main_group_box3 = QGroupBox()
        
        # -- Name groupbox
        self.main_group_box3.setStyleSheet("padding:0; margin:0; border:none;") # width: 20px;height: 20px;
        # -- Add layout to groupbox
        self.main_group_box3.setLayout(self.main_layout3)
        
        
        
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.input_model_label = QLabel("Modelo calibrado")
        self.input_model_text_input = QLineEdit()
        self.input_model_button = QPushButton()
        self.input_model_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.input_model_button.setFixedSize(20,15) 
        self.input_model_button.clicked.connect(lambda: self.btn_select_file_pressed("*.osim"))
                
        self.input_model_zero_line_layout = QHBoxLayout()
        self.input_model_zero_line_layout.addWidget(self.input_model_label)
        self.input_model_zero_line_layout.addWidget(self.input_model_text_input)
        self.input_model_zero_line_layout.addWidget(self.input_model_button)
  
        self.input_model_layout_00 = QVBoxLayout()
        self.input_model_layout_00.addLayout(self.input_model_zero_line_layout)
       
        # -- Create a groupbox
        self.main_group_box00 = QGroupBox()
        # -- Add layout to groupbox
        self.main_group_box00.setLayout(self.input_model_layout_00)
  
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.iktrial_label = QLabel("Archivo de orientación del sensor (cuaterniones)")
        
        self.iktrial_zero_line_layout = QHBoxLayout()
        self.iktrial_zero_line_layout.addWidget(self.iktrial_label)
       
        
        self.iktrial_data_input = QLineEdit()
        self.iktrial_data_input_button = QPushButton()
        self.iktrial_data_input_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.iktrial_data_input_button.setFixedSize(20,15)
        self.iktrial_data_input_button.clicked.connect(lambda: self.btn_select_file_pressed("*.sto"))
        
        
        self.iktrial_visualize_checkbox = QCheckBox("Visualizar CI?")
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_data_input_button2 = QPushButton()
        # self.iktrial_data_input_button2.setFixedSize(110,25)
        # self.iktrial_data_input_button2.setText('Weights...')
        # self.iktrial_data_checkbox = QCheckBox()
        # self.iktrial_data_checkbox.setText('Report orientation errors')
        
        self.iktrial_label_time_range = QLabel("Rango de tiempo:")
        self.iktrial_input_from = QLineEdit("-1")
        self.iktrial_label_to = QLabel("to")
        self.iktrial_input_to = QLineEdit("-1")
        self.iktrial_max_length = QLabel("Rango de tiempo máximo:")
    
        self.iktrial_first_line_layout = QHBoxLayout()
        # self.iktrial_first_line_layout.addWidget(self.iktrial_data_input)
        # self.iktrial_first_line_layout.addWidget(self.iktrial_data_input_button)
        
        self.iktrial_first_and_a_half_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_max_length)
        self.iktrial_first_and_a_half_line_layout.addStretch()
        self.iktrial_first_and_a_half_line_layout.addWidget(self.iktrial_visualize_checkbox)
        
        # TO BE ADDED AT A LATER DATE
        # self.iktrial_second_line_layout = QHBoxLayout()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_input_button2)
        # self.iktrial_second_line_layout.addStretch()
        # self.iktrial_second_line_layout.addWidget(self.iktrial_data_checkbox)
        
        self.iktrial_third_line_layout = QHBoxLayout()
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_time_range)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_from)
        self.iktrial_third_line_layout.addWidget(self.iktrial_label_to)
        self.iktrial_third_line_layout.addWidget(self.iktrial_input_to)
        # self.iktrial_third_line_layout.addWidget(self.iktrial_max_length)
        
        self.choose_model_file_layout_1 = QVBoxLayout()
        # self.choose_model_file_layout_1.addLayout(self.iktrial_zero_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_line_layout)

        # TO BE ADDED AT A LATER DATE
        # self.choose_model_file_layout_1.addLayout(self.iktrial_second_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_third_line_layout)
        self.choose_model_file_layout_1.addLayout(self.iktrial_first_and_a_half_line_layout)
  
        # -- Create a groupbox
        self.main_group_box11 = QGroupBox()
        # -- Name groupbox
        self.main_group_box11.setTitle("Cinemática inversa")
        # -- Add layout to groupbox
        self.main_group_box11.setLayout(self.choose_model_file_layout_1)
  
        #------------------------------------------------------------------------------
        # Define 'Q' widgets
        self.output_motion_text = QLineEdit()
        self.output_motion_text.setReadOnly(True)
        self.orient_label = QLabel("Directorio de salida")
        self.orient_label.setStyleSheet("QLabel {color : black}")
        self.orient_button = QPushButton()
        self.orient_button.setStyleSheet(GLOBAL_BUTTON_DIRECTORY_STYLE) # width: 20px;height: 20px;
        self.orient_button.setFixedSize(20,15) 
        self.orient_button.clicked.connect(lambda: self.btn_select_directory_pressed('output'))
        # Add widgets to a HORIZONTAL layout
        self.orient_first_line_layout = QHBoxLayout()
        self.orient_first_line_layout.addWidget(self.orient_label)
        self.orient_first_line_layout.addWidget(self.output_motion_text)
        self.orient_first_line_layout.addWidget(self.orient_button)
       
        self.orient_layout = QVBoxLayout()
        self.orient_layout.addLayout(self.orient_first_line_layout)
        # self.orient_layout.addLayout(self.orient_second_line_layout)
        # self.orient_layout.addLayout(self.orient_third_line_layout)

        # -- Create a groupbox
        self.main_group_box33 = QGroupBox()
        # -- Name groupbox
        self.main_group_box33.setTitle("Salir")
        # -- Add layout to groupbox
        self.main_group_box33.setLayout(self.orient_layout)
  
       
        # -- CREATE A VERTICAL LAYOUT TO ACCOMODATE ALL THE GROUPBOXES
        self.outer_main_layout = QVBoxLayout()
        self.outer_main_layout.addWidget(self.main_group_box0)
        self.outer_main_layout.addWidget(self.main_group_box1)

        # self.outer_main_layout.addWidget(self.main_group_box2)
        # self.outer_main_layout.addWidget(self.main_group_box00)
        self.outer_main_layout.addWidget(self.main_group_box11)
        self.outer_main_layout.addWidget(self.main_group_box33)
        self.outer_main_layout.addWidget(self.main_group_box3)
       
        
        # POST-AMBLE???!!!
        self.setLayout(self.outer_main_layout)
        layout = QHBoxLayout()
        widget = QWidget()
        widget.setLayout(layout)
    
    
    
    
    
    
    def run_one_click(self):
        if (self.input_still_directory is None) or (self.input_move_directory is None) or ( self.output_directory is None):
            print("Missing field")
            return
       
        try:
            self.get_min_rows_cvss(self.input_still_directory, 'still')
        except Exception as err:
            logging.critical(err)
            print("\tWARNING: Error: The system cannot find the path specified: '' -> get_min_rows_cvss")
            return
        try:        
            self.get_min_rows_cvss(self.input_move_directory, 'move')
        except Exception as err:
            logging.critical(err)
            print("\tWARNING: Error: The system cannot find the path specified: '' -> get_min_rows_cvss")
            return
        
        if len(os.listdir(self.input_still_directory)) != len(os.listdir(self.input_move_directory)):
            # error_dialog = QtWidgets.QErrorMessage()
            # error_dialog.showMessage('Oh no!')
            # error_dialog.setWindowFlag(QtCore.Qt.WindowStaysOnTopHint, True)
            # error_dialog.exec_()
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Critical)
            msg.setWindowIcon(QtGui.QIcon('./resources/images/dot.png'))
            msg.setText("Número desigual de archivos csv en directorios quieto/movimiento")
            # msg.setInformativeText('More information')
            msg.setWindowFlag(QtCore.Qt.WindowStaysOnTopHint, True)
            msg.setWindowTitle("AVISO")
            msg.exec_()
            return
                  
        self.create_opensim('still')
        self.create_opensim('move')
        self.run_calibrate()
        
        
             
    def btn_select_directory_pressed(self, sendingtag):
        
        options = QFileDialog.Options()
        options |= QFileDialog.DontUseNativeDialog
        
        
        
        if sendingtag == 'still' or sendingtag == 'move':
            dr = './data/Two_arm_test/Two_arm_test'
        else:
            dr = './data/testdirs'
        
        
        path = QFileDialog.getExistingDirectory(self, "Seleccionar directorio", './datos/ejemplos/', options=options)
        
        if sendingtag == 'still':
            self.input_still_dir.setText(path)
            self.input_still_directory = path
        elif sendingtag == 'move':
            self.input_move_dir.setText(path)
            self.input_move_directory = path
            if not path:
                print("\tWARNING: Error: empty list 'paths'")
                return
            self.get_min_rows_cvss(self.input_move_directory, 'move')
        elif sendingtag == 'output':
            self.output_directory = path
            # print(self.output_directory)
            self.output_motion_text.setText(self.output_directory)
            
            
    def btn_save_file_pressed(self):
        name = QFileDialog.getSaveFileName(self, 'Guardar archivo', "", "Archivos motion de OpenSIM (*.mot)")
        self.output_motion_name = name[0]
        # print(self.output_motion_name)
        self.output_motion_text.setText(self.output_motion_name)
       
    def get_min_rows_cvss(self, directory, sendingtag):
        filelist = os.listdir(directory)
        # Long-winded way of finding minimum number of rows
        readFiles = []
        for z in filelist:
            # print(directory + '/' + z)
            readFiles.append(len(pd.read_csv(directory + '/' + z,skiprows=11)));
            minRows = min(readFiles)
            # print("combined data frame shape", minRows)    
        if sendingtag == 'still':
            self.minRows_still = minRows
            self.filelist_still = filelist
        elif sendingtag == 'move':
            self.minRows_move = minRows
            self.filelist_move = filelist
            self.minRecordingLengthSecs = (self.minRows_move/60.00)
            self.iktrial_max_length.setText("Rango de tiempo máximo:   " + str(round(self.minRecordingLengthSecs,2)) + 's') 
            
   
    def create_opensim(self, sendingtag):
              
       if sendingtag == 'still':
           minRows = self.minRows_still
           filelist = self.filelist_still
           path = self.input_still_directory
           sdtag = 'quieto' 
       elif sendingtag == 'move':
           minRows = self.minRows_move
           filelist = self.filelist_move
           path = self.input_move_directory
           sdtag = 'movimiento'
        ## FIX THIS. It is incorrect.
       # paths = self.paths
       # minRows = self.minRows
       # minRecordingLengthSecs = self.minRecordingLengthSecs
       
       # save_path = QFileDialog.getSaveFileName(self, "Export","","Storage Files (*.sto)")[0]
       
       # if save_path:
           
       # Initialize the values
       column_names = ["time"]
       total_data = []
        
       filelist = [ filename for filename in filelist if filename.endswith('.csv') ]
        
       # Find file names        
       for i in filelist:   
                 
            # # Retrieve filename
            # filename = i.split('/')[-1].replace(" ","_")
            # print(i.split('/')[-1])
            # print(path + '/' + i)
            # self.ui.txt_debugText.insertPlainText("\r" + filename )
            
            df = pd.read_csv(path + '/' + i,header=10)
            data = df.loc[0:minRows][['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']]
         
            total_data.append(data)    
            # print(data.head)
            # paths(i).split('_')[0]
            
            # Extract data rate
            df1 = pd.read_csv(path + '/' + i, nrows=9,skiprows = 1,on_bad_lines='skip')
            fs = df1.iloc[[3],[1]].to_string()[-4:-2]
            # print(fs)
            
            original_imu_name =df1.columns[1].replace(" ","_").lower()
            # print(" --- original name from csv:", original_imu_name)
                       
            match original_imu_name:
                case "ante_brazo_derec" | "ante_brazo_derecho":
                    new_imu_name = 'radius_r_imu'   
                    column_names.append(new_imu_name)
                    # print("radius_r_imu")
                case "ante_brazo_izq" | "ante_brazo_izquierdo":
                    new_imu_name = 'radius_l_imu'
                    column_names.append(new_imu_name)
                    # print("radius_l_imu")
                case "brazo_derec" | "brazo_derecho":
                    new_imu_name = 'humerus_r_imu'
                    column_names.append(new_imu_name)
                    # print("humerus_r_imu")
                case "brazo_izq" | "brazo_izquierdo":
                    new_imu_name = 'humerus_l_imu'
                    column_names.append(new_imu_name)
                    # print("humerus_l_imu")
                case "pecho":
                    new_imu_name = 'torso_imu'
                    column_names.append(new_imu_name)
                    # print("torso_imu")
                case     _:
                    new_ime_name =  '__error__'
                    print("__error__")
                        
                                 
                    
            # print(" --- new name for .sto file", new_imu_name)
            # print(column_names)
            
        
       combined_df = pd.concat(total_data, axis=1) 
       # print("combined data frame shape", combined_df.shape)  
                
       # Create time vector - this is a bit of a bodge at the moment
       tmp_time = np.arange(0, minRows, 0.0167)
       time = tmp_time[0:minRows]
       timedf = pd.DataFrame(time, columns=['time'])
       DF = pd.concat([timedf,combined_df],axis=1)
       
       # Write file
       fnmae  = open(self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + sdtag + '.sto' , "w")
       fnmae.write("DataRate=60.00\n")
       fnmae.write("DataType=Quaternion\n")
       fnmae.write("version=3\n")
       fnmae.write("OpenSimVersion=4.5\n")
       fnmae.write("endheader\n")
       separator = "\t"
       column_names = separator.join(column_names)
       fnmae.write(column_names)
       fnmae.write("\n")
       
       # For each row minus 1
       for i in range (len(DF) - 1):
           for z in range (0, (len(filelist)*4) + 1):
               if z % 4 == 0 and z < len(filelist)*4:
                   fnmae.write(str(DF.iloc[i,z]) + "\t")
               elif z == len(filelist*4):
                   fnmae.write(str(DF.iloc[i,z]) + "")
               else:
                   fnmae.write(str(DF.iloc[i,z]) + ",")
           # fnmae.seek(-1, os.SEEK_END)
           # fnmae.truncate()
           fnmae.write("\n")
           
       fnmae.close()       
       # self.populate_plotting_dropdown(DF) 
       
    
    def calibrate_complete(self):
        self.thread.quit()
        self.thread.wait()
        # self.runbutt_button_run.setEnabled(True)
        # print("calibrate complete")
      
    def text_changed(self, s): # s is a str
        # print(s)
        # print("CHECK WHY THIS IS HERE")
        pass
    
    def btn_select_file_pressed(self, file_extension):
        # self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./data/MODELS\Model90_1_snapshots", file_extension )[0]
        
        self.paths = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/", file_extension )[0]
        
        if not self.paths:
            print("\tWARNING: Error: empty list 'paths'")
            return 
                       
        self.filename = self.paths[0].split('/')[-1]
        # Sanity check
        # print(self.paths[0])
        
        # Here we're just reflecting the choice in the relevant text box
        if file_extension == "*.osim":
            # Name in open dialog
            self.modello_text.setText(self.paths[0])
            # Set model path
            self.model_name_path = self.paths[0]
        # else:
            # self.orient_text.setText(self.paths[0])
            # self.orientation_file_path = self.paths[0]
            # # this should return a list that we can use to populate the 
            # self.placement1_combo_name.addItems(ApplicationWindow.read_sto_header(self.paths[0]))
            # print('BOO!')
        # return self.filename
       
        
        # self.ui.txt_debugText.insertPlainText("\r" + "Loaded files:" )
        
        # for i in self.paths:   
        #     # Retrieve filename
        #     filename = i.split('/')[-1].replace(" ","_")
        #     print(i.split('/')[-1])
        #     print(filename)
        #     # self.ui.txt_debugText.insertPlainText("\r" + filename )
        
        #     ## MAKING EVERYTHING GLOBAL --- FIX ---
        #     # self.paths = paths
        #     self.readFiles = readFiles
        #     self.minRows = minRows
        #     self.minRecordingLengthSecs = math.floor((minRows/60.00))
        #     print("min rec len", self.minRecordingLengthSecs)   
        
        
        
        
        
        
        
        
        
        # # Here we're just reflecting the choice in the relevant text box
        # if file_extension == "*.osim":
        #     # Name in open dialog
        #     self.model_input.setText(self.paths[0])
        #     # Set model path
        #     self.model_name_path = self.paths[0]
        # else:
        #     self.orient_text.setText(self.paths[0])
        #     self.orientation_file_path = self.paths[0]
        #     # this should return a list that we can use to populate the 
        #     self.placement1_combo_name.addItems(ApplicationWindow.read_sto_header(self.paths[0]))
    
    

    def save(self):
        save_path = QFileDialog.getSaveFileName(self, "Save osim","","opensim (*.osim)")[0]
        self.model.printToXML(save_path)
           
    def run_calibrate(self): 
        # print('run_calibrate')  
        self.runbutt_button_run.setEnabled(False)
        # # self.thread.start()
        # # self.runbutt_button_run.setEnabled(False)
        
        worker_calibrate = Worker(self.calibrate_process_thread)
        self.prnt_thrdpl.start(worker_calibrate)
        worker_calibrate.signals.result.connect(self.calibrate_thread_finished)
        # print(self.prnt_thrdpl)
        
    def calibrate_process_thread(self):
        self.model_calibrated = opensense_calibrate_model(self,  self.model_name_path, self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + 'quieto.sto', ['-90', '0', '0'],'torso_imu', 'z')
        # time.sleep(1)
        return self.model_calibrated
    
    def calibrate_thread_finished(self,s):
        # self.runbutt_button_run.setEnabled(True)
        # print("thread finished")
        # print(self.model_calibrated)
        self.model_calibrated.printToXML(self.output_directory + '/' +  self.output_directory.split('/')[-1] + '_modelo_calibrado.osim')
        # print("Calibrate complete")
        self.runIK()
        
    def runIK(self): 
        self.runbutt_button_run.setEnabled(False)
        worker = Worker(self.process_thread)
        self.prnt_thrdpl.start(worker)
        worker.signals.result.connect(self.thread_finished)
        
        # self.thread.start()   
        # self.model = opensense_orientation_tracking(self, self.model_name_file_path, self.iktrial_orientation_file_path, [self.orient3_combo_X.currentText(), self.orient3_combo_Y.currentText(), self.orient3_combo_Z.currentText()], str(self.iktrial_input_from.text()), str(self.iktrial_input_to.text()),self.output_data_file_path, self.iktrial_visualize_checkbox.isChecked()) 
    def process_thread(self):
        
        print(self.output_directory + '/' + self.output_directory.split('/')[-1])
        
        # self.model = opensense_orientation_tracking(self, self.output_directory + '/' +  self.output_directory.split('/')[-1] + '_modelo_calibrado.osim', self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + 'movimiento.sto', ['-90', '0', '0'], str(self.iktrial_input_from.text()), str(self.iktrial_input_to.text()), self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + 'archivo_de_movimiento.mot', self.iktrial_visualize_checkbox.isChecked(), str(round(self.minRecordingLengthSecs,2)), self.output_directory) 
        opensense_orientation_tracking(self, self.output_directory + '/' +  self.output_directory.split('/')[-1] + '_modelo_calibrado.osim', self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + 'movimiento.sto', ['-90', '0', '0'], str(self.iktrial_input_from.text()), str(self.iktrial_input_to.text()), self.output_directory + '/' + self.output_directory.split('/')[-1] + '_' + 'archivo_de_movimiento.mot', self.iktrial_visualize_checkbox.isChecked(), str(round(self.minRecordingLengthSecs,2)), self.output_directory) 
        self.imported_MOT = pd.read_csv(self.output_directory + '/' + 'ik_' + self.output_directory.split('/')[-1] + '_' + 'movimiento.mot', skiprows=6,sep='\t')
        # print(self.output_directory + '/')
        # print(self.imported_MOT)
        self.imported_MOT.to_csv(self.output_directory + '/'  + self.output_directory.split('/')[-1] + 'movimiento.csv', sep=',')
       
        
    def thread_finished(self, s):
        # print("IK thread finished")
        self.runbutt_button_run.setEnabled(True)
        
        # print(s)
        # procesamiento


# class MyFigureCanvas(FigureCanvas, anim.FuncAnimation):
    # '''
    # This is the FigureCanvas in which the live plot is drawn.

    # '''
    # def __init__(self, x_len:int, y_range:List, interval:int) -> None:
        # '''
        # :param x_len:       The nr of data points shown in one plot.
        # :param y_range:     Range on y-axis.
        # :param interval:    Get a new datapoint every .. milliseconds.

        # '''
        # FigureCanvas.__init__(self, mpl_fig.Figure())
        # # Range settings
        # self._x_len_ = x_len
        # self._y_range_ = y_range

        # # Store two lists _x_ and _y_
        # x = list(range(0, x_len))
        # y = [0] * x_len
        
        # # Store a figure and ax
        # self._ax_  = self.figure.subplots()
        # self._ax_.set_ylim(ymin=self._y_range_[0], ymax=self._y_range_[1])
        # self._line_, = self._ax_.plot(x, y)
        # self._ax_.spines['top'].set_visible(False)
        # self._ax_.spines['bottom'].set_visible(False)
        # self._ax_.spines['right'].set_visible(False)
        # self._ax_.get_xaxis().set_visible(False)

        # # Call superclass constructors
        # anim.FuncAnimation.__init__(self, self.figure, self._update_canvas_, fargs=(y,), interval=interval, blit=True)
        # return

    # def _update_canvas_(self, i, y) -> None:
        # '''
        # This function gets called regularly by the timer.

        # '''
        # y.append(round(get_next_datapoint(), 2))     # Add new datapoint
        # # if ApplicationWindow.MBIENT_DEVICE:
            # # y.append(round(self.Mbstates.ax[0], 2))     # Add new datapoint
        # # else:
            # # y.append(round(get_next_datapoint(), 2))  
        # y = y[-self._x_len_:]                        # Truncate list _y_
        # self._line_.set_ydata(y)
        # return self._line_,


# def get_next_datapoint():
    # #print("Get data point")
    # # return ApplicationWindow.SocketFloat

    # #return float(12.0)
    # return 100*ApplicationWindow.MbientFloat

#---#---#---#---#---#---#---#---#---#---#---#---#---#---#---#---#---#---#---#--
# from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg, NavigationToolbar2QT as NavigationToolbar


class MplCanvas(FigureCanvasQTAgg):
# This needs to be modified to include the BMC logo
    def __init__(self, parent=None, width=6, height=6, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = fig.add_subplot(111)   
        fig.tight_layout()
        super(MplCanvas, self).__init__(fig)
    
    

class ApplicationWindow(QtWidgets.QMainWindow):
    
    try:
        #-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#
        # SIMPLE RUNTIME STORAGE OF LAST VISITED DIRECTORY
        #-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#-#
        
        #test utilities loaded
        util.load_confirmation()
        
        # Variable to graph line M5 IMU output
        # SocketFloat = 0
        # MbientFloat = 0
        # client = SimpleUDPClient("127.0.0.1", 3001)
               
        def __init__(self): 
            super(ApplicationWindow, self).__init__()
            
            # Bring window to front
            self.activateWindow()      
            print("----------------------------------")
            print('VERSION NUMBER:  ' + VERSIONNUMBER)
            print('BUILD NUMBER:  ' + BUILDNUMBER) 
            print('GITREVHEAD:  ' + GITREVHEAD)
            print('VERSION NAME:  ' + VERSIONNAME)
            print('FRIENDLY VERSION NAME:  ' + FRIENDLYVERSIONNAME)
            print("----------------------------------")
            
            
            
            # Set up Multithread Pool
            self.threadpool = QThreadPool()
            print('Multithreading with maximum %d threads' % self.threadpool.maxThreadCount())
            
            # Set up ui stuff from import
            self.ui = Ui_MainWindow()
            self.ui.setupUi(self)
                   
            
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
            logging.info("Multithreading with maximum %d threads" % self.threadpool.maxThreadCount())
            
            
            
            
            
            self.setWindowFlag(Qt.WindowMaximizeButtonHint) 
            self.setWindowFlag(Qt.WindowMinimizeButtonHint)
            self.showMaximized()
            # self.ui.limits.setVisible(False)
                  
            self.workingTitleText = FRIENDLYVERSIONNAME
            self.setWindowTitle(self.workingTitleText)
            # self.setWindowIcon(QtGui.QIcon('./artwork/icons/B_trans.png'))
            self.setWindowIcon(QtGui.QIcon('./resources/images/B_trans.png'))
               
            
            # Set right-hand layout
            self.lyt = QtWidgets.QVBoxLayout()
            # self.lytt = QtWidgets.QVBoxLayout()
            
            # Add the graph
            self.ui.form_btm_graph.setLayout(self.lyt)
                 
            
            #2. Place the matplotlib figure
            self.myFigTop = MplCanvas(width=4, height=5.1, dpi=100)
          
            # self.myFigTop.axes.plot([0,1,2,3,4], [10,1,20,3,40])
            # self.setCentralWidget(self.myFigTop)
            
            
            # rect = patches.Rectangle((0, 0.1), 1, 0.2, linewidth=1, edgecolor='r', facecolor='none')
            # self.myFigTop.axes.add_patch(rect)
    
            
            # Create toolbar, passing canvas as first parament, parent (self, the MainWindow) as second.
            self.toolbar = NavigationToolbar(self.myFigTop, self)
            
            layout = QtWidgets.QVBoxLayout()
            self.lyt.addWidget(self.toolbar)
            # self.lyt.addItem(QSpacerItem(0, 100, QSizePolicy.Maximum, QSizePolicy.Expanding))      
            self.lyt.addWidget(self.myFigTop)
            
            self.toolbar.setVisible(False)        
            self.myFigTop.setVisible(False)
          
            # self, parent=None, width=5, height=4, dpi=100
            
            #3. Show
            # self.show()
            
            # self.setWindowIcon(QIcon('./artwork/icon/bmc_logo_small.png'))  
          
            # File path variable
            self.file_path = None
            
            # Custom GUI setup
            gui.setup(self)
            
            # Setup GUI elements
            # self.ui.btn_export_data_csv.setStyleSheet(GLOBAL_BUTTON_STYLE)
    
            self.ui.btn_one_button.setStyleSheet(ONE_CLICK_BUTTON_STYLE)                
            
            with QtCore.QSignalBlocker(self.ui.tgl_arriba_rDa):
                self.ui.tgl_arriba_rDa.setChecked(True)
            with QtCore.QSignalBlocker(self.ui.tgl_abajo_rDa):
                self.ui.tgl_abajo_rDa.setChecked(True)
    
    
            # Enter participant ID text field
            # self.ui.lne_participantID.textChanged.connect(self.assign_participantID)
            
            # Set folder for saving data
            if not os.path.isdir('./datos/'):
                    os. mkdir('./datos/')
                    print("./datos/ directory does not exist. Creating it ... ")
            self.fullFilePath = './datos/'
            #self.sessionSaveName = ''
            
            # if not os.path.isfile('motus.log'):
            #         os. mkdir('motus.log')
            #         # print("./datos/ directory does not exist. Creating it ... ")
            # self.logPath = 'motus.log'
                
            
            # Configure logging to write to a file, appending new logs to it
            # logging.basicConfig(filename='example.log', level=logging.INFO, filemode='a', format='%(asctime)s - %(levelname)s - %(message)s')
            
            
            # with open('motus.log', 'w') as f:
            #     sys.stdout = f
                # print(datetime.now().strftime("%m_%d_%Y_%H_%M_%S"))
            
                
            
            
            
            
     
            # DISABLE ALL GROUPBOXES ON STARTUP
            self.ui._graficando_variables_.setEnabled(False)
            self.ui._graficando_variables_.setStyleSheet("QGroupBox::title{ color: gray }")
            self.ui._graficando_tab_.setEnabled(False)
            self.ui._limites_de_eje_.setEnabled(False)
            self.ui._limites_de_eje_.setStyleSheet("QGroupBox::title{ color: gray }")
            self.ui._limites_de_rango_.setEnabled(False)
            self.ui._limites_de_rango_.setStyleSheet("QGroupBox::title{ color: gray }")
    
            self.ui.btn_reset_x_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE_DISABLED)
            self.ui.btn_reset_y_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE_DISABLED)
            self.ui.btn_reset_arriba.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE_DISABLED)
            self.ui.btn_reset_abajo.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE_DISABLED)
            
            self.toggle_graficando_anotaciones(False)
                  
            
            
            
           
    
            
    
        
            # Set Recording data
            # self.REC_BT = False
            # self.REC_VIDEO = False
            # self.ui.btn_start_record.setEnabled(False)
            # self.BT_DEVICE_CONNECTED = False
            # self.VIDEO_DEVICE_CONNECTED = False
            # self.MBIENT_DEVICE = False
          
            # Set up test plots
            ########################## https://stackoverflow.com/questions/53157230/embed-a-matplotlib-plot-in-a-pyqt5-gui
            
            # self.lyt = QtWidgets.QVBoxLayout()
            # self.lytt = QtWidgets.QVBoxLayout()
            # self.ui.form_btm_graph.setLayout(self.lyt)
            
            # #2. Place the matplotlib figure
            # self.myFigTop = MyFigureCanvas(x_len=200, y_range=[-200, 200], interval=200)
            # self.lyt.addWidget(self.myFigTop)
    
            # #3. Show
            # self.show()
            
            # return
        
        
        # def start_device(self):
            # print("start device")
     
        # def open_file(self, file_extension, output_text): #, output_text
            # # global file_path
            # self.file_path
            # path = QFileDialog.getOpenFileName(self, "Open", "./", "*" + file_extension)[0]
            # if path:
                # output_text.setPlainText(open(path).read())
                # self.file_path = path
            # return self.file_path # I DON'T THINK THIS IS GOOD PRACTICE
        
        # def save(self, file_type):
            # if self.file_path is None:
                # self.save_as(file_type)
            # else:
                # with open(self.file_path + "." + file_type, "w") as f:
                    # f.write(self.ui.txt_debugText.toPlainText())
                # self.ui.txt_debugText.document().setModified(False)
    
        # def save_as(self, file_type):
            # # global file_path
            # path = QFileDialog.getSaveFileName(self, "Save As")[0]
            # if path:
               # self.file_path = path
         
               # self.save(file_type)           
    
    
        def toggle_graficando_anotaciones(self, toggleflag):
            
            self.ui.lbl_texto_de_flecha.setEnabled(toggleflag)
            self.ui.led_flecha_arriba.setEnabled(toggleflag)
            
            
            self.ui.lbl_text_size_top_arrow.setEnabled(toggleflag)
            self.ui.spb_size_top_arrow_text.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_x.setEnabled(toggleflag)
            self.ui.dsb_x_pos_arrow_top.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_Y_cabeza.setEnabled(toggleflag)
            self.ui.dsb_length_arrow_top.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_y_cola.setEnabled(toggleflag)
            self.ui.dsb_y_pos_arrow_top.setEnabled(toggleflag)
            
            self.ui.lbl_large_de_line_arriba.setEnabled(toggleflag)
            self.ui.led_arrow_size_top.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_abajo.setEnabled((toggleflag))
            
            self.ui.lbl_texto_de_flecha_abajo.setEnabled(toggleflag)
            self.ui.led_flecha_abajo.setEnabled(toggleflag)
            
            self.ui.lbl_text_size_bottom_arrow.setEnabled(toggleflag)
            self.ui.spb_size_bottom_arrow_text.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_x_abajo.setEnabled(toggleflag)
            self.ui.dsb_x_pos_arrow_bottom.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_y_cola_abajo.setEnabled(toggleflag)
            self.ui.dsb_length_arrow_bottom.setEnabled(toggleflag)
            
            self.ui.lbl_posicion_de_la_flecha_Y_cabeza_abajo.setEnabled(toggleflag)
            self.ui.dsb_y_pos_arrow_bottom.setEnabled(toggleflag)
    
            self.ui.lbl_large_de_line_abajo.setEnabled(toggleflag)
            self.ui.led_arrow_size_bottom.setEnabled(toggleflag) 
      
        def flechas_state_changed(self):
            if self.ui.cbx_show_flecha.isChecked():
              self.toggle_graficando_anotaciones(True)
            else:
             self.toggle_graficando_anotaciones(False)
       
        
        @staticmethod  
        def read_sto_header(path_to_sto):
            hr = pd.read_csv(path_to_sto, nrows=1, header = 5,sep = '\t')
            return hr.drop('time', axis=1)
            
        def load_dot_csv(self):
            # TODO -> VECTORIZE
            
            # SANITY CHECK - DELETE
            # print("load dot csv")
            
            # self.file_path
            
            # Prompt user for paths
            try:
                paths = QFileDialog.getOpenFileNames(self, "Open", "./data", "*.csv" )[0]
            except:
                paths = QFileDialog.getOpenFileNames(self, "Open", "./datos/", "*.csv" )[0]
            # Long-winded way of finding minimum number of rows
            readFiles = []
            for z in paths:
                readFiles.append(len(pd.read_csv(z,skiprows=11)));
                minRows = min(readFiles)
                # print("combined data frame shape", minRows)
            
            # self.ui.txt_debugText.insertPlainText("\r" + "Loaded files:" )
            
            for i in paths:   
                # Retrieve filename
                filename = i.split('/')[-1].replace(" ","_")
                # print(i.split('/')[-1])
                # print(filename)
                # self.ui.txt_debugText.insertPlainText("\r" + filename )
            
                ## MAKING EVERYTHING GLOBAL --- FIX ---
                self.paths = paths
                self.readFiles = readFiles
                self.minRows = minRows
                self.minRecordingLengthSecs = math.floor((minRows/60.00))
                # print("min rec len", self.minRecordingLengthSecs)
                
        def load_metawear_csv(self):  
            # print("load metawear csv")
            
            # Prompt user for paths
            paths = QFileDialog.getOpenFileNames(self, "Abrir", "C:\\Users\\Scott\\Dropbox\\__PROJECTS__\\metawear_openSIM", "*.csv" )[0]
            
            # Long-winded way of finding minimum number of rows
            readFiles = []
            for z in paths:
                readFiles.append(len(pd.read_csv(z)));
                minRows = min(readFiles)
            
            # print("combined data frame shape", minRows)
            
            # self.ui.txt_debugText.insertPlainText("\r" + "Loaded files:" )
            
            for i in paths:   
                # Retrieve filename
                filename = i.split('/')[-1].replace(" ","_")
                # print(i.split('/')[-1])
                # print(filename)
                # self.ui.txt_debugText.insertPlainText("\r" + filename )
            
                ## MAKING EVERYTHING GLOBAL --- FIX ---
                self.pathsMW = paths
                self.readFilesMW = readFiles
                self.minRowsMW = minRows
                self.minRecordingLengthSecsMW = math.floor((minRows/60.00))
                # print("min rec lenMW", self.minRecordingLengthSecsMW)
         
            
        def create_opensim(self, file_type):
            
            # print("create opensim")
                    
            ## FIX THIS. It is incorrect.
            paths = self.paths
            minRows = self.minRows
            minRecordingLengthSecs = self.minRecordingLengthSecs
            
            save_path = QFileDialog.getSaveFileName(self, "Export","","Storage Files (*.sto)")[0]
            
            if save_path:
                
                # Initialize the values
                column_names = ["time"]
                total_data = []
                
                # Find file names        
                for i in paths:   
                         
                    # Retrieve filename
                    filename = i.split('/')[-1].replace(" ","_")
                    # print(i.split('/')[-1])
                    # print(filename)
                    # self.ui.txt_debugText.insertPlainText("\r" + filename )
                    
                    df = pd.read_csv(i,header=10)
                    data = df.loc[0:minRows][['Quat_W', 'Quat_X', 'Quat_Y', 'Quat_Z']]
                 
                    total_data.append(data)    
                    # print(data.head)
                    # paths(i).split('_')[0]
                    
                    # Extract data rate
                    df1 = pd.read_csv(i, nrows=9,skiprows = 1,on_bad_lines='skip')
                    fs = df1.iloc[[3],[1]].to_string()[-4:-2]
                    # print(fs)
                    
                    original_imu_name =df1.columns[1].replace(" ","_").lower()
                    # print(" --- original name from csv:", original_imu_name)
                               
                    match original_imu_name:
                        case "ante_brazo_derec" | "ante_brazo_derecho":
                            new_imu_name = 'radius_r_imu'   
                            column_names.append(new_imu_name)
                            # print("radius_r_imu")
                        case "ante_brazo_izq" | "ante_brazo_izquierdo":
                            new_imu_name = 'radius_l_imu'
                            column_names.append(new_imu_name)
                            # print("radius_l_imu")
                        case "brazo_derec" | "brazo_derecho":
                            new_imu_name = 'humerus_r_imu'
                            column_names.append(new_imu_name)
                            # print("humerus_r_imu")
                        case "brazo_izq" | "brazo_izquierdo":
                            new_imu_name = 'humerus_l_imu'
                            column_names.append(new_imu_name)
                            # print("humerus_l_imu")
                        case "pecho":
                            new_imu_name = 'torso_imu'
                            column_names.append(new_imu_name)
                            # print("torso_imu")
                        case     _:
                            new_ime_name =  '__error__'
                            # print("__error__")
                                
                                         
                            
                    # print(" --- new name for .sto file", new_imu_name)
                    # print(column_names)
                    
                
                combined_df = pd.concat(total_data, axis=1) 
                # print("combined data frame shape", combined_df.shape)  
                        
                # Create time vector - this is a bit of a bodge at the moment
                tmp_time = np.arange(0, minRows, 0.0167)
                time = tmp_time[0:minRows]
                timedf = pd.DataFrame(time, columns=['time'])
                DF = pd.concat([timedf,combined_df],axis=1)
                     
               
                # Write file
                fnmae  = open(save_path, "w")
                fnmae.write("DataRate=60.00\n")
                fnmae.write("DataType=Quaternion\n")
                fnmae.write("version=3\n")
                fnmae.write("OpenSimVersion=4.5\n")
                fnmae.write("endheader\n")
                separator = "\t"
                column_names = separator.join(column_names)
                fnmae.write(column_names)
                fnmae.write("\n")
                
            # For each row minus 1
            for i in range (len(DF) - 1):
                for z in range (0, (len(paths)*4) + 1):
                    if z % 4 == 0 and z < len(paths)*4:
                        fnmae.write(str(DF.iloc[i,z]) + "\t")
                    elif z == len(paths*4):
                        fnmae.write(str(DF.iloc[i,z]) + "")
                    else:
                        fnmae.write(str(DF.iloc[i,z]) + ",")
                # fnmae.seek(-1, os.SEEK_END)
                # fnmae.truncate()
                fnmae.write("\n")
                    
            fnmae.close()       
            self.populate_plotting_dropdown(DF)            
     
        def create_metawear(self, file_type):
            
            # print("create metawear")
            
            ## FIX THIS. It is incorrect.
            paths = self.pathsMW
            minRows = self.minRowsMW
            minRecordingLengthSecs = self.minRecordingLengthSecsMW
            
            save_path = QFileDialog.getSaveFileName(self, "Export","","Storage Files (*.sto)")[0]
            
            if save_path:
                    
                # Initialize values
                column_names = ["time"]
                total_data = []
               
                # Find file names        
                for i in paths:   
                         
                    # Retrieve filename
                    filename = i.split('/')[-1].replace(" ","_")
                    # print(i.split('/')[-1])
                    # print(filename)
                    # self.ui.txt_debugText.insertPlainText("\r" + filename )
                
                    # Long-winded way of finding minimum number of rows
                    readFilesSize = []
              
                    df = pd.read_csv(i,header=None)
                    data = df.iloc[1:minRows-1,3:7].reset_index()
                    data = data.drop('index', axis=1)
                     
                    total_data.append(data)    
                        
                    # THE SAMPLING FREQUENCY IF FIXED AT 100Hz HERE
                    fs = 100   
                      
                    # original_imu_name = df1.columns[1].replace(" ","_")
                    oimuname = i.split('/')[len(i.split('/'))-1]
                    original_imu_name = oimuname.split('_')[1].replace("-","_")
                    # print(" --- original name from csv:", original_imu_name)
                                   
                    match original_imu_name:
                            case "ante_brazo_derec" | "ante_brazo_derecho":
                                new_imu_name = 'radius_r_imu'   
                                column_names.append(new_imu_name)
                                # print("radius_r_imu")
                            case "ante_brazo_izq" | "ante_brazo_izquierda":
                                new_imu_name = 'radius_l_imu'
                                column_names.append(new_imu_name)
                                # print("radius_l_imu")
                            case "brazo_derec" | "brazo_derecho":
                                new_imu_name = 'humerus_r_imu'
                                column_names.append(new_imu_name)
                                # print("humerus_r_imu")
                            case "brazo_izq" | "brazo_izquierda":
                                new_imu_name = 'humerus_l_imu'
                                column_names.append(new_imu_name)
                                # print("humerus_l_imu")
                            case "pecho":
                                new_imu_name = 'torso_imu'
                                column_names.append(new_imu_name)
                                # print("torso_imu")
                            case     _:
                                new_ime_name =  '__error__'
                                # print("__error__")
                                            
                        # print(" --- new name for .sto file", new_imu_name)
                        # print(column_names)
                        
                combined_df = pd.concat(total_data, axis=1) 
                # print(combined_df.shape)  
                    
                # Create time vector - this is a bit of a bodge at the moment
                time = np.arange(0, 0 + (minRows/100)*(minRows/100), 0.01)[:len(combined_df)] # Remember the sampleing frequency is fixed
                # time = tmp_time[0:minRows]
                timedf = pd.DataFrame(time, columns=['time'])
                DF = pd.concat([timedf,combined_df],axis=1)
                            
                # Write file
                fnmae  = open(save_path, "w")
                fnmae.write("DataRate=100.00\n")
                fnmae.write("DataType=Quaternion\n")
                fnmae.write("version=3\n")
                fnmae.write("OpenSimVersion=4.5\n")
                fnmae.write("endheader\n")
                separator = "\t"
                column_names = separator.join(column_names)
                fnmae.write(column_names)
                fnmae.write("\n")
                for i in range (len(DF)):
                    fnmae.write(str(DF.iloc[i,0]))
                    fnmae.write("\t")
                    fnmae.write(str(DF.iloc[i,1]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,2]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,3]))   
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,4]))
                    fnmae.write("\t")
                    fnmae.write(str(DF.iloc[i,5]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,6]))   
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,7]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,8]))
                    fnmae.write("\t")
                    fnmae.write(str(DF.iloc[i,9])) 
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,10]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,11]))
                    fnmae.write(",")
                    fnmae.write(str(DF.iloc[i,12])) 
                    fnmae.write("\n")
                
                fnmae.close()
        
        def populate_plotting_dropdown(self, dataframe):
            pass
            # print("populate ok")
            
            
        def save_csv(self, savepath):
            try: 
                # savepath = QFileDialog.getSaveFileName(self, "Guardar csv","","*.csv")[0]
                self.imported_MOT.to_csv(savepath, sep=',')           
            except:
                pass
     
        def load_dot_mot(self):
            
            try:
            # This import .mot file in for plotting
                path = QFileDialog.getOpenFileNames(self, "Abrir", "C:/Users/Scott/Dropbox/Model90_1_snapshots", "*.mot" )[0]
            except:
                path = QFileDialog.getOpenFileNames(self, "Abrir", "./datos/ejemplos/modelos/ejemplo_de_salida/", "*.mot" )[0]
            # path = QFileDialog.getOpenFileNames(self, "Open", "./data/testdirs", "*.mot" )[0]
            if not path:
                print("\tWARNING: object has no attribute 'path'")
                logging.warning("object has no attribute 'path'")
                return
            
            # Read mot file 
            self.imported_MOT = pd.read_csv(path[0],skiprows=6,sep='\t')
            
            # Initialize the plot size variables
            self.initialize_graph_sizes()
            
            # Initialize plotting widgets6
            self.initialize_plotting_widgets()
    
            
            #This is called the first time the combo box is loaded
            self.plot_mot()
                            
            
        def plot_spinbox_changed(self):  
            #This is called the first time the combo box is loaded
            self.plot_mot()
    
            
                    
    
        def plot_mot(self): 
            
            # print('#-#-#-#-#-#-#-#-#-#-#-#-# PLOT MOT #-#-#-#-#-#-#-#-#-#-#-#-#')
            x_plot_offset = 3
            self.ui.form_btm_graph.setStyleSheet("background-color: white;")
            
            self.ui.btn_reset_x_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_y_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_arriba.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_abajo.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            
    
            # Get list of column names
            column_names = list(self.imported_MOT.columns.values)
            # Add column names to combobox
            self.ui.cbx_imported_mot_x.addItem('Tiempo')
            self.ui.cbx_imported_mot_x.setEnabled(False)
            column_names.remove('time')       
            self.ui.cbx_imported_mot_y.addItems(column_names)
            
            
            self.toolbar.setVisible(True)        
            self.myFigTop.setVisible(True)
            
            
    
            df = pd.DataFrame(self.imported_MOT, columns = ['time', self.ui.cbx_imported_mot_y.currentText()])
            
            self.maxxY = round((df.loc[:,self.ui.cbx_imported_mot_y.currentText()].max()) + x_plot_offset)
            self.minnY = round((df.loc[:,self.ui.cbx_imported_mot_y.currentText()].min()) - x_plot_offset)
            self.maxxX = (df.loc[:,'time'].max()) + x_plot_offset
            self.minnX = (df.loc[:,'time'].min()) - x_plot_offset
           
            
           
            # Set limits on plot
            self.myFigTop.axes.set_ylim(self.minnY, self.maxxY)
            self.myFigTop.axes.set_xlim(self.minnX, self.maxxX)
            
            
    
            
            # SET UP ARROWS
            # TOP
            with QtCore.QSignalBlocker(self.ui.dsb_x_pos_arrow_top) as blocker:
                self.ui.dsb_x_pos_arrow_top.setValue(0.8)
            with QtCore.QSignalBlocker(self.ui.dsb_y_pos_arrow_top) as blocker:
                self.ui.dsb_y_pos_arrow_top.setValue(0.75)
            with QtCore.QSignalBlocker(self.ui.dsb_length_arrow_top) as blocker:
                self.ui.dsb_length_arrow_top.setValue(0.5)
            self.ui.led_flecha_arriba.setText('Marcador de posición')
            self.ui.cbx_show_flecha.setCheckState(False)
            
            with QtCore.QSignalBlocker(self.ui.dsb_x_pos_arrow_bottom) as blocker:
                self.ui.dsb_x_pos_arrow_bottom.setValue(0.8)
            with QtCore.QSignalBlocker(self.ui.dsb_y_pos_arrow_bottom) as blocker:
                self.ui.dsb_y_pos_arrow_bottom.setValue(0.25)
            with QtCore.QSignalBlocker(self.ui.dsb_length_arrow_bottom) as blocker:
                self.ui.dsb_length_arrow_bottom.setValue(0.5)
            self.ui.led_flecha_abajo.setText('Marcador de posición')
            self.ui.cbx_show_flecha.setCheckState(False)
                      
            # Setting the values in the comboboxes   
           
            with QtCore.QSignalBlocker(self.ui.dsb_y_axis_max):
                self.ui.dsb_y_axis_max.setValue(self.maxxY)
            
            
            self.ui.RdAa_max.setValue(self.maxxY)
            with QtCore.QSignalBlocker(self.ui.dsb_y_axis_min) as blocker:
                self.ui.dsb_y_axis_min.setValue(self.minnY)
            self.ui.dsb_x_axis_max.setValue(self.maxxX)
            self.ui.dsb_x_axis_min.setValue(self.minnX)
            self.ui.RdAaB_min.setValue(self.minnY)
            
            self.myFigTop.axes.cla() 
            
            # self.maxxX = self.myFigTop.axes.get_xlim()[1]
            # self.minnX = self.myFigTop.axes.get_xlim()[0]
           
                    
            ### THE PLOTTING ###
            self.de_plot = df.plot(ax = self.myFigTop.axes, x='time', y=self.ui.cbx_imported_mot_y.currentText(), linewidth=self.ui.spb_thickness_of_line.value())
            
            
            
            self.ui.led_legend_text.setText(self.ui.cbx_imported_mot_y.currentText())
            self.myFigTop.axes.legend([self.ui.led_legend_text.text()], fontsize=self.ui.spb_legend_text_size.value(), loc='upper right')
    
            
            self.myFigTop.axes.axes.grid(True)
            
    
           
            # ('Tiempo (s)', fontsize=self.ui.spb_label_size.value())
            self.myFigTop.axes.set_xlabel('Tiempo (s)', fontsize=self.ui.spb_label_size.value())
            self.myFigTop.axes.set_ylabel('Grados (°)', fontsize=self.ui.spb_label_size.value())
            self.myFigTop.axes.tick_params(axis='both', labelsize=self.ui.spb_tick_size.value())
    
    
            # self.myFigTop.xlabel(fontsize = 24)
            
            
             # class matplotlib.patches.Rectangle(xy, width, height, *, angle=0.0, rotation_point='xy', **kwargs)
             #                +------------------+
             #                |                  |
             #              height               |   
             #                |                  |
             #               (xy)---- width -----+
            
            
            y_axis_plot_range =  round(abs((self.maxxY) + abs(self.minnY)))
            
            self.range_offset = round((self.maxxY - self.minnY)/5)
                 
                            
            self.rect = patches.Rectangle((self.minnX, self.maxxY),                         self.maxxX+10, -1*self.range_offset, linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)        
            self.rect2 = patches.Rectangle((self.minnX,  self.maxxY - self.range_offset),   self.maxxX+10, -1*self.range_offset, linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
                   
            self.rect3 = patches.Rectangle((self.minnX,  self.minnY + self.range_offset),  self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
            self.rect4 = patches.Rectangle((self.minnX,  self.minnY),                      self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)
                    
            if self.ui.tgl_arriba_rDa.isChecked():         
                self.myFigTop.axes.add_patch(self.rect)
                self.boundary_line = self.myFigTop.axes.axhline(y = self.maxxY - self.range_offset,color = 'r', linestyle = '-')
                self.myFigTop.axes.add_patch(self.rect2)
            
            if self.ui.tgl_abajo_rDa.isChecked():  
                self.myFigTop.axes.add_patch(self.rect3)
                self.boundary_line_lower = self.myFigTop.axes.axhline(y = self.minnY + self.range_offset, color = 'r', linestyle = '-')
                self.myFigTop.axes.add_patch(self.rect4)
                           
            self.show()
    
           
            # Set some  intial values for rectangles
            self.inital_upper_boundary = self.maxxY - self.range_offset 
            self.ui.RdAa_limite.setValue(self.inital_upper_boundary)
            
            # self.ui.RdAa_limite.setMinimum(-1*self.range_offset)
            
            self.initial_rect2_bottom_limit = self.maxxY - 2*self.range_offset
            self.ui.RdAa_min.setValue(self.initial_rect2_bottom_limit) 
                    
            self.initial_rect3_top_limit = self.minnY + 2*self.range_offset
            self.ui.RdAaB_max.setValue(self.initial_rect3_top_limit) 
            
            self.initial_rect4_lower_boundary = self.minnY + 1*self.range_offset
            self.ui.RdAaB_limite.setValue(self.initial_rect4_lower_boundary) 
            
            
            self.ui.led_titulo_text.setText(self.ui.cbx_imported_mot_y.currentText())
            self.myFigTop.axes.set_title(self.ui.led_titulo_text.text(), fontsize=self.ui.spb_titulo_text_size.value())
        
                       
            self.arriba_range_max = self.ui.RdAa_max.value()
            self.arriba_range_limit = self.ui.RdAa_limite.value()
            self.arriba_range_min = self.ui.RdAa_min.value()
            
            # print(self.arriba_range_max)
            # print(self.arriba_range_limit)
            # print(self.arriba_range_min)
            
                    
            self.abajo_range_max = self.ui.RdAaB_max.value()
            self.abajo_range_limit = self.ui.RdAaB_limite.value()
            self.abajo_range_min = self.ui.RdAaB_min.value()
            
            # print(self.abajo_range_max)
            # print(self.abajo_range_limit)
            # print(self.abajo_range_min)
                
            self.main_reset_y_axis()
            
            self.myFigTop.draw()
             
        
        def initialize_graph_sizes(self):
                    
            self.ui.spb_thickness_of_line.setMaximum(6)
            self.ui.spb_thickness_of_line.setMinimum(2)
            self.ui.spb_thickness_of_line.setValue(2)
            # Set default number in item list
            self.ui.cbx_imported_mot_y.setCurrentIndex(0)
        
            
        def initialize_plotting_widgets(self):
        
            # ENABLE ALL WIDGETS ON MOT IMPORT
            self.ui._graficando_variables_.setEnabled(True)
            self.ui._graficando_variables_.setStyleSheet("QGroupBox::title{ color: black}")
            self.ui._graficando_tab_.setEnabled(True)
            self.ui._limites_de_eje_.setEnabled(True)
            self.ui._limites_de_eje_.setStyleSheet("QGroupBox::title{ color: black}")
            self.ui._limites_de_rango_.setEnabled(True)
            self.ui._limites_de_rango_.setStyleSheet("QGroupBox::title{ color: black}")
            
            
    
            self.ui.btn_reset_x_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_y_axis.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_arriba.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE)
            self.ui.btn_reset_abajo.setStyleSheet(GLOBAL_RESET_BUTTON_STYLE_DISABLED)
        
    
        
        def update_medio_top_state(self):
            if self.ui.cbx_MEDIO.isChecked():
               # print('checked')
               pass
            else:
                pass
                # print('not checked')
        
        def rango_de_articulacion_arriba_max(self):
            # print("rango_de_articulacion_arriba_max")
            pass
        
        
        def rango_de_articulacion_arriba_limite(self):
            # print("range offset", self.range_offset)
            
            
            
            self.rect.remove()
            self.rect2.remove()
            
            self.boundary_line.remove()
            # self.myFigTop.draw()
            
            # print(self.myFigTop.axes.axhline())
        
            # print((self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())
            
            
            
            # print( self.ui.RdAa_limite.value())
            self.boundary_line = self.myFigTop.axes.axhline(y = self.ui.RdAa_limite.value(), color  = 'r', linestyle = '-')
            
           
            
            # #self.line = patches.Rectangle((self.minnX, (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value()),  self.maxxX+10, 0.25, linewidth=0.25, facecolor='red')   
            # #self.myFigTop.axes.add_patch(self.line)
            
            
            #x,y,width,height
            
            self.rect = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_max.value()),  self.maxxX+10, -1*(self.ui.dsb_y_axis_max.value() - self.ui.RdAa_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)   
            self.rect2 = patches.Rectangle((self.minnX,self.ui.RdAa_limite.value()), self.maxxX+10, self.ui.RdAa_min.value() - self.ui.RdAa_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
            
            # print('self.inital_upper_boundary',self.inital_upper_boundary)
            
    
            
            
            # self.rect3 = patches.Rectangle((self.minnX,  self.minnY + self.range_offset),  self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
            # self.rect4 = patches.Rectangle((self.minnX,  self.minnY),  self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)
                    
            self.myFigTop.axes.add_patch(self.rect)
            self.myFigTop.axes.add_patch(self.rect2)
           
            
            
            self.myFigTop.draw()
            
            # self.myFigTop.axes.add_patch(self.rect3)
            # self.myFigTop.axes.add_patch(self.rect4)
                   
            # self.show()
            
            # print((-1*self.range_offset)+self.ui.RdAa_limite.value())
            # print(self.myFigTop.axes.get_ylim()[1])
            # print(self.maxxY)
            
            
            # print("boo",self.myFigTop.axes.get_ylim()[1] - self.range_offset)
        
        def rango_de_articulacion_arriba_min(self):
            # rect = patches.Rectangle((self.minnX, self.maxxY+10),  self.maxxX+10, self.extremo_min.value() , linewidth=1, edgecolor='r', facecolor='r', alpha = 0.5)
            # self.myFigTop.axes.add_patch(rect)
           
            # print('init rect2 bottom',self.initial_rect2_bottom_limit)
            # print('---',self.ui.RdAa_min.value())
                   
           
            # self.current_rango_de_art_arriba_min = self.ui.RdAa_min.value() - self.range_offset
           
            # print("extremo_min_change")
            self.rect2.remove()
            
            self.rect2 = patches.Rectangle((self.minnX,   self.ui.RdAa_limite.value()),  self.maxxX+10, -1*(self.ui.RdAa_limite.value()  - self.ui.RdAa_min.value() ) , linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
            
            # print('maxxY',self.maxxY )
            # print('(self.maxxY - self.range_offset)', (self.range_offset))
            # print(' (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())',  (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())
            # print(' self.ui.RdAa_limite.value()',  (self.ui.RdAa_limite.value()))
            # print(' self.ui.RdAa_limite.value()',  -1*(self.ui.RdAa_limite.value()  - self.ui.RdAa_min.value() )   )
            
            
            
            self.myFigTop.axes.add_patch(self.rect2)
             
            self.myFigTop.draw()
        
                              
        
        
        def rango_de_articulacion_abajo_limite(self):
            self.boundary_line_lower.remove()
            self.rect3.remove()
            self.rect4.remove()
            
            self.boundary_line_lower = self.myFigTop.axes.axhline(y = self.ui.RdAaB_limite.value(), color  = 'r', linestyle = '-')
               
            self.rect3 = patches.Rectangle((self.minnX, self.ui.RdAaB_max.value()),  self.maxxX+10, (self.ui.RdAaB_limite.value()-self.ui.RdAaB_max.value() ), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)  
            self.rect4 = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_min.value()),  self.maxxX+10, -1*(self.ui.dsb_y_axis_min.value() - self.ui.RdAaB_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)  
            
            self.myFigTop.axes.add_patch(self.rect3)
            self.myFigTop.axes.add_patch(self.rect4)
            
            self.myFigTop.draw()
        
        
        def rango_de_articulacion_arriba_max(self):
            self.rect3.remove()
            self.rect3 = patches.Rectangle((self.minnX, self.ui.RdAaB_limite.value()), self.maxxX+10, self.ui.RdAaB_max.value() - self.ui.RdAaB_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
            self.myFigTop.axes.add_patch(self.rect3)
            
            self.myFigTop.draw()
          
            
          
            
          
        
        def label_size_change(self):
            self.myFigTop.axes.set_xlabel('Tiempo (s)', fontsize=self.ui.spb_label_size.value())
            self.myFigTop.axes.set_ylabel('Degrados (°)', fontsize=self.ui.spb_label_size.value())
            self.myFigTop.draw()
        
        def tick_size_change(self):
            self.myFigTop.axes.tick_params(axis='both', labelsize=self.ui.spb_tick_size.value())
            self.myFigTop.draw()
        
        def titulo_size_change(self):
            self.myFigTop.axes.set_title(self.ui.led_titulo_text.text(),fontsize=self.ui.spb_titulo_text_size.value())
            self.myFigTop.draw()
            
        def titulo_text_change(self):
            self.myFigTop.axes.set_title(self.ui.led_titulo_text.text(),fontsize=self.ui.spb_titulo_text_size.value())
            self.myFigTop.draw()
    
        def legend_size_change(self):
            self.myFigTop.axes.legend([self.ui.led_legend_text.text()],fontsize=self.ui.spb_legend_text_size.value(), loc='upper right')
            self.myFigTop.draw()
            
        def legend_text_change(self):
            self.myFigTop.axes.legend([self.ui.led_legend_text.text()],fontsize=self.ui.spb_legend_text_size.value(), loc='upper right')
            self.myFigTop.draw()
            
        def line_thickness_change(self):
            # self.plot_mot()
            self.myFigTop.axes.lines[0].set_linewidth(self.ui.spb_thickness_of_line.value())
            self.myFigTop.draw()
    
            
        def y_axis_max_change(self):
                  
            self.current_maxxY =  self.ui.dsb_y_axis_max.value() - self.maxxY
            
            self.myFigTop.axes.set_ylim(self.ui.dsb_y_axis_min.value(), self.ui.dsb_y_axis_max.value())
            
            current = self.ui.dsb_y_axis_max.value()
            self.ui.RdAa_max.setValue(current)
            # print('y_axis_max_change',current)
           
            self.rect.remove()
            self.rect = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_max.value()),  self.maxxX+10, (self.ui.RdAa_limite.value()-self.ui.dsb_y_axis_max.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)
            self.myFigTop.axes.add_patch(self.rect)
            self.myFigTop.draw()
            
        def y_axis_max_change2(self):
            current = self.ui.RdAa_max.value()
            self.ui.dsb_y_axis_max.setValue(current)
            # print('y_axis_max_change2',current)
            
            
        def y_axis_min_change(self):
                  
            self.current_minnY =  self.ui.dsb_y_axis_min.value() + self.minnY
            
            self.myFigTop.axes.set_ylim(self.ui.dsb_y_axis_min.value(), self.ui.dsb_y_axis_max.value())
            
            # print('self.current_minnY' ,self.current_minnY)
            # print('self.ui.dsb_y_axis_min.value()',self.ui.dsb_y_axis_min.value())
            # print('self.ui.dsb_y_axis_max.value()',self.ui.dsb_y_axis_max.value())
            
            
            with QtCore.QSignalBlocker(self.ui.dsb_y_axis_min) as blocker:
                current = self.ui.dsb_y_axis_min.value()
            
            with QtCore.QSignalBlocker(self.ui.RdAaB_min) as blocker:
                self.ui.RdAaB_min.setValue(current)
            
           
            self.rect4.remove()
            self.rect4 = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_min.value()),  self.maxxX+10, (self.ui.RdAaB_limite.value()-self.ui.dsb_y_axis_min.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)
            self.myFigTop.axes.add_patch(self.rect4)
            self.myFigTop.draw()
             
        def y_axis_min_change2(self):
            current = self.ui.RdAaB_min.value()
            self.ui.dsb_y_axis_min.setValue(current)
            # print('change2',current)
            self.myFigTop.draw()
                  
       
        # def y_axis_min_change(self):
        #     self.myFigTop.axes.set_ylim(self.ui.dsb_y_axis_min.value(), self.ui.dsb_y_axis_max.value())
        #     self.myFigTop.draw_idle()   
        
        def x_axis_max_change(self):
            self.myFigTop.axes.set_xlim(self.ui.dsb_x_axis_min.value(), self.ui.dsb_x_axis_max.value())
            self.myFigTop.draw_idle() 
        
        def x_axis_min_change(self):
            self.myFigTop.axes.set_xlim(self.ui.dsb_x_axis_min.value(), self.ui.dsb_x_axis_max.value())
            self.myFigTop.draw_idle() 
        
        def x_pos_arrow_top_change(self):
            
            self.top_arrow.remove()   
          
            self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                xy=(self.ui.dsb_x_pos_arrow_top.value(),self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
    
            
            self.myFigTop.draw()
        
        def x_pos_arrow_bottom_change(self):
            
            self.bottom_arrow.remove()   
          
            self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                xy=(self.ui.dsb_x_pos_arrow_bottom.value(),self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            
            
            self.myFigTop.draw()
        
        def y_pos_arrow_top_change(self):
            
            self.top_arrow.remove()  
            
            self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                xy=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            len_line = round(self.ui.dsb_y_pos_arrow_top.value()-self.ui.dsb_length_arrow_top.value(),2);
            self.ui.led_arrow_size_top.setText(str(len_line))
            
            self.myFigTop.draw()
        
        def y_pos_arrow_bottom_change(self):
            
            self.bottom_arrow.remove()  
            
            self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                xy=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            len_line = round(self.ui.dsb_y_pos_arrow_bottom.value()-self.ui.dsb_length_arrow_bottom.value(),2);
            self.ui.led_arrow_size_bottom.setText(str(len_line))
            
    
            
            self.myFigTop.draw()
         
        def x_text_arrow_change(self):
            
            self.top_arrow.remove()  
            
            self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                xy=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            self.myFigTop.draw()
            
            
        def x_text_arrow_change_abajo(self):
            
            self.bottom_arrow.remove()  
            
            self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                xy=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            self.myFigTop.draw()
            
        def length_arrow_top_change(self):
            
            self.top_arrow.remove()  
            
            self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                xy=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            len_line =round(self.ui.dsb_y_pos_arrow_top.value()-self.ui.dsb_length_arrow_top.value(),2);
            self.ui.led_arrow_size_top.setText(str(len_line))
            
            self.myFigTop.draw()
        
        def length_arrow_bottom_change(self):
            
            self.bottom_arrow.remove()  
            
            self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                xy=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
                fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            
            len_line = round(self.ui.dsb_y_pos_arrow_bottom.value()-self.ui.dsb_length_arrow_bottom.value(),2);
            self.ui.led_arrow_size_bottom.setText(str(len_line))
            
            self.myFigTop.draw()
            
            
        def arrow_top_visibility(self):
            if self.ui.cbx_show_flecha.isChecked():       
                self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                    xy=(self.ui.dsb_x_pos_arrow_top.value(),self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                    xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction', 
                    fontsize=self.ui.spb_size_top_arrow_text.value(),
                    arrowprops=dict(facecolor='black', shrink=0.05),
                    horizontalalignment='left', verticalalignment='top')
                
                len_line = round(self.ui.dsb_y_pos_arrow_top.value()-self.ui.dsb_length_arrow_top.value(),2);
                self.ui.led_arrow_size_top.setText(str(len_line))
                
                
                self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                    xy=(self.ui.dsb_x_pos_arrow_bottom.value(),self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                    xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction', 
                    fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                    arrowprops=dict(facecolor='black', shrink=0.05),
                    horizontalalignment='left', verticalalignment='top')
                
                len_line = round(self.ui.dsb_y_pos_arrow_bottom.value()-self.ui.dsb_length_arrow_bottom.value(),2);
                self.ui.led_arrow_size_bottom.setText(str(len_line))
            else:
                self.top_arrow.remove()
                self.bottom_arrow.remove()
                
            self.myFigTop.draw()
            
            
        def top_arrow_size_change(self):
            self.top_arrow.remove()  
            self.top_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_arriba.text(),
                xy=(self.ui.dsb_x_pos_arrow_top.value(),self.ui.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_top.value(), self.ui.dsb_length_arrow_top.value()), textcoords='axes fraction', 
                fontsize=self.ui.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            self.myFigTop.draw()
        
        def bottom_arrow_size_change(self):
            self.bottom_arrow.remove()  
            self.bottom_arrow =  self.myFigTop.axes.annotate(self.ui.led_flecha_abajo.text(),
                xy=(self.ui.dsb_x_pos_arrow_bottom.value(),self.ui.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
                xytext=(self.ui.dsb_x_pos_arrow_bottom.value(), self.ui.dsb_length_arrow_bottom.value()), textcoords='axes fraction', 
                fontsize=self.ui.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left', verticalalignment='top')
            self.myFigTop.draw()
        
        
        def main_reset_x_axis(self):
            self.myFigTop.axes.set_xlim(self.minnX, self.maxxX)
            self.ui.dsb_x_axis_max.setValue(self.maxxX)
            self.ui.dsb_x_axis_min.setValue(self.minnX)
            self.myFigTop.draw()
            
        def main_reset_y_axis(self):
            # print("boo")
            self.myFigTop.axes.set_ylim(self.minnY, self.maxxY)
            self.ui.dsb_y_axis_max.setValue(self.maxxY)
            self.ui.dsb_y_axis_min.setValue(self.minnY)
            self.myFigTop.draw()
            
        def main_reset_high_ranges(self):
            self.ui.RdAa_max.setValue(self.arriba_range_max)
            self.ui.RdAa_limite.setValue(self.arriba_range_limit)
            self.ui.RdAa_min.setValue(self.arriba_range_min)
        
        def main_reset_low_ranges(self):
            self.ui.RdAaB_max.setValue(self.abajo_range_max)
            self.ui.RdAaB_limite.setValue(self.abajo_range_limit)
            self.ui.RdAaB_min.setValue(self.abajo_range_min)
        
        
        def rDa_arriba_visibility(self):
            if self.ui.tgl_arriba_rDa.isChecked():
                self.ui.RdAa_max.setEnabled(True)
                self.ui.RdAa_limite.setEnabled(True)
                self.ui.RdAa_min.setEnabled(True)
                self.ui.btn_reset_arriba.setEnabled(True)
                self.rect = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_max.value()),  self.maxxX+10, -1*(self.ui.dsb_y_axis_max.value() - self.ui.RdAa_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)   
                self.boundary_line = self.myFigTop.axes.axhline(y = self.ui.RdAa_limite.value(), color  = 'r', linestyle = '-')
                self.rect2 = patches.Rectangle((self.minnX,self.ui.RdAa_limite.value()), self.maxxX+10, self.ui.RdAa_min.value() - self.ui.RdAa_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
                self.myFigTop.axes.add_patch(self.rect)
                self.myFigTop.axes.add_patch(self.rect2)
                self.myFigTop.draw()
            else:
                self.ui.RdAa_max.setEnabled(False)
                self.ui.RdAa_limite.setEnabled(False)
                self.ui.RdAa_min.setEnabled(False)
                self.ui.btn_reset_arriba.setEnabled(False)
                self.rect.remove()
                self.boundary_line.remove()
                self.rect2.remove()
                self.myFigTop.draw()
        
        
        
        def rDa_abajo_visibility(self):
            if self.ui.tgl_abajo_rDa.isChecked():
                self.ui.RdAaB_max.setEnabled(True)
                self.ui.RdAaB_limite.setEnabled(True)
                self.ui.RdAaB_min.setEnabled(True)
                self.ui.btn_reset_abajo.setEnabled(True)
                self.rect3 = patches.Rectangle((self.minnX, self.ui.RdAaB_max.value()),  self.maxxX+10, (self.ui.RdAaB_limite.value()-self.ui.RdAaB_max.value() ), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)  
                self.boundary_line_lower = self.myFigTop.axes.axhline(y = self.ui.RdAaB_limite.value(), color  = 'r', linestyle = '-')
                self.rect4 = patches.Rectangle((self.minnX, self.ui.dsb_y_axis_min.value()),  self.maxxX+10, -1*(self.ui.dsb_y_axis_min.value() - self.ui.RdAaB_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)  
                self.myFigTop.axes.add_patch(self.rect3)
                self.myFigTop.axes.add_patch(self.rect4)
                self.myFigTop.draw()
    
            else:
                self.ui.RdAaB_max.setEnabled(False)
                self.ui.RdAaB_limite.setEnabled(False)
                self.ui.RdAaB_min.setEnabled(False)
                self.ui.btn_reset_abajo.setEnabled(False)
                self.rect3.remove()
                self.boundary_line_lower.remove()
                self.rect4.remove()
                self.myFigTop.draw()
      
        def csv_converter(self):
            dialog = InputDialogCSVCONVERT()
            dialog.setWindowTitle("Conversión de csv Movella DOT")
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setStyleSheet("""QLabel{
                font-size:12px;
                font-family:Helvetica;
            }
                QLineEdit{
                font-size:12px;
                font-family:Helvetica;
            }
                QGroupBox{
                font-size:12px;
                font-family:Helvetica;
            }
                QCheckBox{
                font-size:12px;
                font-family:Helvetica;
            }
            """)
            dialog.resize(800,230)
            dialog.exec()
        
        def imu_placer(self):
            dialog = InputDialog(self)
            dialog.setWindowTitle("IMU Posicionamiento")
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setStyleSheet("""QLabel{
                font-size:12px;
                font-family:Helvetica;
            }
                QLineEdit{
                font-size:12px;
                font-family:Helvetica;
            }
                QGroupBox{
                font-size:12px;
                font-family:Helvetica;
            }
                QCheckBox{
                font-size:12px;
                font-family:Helvetica;
            }
            """)
            dialog.resize(400,230)
            dialog.exec()
    
        
        def imu_ik(self):
            dialog = InputDialogIK(self)
            dialog.setWindowTitle("IMU Cinemática inversa")
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setStyleSheet("""QLabel{
                font-size:12px;
                font-family:Helvetica;
            }
                QLineEdit{
                font-size:12px;
                font-family:Helvetica;
            }
                QGroupBox{
                font-size:12px;
                font-family:Helvetica;
            }
                QCheckBox{
                font-size:12px;
                font-family:Helvetica;
            }
            """)
            dialog.resize(400,330)
            dialog.exec()
            
        def imu_placer_imu_ik(self):
            dialog = InputDialogALL(self)
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setStyleSheet("""QLabel{
                font-size:12px;
                font-family:Helvetica;
            }
                QLineEdit{
                font-size:12px;
                font-family:Helvetica;
            }
                QGroupBox{
                font-size:12px;
                font-family:Helvetica;
            }
                QCheckBox{
                font-size:12px;
                font-family:Helvetica;
            }
            """)
            dialog.setWindowTitle("Cinemática inversa y de posicionamiento de IMU")
            dialog.resize(500,430)
            dialog.exec()
       
        
        def one_click(self):    
            
            dialog = InputDialogONECLICK(self)
            dialog.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            dialog.setStyleSheet("""QLabel{
                font-size:12px;
                font-family:Helvetica;
            }
                QLineEdit{
                font-size:12px;
                font-family:Helvetica;
            }
                QGroupBox{
                font-size:12px;
                font-family:Helvetica;
            }
                QCheckBox{
                font-size:12px;
                font-family:Helvetica;
            }
            """)
            dialog.setWindowTitle("Un clic Posicionamiento & Cinemática inversa")
            dialog.resize(650,390)
            dialog.exec()    
   
        def one_button_click(self):
            self.one_click()
    
            
        # def just_a_test(self):
        #     print("foo!")
        #     print("foo!")
                      
        # def start_imu_calib(self):
        #     print("started calibration")
        #     # opensense_calibrate_model(self)
      
        # def finish_imu_calib(self):
        #     print("finish calibration")
    
    
    
    
    
        def generate_report(self):
            
            save_path = QFileDialog.getSaveFileName(self, "Create report","","Word document (*.docx)")[0]
            
            if save_path:
                # Create a new Document
                self.doc = Document()
                
                # Call function to add table to header
                self.add_table_to_header(self.doc)
                
                # Add content to the main body of the document (optional)
                self.header_paragraph.add_paragraph("Versión <fecha aqui>")
                
                # Set font for document
                self.set_font(self.doc, font_name='Arial', font_size=11)
                
                # Call function to set font for header
                self.set_header_font(self.doc.sections[0].header, font_name='Arial', font_size=14)
                            
                # Save the document
                # doc.save('document_with_header_table.docx')
                
                # print("Document created successfully!")
                # document = Document()
                # section = document.sections[0]
                # header = section.header
                # table = header.add_table(rows=1, cols=3, width=Inches(2))
                # cell = table.cell(0, 1)
                # cell.text = "BMC BIOMECÁNICA Y CIA LTDA"
                # cell = table.cell(0, 2)
                # cell.text = "Titulo de proyecto"
                # cell = table.cell(0, 3)
                # cell.text = "CODIGO"
                # header.paragraphs[0].text = "foo"
                
                # document.add_heading('encabezado 1', 0)
                # document.add_heading('encabezado 2', 0)
                
                self.doc.save(save_path)
                
                
                # self.doc.save('C:/Users/Scott/Dropbox/__PROJECTS__/bmc_analyze/Python/bc_analyze_app/document_with_custom_header_font_updated.docx')
                
        def add_table_to_header(self, document):
            # Get the default header for all sections
            default_header = document.sections[0].header
        
            # Add a paragraph to the header
            self.header_paragraph = default_header.paragraphs[0] if default_header.paragraphs else default_header.add_paragraph()
            self.header_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
            # Create a 1 x 3 table
            table = document.add_table(rows=1, cols=3)
            
            # Apply a table style
            table.style = 'Table Grid'
            
            # Set cell width and height
            table.autofit = False  # Disable autofit to set custom cell widths
            # for row in table.rows:
            #     for cell in row.cells:
            #         cell.width = Cm(6.7)  # Set width of cells
            #         cell.height = Cm(0.93)  # Set height of cells
         
                    # Set font properties for each cell
                    # for paragraph in cell.paragraphs:
                        
                    #     for run in paragraph.runs:
                    #         print("foo" )
                    #         run.font.size = Pt(10)  # Set font size
                    #         run.font.name = 'Arial'  # Set fontMOTUS name
            
            # Populate the table with some data
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'MOTUS'
            hdr_cells[1].text = 'Titiulo de projecto'
            hdr_cells[2].text = 'Codigo de proyecto'
            
            
            hdr_cells[0].width = Cm(6.7)
            hdr_cells[1].width = Cm(6.25)
            hdr_cells[2].width = Cm(3.03)
        
            # Insert the table into the header paragraph
            table_xml = table._tbl
            header_paragraph._p.addnext(table_xml)
        
            # Set the table to be centered within the header
            # tblPr = table_xml.get_or_add_tblPr()
            # tblPr.jc.val = 'center'        
        
        def set_font(self, doc, font_name='Arial', font_size=10):
            # Set font for all paragraphs in the document
            for paragraph in doc.paragraphs:
                for run in paragraph.runs:
                    run.font.name = font_name
                    run.font.size = Pt(font_size)
                    
        def set_header_font(self, header, font_name='Arial', font_size=8):
            for paragraph in header.paragraphs:
                for run in paragraph.runs:
                    run.font.name = font_name
                    run.font.size = Pt(font_size)
        
      
        def show_about_dialog(self):
            self.qmb = QDialog()
            # self.qmb.setWindowIcon(QtGui.QIcon('./artwork/icons/B_trans.png'))
            self.qmb.setWindowIcon(QtGui.QIcon('./resources/images/B_trans.png'))
            self.qmb.setWindowTitle("Acerca MOTUS")
            self.qmb.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
            self.qmb.resize(400, 250)
            self.qmb.setStyleSheet("background-color: white;")
            
            # Set up message box 
            self.image_label = QLabel()
            # self.pixmap = QPixmap('./artwork/icons/about_image.png')
            self.pixmap = QPixmap('./resources/images/about_image.png')
            self.image_label.setPixmap(self.pixmap)
            self.git_number_label = QLabel('Control de versiones:  '+ GITREVHEAD)
            self.build_number_label = QLabel('Número de compilación:  '+ BUILDNUMBER)
            self.version_number_label = QLabel('Número de versión:  ' + VERSIONNUMBER)
            self.version_name_label = QLabel('Nombre de versión:  ' + VERSIONNAME)
            self.empresa_label = QLabel('Beveridge Industries''')
                    
            self.main_layout = QVBoxLayout()
            self.main_layout.addWidget(self.image_label,alignment=Qt.AlignCenter)
            self.main_layout.addWidget(self.version_name_label)
            self.main_layout.addWidget(self.version_number_label)
            self.main_layout.addWidget(self.build_number_label)
            self.main_layout.addWidget(self.git_number_label)
            self.main_layout.addWidget(self.empresa_label)
           
            self.main_group_box = QGroupBox() 
            self.main_group_box.setLayout(self.main_layout)
            
            self.qmb.setLayout(self.main_layout)
          
            self.qmb.exec_()
            
                # def import_elaf(self):
            # self.eaf_file_path = self.open_file('.eaf', self.ui.txt_debugText_analyze) 
            # eafobject = pympi.Elan.Eaf(self.eaf_file_path) 
            # self.eaf_object = eafobject
       
        # def import_elan_project(self):
            # self.eaf_file_path = self.open_file('.eaf')
            # # eafobject = pympi.Elan.Eaf(r"C:\Users\Scott\Desktop\IHPC\010-04002.eaf")
            # self.eaf_object = pympi.Elan.Eaf(self.eaf_file_path)
            # linkedEafFiles = self.eaf_object.get_linked_files()
            # print(linkedEafFiles)
            # self.ui.txt_debugText_analyze.setPlainText(' '.join([str(elem) for elem in linkedEafFiles]))
     
        # def analyze_eaf(self):
            # try:
                # eafobject_tier_names = self.eaf_object.get_tier_names() #dict_keys type
                # eafobject_full_time = self.eaf_object.get_full_time_interval()
                # self.ui.txt_debugText_analyze.clear()
                # self.ui.txt_debugText_analyze.insertPlainText(self.file_path + "\r" + "\r")
                # self.eaf_analysis_list = []
                
                # for tiers in eafobject_tier_names:
                    # analysis_output_string = tiers + " count:   " + str(len(self.eaf_object.get_annotation_data_between_times(tiers,eafobject_full_time[0], eafobject_full_time[1])))
                    # print(analysis_output_string)
                    # self.eaf_analysis_list.append(analysis_output_string)
                    # self.ui.txt_debugText_analyze.insertPlainText(analysis_output_string + "\r")
                    
                # eaf_bite_times = np.asarray(self.eaf_object.get_annotation_data_between_times('Bite',eafobject_full_time[0], eafobject_full_time[1]))    
                # eaf_swallow_times = np.asarray(self.eaf_object.get_annotation_data_between_times('Swallow',eafobject_full_time[0], eafobject_full_time[1]))
                # eaf_total_meal_duration = np.int_(eaf_swallow_times[-1,1]) - np.int_(eaf_bite_times[0,1]) 
                # eaf_inter_bite_interval =np.mean(np.diff(np.int_(eaf_bite_times[:,0])))
                
                # print("First bite time (ms):  " + eaf_bite_times[0,1])
                # print("Final swallow time (ms):  " + eaf_swallow_times[-1,1])
                # print("Total meal duration (ms):  " + str(eaf_total_meal_duration))
                # print(eaf_bite_times)
                # print(eaf_bite_times[:,0])
                # print(np.diff(np.int_(eaf_bite_times[:,0])))
                # print(np.mean(np.diff(np.int_(eaf_bite_times[:,0]))))
                
                # self.ui.txt_debugText_analyze.insertPlainText("\r" + "Total meal duration (first bite -> final swallow):   " + str("{:.2f}".format((np.float(eaf_total_meal_duration/60000)))) + " minutes" + "/" + str(np.float(eaf_total_meal_duration/1000)) + " seconds")
                # self.ui.txt_debugText_analyze.insertPlainText("\r" + "Mean inter-bite interval:   " + str("{:.2f}".format(eaf_inter_bite_interval/1000) + " seconds"))
            # except:
                # print("No elan file loaded")
    
        # def import_imu(self):
            # self.imu_file_path = self.open_file('.csv') 
            # self.ui.txt_debugText_analyze.clear()
            
            # start_imu_import = Worker(self.load_imu, imu_file_path = self.imu_file_path) 
            # start_imu_import.signals.result.connect(self.imu_loaded_output) 
            # self.threadpool.start(start_imu_import) 
            
        # def progress_animation(self):
            # print("LOADING")
         
        # def load_imu(self, imu_file_path): 
            # imu_data = np.genfromtxt(self.imu_file_path, delimiter=",")
            # return imu_data
            
        # def imu_loaded_output(self, s):
            # self.ui.txt_debugText_analyze.insertPlainText(str(s.shape[0]) + "  rows" + "\n" +str(s.shape[1]) + "  columns" )
            # s.transpose
            # self.ui.txt_debugText_analyze.insertPlainText("\nSuccessfully transposed")
            # self.ui.txt_debugText_analyze.insertPlainText("\nSuccessfully loaded")
           
    
    #### PROCESSING ############
    
        # def start_the_AI(self):
        #     self.ui.txt_debugText_analyze.clear()
        #     self.ui.txt_debugText_analyze.insertPlainText("The AI has started")
            
             
    #### VIDEO #############
            
        # def start_video(self):
            # print("Starting video(1) - View Script")
            # print("Connecting to video (1)") 
            # # self.record_video = Camera(0)
            # # self.record_video.start_video()
            # # try:
                # # self.record_video = Camera(self.VIDEO_DEVICE_IDX) # I think this is supposed to live inside the thread
                # # start_video_worker = Worker(self.record_video.start_video) # Create a thread for the video
                # # self.threadpool.start(start_video_worker) # Start a thread for the video
                
            # self.record_video = Camera()
            # start_video_worker = Worker(self.record_video.start_video) # Create a thread for the video
            # self.threadpool.start(start_video_worker) # Start a thread for the video
            # self.record_video.image_data.connect(self.display_video_frame)
            # self.VIDEO_DEVICE_CONNECTED = True
            # self.data_recording_check()
            # self.ui.btn_connectToVideoDevice.setEnabled(False)
    
            # except:
                # self.VIDEO_DEVICE_IDX = 0
                # self.record_video = Camera(self.VIDEO_DEVICE_IDX) # I think this is supposed to live inside the thread
                # print('Warning: No video device was selected. Choose video device')
    
      
        # def stop_video(self):
            
            # self.record_video.stop_video()
            '''
            try:
                print("Stoping video(1) - View Script")
                self.record_video.stop_video()
                self.VIDEO_DEVICE_CONNECTED = False
                self.REC_VIDEO = False
                self.data_recording_check()
                self.ui.btn_connectToVideoDevice.setEnabled(True)
                self.ui.btn_disconnectFromVideoDevice.setEnabled(True)  
            except:
                print("No video device connected")
            '''
            
        # def display_video_frame(self, pixmap_image: QPixmap):
            # self.ui.img_label_measure.setPixmap(pixmap_image)
        
        # def assign_video_device_index(self):
            # self.VIDEO_DEVICE_IDX = int(self.ui.cbx_videoSelectedDevices.currentText())
            # print(self.VIDEO_DEVICE_IDX)
            
            
    #### BLUETOOTH #############
    # M5Stick C         
        # def m5connect_bluetooth(self, progress_callback):
            # if self.watch_address != "":
                # self.init_bt_data()
                # self.socket = QBluetoothSocket(QBluetoothServiceInfo.RfcommProtocol)
                # print(self.socket)
                # self.socket.connectToService(QBluetoothAddress(self.watch_address), QBluetoothUuid(self.watch_address)) 
        
                # #if not os.path.isdir('.././data/'):
                 # #   os.mkdir('.././data/')
                  # #  print("/data/ directory does not exist. Creating it ... ")
                # #self.fullFilePath = '.././data/'
                # self.sessionSaveName = datetime.now().strftime("%m_%d_%Y_%H_%M_%S") 
                
                
                # # self.socket.error.connect(self.connect_bluetooth_error)
                            
                # self.socket.readyRead.connect(self.readSocket)
                # self.socket.stateChanged.connect(self.monitor_socket_state)
                # self.socket.error.connect(self.showDialogBT)
        
                
                # self.t0 = time.time()
                # print(datetime.now()) 
                # self.ui.btn_m5connectToBluetoothDevice.setEnabled(False)
                # self.BT_DEVICE_CONNECTED = True
                # self.data_recording_check()
            # else:
                # self.showDialogSelectBTDevice()
                # self.update_bluetooth_display()
    
        # def monitor_socket_state(self, state):
            # print("State:" + str(state))
            # print("socket state changed")
            # if (state == self.socket.SocketState.UnconnectedState):
                # self.t1 = time.time()
                # total = self.t1-self.t0
                # print(total)
                # print(datetime.now())
                # self.ui.btn_m5connectToBluetoothDevice.setEnabled(True)
                
        # def connect_bluetooth_error(self, socket_error):
            # print("Bluetooth connection error")
            # print(socket_error)
               
        # def m5disconnect_bluetooth(self): 
            # try:
                # self.socket.disconnectFromService()
                # self.ui.btn_m5connectToBluetoothDevice.setEnabled(True)
                # self.ui.btn_m5connectToBluetoothDevice.setEnabled(True)
                # if self.REC_BT:
                    # self.write_btdata_csv()
                # self.clear_bt_data()
                # self.BT_DEVICE_CONNECTED = False
                # self.REC_BT = False
                # self.data_recording_check()
                    
            # except:
                # print("No BT device connected")
            
        # def readSocket(self):
    
            # try:
                # # ApplicationWindow.SocketFloat = float(self.socket.read(1024).decode())
                # # print(datetime.now().strftime("%m/%d/%Y, %H:%M:%S") + "," + self.socket.read(512).decode())
                # self.data = self.socket.read(512).decode()
                # #print(self.data)
                # self.decode_bluetooth_data()
                
            # except:
                # ApplicationWindow.SocketFloat = 0.0
        
        # def decode_bluetooth_data(self):
            # spStr = self.data.split("\r\n")
            # for i in range(0,len(spStr)):
                # measurementInstance = spStr[i].split(",")
                
                # ApplicationWindow.SocketFloat = float(measurementInstance[4])
                
                # if self.REC_BT:
                    # if len(measurementInstance)== 6: # 6 is the number of values we expect for 3 (acc) and 3 (gyro)
        
                        # self.timeStamp.append(datetime.now().strftime("%m_%d_%Y_%H:%M:%S.%f"))
        
                        # self.ax.append(float(measurementInstance[0]))
                        # self.ay.append(float(measurementInstance[1]))
                        # self.az.append(float(measurementInstance[2]))
                        # self.gx.append(float(measurementInstance[3]))
                        # self.gy.append(float(measurementInstance[4]))
                        # self.gz.append(float(measurementInstance[5]))
                        # print(len(self.ax))
                    # else:
                        # print("Incomplete accelerometer frame")
    
    
    # # Mbient_MMR
        # def Mbconnect_bluetooth(self):
            # print("Connecting to MBient")
            # #Sanity Check
            # print(self.watch_address)
          
            # try:
                    
                # self.Mbstates = connect_to_device(self.watch_address)
                
                
                # for s in self.Mbstates:
                    # mbLed.flash_led(s.device)
                # configure_devices(self.Mbstates)
                # # self.initialize_osc()
                
                # start_Mbient_worker = Worker(start_devices,states = self.Mbstates) 
                # self.threadpool.start(start_Mbient_worker) 
                # #start_devices(self.Mbstates)
                # for s in self.Mbstates:
                    # s.plotV.connect(receive_plot_data)
                    # s.plotV.connect(transmit_osc)
                
                # self.ui.btn_MbconnectToBluetoothDevice.setEnabled(False)
                # self.ui.btn_MbdisconnectFromBluetoothDevice.setEnabled(True)
                # self.MBIENT_DEVICE = True
                # self.BT_DEVICE_CONNECTED = True
                # self.data_recording_check()
    
    
            # except:
                # self.showDialogCannotConnectMb()
                # print("Cannot connect. Please try again")
        
        
        # def Mbdisconnect_bluetooth(self):
            # # This takes a while.  Add delay or wait.
            # print("Disconnect MBient")
            # release_devices(self.Mbstates)
            # self.ui.btn_MbconnectToBluetoothDevice.setEnabled(True)
            # self.ui.btn_MbdisconnectFromBluetoothDevice.setEnabled(False)
            # if self.REC_BT:
                # self.write_btdata_csv()
            # self.REC_BT = False
            # self.BT_DEVICE_CONNECTED = False
            # self.MBIENT_DEVICE = False
            # self.data_recording_check()
            # # Give us an indication of the number of MBient samples captured   
            # for s in self.Mbstates:
                # print("---Total IMU samples RECORDED---", len(s.ax))
                
     
        # def write_btdata_csv(self):
            # print("Writing IMU CSV file")
            # with open(self.fullFilePath + self.participant_name +"_"+ self.session    Name + ".csv", 'w', newline='') as fp:
                # self.writer = csv.writer(fp, delimiter=',')
                # if self.MBIENT_DEVICE:
                    # for s in self.Mbstates:
                        # s.ax.insert(0,'ax')
                        # s.ay.insert(0,'ay')
                        # s.az.insert(0,'az')
                        # s.gx.insert(0,'gx')
                        # s.gy.insert(0,'gy')
                        # s.gz.insert(0,'gz')
                        # s.timeStamp.insert(0,'time')
                        # s.sampleStamp.insert(0,'sample')
                        # self.writer.writerow(s.ax)
                        # self.writer.writerow(s.ay)
                        # self.writer.writerow(s.az)
                        # self.writer.writerow(s.gx)
                        # self.writer.writerow(s.gy)
                        # self.writer.writerow(s.gz)
                        # self.writer.writerow(s.timeStamp)
                        # self.writer.writerow(s.sampleStamp)
                # else:                        
                    # self.writer.writerow(self.ax)
                    # self.writer.writerow(self.ay)
                    # self.writer.writerow(self.az)
                    # self.writer.writerow(self.gx)
                    # self.writer.writerow(self.gy)
                    # self.writer.writerow(self.gz)
                    # self.writer.writerow(self.timeStamp)
                # fp.close()
            
                
        # def init_bt_data(self):
            # self.ax = ["ax"]
            # self.ay = ["ay"]
            # self.az = ["az"]
            # self.gx = ["gx"]
            # self.gy = ["gy"]
            # self.gz = ["gz"]
            # self.timeStamp=["time"]
        
    
        
        # def clear_bt_data(self):
            # print("Reseting accelerometer arrays")
            # self.ax.clear()
            # self.ay.clear()
            # self.az.clear()
            # self.gx.clear()
            # self.gy.clear()
            # self.gz.clear()
            # self.timeStamp.clear()
    
        # def discover_bluetooth(self):
            # # self.ui.btn_searchBluetoothDevices.setEnabled(False)
            # self.agent = QBluetoothDeviceDiscoveryAgent(self) # Create an instance of the agent
            # self.agent.deviceDiscovered.connect(self.display_bluetooth_devices_progress)
            # self.agent.finished.connect(self.display_bluetooth_devices)
            # self.agent.setLowEnergyDiscoveryTimeout(1000)
            # self.agent.start()
            
        # def display_bluetooth_devices_progress(self, *args, **kwargs):
            # print ("Searching for bluetooth devices ...", args,  kwargs)
            
        # def display_bluetooth_devices(self, *args, **kwargs): 
            # print ("DISPLAY DEVICES FINISHED", args,  kwargs)
            # print(type(self.agent.discoveredDevices()))
            # list_of_devices_list = []
            # for var in self.agent.discoveredDevices():
                # list_of_devices_list.append(var.name() + '   ' + var.address().toString())
            # print(list_of_devices_list)
            # self.ui.cbx_bluetoothDevices.clear()
            # self.ui.cbx_bluetoothDevices.addItems(list_of_devices_list)
            # self.ui.btn_searchBluetoothDevices.setEnabled(True)
       
        # def initialize_bluetooth_selected_devices(self):
            # print("initialized")
            
        # def initialize_osc(self):
            # self.ip = "127.0.0.1"
            # self.port = 3001
            # self.client = SimpleUDPClient(self.ip, self.port)
            # print("OSC successfully initialized\n")
            
        
     # #### RECORD data  #############  
     
        # def start_recording_data(self):
            # if self.REC_BT == True or self.REC_VIDEO == True: # something is recording
                # self.stop_video()
                # # print("Recording(1)...")
                # self.ui.btn_start_record.setText("RECORD")
                # self.m5disconnect_bluetooth()
                # if self.MBIENT_DEVICE:
                    # self.Mbdisconnect_bluetooth()
                    # for s in self.Mbstates:
                        # s.RECORD_MBIENT = False
                       
            # elif self.participant_name != "": #There is a name in the box. # Nothing is recording
                # print("Recording(2)...")
                # if (not self.BT_DEVICE_CONNECTED or not self.MBIENT_DEVICE) and self.VIDEO_DEVICE_CONNECTED:
                    # self.showDialogRECSingleStream(0) #Dialog "You are only recording video"
                # if not self.VIDEO_DEVICE_CONNECTED and (self.BT_DEVICE_CONNECTED or self.MBIENT_DEVICE):
                    # self.showDialogRECSingleStream(1) #Dialog "You are only recording bluetooth"
                    
                # elif self.VIDEO_DEVICE_CONNECTED and (self.BT_DEVICE_CONNECTED or self.MBIENT_DEVICE):
                    # self.REC_BT = True
                    # self.REC_VIDEO = True
                    # for s in self.Mbstates:
                        # s.RECORD_MBIENT = True
                       
                # if self.REC_VIDEO or self.REC_BT:    
                    # print("Recording...")
                    # self.sessionSaveName = datetime.now().strftime("%m_%d_%Y_%H_%M_%S")
                    
                    # if self.VIDEO_DEVICE_CONNECTED:
                        # fileName = self.fullFilePath + self.participant_name +"_"+ self.sessionSaveName 
                        # self.record_video.start_recording(fileName)
                        # self.ui.btn_disconnectFromVideoDevice.setEnabled(False)
                    # if self.BT_DEVICE_CONNECTED:
                        # self.ui.btn_m5disconnectFromBluetoothDevice.setEnabled(False)
                        # self.ui.btn_MbdisconnectFromBluetoothDevice.setEnabled(False)
                    # self.ui.btn_start_record.setText("STOP RECORDING")
               
    
            # else:
                # self.showDialogParticipantNameREC()
                # self.update_bluetooth_display()
                
        # def data_recording_check(self):       
            # if not self.BT_DEVICE_CONNECTED and not self.VIDEO_DEVICE_CONNECTED: # Nothing connected
                # self.ui.btn_start_record.setEnabled(False)
                
            # if self.VIDEO_DEVICE_CONNECTED or self.BT_DEVICE_CONNECTED or self.MBIENT_DEVICE: # Something connected
                # self.ui.btn_start_record.setEnabled(True)
        
         
            
     # #### GUI FILE HANDLING FEEDBACK  #############  
     
        # def assign_participantID(self):
            # if self.ui.lne_participantID.text() != '': 
                # self.participant_name = self.ui.lne_participantID.text()
                # self.update_bluetooth_display()
        
        # def m5assign_bluetooth_device_details(self):
            # self.watch_number = self.ui.cbx_m5bluetoothSelectedDevices.currentText().split(',')[0]
            # self.watch_address = self.ui.cbx_m5bluetoothSelectedDevices.currentText().split(',')[1]
            # self.watch_name = self.ui.cbx_m5bluetoothSelectedDevices.currentText().split(',')[2]
            # self.update_bluetooth_display()
            
        # def Mbassign_bluetooth_device_details(self):
            # self.watch_number = self.ui.cbx_MbbluetoothSelectedDevices.currentText().split(',')[0]
            # self.watch_address = self.ui.cbx_MbbluetoothSelectedDevices.currentText().split(',')[1]
            # self.watch_name = self.ui.cbx_MbbluetoothSelectedDevices.currentText().split(',')[2]
            # self.update_bluetooth_display()
        
        # def update_bluetooth_display(self):
            # self.ui.txt_debugText.clear()
            # self.ui.txt_debugText.insertPlainText("\r" + "Participant ID: " + self.participant_name + "\r")     
            # self.ui.txt_debugText.insertPlainText("Time stamp: " + datetime.now().strftime("%m/%d/%Y, %H:%M:%S") + "\r")     
            # self.ui.txt_debugText.insertPlainText("Watch number: " + self.watch_number + "\r")
            # self.ui.txt_debugText.insertPlainText("Watch address: " + self.watch_address + "\r")
            # self.ui.txt_debugText.insertPlainText("Watch name: " + self.watch_name + "\r")
           
            # if ((self.ui.cbx_m5bluetoothSelectedDevices.currentIndex() != -1) and (self.participant_name != "")):
                # self.ui.btn_m5connectToBluetoothDevice.setEnabled(True)
                 
    # #### UI Dialog boxes #############      
    
        # def showDialogBT(self,error):
            # self.write_btdata_csv()
            # self.clear_bt_data()
            # msgBox = QMessageBox()
            # msgBox.setIcon(QMessageBox.Critical)
            # msgBox.setText("No accelerometer data received. Please check device battery")
            # msgBox.setWindowTitle("Battery Low")
            # msgBox.setStandardButtons(QMessageBox.Ok)
            # returnValue = msgBox.exec()
            # if returnValue == QMessageBox.Ok:
                # self.REC_BT = False
                # self.BT_DEVICE_CONNECTED = False
                # self.data_recording_check()
                # print('OK clicked. BT disconnected')
                
        # def showDialogParticipantNameREC(self):
            # msgBox = QMessageBox()
            # msgBox.setIcon(QMessageBox.Warning)
            # msgBox.setText("You need to enter a Participant ID to record data")
            # msgBox.setWindowTitle("Participant ID")
            # msgBox.setStandardButtons(QMessageBox.Ok)
            # returnValue = msgBox.exec()
            # if returnValue == QMessageBox.Ok:
                # print('OK clicked. Participand ID missing')
             
        # def showDialogRECSingleStream(self, code):
            # msgBox = QMessageBox()
            # msgBox.setIcon(QMessageBox.Warning)
            # if code == 0:
                # messageText = "You are only recording video data"
            # elif code == 1:
                # messageText = "You are only recording Bluetooth data"
            # msgBox.setText(messageText)
            # msgBox.setInformativeText("Do you want to proceed?");
            # msgBox.setWindowTitle("Record Data")
            # msgBox.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            # returnValue = msgBox.exec()
            # if returnValue == QMessageBox.Yes and code == 1:
                # self.REC_BT = True
                # for s in self.Mbstates:
                    # s.RECORD_MBIENT = True
            # if returnValue == QMessageBox.No and code == 1:
                # self.REC_BT = False
                # for s in self.Mbstates:
                    # s.RECORD_MBIENT = False
            # if returnValue == QMessageBox.Yes and code == 0:
                # self.REC_VIDEO = True
            # if returnValue == QMessageBox.No and code == 0:
                # self.REC_VIDEO = False
                
        # def showDialogSelectBTDevice(self):
            # msgBox = QMessageBox()
            # msgBox.setIcon(QMessageBox.Warning)
            # msgBox.setText("Please select one watch from the list")
            # msgBox.setWindowTitle("Bluetooth Device")
            # msgBox.setStandardButtons(QMessageBox.Ok)
            # returnValue = msgBox.exec()
            # if returnValue == QMessageBox.Ok:
                # print('OK clicked. Select BT device')
                
        # def showDialogCannotConnectMb(self):
            # msgBox = QMessageBox()
            # msgBox.setIcon(QMessageBox.Warning)
            # msgBox.setText("Cannot connect to " + self.watch_name + "\n" + "Please try again")
            # msgBox.setWindowTitle("Bluetooth Device")
            # msgBox.setStandardButtons(QMessageBox.Ok)
            # returnValue = msgBox.exec()
            # if returnValue == QMessageBox.Ok:
                # print('OK clicked. Please try again to connect')
                   
    # #### ELAN PROCESSING #############  
            
        # def export_data(self, file_type):
            # fullFilePath = './data/'
            # SessionSaveName = datetime.now().strftime("%m_%d_%Y_%H_%M_%S") 
            # print(file_type)
            # if (file_type == 'mat'):
                # Trajectories = {'Count': 'count',
                                # 'Labels': 'labels',     
                                # 'Data': 'data'}
    
                # Annotations = {'Count': 'count', 
                               # 'Labels': 'labels', 
                               # 'Data': 'data',
                               # 'Frequencies': 'frequencies'}
              
                # topLevel = {'File': fullFilePath, 
                            # 'Timestamp': 'timestamp', 
                            # 'StartFrame': 'startframe', 
                            # 'Frames': 'frames',
                            # 'FrameRate': 'framerate',
                            # 'Trajectories': Trajectories,
                            # 'Annotations': Annotations}
              
                # sio.savemat(fullFilePath + SessionSaveName + '.mat', {"SessionSaveName": topLevel})
                
            # elif (file_type == 'csv'):
                # with open(fullFilePath + SessionSaveName + ".csv", 'w', newline='') as file:
                    # writer = csv.writer(file, delimiter=' ')
                    # writer.writerows(self.eaf_analysis_list)
                    # # https://docs.python.org/3/library/csv.html#csv.DictWriter
            
            # elif (file_type == 'eaf'):
                # self.eaf_object = pympi.Elan.Eaf()
                # self.eaf_object.add_tier("ChewViewTestTier")
                # self.eaf_object.add_annotation("ChewViewTestTier", 1, 10000,"TestAnnotation")
                # self.eaf_object.remove_linked_files()   
                # # self.eaf_object.to_file(self.eaf_file_path.replace('.eaf', '_fto.eaf'))
                # # self.eaf_object.to_file(fullFilePath + SessionSaveName + '.eaf')
                # self.eaf_object.to_file(r"C:\Users\Scott\Documents\GIT_PROJECTS\EatingBehaviours\eating_behaviours\Python\test.eaf")
            # else:
                # print("EXPORT WITH NOTHING")
                
    #### APP CLEANUP #############        
        def cleanUp(self):
            logging.shutdown()
            try:
                self.socket.disconnectFromService()
            except:
                print("No bluetooth connected.      Closing...")
                logging.info("No bluetooth connected.      Closing...")
    
            try:
                self.record_video.close_camera()            
            except:
                print("No video device connected.  Closing...")
                logging.info("No video device connected.  Closing...")
    
            try:
                if (os.path.exists(self.fullFilePath + self.participant_name +"_"+ self.sessionSaveName + ".csv")):
                    print("IMU data was saved.  Closing...")
                    logging.info("IMU data was saved..  Closing...")
                else:
                    try:
                        self.write_btdata_csv()
                        if (len(self.ax)>1): # There is something to save - not just an empty file.
                            self.write_btdata_csv()
                            self.record_video.close_camera()
                    except:
                        print("No IMU data to save.  Closing...")
                        logging.info("No IMU data.  Closing...")
            except:
                print("No IMU data.  Closing...") 
                logging.info("No IMU data.  Closing...") 
            
            try:
                if (os.path.exists(self.fullFilePath + self.participant_name +"_"+ self.sessionSaveName + "_videoWallTS.csv") or 
                os.path.exists(self.fullFilePath + self.participant_name +"_"+ self.sessionSaveName + "_videoElapTS.csv") or 
                os.path.exists(self.fullFilePath + self.participant_name +"_"+ self.sessionSaveName + "_videoLogfile.csv")):
                    print("Wallclock, elapsed, and log file data saved")
                    logging.info("Wallclock, elapsed, and log file data saved")
                else:
                    try:
                        if (len(self.record_video.videoTimestampsElapsed)>1):
                            self.record_video.write_vTimestamps_csv()
                            
                    except:
                        print("No timestamp data to save.  Closing...")
                        logging.info("No timestamp data to save.  Closing...")        
            except:
                print("No timestamp data.  Closing...")
                logging.info("No timestamp data.  Closing...")
    
    except Exception as err:
        logging.critical(err)  
        print(err)  
        logging.shutdown()
    
    ##### MBIENT STUFF       
    
    # def connect_to_device(device_mac_address):
    
        # states = []
        # d = MetaWear("device_mac_address")
        # d.connect()
        # print("Connected to " + d.address)
        # states.append(State(d))
        # return states
    
    # def receive_plot_data(p: float):
        # ApplicationWindow.MbientFloat = p
        # # print('Received plot data: '+ str(ApplicationWindow.MbientFloat))
        # return  ApplicationWindow.MbientFloat
    
    # def transmit_osc(p: float):
        # ApplicationWindow.client.send_message("/some/address", p)
        
    
    # def configure_devices(states):
        # for s in states:
            # print("Configuring %s" % (s.device.address))
            # s.setup()
            
    # def start_devices(states):
        # print("started")
        # for s in states:
            
            # s.start()        
            # print("connected")
    
    # def release_devices(states):
        # print("Devices released")
        # events = []
        # for s in states:
            # e = Event()
            # events.append(e)
    
            # s.device.on_disconnect = lambda s: e.set()
            # libmetawear.mbl_mw_debug_reset(s.device.board)
    
        # for e in events:
            # e.wait()
        

                

def main():
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True) #enable highdpi scaling
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True) #use highdpi icons
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    app = QtWidgets.QApplication(sys.argv)
    # pixmap = QPixmap("./artwork/icons/bmc_logo_splash.png")
    pixmap = QPixmap("./resources/images/bmc_logo_splash.png")
    splash = QSplashScreen(pixmap)
    splash.show()
    time.sleep(0.75)
    splash.close()
    application = ApplicationWindow()
    app.aboutToQuit.connect(application.cleanUp)
    application.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
    
   