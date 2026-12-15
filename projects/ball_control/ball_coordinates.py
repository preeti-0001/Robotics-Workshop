import cv2
import numpy as np

cap = cv2.VideoCapture(0)

lower_orange = np.array([5, 100, 100])
upper_orange = np.array([25, 255, 255])

while True:

    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.flip(frame, 1)

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    mask = cv2.inRange(
        hsv, lower_orange, upper_orange
    )

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    if contours:

        largest = max(contours, key=cv2.contourArea)

        if cv2.contourArea(largest) > 500:

            M = cv2.moments(largest)

            if M["m00"] != 0:

                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])

                cv2.circle(
                    frame, (cx, cy), 7, (0, 0, 255), -1
                )

                cv2.putText(
                    frame,
                    f"X: {cx} Y: {cy}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                print("Ball coordinates:", cx, cy)

    cv2.imshow("Ball Coordinates", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()