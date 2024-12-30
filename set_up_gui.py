# -- PYQT  -----------------------
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *#Qt, QThread, QTimer, pyqtSignal, QRunnable, pyqtSlot
from PyQt5.QtGui import *#QKeySequence, QIcon  ## QKeySequence encapsulates a key sequence as used by shortcuts.
from PyQt5.QtBluetooth import *
from PyQt5 import QtGui, QtCore, QtWidgets

m5_manual_list_of_devices_list = ["1,D8:A0:1D:4F:A9:6E,M5STICKC_1", 
                                   "2,D8:A0:1D:54:A6:D2,M5STICKC_2",
                                   "3,D8:A0:1D:55:37:AE,M5STICKC_3",
                                   "4,D8:A0:1D:55:A3:7E,M5STICKC_4",
                                   "5,D8:A0:1D:55:A4:E6,M5STICKC_5",
                                   "6,D8:A0:1D:46:38:8E,M5STICKC_6",
                                   "7,D8:A0:1D:55:A5:AE,M5STICKC_7",
                                   "8,D8:A0:1D:55:A3:B2,M5STICKC_8",
                                   "9,D8:A0:1D:46:48:E2,M5STICKC_9",
                                   "10,D8:A0:1D:56:BB:FE,M5STICKC_10",
                                   "11,D8:A0:1D:55:A5:4E,M5STICKC_11",
                                   "12,D8:A0:1D:56:BD:C2,M5STICKC_12",
                                   "13,D8:A0:1D:56:42:46,M5STICKC_13",
                                   "14,D8:A0:1D:58:3E:4A,M5STICKC_14",
                                   "15,D8:A0:1D:58:43:7A,M5STICKC_15",
                                   "16,D8:A0:1D:58:41:AA,M5STICKC_16",
                                   "17,D8:A0:1D:58:38:06,M5STICKC_17",
                                   "18,D8:A0:1D:56:0A:46,M5STICKC_18",
                                   "19,D8:A0:1D:56:10:7E,M5STICKC_19",
                                   "20,D8:A0:1D:58:4D:8A,M5STICKC_20",
                                   "21,D8:A0:1D:58:38:0E,M5STICKC_21",
                                   "22,D8:A0:1D:58:52:76,M5STICKC_22"]


Mb_manual_list_of_devices_list = ["0,CB:43:11:E5:84:8D,Mbient_MMR_0",
                                  "1,CD:81:E9:28:15:CB,Mbient_MMR_1",
                                  "2,FF:57:AB:2D:37:B0,Mbient_MMR_2",                                
                                  "3,C9:5B:E3:43:03:18,Mbient_MMR_3",                                
                                  "4,EF:68:3B:34:84:8D,Mbient_MMR_4",
                                  "5,CC:F9:21:16:60:45,Mbient_MMR_5",
                                  "6,D9:F0:66:DD:E7:A3,Mbient_MMR_6",
                                  "7,E6:F2:6D:A6:71:46,Mbient_MMR_7",
                                  "8,DF:99:60:53:3D:FA,Mbient_MMR_8"]   

