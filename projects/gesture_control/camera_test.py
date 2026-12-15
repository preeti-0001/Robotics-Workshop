
import cv2

# Initialize laptop camera
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ERROR: Unable to access camera.")
    exit()

print("Camera initialized successfully!")
print("Press Q to exit.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("ERROR: Unable to capture frame.")
        break

    # Mirror the video feed
    frame = cv2.flip(frame, 1)

    # Display camera feed
    cv2.imshow("Gesture Keyboard - Camera Test", frame)

    # Exit when Q is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release camera and close windows
cap.release()
cv2.destroyAllWindows()

print("Camera closed successfully.")
