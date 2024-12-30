# ----------------------------------------------------------------------- #
# The OpenSim API is a toolkit for musculoskeletal modeling and           #
# simulation. See http://opensim.stanford.edu and the NOTICE file         #
# for more information. OpenSim is developed at Stanford University       #
# and supported by the US National Institutes of Health (U54 GM072970,    #
# R24 HD065690) and by DARPA through the Warrior Web program.             #
#                                                                         #
# Copyright (c) 2005-2019 Stanford University and the Authors             #
# Author(s): James Dunne                                                  #
#                                                                         #
# Licensed under the Apache License, Version 2.0 (the "License");         #
# you may not use this file except in compliance with the License.        #
# You may obtain a copy of the License at                                 #
# http://www.apache.org/licenses/LICENSE-2.0.                             #
#                                                                         #
# Unless required by applicable law or agreed to in writing, software     #
# distributed under the License is distributed on an "AS IS" BASIS,       #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or         #
# implied. See the License for the specific language governing            #
# permissions and limitations under the License.                          #
# ----------------------------------------------------------------------- 

# Example code to perform orienation tracking with OpenSense. This
# script uses the OpenSense library functions and is part of the OpenSense
# Example files. 

# Import OpenSim Libraries
import opensim as osim
from math import radians
import pandas as pd
import os

def opensense_orientation_tracking(self, model_file_name, orienation_file_name, rotations, range_from, range_to, output_model_file_name, visualize_flag, range_full, output_file_directory):
    # Set variables to use
    # modelFileName = 'calibrated_Rajagopal_2015.osim';                # The path to an input model
    # orientationsFileName = 'boo.sto';   # The path to orientation data for calibration 
    # sensor_to_opensim_rotation = osim.Vec3(-pi/2, 0, 0); # The rotation of IMU data to the OpenSim world frame
    # visualizeTracking = True;  # Boolean to Visualize the tracking simulation
    # startTime = 1;          # Start time (in seconds) of the tracking simulation. 
    # endTime = 10;              # End time (in seconds) of the tracking simulation.
    # resultsDirectory = 'IKResults';
    
    # print(model_file_name)
    # print(orienation_file_name)
    # print(rotations)
    # print(range_from)
    # print(range_to)
    # print(output_model_file_name)
    
    
    modelFileName = model_file_name;                # The path to an input model
    orientationsFileName = orienation_file_name;   # The path to orientation data for calibration 
    sensorToOpensimRotation = osim.Vec3(radians(int(rotations[0])), radians(int(rotations[1])), radians(int(rotations[2]))); # The rotation of IMU data to the OpenSim world frame
    visualizeTracking = visualize_flag;  # Boolean to Visualize the tracking simulation
    startTime = range_from;          # Start time (in seconds) of the tracking simulation. 
    endTime = range_to;              # End time (in seconds) of the tracking simulation.
    
    
    # if os.path.exists('C:/Users/scottB/Desktop'):
    
    #     resultsDirectory = 'C:/Users/scottB/Desktop';
    # else:
    
    print(output_model_file_name)
    # print("--here--")
    
        
    # resultsDirectory = output_file_directory + output_model_file_name.split('/')[-2];
    resultsDirectory = output_file_directory;
    
    if (startTime == '-1') and (endTime == '-1'):
        print("Full range")
        startTime = 0;
        endTime = range_full
        # df = pd.read_csv('C:/Users/Scott/Dropbox/Model90_1_snapshots/movimiento_90.sto',header=6,sep='\t|,',engine='python')
        # endTime = df.iloc[[-1],[0]].iat[0,0]
     
    print('modelFileName', modelFileName)
    print('orientationsFileName', orientationsFileName)
    print('sensorToOpensimRotation', sensorToOpensimRotation)
    print('resultsDirectory', resultsDirectory)
    
    
    
    
    
    # Instantiate an InverseKinematicsTool
    imuIK = osim.IMUInverseKinematicsTool();
     
    # Set tool properties
    imuIK.set_model_file(modelFileName);
    imuIK.set_orientations_file(orientationsFileName);
    imuIK.set_sensor_to_opensim_rotations(sensorToOpensimRotation)
    imuIK.set_results_directory(resultsDirectory)
    
    # Set time range in seconds
    imuIK.set_time_range(0, float(startTime)); 
    imuIK.set_time_range(1, float(endTime));   
    
    # Run IK
    imuIK.run(visualizeTracking);
    