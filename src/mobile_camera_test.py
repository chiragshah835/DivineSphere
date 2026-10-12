import cv2


# ============================================================
# CHANGE THIS TO YOUR PHONE'S IP ADDRESS
# ============================================================

PHONE_IP = "192.168.1.26"  # Replace with your phone's IP address

STREAM_URL = f"http://{PHONE_IP}:8080/video"


print("Connecting to:")
print(STREAM_URL)


camera = cv2.VideoCapture(STREAM_URL)


if not camera.isOpened():

    print()
    print("❌ Could not connect to mobile camera")
    print()
    print("Check:")
    print("1. Phone and laptop are on the same Wi-Fi")
    print("2. IP Webcam server is running")
    print("3. Phone IP address is correct")
    print("4. Port 8080 is correct")

    exit()


print()
print("✅ Mobile camera connected!")
print()
print("Press Q to stop.")


while True:

    success, frame = camera.read()


    if not success:

        print("❌ Could not read frame")

        break


    cv2.imshow(
        "DivineSphere - Mobile Camera",
        frame
    )


    key = cv2.waitKey(1) & 0xFF


    if key == ord("q"):

        break


camera.release()

cv2.destroyAllWindows()