from ultralytics import YOLO
import cv2
import time


# ============================================================
# DIVINESPHERE - MODULE 1
# AI WAITING TIME PREDICTION
# ============================================================


# ------------------------------------------------------------
# CAMERA / VIDEO SOURCE
# ------------------------------------------------------------

VIDEO_SOURCE = r"D:\DivineSphere\videos\temple.mp4"

# Later, for mobile camera:
# VIDEO_SOURCE = "http://YOUR_PHONE_IP:8080/video"


# ------------------------------------------------------------
# DISPLAY SETTINGS
# ------------------------------------------------------------

DISPLAY_WIDTH = 600
DISPLAY_HEIGHT = 720


# ------------------------------------------------------------
# LOAD YOLO MODEL
# ------------------------------------------------------------

print("Loading YOLO model...")

model = YOLO("yolo11n.pt")

print("YOLO model loaded successfully.")


# ------------------------------------------------------------
# OPEN VIDEO
# ------------------------------------------------------------

cap = cv2.VideoCapture(VIDEO_SOURCE)

if not cap.isOpened():

    print("ERROR: Could not open video/camera.")
    print("Check the video path or mobile camera URL.")
    exit()


# ------------------------------------------------------------
# ORIGINAL VIDEO INFORMATION
# ------------------------------------------------------------

original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print(
    f"Original Video Resolution: "
    f"{original_width} x {original_height}"
)


# ------------------------------------------------------------
# CREATE DISPLAY WINDOW
# ------------------------------------------------------------

WINDOW_NAME = "DivineSphere - AI Waiting Time Prediction"

cv2.namedWindow(
    WINDOW_NAME,
    cv2.WINDOW_NORMAL
)

cv2.resizeWindow(
    WINDOW_NAME,
    DISPLAY_WIDTH,
    DISPLAY_HEIGHT
)


# ------------------------------------------------------------
# VIRTUAL QUEUE LINE
# ------------------------------------------------------------

LINE_Y = int(original_height * 0.55)


# ------------------------------------------------------------
# COUNTERS
# ------------------------------------------------------------

in_count = 0
out_count = 0

previous_positions = {}

counted_in_ids = set()
counted_out_ids = set()


# ------------------------------------------------------------
# RATE CALCULATION
# ------------------------------------------------------------

entry_events = []
exit_events = []

last_rate_calculation = time.time()

entry_rate = 0
exit_rate = 0


# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------