def setup(self):
        ## ------- MENU BAR ------- ##
        self.file_menu = self.menuBar().addMenu("&Archivo")
        self.tools_menu = self.menuBar().addMenu("&Herramientas")
        self.menuBar().setStyleSheet("font-size: 10pt; font-family: 'Helvetica';")
        
        
        # CREATE action
        self.load_DOT_csv_action = QAction("&Convertir Movella DOT .csv")
        # self.load_Metawear_csv_action = QAction("&Load Metawear MMR csv")
        # self.exportSIM_action = QAction("&Export to openSIM")
        # self.exportMETAWEAR_action = QAction("&Export to openMETAWEAR")
        # self.generateReport_action = QAction("&Generate report") 
        self.importDOTmot_action = QAction("&Importar DOT .mot") 
        # self.importMETAWEARmot_action = QAction("&Import METAWEAR sto") 
               
        
        #---------------------------------------------------------------
        self.tools_menu.excelProcessing_action = QAction("&Add EXCEL expression")
        self.tools_menu.imuPlacer_action = QAction("&IMU Posicionamiento")
        self.tools_menu.imuIK_action = QAction("&IMU Cinemática inversa")
        self.tools_menu.imuPlacer_imuIK_action = QAction("&Cinemática inversa y de posicionamiento de IMU")
        
                
        
        
        # ADD action
        self.file_menu.addAction(self.load_DOT_csv_action)
       # self.file_menu.addAction(self.load_Metawear_csv_action)
        # self.file_menu.addAction(self.exportSIM_action)
       # self.file_menu.addAction(self.exportMETAWEAR_action)
        #---------------------------------------------------------------
        #self.file_menu.addSeparator()
        #self.file_menu.addAction(self.generateReport_action)
        #---------------------------------------------------------------
        self.file_menu.addSeparator()   
        self.file_menu.addAction(self.importDOTmot_action)
        #self.file_menu.addAction(self.importMETAWEARmot_action)
        
       
        
        ## tools menu ##
        #self.tools_menu.addAction(self.tools_menu.excelProcessing_action)
        self.tools_menu.addAction(self.tools_menu.imuPlacer_action)
        self.tools_menu.addAction(self.tools_menu.imuIK_action)
        # self.tools_menu.addAction(self.tools_menu.imuPlacer_imuIK_action)
     

        # SHORTCUT
        self.load_DOT_csv_action.setShortcut(QKeySequence("Ctrl+L"))
        self.importDOTmot_action.setShortcut(QKeySequence("Ctrl+I"))
        # self.load_Metawear_csv_action.setShortcut(QKeySequence("Ctrl+M"))
        # self.exportSIM_action.setShortcut(QKeySequence("Ctrl+E"))
        # self.generateReport_action.setShortcut(QKeySequence("Ctrl+G"))
        
        # CALLBACK for the menu element        
        self.load_DOT_csv_action.triggered.connect(self.csv_converter)
        # self.load_Metawear_csv_action.triggered.connect(self.load_metawear_csv)
        # self.exportSIM_action.triggered.connect(self.create_opensim)
        # self.exportMETAWEAR_action.triggered.connect(self.create_metawear)
        
        # self.importMETAWEARmot_action.triggered.connect(self.import_metawear_mot)
        self.importDOTmot_action.triggered.connect(self.load_dot_mot)
        
        
        # self.generateReport_action.triggered.connect(self.generate_report)
        
        self.tools_menu.imuPlacer_action.triggered.connect(self.imu_placer)
        self.tools_menu.imuIK_action.triggered.connect(self.imu_ik)
        self.tools_menu.imuPlacer_imuIK_action.triggered.connect(self.imu_placer_imu_ik)
        
        
        
            
        

       
        
         
        
        # self.newSessionAction = QAction("&New Session")
        # self.openSessionAction = QAction("&Open Session")
        # self.openRecentSessionAction = QAction("&Open Recent Session")
        #self.closeAction = QAction("&Close")
        # # ----------------------------------------------------------
        # self.importELANProjectAction = QAction("Import &ELAN Project")
        # # ----------------------------------------------------------
        # self.importSessionDataAsEAFAction = QAction("EAF (.eaf)");
        # self.importSessionDataAsIMUAction = QAction("IMU/Watch file (.csv)");
        # self.importSessionDataAsVIDEOAction = QAction("Video File (.mp4)");
        # # ----------------------------------------------------------         
        # self.openFileAction = QAction("&Open File")
        # self.saveAction = QAction("&Save");
        # self.saveAsAction = QAction("Save &As...");
        # # ----------------------------------------------------------
        # self.exportSessionDataAsEAFAction = QAction("EAF (.eaf)");
        # self.exportSessionDataAsMATAction = QAction("Matlab (.mat)");
        # self.exportSessionDataAsXLSAction = QAction("Microsoft Excel (.xls)");
        # self.exportSessionDataAsCSVAction = QAction("CSV Tab delimted text file (.csv)");
        # ----------------------------------------------------------
        self.exitAction = QAction("&Salir")
        # ----------------------------------------------------------
        
        # --- FILE MENU ELEMENTS ---
        # self.newSessionAction.setShortcut(QKeySequence("Ctrl+N"))
        # self.file_menu.addAction(self.newSessionAction)
        # self.newSessionAction.setDisabled(True)
        # self.openSessionAction.setShortcut(QKeySequence("Ctrl+O"))
        # self.file_menu.addAction(self.openSessionAction)
        # self.openSessionAction.setDisabled(True)
        # self.file_menu.addAction(self.openRecentSessionAction)
        # self.openRecentSessionAction.setDisabled(True)
        # self.closeAction.setShortcut(QKeySequence("Ctrl+W"))
        # self.file_menu.addAction(self.closeAction)
        # self.closeAction.setDisabled(True)
        
        # ----------------------------------------------------------
        # self.file_menu.addAction(self.importELANProjectAction)
        # self.file_menu.addSeparator()
        # ----------------------------------------------------------
        # self.file_menu.addAction(self.openFileAction)
        # self.openFileAction.setDisabled(True)
        # self.file_menu.addAction(self.saveAction)
        # self.saveAction.setDisabled(True)
        # self.file_menu.addAction(self.saveAsAction)
        # self.saveAsAction.setDisabled(True)
        # self.file_menu.addSeparator()
        # ----------------------------------------------------------
        
        # Import sub file menu
        # self.file_menu_import_menu = self.file_menu.addMenu("Import...")

        # self.file_menu_import_menu.addAction(self.importSessionDataAsEAFAction) 
        # self.file_menu_import_menu.addAction(self.importSessionDataAsIMUAction) 
        # self.file_menu_import_menu.addAction(self.importSessionDataAsVIDEOAction)
        # self.importSessionDataAsVIDEOAction.setDisabled(False)
 

        
        # Export sub file menu
        # self.file_menu_export_menu = self.file_menu.addMenu("Export Session Data As...")
        
        # self.file_menu_export_menu.addAction(self.exportSessionDataAsEAFAction)
        # self.exportSessionDataAsEAFAction.setDisabled(False)
        # self.file_menu_export_menu.addAction(self.exportSessionDataAsMATAction)
        # self.exportSessionDataAsXLSAction.setDisabled(True)
        # self.file_menu_export_menu.addAction(self.exportSessionDataAsXLSAction)
        #self.exportSessionDataAsCSVAction.setDisabled(True)
        # self.file_menu_export_menu.addAction(self.exportSessionDataAsCSVAction)
                    
        self.file_menu.addSeparator()
        # ----------------------------------------------------------
        
        self.exitAction.setShortcut(QKeySequence("Ctrl+Q"))
        self.file_menu.addAction(self.exitAction)
        
        # --- FILE MENU CALLBACKS ---
        # self.openFileAction.triggered.connect(self.open_file)
        # self.saveAction.triggered.connect(self.save)    
        # self.saveAsAction.triggered.connect(self.save_as)
        self.exitAction.triggered.connect(self.close)
        
        # self.importSessionDataAsEAFAction.triggered.connect(self.import_elaf)
        # self.importELANProjectAction.triggered.connect(self.import_elan_project)
        
        # self.importSessionDataAsIMUAction.triggered.connect(self.import_imu)
        
        # self.exportSessionDataAsEAFAction.triggered.connect(lambda: self.export_data("eaf"))
        # self.exportSessionDataAsMATAction.triggered.connect(lambda: self.export_data("mat"))
        # self.exportSessionDataAsCSVAction.triggered.connect(lambda: self.export_data("csv"))
        
        
        ## --- EDIT MENU ---
        #self.edit_menu = self.menuBar().addMenu("&Edit")       
        #self.preferencesAction = QAction("&Preferences")
        
        # --- EDIT MENU ELEMENTS ---
        #self.edit_menu.addAction(self.preferencesAction)
        #self.preferencesAction.setDisabled(True)
        
        # --- EDIT MENU CALLBACKS ---
        # self.preferencesAction.triggered.connect(self.open_file)
        




        
        # --- HELP MENU ---
        self.help_menu = self.menuBar().addMenu("&Ayuda")
        
        self.aboutAction = QAction("&Acerca MOTUS")
        # self.helpContentsAction = QAction("&Help Contents")
        
        # --- HELP MENU ELEMENTS ---
        # self.helpContentsAction.setShortcut(QKeySequence("Ctrl+H"))
        # self.help_menu.addAction(self.helpContentsAction)
        # self.helpContentsAction.setDisabled(True)
        # self.help_menu.addSeparator()
        # ---------------------------------------------------------
        self.aboutAction.setShortcut(QKeySequence("Ctrl+A"))
        self.help_menu.addAction(self.aboutAction)
            
        # --- HELP MENU CALLBACKS ---
        self.aboutAction.triggered.connect(self.show_about_dialog)
        
        
        # _GRAFICANDO VARIABLES_
        # self.ui.cbx_imported_mot_x.currentTextChanged.connect(self.plot_spinbox_changed)
        self.ui.cbx_imported_mot_y.currentTextChanged.connect(self.plot_spinbox_changed)
        
        
        # self.ui.btn_BTN2.clicked.connect(self.just_a_test)
        
        
        # Bluetooth Device Buttons
        # M5Stick C
    
        # self.ui.btn_m5connectToBluetoothDevice.clicked.connect(self.m5connect_bluetooth)
        # self.ui.btn_m5disconnectFromBluetoothDevice.clicked.connect(self.m5disconnect_bluetooth)
        
        # self.ui.btn_m5connectToBluetoothDevice.setEnabled(True)
        
        # self.ui.cbx_m5bluetoothSelectedDevices.addItems(m5_manual_list_of_devices_list)
        # self.ui.cbx_m5bluetoothSelectedDevices.setCurrentIndex(-1)
        # self.ui.cbx_m5bluetoothSelectedDevices.currentTextChanged.connect(self.m5assign_bluetooth_device_details)
        
        # Mbient
        # self.ui.btn_MbconnectToBluetoothDevice.clicked.connect(self.Mbconnect_bluetooth)
        # self.ui.btn_MbdisconnectFromBluetoothDevice.clicked.connect(self.Mbdisconnect_bluetooth)
        
        # self.ui.cbx_MbbluetoothSelectedDevices.addItems(Mb_manual_list_of_devices_list)
        # self.ui.cbx_MbbluetoothSelectedDevices.setCurrentIndex(-1)
        # self.ui.cbx_MbbluetoothSelectedDevices.currentTextChanged.connect(self.Mbassign_bluetooth_device_details)
        
        # Video Device Buttons
        # self.ui.btn_connectToVideoDevice.clicked.connect(self.start_video)
        
        # self.ui.btn_disconnectFromVideoDevice.clicked.connect(self.stop_video)
        
        # Record Button
        # self.ui.btn_start_record.clicked.connect(self.start_recording_data)

        # self.ui.cbx_videoSelectedDevices.addItems(["0","1","2"])
        # self.ui.cbx_videoSelectedDevices.setCurrentIndex(-1)
        # self.ui.cbx_videoSelectedDevices.currentTextChanged.connect(self.assign_video_device_index)
        
        # ANALYZE TAB - Analyze EAF button
        # self.ui.btn_analyze_eaf.clicked.connect(self.analyze_eaf)
        
        # ANALYZE TAB - The AI button
        # self.ui.btn_theAI.clicked.connect(self.start_the_AI)
        
        # ------------------ DISABLE ALL MENUS ------------------
        # self.file_menu.menuAction().setVisible(True)
        # self.openFileAction.setVisible(False)
        # self.saveAction.setVisible(False)
        # self.saveAsAction.setVisible(False)
        # self.exitAction.setVisible(True)
        
        # self.openSessionAction.setVisible(False)
        # self.newSessionAction.setVisible(False)
        # self.openRecentSessionAction.setVisible(False)
        # self.closeAction.setVisible(False)
        # self.importELANProjectAction.setVisible(False)
                
        # self.file_menu_export_menu.menuAction().setVisible(True)
        # self.file_menu_import_menu.menuAction().setVisible(True)

        # self.importSessionDataAsEAFAction.triggered.connect(self.import_elaf)
        # self.importELANProjectAction.triggered.connect(self.import_elan_project)
        
        # self.exportSessionDataAsEAFAction.triggered.connect(lambda: self.export_data("eaf"))
        # self.exportSessionDataAsMATAction.triggered.connect(lambda: self.export_data("mat"))
        # self.exportSessionDataAsCSVAction.triggered.connect(lambda: self.export_data("csv"))
        
        
        #self.edit_menu.menuAction().setVisible(True)
        self.help_menu.menuAction().setVisible(True)
        
        
        
        # self.ui.btn_export_data_csv.clicked.connect(self.save_csv)
        
        # _GRAFICANDO_
        self.ui.spb_label_size.valueChanged.connect(self.label_size_change)
        self.ui.spb_tick_size.valueChanged.connect(self.tick_size_change)
        
        self.ui.led_titulo_text.textEdited.connect(self.titulo_size_change)
        self.ui.spb_titulo_text_size.valueChanged.connect(self.titulo_size_change)
        self.ui.led_legend_text.textEdited.connect(self.legend_text_change)
        self.ui.spb_legend_text_size.valueChanged.connect(self.legend_size_change)
        
        self.ui.spb_thickness_of_line.valueChanged.connect(self.line_thickness_change)

        # _LIMITES_
        # self.ui.RdAa_max.valueChanged.connect(self.y_axis_max_change)
        
        self.ui.RdAa_limite.valueChanged.connect(self.rango_de_articulacion_arriba_limite)
        self.ui.RdAa_min.valueChanged.connect(self.rango_de_articulacion_arriba_min)
        # self.ui.cbx_MEDIO.stateChanged.connect(self.update_medio_top_state)
        
        self.ui.RdAaB_limite.valueChanged.connect(self.rango_de_articulacion_abajo_limite)

        self.ui.btn_reset_x_axis.clicked.connect(self.main_reset_x_axis)
        self.ui.btn_reset_y_axis.clicked.connect(self.main_reset_y_axis)
        
        self.ui.btn_reset_arriba.clicked.connect(self.main_reset_high_ranges)
        self.ui.btn_reset_abajo.clicked.connect(self.main_reset_low_ranges)
        
        self.ui.tgl_arriba_rDa.stateChanged.connect(self.rDa_arriba_visibility)
        self.ui.tgl_abajo_rDa.stateChanged.connect(self.rDa_abajo_visibility)
        
        self.ui.RdAaB_max.valueChanged.connect(self.rango_de_articulacion_arriba_max)

                
        # _LIMITES DE EJE_
        self.ui.dsb_y_axis_max.valueChanged.connect(self.y_axis_max_change)
        self.ui.dsb_y_axis_min.valueChanged.connect(self.y_axis_min_change)
       
        self.ui.dsb_x_axis_max.valueChanged.connect(self.x_axis_max_change)
        self.ui.dsb_x_axis_min.valueChanged.connect(self.x_axis_min_change) 
        
        self.ui.RdAa_max.valueChanged.connect(self.y_axis_max_change2)
        self.ui.RdAaB_min.valueChanged.connect(self.y_axis_min_change2)
        
       
        self.ui.btn_one_button.clicked.connect(self.one_button_click)
        
        
        # ARROW TAB
        self.ui.led_flecha_arriba.textEdited.connect(self.x_text_arrow_change)
        self.ui.led_flecha_abajo.textEdited.connect(self.x_text_arrow_change_abajo)
        
        self.ui.dsb_x_pos_arrow_top.valueChanged.connect(self.x_pos_arrow_top_change)
        self.ui.dsb_y_pos_arrow_top.valueChanged.connect(self.y_pos_arrow_top_change)
        self.ui.dsb_length_arrow_top.valueChanged.connect(self.length_arrow_top_change)
        self.ui.cbx_show_flecha.stateChanged.connect(self.arrow_top_visibility)
        self.ui.spb_size_top_arrow_text.valueChanged.connect(self.top_arrow_size_change)
        # BOTTOM
        self.ui.dsb_x_pos_arrow_bottom.valueChanged.connect(self.x_pos_arrow_bottom_change)
        self.ui.dsb_y_pos_arrow_bottom.valueChanged.connect(self.y_pos_arrow_bottom_change)
        self.ui.dsb_length_arrow_bottom.valueChanged.connect(self.length_arrow_bottom_change)
        self.ui.spb_size_bottom_arrow_text.valueChanged.connect(self.bottom_arrow_size_change)
        
        self.ui.cbx_show_flecha.stateChanged.connect(self.flechas_state_changed)
        
        
        

        
