
import opensim as osim
from math import radians
import sys
import re


class StdoutInterceptor:
    def __init__(self, progress_callback, final_time):
        self.progress_callback = progress_callback
        self.final_time = final_time
        self.stdout = sys.stdout

    def write(self, text):
        self.stdout.write(text)
        match = re.search(r"Solved at time: ([0-9.]+)", text)
        if match:
            current_time = float(match.group(1))
            percent = int((current_time / self.final_time) * 100)
            self.progress_callback(percent)

    def flush(self):
        self.stdout.flush()


def opensense_orientation_tracking(self, model_file_name, orienation_file_name, rotations, range_from, range_to, output_model_file_name, visualize_flag, range_full, output_file_directory):
    modelFileName = model_file_name
    orientationsFileName = orienation_file_name
    sensorToOpensimRotation = osim.Vec3(
        radians(int(rotations[0])),
        radians(int(rotations[1])),
        radians(int(rotations[2]))
    )

    # Handle full range or convert user-specified range
    try:
        if str(range_from) == "-1" or str(range_to) == "1":
            startTime = 0.0
            endTime = float(range_full)
            print("🟢 Using full range:", startTime, "to", endTime)
        else:
            startTime = float(range_from)
            endTime = float(range_to)
            print("🟡 Using custom range:", startTime, "to", endTime)
    except Exception as e:
        print("❌ Error interpreting time range:", e)
        startTime = 0.0
        endTime = float(range_full)
        print("🔁 Fallback to full range:", startTime, "to", endTime)

    resultsDirectory = output_file_directory

    print("📌 IK Config:")
    print(' - Model file:', modelFileName)
    print(' - Orientation file:', orientationsFileName)
    print(' - Rotation:', sensorToOpensimRotation)
    print(' - Output dir:', resultsDirectory)
    print(' - Time range:', startTime, '→', endTime)

    # Configure and run IK
    imuIK = osim.IMUInverseKinematicsTool()
    imuIK.set_model_file(modelFileName)
    imuIK.set_orientations_file(orientationsFileName)
    imuIK.set_sensor_to_opensim_rotations(sensorToOpensimRotation)
    imuIK.set_results_directory(resultsDirectory)
    imuIK.set_time_range(0, startTime)
    imuIK.set_time_range(1, endTime)

    imuIK.run(visualize_flag)
