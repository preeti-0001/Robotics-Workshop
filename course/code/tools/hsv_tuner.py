"""Find the HSV range of your orange ball under the room's lighting.

    python3 hsv_tuner.py          (camera 0)
    python3 hsv_tuner.py 1        (another camera)

Drag the sliders until only the ball is white in the "mask" window, then
pass the numbers to the ball tracker, e.g.
    ros2 run workshop_bot ball_tracker --ros-args -p hsv_low:="[5,120,90]" -p hsv_high:="[22,255,255]"
Press q to quit; the final values are printed.
"""
import sys

import cv2
import numpy as np

cam = int(sys.argv[1]) if len(sys.argv) > 1 else 0
cap = cv2.VideoCapture(cam)

cv2.namedWindow('sliders')
for name, start, top in [('H low', 5, 179), ('H high', 25, 179),
                         ('S low', 100, 255), ('S high', 255, 255),
                         ('V low', 100, 255), ('V high', 255, 255)]:
    cv2.createTrackbar(name, 'sliders', start, top, lambda v: None)

low = high = None
while True:
    ok, frame = cap.read()
    if not ok:
        break
    frame = cv2.flip(frame, 1)
    hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (11, 11), 0), cv2.COLOR_BGR2HSV)
    get = lambda n: cv2.getTrackbarPos(n, 'sliders')
    low = [get('H low'), get('S low'), get('V low')]
    high = [get('H high'), get('S high'), get('V high')]
    mask = cv2.inRange(hsv, np.array(low, np.uint8), np.array(high, np.uint8))
    cv2.imshow('camera', frame)
    cv2.imshow('mask', mask)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

if low and high:
    print('-p hsv_low:="[%d,%d,%d]" -p hsv_high:="[%d,%d,%d]"' % (*low, *high))
cap.release()
cv2.destroyAllWindows()
