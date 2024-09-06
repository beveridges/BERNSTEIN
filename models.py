import numpy as np
# import cv2
import ffmpeg #conda install conda-forge::ffmpeg-python
#import bluetooth

#from imutils.video import VideoStream
#import dlib
# from imutils import face_utils
#import imutils
from time import time
import csv

from PyQt5 import QtCore
from PyQt5 import QtGui
from PyQt5.QtGui import QPixmap

from datetime import datetime
import time

import subprocess as sp


class Camera(QtCore.QObject):
    
    image_data = QtCore.pyqtSignal(QPixmap)

    
    def __init__(self, cam_num=0, parent=None):
        super().__init__(parent)   # I am not entirely sure how this works but it is required to inherit QtObject in Camera
        #self.cap = None
        #self.last_frame = np.zeros((1,1))
        print("cam_num", cam_num)
        # self.cap = cv2.VideoCapture(cam_num,cv2.CAP_DSHOW)
        # self.cam_num = cam_num
        self.image = QtGui.QImage()
        self.stop_flag = False
        self.REC_VIDEO = False
        self.WRITER = False
        self.filename = ""
        # self.videoTimestamps = ["time"]
        self.videoTimestampElapsed = []
        self.videoTimestampsWallclock = []
        self.videoLengthSamples = 0

       
    def start_video(self):
        print("-----VIDEO STARTED----")

        # UNIX EPOCH https://stackoverflow.com/questions/3169916/can-ffmpeg-burn-in-time-code        
        
        width = 640
        height = 480
        timecode_text_offset_x = 420 # text_w does not function (https://kkroening.github.io/ffmpeg-python/)
        timecode_text_offset_y = 50  # text_h does not function
        
        self.process1 = (
            ffmpeg
            .input('video=Integrated Camera', format='dshow', rtbufsize='100M').hflip()
            # .filter_('scale', size='hd1080', force_original_aspect_ratio='increase')
            .drawtext(text="%{n}",fontsize='42',fontcolor='white',box='1',boxcolor='black@0.5',boxborderw=5,x=width/2 -  timecode_text_offset_x, y=height - timecode_text_offset_y, start_number=0, escape_text=False)
            .drawtext(text='%{pts:gmtime:'+str(int(time.time()))+':%d-%m-%Y %H\:%M\:%S}',rate=25,fontsize='30',fontcolor='white',box='1',boxcolor='black@0.5',boxborderw=5,x=width-timecode_text_offset_x, y=height-timecode_text_offset_y, start_number=0, escape_text=False)
            .output('pipe:', format='rawvideo', preset='ultrafast', pix_fmt='rgb24')
            .run_async(pipe_stdout=True)
        )
        # timecode='00:00:00:00',rate=25
        self.process2 = (
            ffmpeg
            .input('pipe:', format='rawvideo', pix_fmt='rgb24', s='{}x{}'.format(width, height))
            .drawtext(text="%{n}", fontsize='45',fontcolor='white',box='1',boxcolor='black@0.5',boxborderw=5,x=width/2 -  timecode_text_offset_x - 140,y=height - timecode_text_offset_y, start_number=0, escape_text=False)
            .output('Illbeamazed.mp4',  preset='ultrafast', pix_fmt='yuv420p')
            .overwrite_output()
            .run_async(pipe_stdin=True)
        )
        # timecode='00:00:00:00',rate=25,
        while True:
            in_bytes = self.process1.stdout.read(width * height * 3)
            if not in_bytes:
                break
            in_frame = (
                np
                .frombuffer(in_bytes, np.uint8)
                .reshape([height, width, 3])
            )
                
            image = QtGui.QImage(in_frame, in_frame.shape[1], in_frame.shape[0], QtGui.QImage.Format_RGB888)
            pixmap = QtGui.QPixmap.fromImage(image)
            self.image_data.emit(pixmap)
            
            out_frame = in_frame
            
            self.process2.stdin.write(
                out_frame
                .astype(np.uint8)
                .tobytes()
            )

        self.process2.stdin.close()
        self.process1.wait()
        self.process2.wait()
        
        
    def stop_video(self):

        self.process1.terminate()
        self.process2.stdin.close()
        self.process1.wait()
        self.process2.wait()
        self.process2.stdin.close()
     
    
    def start_recording(self, filename):
        self.startRecTime = datetime.now()
        print("Starting video recording", self.startRecTime)
        self.REC_VIDEO = True
        self.filename = filename
        print(self.filename)
        self.init_vTimestamp_data()


    def close_camera(self):
        print("Closing camera")
        self.stop_flag = True
        self.cap.release()
        cv2.destroyAllWindows()

        
    def init_vTimestamp_data(self):
        self.videoTimestampsElapsed = []
        self.videoTimestampsWallclock = []
    
    def clear_vTimestamp_data(self):
        self.videoTimestampsElapsed.clear()
        self.videoTimestampsWallclock.clear()
        print("Finished reseting video timestamps")
    
    def write_vTimestamps_csv(self):
        print("Writing video CSV file")
        with open(self.filename + "_videoElapTS.csv", 'w', newline='') as fp:
            self.csvwriterEl = csv.writer(fp, delimiter=',')
            for val in self.videoTimestampsElapsed:
                self.csvwriterEl.writerow([val])
        fp.close()
        
        with open(self.filename + "_videoWallTS.csv", 'w', newline='') as fpp:
            self.csvwriterWc = csv.writer(fpp, delimiter=',')
            for vall in self.videoTimestampsWallclock:
                self.csvwriterWc.writerow([vall])
        fpp.close()
               
        print("Finished writing timestamps")
        self.write_log_file()
    
    def write_log_file(self):
        print("---Average fps---", np.mean(np.reciprocal((np.diff(self.videoTimestampsElapsed)))))
        print("Writing log file csv")
        with open(self.filename + "_videoLogfile.csv", 'w', newline='') as fp:
            self.csvwriter = csv.writer(fp)
            self.csvwriter.writerow(["fps", np.mean(np.reciprocal((np.diff(self.videoTimestampsElapsed))))])
            self.csvwriter.writerow(["Start tecord time", self.startRecTime])
            self.csvwriter.writerow(["Total video frames recorded",self.videoLengthSamples])
            self.csvwriter.writerow(["Total video recorded secs",  self.videoLengthSamples/ np.mean(np.reciprocal((np.diff(self.videoTimestampsElapsed))))])
            self.csvwriter.writerow(["End tecord time", self.stopRecTime])  
            self.csvwriter.writerow(["Total time recorded", (self.stopRecTime - self.startRecTime).total_seconds()])
        fp.close()
             
               
    def __str__(self):
        return 'OpenCV Camera {}'.format(self.cam_num)

      
        
#if __name__ == '__main__':
    

    
	
	
