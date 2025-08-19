import cv2
from PyQt5 import QtCore, QtGui
from PyQt5.QtGui import QPixmap
import threading
import time


class Camera(QtCore.QObject):
    image_data = QtCore.pyqtSignal(QPixmap)

    def __init__(self, cam_num=0, parent=None):
        super().__init__(parent)
        self.cam_num = cam_num
        self.cap = cv2.VideoCapture(self.cam_num, cv2.CAP_DSHOW)
        if self.cap.isOpened():
            print(f"[INFO] Camera {self.cam_num} opened successfully.")
        else:
            print(f"[ERROR] Failed to open camera {self.cam_num}.")

        # self.timer = QtCore.QTimer()
        # self.timer.timeout.connect(self.query_frame)

        self.record = False
        self.writer = None
        self.record_filename = ""
        # self.fps = 30
        for _ in range(5):
            self.cap.read()
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        print(self.fps)
        if self.fps <= 1 or self.fps > 120:
            print(
                f"[WARN] Invalid FPS reported: {self.fps}. Defaulting to 30.")
            self.fps = 15  # fallback in case camera lies
        else:
            print(f"[INFO] Native camera FPS: {self.fps}")

        self.frame_size = (
            int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        )

    def _capture_loop(self):
        print("[DEBUG] Starting capture loop...")
        frame_interval = 1.0 / self.fps
        while self._running and self.cap.isOpened():
            start_time = time.time()

            ret, frame = self.cap.read()
            if ret:
                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                qt_image = QtGui.QImage(
                    rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qt_image)
                self.image_data.emit(pixmap)

                if self.record and self.writer:
                    self.writer.write(frame)

            elapsed = time.time() - start_time
            sleep_time = max(0, frame_interval - elapsed)
            time.sleep(sleep_time)

    @property
    def running(self):
        return self._running

    @staticmethod
    def enumerate_devices(max_devices=5):
        available = []
        for i in range(max_devices):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap is not None and cap.isOpened():
                available.append(i)
            cap.release()
        return available

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop)
        self._thread.start()

    # def stop(self):
    #     self._running = False
    #     if self.cap:
    #         self.cap.release()
    #     if hasattr(self, "_thread"):
    #         self._thread.join()

    # def stop(self):
    #     print("[INFO] Stopping camera...")

    #     # Stop the capture loop
    #     self._running = False

    #     # Stop the timer (if you're using one to trigger `query_frame`)
    #     if hasattr(self, "timer") and self.timer.isActive():
    #         self.timer.stop()

    #     # Stop recording if it's still running
    #     if getattr(self, "recording", False):
    #         self.stop_recording()

    #     # Release camera resource
    #     if hasattr(self, "cap") and self.cap:
    #         self.cap.release()
    #         self.cap = None

    #     # Wait for capture thread to finish
    #     if hasattr(self, "_thread") and self._thread.is_alive():
    #         self._thread.join()

    #     print("[INFO] Camera fully stopped.")

    def start_recording(self, filename="output.avi"):
        self.record_filename = filename
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        print(
            f"[INFO] Starting recording to {filename} at {self.fps} FPS, size {self.frame_size}")
        self.writer = cv2.VideoWriter(
            self.record_filename, fourcc, self.fps, self.frame_size)
        self.record = True

    def stop_recording(self):
        print("[INFO] Stopping recording...")
        self.record = False  # match what _capture_loop checks
        if self.writer is not None:
            try:
                self.writer.release()
                print("[INFO] Video writer released.")
            except Exception as e:
                print(f"[WARN] Error releasing writer: {e}")
            self.writer = None

    def stop(self):
        print("[INFO] Stopping camera...")

        # Stop recording first
        if self.record:
            self.stop_recording()

        # Stop the capture loop
        self._running = False

        # Stop the timer if it exists
        if hasattr(self, "timer") and self.timer.isActive():
            self.timer.stop()

        # Wait for capture thread to finish before releasing cap
        if hasattr(self, "_thread") and self._thread.is_alive():
            self._thread.join(timeout=2.0)

        # Release camera resource
        if self.cap is not None:
            try:
                self.cap.release()
                print("[INFO] Camera capture released.")
            except Exception as e:
                print(f"[WARN] Error releasing camera: {e}")
            self.cap = None

        # Optional: destroy OpenCV windows (even if not used)
        try:
            cv2.destroyAllWindows()
        except:
            pass

        print("[INFO] Camera fully stopped.")

    # def stop_recording(self):
    #     print("[INFO] Stopping recording...")

    #     self.recording = False
    #     if hasattr(self, "writer") and self.writer:
    #         self.writer.release()
    #         self.writer = None

    # def stop_recording(self):
    #     self.record = False
    #     if self.writer is not None:
    #         self.writer.release()
    #         self.writer = None
    #         print("[INFO] Recording stopped")

    # def _capture_loop(self):
    #     print("[DEBUG] Starting capture loop...")
    #     while self._running and self.cap.isOpened():
    #         ret, frame = self.cap.read()
    #         if ret:
    #             rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    #             h, w, ch = rgb_image.shape
    #             bytes_per_line = ch * w
    #             qt_image = QtGui.QImage(
    #                 rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
    #             pixmap = QPixmap.fromImage(qt_image)
    #             self.image_data.emit(pixmap)

    #             if self.record and self.writer:
    #                 self.writer.write(frame)