while True:

    success, frame = cap.read()

    if not success:

        print("Video ended or camera disconnected.")
        break


    # ========================================================
    # YOLO TRACKING
    # ========================================================

    results = model.track(

        frame,

        persist=True,

        classes=[0],

        conf=0.5,

        tracker="bytetrack.yaml",

        verbose=False
    )


    # ========================================================
    # PROCESS DETECTIONS
    # ========================================================

    if results[0].boxes is not None:

        boxes = results[0].boxes

        if boxes.id is not None:

            ids = boxes.id.int().cpu().tolist()

            xyxy = boxes.xyxy.cpu().numpy()


            for person_id, box in zip(ids, xyxy):

                x1, y1, x2, y2 = map(int, box)


                # ------------------------------------------------
                # CENTER POINT
                # ------------------------------------------------

                center_x = int((x1 + x2) / 2)

                center_y = int((y1 + y2) / 2)


                # ------------------------------------------------
                # DRAW PERSON BOX
                # ------------------------------------------------

                cv2.rectangle(

                    frame,

                    (x1, y1),

                    (x2, y2),

                    (0, 255, 0),

                    2
                )


                # ------------------------------------------------
                # DRAW PERSON ID
                # ------------------------------------------------

                cv2.putText(

                    frame,

                    f"ID: {person_id}",

                    (x1, max(y1 - 10, 20)),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.6,

                    (0, 255, 0),

                    2
                )


                # ------------------------------------------------
                # DRAW CENTER POINT
                # ------------------------------------------------

                cv2.circle(

                    frame,

                    (center_x, center_y),

                    5,

                    (0, 0, 255),

                    -1
                )


                # =================================================
                # LINE CROSSING
                # =================================================

                if person_id in previous_positions:

                    previous_y = previous_positions[person_id]


                    # ------------------------------------------------
                    # MOVING DOWN = ENTER
                    # ------------------------------------------------

                    if (

                        previous_y < LINE_Y

                        and center_y >= LINE_Y

                        and person_id not in counted_in_ids

                    ):

                        in_count += 1

                        entry_events.append(time.time())

                        counted_in_ids.add(person_id)

                        print(

                            f"Person {person_id} ENTERED | "

                            f"IN = {in_count}"
                        )


                    # ------------------------------------------------
                    # MOVING UP = EXIT
                    # ------------------------------------------------

                    elif (

                        previous_y > LINE_Y

                        and center_y <= LINE_Y

                        and person_id not in counted_out_ids

                    ):

                        out_count += 1

                        exit_events.append(time.time())

                        counted_out_ids.add(person_id)

                        print(

                            f"Person {person_id} EXITED | "

                            f"OUT = {out_count}"
                        )


                # Save current position

                previous_positions[person_id] = center_y


    # ========================================================
    # QUEUE COUNT
    # ========================================================

    queue_count = max(

        0,

        in_count - out_count
    )


    # ========================================================
    # ENTRY / EXIT RATE
    # ========================================================

    current_time = time.time()


    if current_time - last_rate_calculation >= 60:

        one_minute_ago = current_time - 60


        entry_events = [

            t

            for t in entry_events

            if t >= one_minute_ago
        ]


        exit_events = [

            t

            for t in exit_events

            if t >= one_minute_ago
        ]


        entry_rate = len(entry_events)

        exit_rate = len(exit_events)


        last_rate_calculation = current_time


    # ========================================================
    # WAITING TIME
    # ========================================================

    effective_exit_rate = max(

        exit_rate,

        1
    )


    estimated_waiting_time = (

        queue_count / effective_exit_rate
    )


    # ========================================================
    # CROWD LEVEL
    # ========================================================

    if queue_count <= 15:

        crowd_level = "LOW"

    elif queue_count <= 30:

        crowd_level = "MEDIUM"

    elif queue_count <= 50:

        crowd_level = "HIGH"

    else:

        crowd_level = "VERY HIGH"


    # ========================================================
    # DRAW VIRTUAL QUEUE LINE
    # ========================================================

    cv2.line(

        frame,

        (0, LINE_Y),

        (original_width, LINE_Y),

        (255, 0, 255),

        3
    )


    cv2.putText(

        frame,

        "QUEUE LINE",

        (20, LINE_Y - 15),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (255, 0, 255),

        2
    )


    # ========================================================
    # DASHBOARD OVERLAY
    # ========================================================

    overlay = frame.copy()


    cv2.rectangle(

        overlay,

        (10, 10),

        (430, 235),

        (0, 0, 0),

        -1
    )


    frame = cv2.addWeighted(

        overlay,

        0.65,

        frame,

        0.35,

        0
    )


    # ========================================================
    # DASHBOARD TEXT
    # ========================================================

    cv2.putText(

        frame,

        "DIVINESPHERE",

        (30 , 55),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.9,

        (255, 255, 255),

        3
    )


    cv2.putText(

        frame,

        f"IN: {in_count}",

        (30, 105),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (0, 255, 0),

        2
    )


    cv2.putText(

        frame,

        f"OUT: {out_count}",

        (220, 105),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (0, 165, 255),

        2
    )


    cv2.putText(

        frame,

        f"QUEUE: {queue_count}",

        (30, 155),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.75,

        (255, 255, 255),

        2
    )


    cv2.putText(

        frame,

        f"ENTRY RATE: {entry_rate}/min",

        (230, 205),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.6,

        (255, 255, 255),

        2
    )


    cv2.putText(

        frame,

        f"EXIT RATE: {exit_rate}/min",

        (30, 250),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.6,

        (255, 255, 255),

        2
    )


    cv2.putText(

        frame,

        f"WAIT: {estimated_waiting_time:.1f} min",

        (30, 300),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.7,

        (0, 255, 255),

        2
    )


    cv2.putText(

        frame,

        f"CROWD: {crowd_level}",

        (30, 340),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.55,

        (255, 255, 255),

        2
    )


    # ========================================================
    # RESIZE VIDEO FOR DISPLAY
    # ========================================================

    display_frame = cv2.resize(

        frame,

        (DISPLAY_WIDTH, DISPLAY_HEIGHT),

        interpolation=cv2.INTER_AREA
    )


    # ========================================================
    # SHOW VIDEO
    # ========================================================

    cv2.imshow(

        WINDOW_NAME,

        display_frame
    )


    # ========================================================
    # KEYBOARD
    # ========================================================

    key = cv2.waitKey(1) & 0xFF


    # Press Q to quit

    if key == ord("q"):

        break


# ============================================================
# CLEANUP
# ============================================================

cap.release()

cv2.destroyAllWindows()


print("\n======================================")

print("DivineSphere Module 1 Stopped.")

print("======================================")

print(f"Total IN: {in_count}")

print(f"Total OUT: {out_count}")

print(f"Final Queue: {queue_count}")

print(
    f"Estimated Waiting Time: "
    f"{estimated_waiting_time:.1f} minutes"
)