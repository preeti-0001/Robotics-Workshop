import cv2
import numpy as np
import serial
import time

# Set correct ESP8266 port
ser = serial.Serial('COM5', 115200, timeout=1)

time.sleep(2)

cap = cv2.VideoCapture(0)

lower_orange = np.array([5, 100, 100])
upper_orange = np.array([25, 255, 255])

last_command = None

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.flip(frame, 1)

        height, width = frame.shape[:2]

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        mask = cv2.inRange(
            hsv,
            lower_orange,
            upper_orange
        )

        kernel = np.ones((5, 5), np.uint8)

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            kernel
        )

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        command = 'S'

        left_x = int(width * 0.42)
        right_x = int(width * 0.58)

        top_y = int(height * 0.42)
        bottom_y = int(height * 0.58)

        # Draw centre zone
        cv2.rectangle(
            frame,
            (left_x, top_y),
            (right_x, bottom_y),
            (255, 255, 0),
            2
        )

        if contours:

            largest = max(contours, key=cv2.contourArea)

            if cv2.contourArea(largest) > 500:

                M = cv2.moments(largest)

                if M["m00"] != 0:

                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])

                    cv2.circle(
                        frame,
                        (cx, cy),
                        7,
                        (0, 0, 255),
                        -1
                    )

                    # Determine direction
                    if cy < top_y:
                        command = 'F'

                    elif cy > bottom_y:
                        command = 'B'

                    elif cx < left_x:
                        command = 'L'

                    elif cx > right_x:
                        command = 'R'

                    else:
                        command = 'S'

                    cv2.putText(
                        frame,
                        f"Ball: {cx}, {cy}",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )

        # Send command continuously as a heartbeat
        ser.write(command.encode())

        if command != last_command:
            print("Command:", command)
            last_command = command

        cv2.putText(
            frame,
            "Movement: " + command,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 0),
            2
        )

        cv2.imshow("Ball Following Robot", frame)
        cv2.imshow("Orange Mask", mask)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    ser.write(b'S')

    cap.release()
    ser.close()

    cv2.destroyAllWindows()