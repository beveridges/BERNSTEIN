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
# Licensed under the Apache License, Version 2.0 (the "License")         #
# you may not use this file except in compliance with the License.        #
# You may obtain a copy of the License at                                 #
# http://www.apache.org/licenses/LICENSE-2.0.                             #
#                                                                         #
# Unless required by applicable law or agreed to in writing, software     #
# distributed under the License is distributed on an "AS IS" BASIS,       #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or         #
# implied. See the License for the specific language governing            #
# permissions and limitations under the License.                          #
# ----------------------------------------------------------------------- #

# # Import OpenSim libraries
import opensim as osim
import math 


#THIS ISED TO BE A SCRIPT and NOT a METHOD

def opensense_calibrate_model(self, model_file_name, orientation_file_name, *args):
 
    # Set variables to use
    # modelFileName = './opensim/Rajagopal_2015.osim';          # The path to an input model
    # modelFileName = 'C:/Users/Scott/Dropbox/Model90_1_snapshots/Rajagopal2015_opensense_upper_R_unlocked_inc_pose90.osim';          # The path to an input model
    # orientationsFileName = orientations_file_name;   # The path to orientation data for calibration 
    # orientationsFileName = 'C:/Users/Scott/Dropbox/Model90_1_snapshots/quieto_pose_90.sto';   # The path to orientation data for calibration 
    # orientationsFileName = './tests/tw0_arm_quieto_latest.sto';   # The path to orientation data for calibration 
    
    if args and args[0] is not None:    
        sTosr = osim.Vec3(math.radians(int(args[0][0])),math.radians(int(args[0][1])),math.radians(int(args[0][2])));
    else:
        sTosr = osim.Vec3(-math.pi/2, 0, 0);       
        
    if args and len(args) > 1 and args[1] is not None:
        bIMUn = 'torso_imu';
    else:
        bIMUn = args[1];
    
    if args and len(args) > 2 and args[2] is not None:
        bIMUh = 'z';
    else:
        bIMUh = args[2];
       
    
    
    mFn = model_file_name;
    oFn = orientation_file_name;
    # sTosr = args[0];
    # bIMUn = args[1];
    # bIMUh = args[2];
    

    # nnn  = osim.Vec3(math.radians(int(sTosr[0])),math.radians(int(sTosr[1])),math.radians(int(sTosr[2])))
    # This orientation is the default
    # sensor_to_opensim_rotations = osim.Vec3(-math.pi/2, 0, 0);# The rotation of IMU data to the OpenSim world frame
    # baseIMUName = 'torso_imu';                     # The base IMU is the IMU on the base body of the model that dictates the heading (forward) direction of the model.
    # baseIMUHeading = 'z';                           # The Coordinate Axis of the base IMU that points in the heading direction. 
    visulizeCalibration = False;                     # Boolean to Visualize the Output model
    
    # Instantiate an IMUPlacer object
    imuPlacer = osim.IMUPlacer();
    
    # Set properties for the IMUPlacer
    imuPlacer.set_model_file(mFn);
    imuPlacer.set_orientation_file_for_calibration(oFn);
    imuPlacer.set_sensor_to_opensim_rotations(sTosr);
    imuPlacer.set_base_imu_label(bIMUn);
    imuPlacer.set_base_heading_axis(bIMUh);
    
    # Run the IMUPlacer
    imuPlacer.run(visulizeCalibration); 
       
    # # Get the model with the calibrated IMU
    model = imuPlacer.getCalibratedModel();
    
    # # Get filename for save
    mFn = mFn[0].split('/')[-1]    
    
    print(model)
    if model is None:
        print("❌ No se generó el modelo calibrado. El objeto `model` es None.")
        return
    try:
        print("🟡 Intentando guardar el modelo calibrado...")
        model.printToXML(output_model_path)
        print(f"✅ Modelo guardado en: {output_model_path}")
    except Exception as e:
        print(f"❌ Error al guardar el modelo: {e}")
    print(f"✅ Modelo calibrado guardado en: {output_model_path}")
    return model;
    
    
    # # Print the calibrated model to file.
    # model.printToXML('foo1.osim')
   
    imuPlacer.__swig_destroy__;