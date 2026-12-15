
import cv2
import numpy as np

cap = cv2.VideoCapture(0)

# Example orange HSV range.
# May need adjustment for the room lighting.
lower_orange = np.array([5, 100, 100])
upper_orange = np.array([25, 255, 255])

while True:
    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.flip(frame, 1)

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Create orange colour mask
    mask = cv2.inRange(
        hsv,
        lower_orange,
        upper_orange
    )

    # Extract orange region
    result = cv2.bitwise_and(
        frame,
        frame,
        mask=mask
    )

    cv2.imshow("Original", frame)
    cv2.imshow("Orange Mask", mask)
    cv2.imshow("Detected Orange Object", result)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