# import cv2
# from PyQt5 import QtCore, QtGui
# from PyQt5.QtGui import QPixmap
# import threading


# class Camera(QtCore.QObject):
#     image_data = QtCore.pyqtSignal(QPixmap)

#     def __init__(self, cam_num=0, parent=None):
#         super().__init__(parent)
#         self.cam_num = cam_num
#         # self.cap = cv2.VideoCapture(self.cam_num)
#         # self.cap = cv2.VideoCapture(self.cam_num, cv2.CAP_DSHOW)
#         # Try MSMF first
#         self.cap = cv2.VideoCapture(self.cam_num, cv2.CAP_MSMF)

#         print(f"Trying to open camera {self.cam_num} with CAP_MSMF")
#         if self.cap.isOpened():
#             print("Success with CAP_MSMF!")
#         else:
#             print("Failed with CAP_MSMF. Trying CAP_ANY...")
#             self.cap.release()

#             # Fallback to CAP_ANY
#             self.cap = cv2.VideoCapture(self.cam_num, cv2.CAP_ANY)
#             if self.cap.isOpened():
#                 print("Success with CAP_ANY!")
#             else:
#                 print("Failed with all backends.")

#         # print(f"Trying to open camera {self.cam_num} with CAP_DSHOW")
#         # if self.cap.isOpened():
#         #     print("Success!")
#         # else:
#         #     print("Failed to open camera.")
#         self.timer = QtCore.QTimer()
#         self.timer.timeout.connect(self.query_frame)

#         self.record = False
#         self.writer = None
#         self.record_filename = ""
#         self.fps = 30
#         self.frame_size = (640, 480)  # Width, Height

#     # def start(self):
#     #     if not self.timer.isActive():
#     #         self.timer.start(30)  # ~30 fps

#     # def stop(self):
#     #     if self.timer.isActive():
#     #         self.timer.stop()
#     #     if self.cap.isOpened():
#     #         self.cap.release()

#     def start(self):
#         self._running = True
#         self._thread = threading.Thread(target=self._capture_loop)
#         self._thread.start()

#     def stop(self):
#         self._running = False
#         if self.cap:
#             self.cap.release()
#         if hasattr(self, "_thread"):
#             self._thread.join()

#     def start_recording(self, filename="output.avi"):
#         self.record_filename = filename
#         # You can also use 'MP4V' or 'MJPG'
#         fourcc = cv2.VideoWriter_fourcc(*'mp4v')
#         self.writer = cv2.VideoWriter(
#             self.record_filename, fourcc, self.fps, self.frame_size)
#         self.record = True
#         print(f"Recording started: {filename}")

#     def stop_recording(self):
#         self.record = False
#         if self.writer is not None:
#             self.writer.release()
#             self.writer = None
#             print("Recording stopped")

#     def query_frame(self):
#         ret, frame = self.cap.read()
#         if ret:
#             rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#             h, w, ch = rgb.shape
#             bytes_per_line = ch * w
#             image = QtGui.QImage(
#                 rgb.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
#             pixmap = QPixmap.fromImage(image)
#             self.image_data.emit(pixmap)

#             if self.record and self.writer is not None:
#                 self.writer.write(frame)

#     def _capture_loop(self):
#         self.cap = cv2.VideoCapture(self.cam_num, cv2.CAP_DSHOW)
#         while self._running and self.cap.isOpened():
#             ret, frame = self.cap.read()
#             if ret:
#                 rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                 h, w, ch = rgb_image.shape
#                 bytes_per_line = ch * w
#                 qt_image = QtGui.QImage(
#                     rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
#                 pixmap = QPixmap.fromImage(qt_image)
#                 self.image_data.emit(pixmap)

# # @staticmethod
# # def enumerate_devices(max_devices=5):
# #     available = []
# #     for i in range(max_devices):
# #         cap = cv2.VideoCapture(i)
# #         if cap is not None and cap.isOpened():
# #             available.append(i)
# #             cap.release()
# #     return available

# # def enumerate_devices(max_devices=5):
# #     available = []
# #     for i in range(max_devices):
# #         cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
# #         if cap is None or not cap.isOpened():
# #             continue
# #         ret, frame = cap.read()
# #         if ret:
# #             available.append(i)
# #         cap.release()
# #     return available

# @staticmethod
# def enumerate_devices(max_devices=5):
#     available = []
#     for i in range(max_devices):
#         cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
#         if cap is not None and cap.isOpened():
#             available.append(i)
#         cap.release()
#     return available
