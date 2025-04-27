import pandas as pd
import os
from opensim import Model, IMUPlacer, Vec3
import opensim
# <-- Adjust to your real OpenSim install location
os.environ["OPENSIM_HOME"] = r"C:\OpenSim 4.5"
opensim.Logger.setLevelString("debug")


def opensense_calibrate_model(params):
    print("👣 Entered opensense_calibrate_model")

    model_path = params["model_path"]
    orientation_path = params["orientation_path"]
    output_model_path = params["output_model_path"]
    rotations = params["rotations"]
    placement = params["placement"]

    # model_path = r"C:\Users\Scott\Dropbox\QUIETO__REFACTOR\bmc_rajagopal2015_fullROM.osim"
    # orientation_path = r"C:\Users\Scott\Dropbox\QUIETO__REFACTOR\quieto.sto"
    # output_model_path = r"C:\Users\Scott\Dropbox\QUIETO__REFACTOR\bmc_rajagopal2015_fullROM_CALIBRATED.osim"
    # rotations = [
    #     "-90",
    #     "0",
    #     "0"
    # ]
    # placement = {
    #     "name": "torso_imu",
    #     "axis": "x"
    # }

    if not os.path.exists(orientation_path):
        print(f"❌ File not found: {orientation_path}")
        return None

    # print("📦 Loading model:", model_path)
    # model = Model(model_path)
    df = pd.read_csv(params["orientation_path"], sep='\t', skiprows=7)
    print(df.columns)

    print("📈 Creating IMUPlacer...")
    imuPlacer = IMUPlacer()
    imuPlacer.set_model_file(model_path)
    imuPlacer.set_orientation_file_for_calibration(orientation_path)
    imuPlacer.set_sensor_to_opensim_rotations(Vec3(float(rotations[0]), float(rotations[1]), float(rotations[2]))
                                              )
    imuPlacer.set_base_imu_label(placement["name"])
    imuPlacer.set_base_heading_axis(placement["axis"])

    imuPlacer.run(False)
    model = imuPlacer.getCalibratedModel()
    model.printToXML(output_model_path)

    print("✅ Calibration finished")
    return model
