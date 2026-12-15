
import cv2

# Access the default camera
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Unable to access camera")
    exit()

print("Camera started successfully!")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Unable to capture frame")
        break

    # Mirror the image
    # frame = cv2.flip(frame, 1)

    cv2.imshow("My First Computer Vision Program", frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
