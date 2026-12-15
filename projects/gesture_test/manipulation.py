
import cv2

# Read an image
img = cv2.imread("doraemon.jpg")

if img is None:
    print("Image not found!")
    exit()

# Display original image
cv2.imshow("Original Image", img)

# Resize
resized = cv2.resize(img, (400, 300))
cv2.imshow("Resized Image", resized)

# Convert to grayscale
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
cv2.imshow("Grayscale Image", gray)

# Flip image
flipped = cv2.flip(img, 1)
cv2.imshow("Flipped Image", flipped)

# Crop image
cropped = img[50:250, 50:250]
cv2.imshow("Cropped Image", cropped)

cv2.waitKey(0)
cv2.destroyAllWindows()
