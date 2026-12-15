
import cv2
import mediapipe as mp
import pyautogui
import time

# Initialize MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)

# Gesture mapping
gesture_keys = {
    1: ("right", "NEXT SLIDE"),
    2: ("left", "PREVIOUS SLIDE"),
    3: ("esc", "EXIT"),
    4: ("enter", "ENTER"),
    5: ("space", "SPACE")
}

# Detection settings
previous_gesture = None
stable_frames = 0
last_action_time = 0

REQUIRED_FRAMES = 5
COOLDOWN = 0.6

# Finger counting
def count_fingers(lm):

    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]

    count = 0

    # Detect four fingers
    for tip, pip in zip(tips, pips):
        if lm[tip].y < lm[pip].y:
            count += 1

    # Detect thumb
    if lm[4].x < lm[3].x:
        count += 1

    return count


print("Gesture Keyboard Started!")
print("1 = Right Arrow")
print("2 = Left Arrow")
print("3 = Escape")
print("4 = Enter")
print("5 = Space")
print("Press Q to quit.")

try:
    while True:

        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        detected = None
        gesture_name = "NO HAND"

        if results.multi_hand_landmarks:

            hand = results.multi_hand_landmarks[0]

            mp_draw.draw_landmarks(
                frame,
                hand,
                mp_hands.HAND_CONNECTIONS
            )

            detected = count_fingers(hand.landmark)

            names = {
                1: "ONE - NEXT",
                2: "TWO - PREVIOUS",
                3: "THREE - ESC",
                4: "FOUR - ENTER",
                5: "FIVE - SPACE"
            }

            gesture_name = names.get(
                detected, "UNRECOGNIZED"
            )

        # Stabilize gesture
        if detected == previous_gesture:
            stable_frames += 1
        else:
            previous_gesture = detected
            stable_frames = 1

        now = time.time()

        # Trigger keyboard action
        if (
            detected in gesture_keys
            and stable_frames == REQUIRED_FRAMES
            and now - last_action_time >= COOLDOWN
        ):

            key, action = gesture_keys[detected]

            pyautogui.press(key)

            print("Action:", action)

            last_action_time = now

        # Display gesture
        cv2.putText(
            frame,
            gesture_name,
            (20, 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            "Press Q to quit",
            (20, 85),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "Gesture Controlled Keyboard",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    cap.release()
    hands.close()
    cv2.destroyAllWindows()

    print("Program stopped.")
