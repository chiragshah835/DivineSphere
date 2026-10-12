
# ============================================================
# DIVINESPHERE - 2 CAMERA AI MONITORING SYSTEM
#
# CAMERA 01 = IN / OUT COUNTING
# CAMERA 02 = SECURITY
#
# CAMERA 01:
#   - Person detection
#   - ByteTrack tracking
#   - IN / OUT counting using one virtual line
#   - Queue count
#   - Waiting time
#   - FPS
#
# CAMERA 02:
#   - Weapon / suspicious object detection using security.pt
#   - Known-face matching from known_faces/
#   - Security alert
#   - Siren
#   - Alert cooldown
#
# IMPORTANT:
#   1. Put yolo11n.pt in project root.
#   2. Put security.pt in project root.
#   3. Put siren.wav in project root.
#   4. Put known-person photos inside known_faces/
#
# Example:
# D:\DivineSphere\
#     detector.py
#     yolo11n.pt
#     security.pt
#     siren.wav
#     known_faces\
#         person_01.jpg
#         person_02.jpg
#
# Hinglish comments intentionally rakhe gaye hain.
# ============================================================

from ultralytics import YOLO

import cv2
import time
import math
import threading
import os
from pathlib import Path
from collections import deque

# ============================================================
# OPTIONAL FACE RECOGNITION
# ============================================================
# face_recognition install na ho to baaki system phir bhi chalega.
# Face matching automatically disabled ho jayega.

try:
    import face_recognition

    FACE_RECOGNITION_AVAILABLE = True
    print("[FACE] face_recognition library available.")

except Exception as error:

    face_recognition = None
    FACE_RECOGNITION_AVAILABLE = False

    print("[FACE] WARNING: face_recognition unavailable.")
    print("[FACE] Known-face matching disabled.")
    print("[FACE] Reason:", error)


# ============================================================
# SIREN
# ============================================================
# pygame optional rakha hai.
# Agar pygame available nahi hai to AI detection/counting chalega,
# siren sirf disabled rahega.

try:

    import pygame

    pygame.mixer.init()
    SIREN_AVAILABLE = True

    print("[SIREN] pygame mixer initialized.")

except Exception as error:

    pygame = None
    SIREN_AVAILABLE = False

    print("[SIREN] WARNING: pygame/siren unavailable.")
    print("[SIREN] Reason:", error)


# ============================================================
# DIVINESPHERE MODULES
# ============================================================

from src.video_stream import (
    get_camera_frame,
    update_frame,
    get_camera_status,
)

try:

    from src.analytics import (
        update_live_data,
        set_camera_offline,
        set_camera_connecting,
    )

except Exception:

    update_live_data = None
    set_camera_offline = None
    set_camera_connecting = None


# ============================================================
# CAMERA IDs
# ============================================================

CAMERA_COUNTING = "camera_01"
CAMERA_SECURITY = "camera_02"


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

PEOPLE_MODEL_PATH = str(BASE_DIR / "yolo11n.pt")
SECURITY_MODEL_PATH = str(BASE_DIR / "security.pt")
SIREN_PATH = str(BASE_DIR / "siren.wav")
KNOWN_FACES_DIR = BASE_DIR / "known_faces"


# ============================================================
# GENERAL SETTINGS
# ============================================================

FRAME_WIDTH = 640
FRAME_HEIGHT = 360

PEOPLE_CONFIDENCE = 0.35
SECURITY_CONFIDENCE = 0.45

YOLO_IMAGE_SIZE = 416

PERSON_CLASS = 0

# CPU par 1 rakho.
# Agar laptop slow hai to 2 ya 3 kar sakte ho.
INFERENCE_EVERY_N_FRAMES = 1


# ============================================================
# CAMERA 01 COUNTING LINE
# ============================================================

COUNT_LINE_Y = 220
COUNT_LINE_MARGIN = 18

COUNT_TOP_LIMIT = COUNT_LINE_Y - COUNT_LINE_MARGIN
COUNT_BOTTOM_LIMIT = COUNT_LINE_Y + COUNT_LINE_MARGIN


# ============================================================
# TRACKING
# ============================================================

COUNT_COOLDOWN = 1.5
TRACK_TIMEOUT = 3.0


# ============================================================
# WAITING TIME
# ============================================================

RATE_WINDOW_SECONDS = 300.0


# ============================================================
# SECURITY SETTINGS
# ============================================================

SECURITY_ALERT_COOLDOWN = 5.0
SECURITY_ALERT_HOLD = 5.0

# Face match threshold:
# face_recognition ka lower distance better match hota hai.
FACE_DISTANCE_THRESHOLD = 0.48

# Ek hi known person ko baar-baar alert na kare.
FACE_ALERT_COOLDOWN = 10.0


# ============================================================
# GLOBAL DEVICE
# ============================================================

try:

    import torch

    if torch.cuda.is_available():

        DEVICE = 0
        USE_HALF = True

        print()
        print("[DEVICE] CUDA GPU detected.")
        print("[DEVICE]", torch.cuda.get_device_name(0))

    else:

        DEVICE = "cpu"
        USE_HALF = False

        print()
        print("[DEVICE] CUDA GPU not detected.")
        print("[DEVICE] Using CPU.")

except Exception as error:

    DEVICE = "cpu"
    USE_HALF = False

    print()
    print("[DEVICE] Device check failed.")
    print("[DEVICE] Using CPU.")
    print("[DEVICE] Reason:", error)


# ============================================================
# LOAD PEOPLE MODEL
# ============================================================

print()
print("=" * 72)
print("DIVINESPHERE AI SYSTEM")
print("=" * 72)

print("[MODEL] Loading people model...")

people_model = YOLO(
    PEOPLE_MODEL_PATH
)

print("[MODEL] People model loaded.")


# ============================================================
# LOAD SECURITY MODEL
# ============================================================

security_model = None

try:

    security_model = YOLO(
        SECURITY_MODEL_PATH
    )

    print("[SECURITY] security.pt loaded successfully.")

except Exception as error:

    print()
    print("[SECURITY] WARNING")
    print("[SECURITY] security.pt could not be loaded.")
    print("[SECURITY] Weapon detection is disabled.")
    print("[SECURITY] Reason:", error)


# ============================================================
# KNOWN FACE DATA
# ============================================================

known_face_encodings = []
known_face_names = []

face_last_alert = {}


def load_known_faces():

    """
    known_faces folder ke andar images load karta hai.

    Filename hi person ka display name banega.

    Example:
        rahul.jpg
        = Rahul

        person_01.jpg
        = Person 01
    """

    global known_face_encodings
    global known_face_names

    known_face_encodings = []
    known_face_names = []

    if not FACE_RECOGNITION_AVAILABLE:

        print("[FACE] Matching disabled because library unavailable.")
        return

    KNOWN_FACES_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    image_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    files = [
        file
        for file in KNOWN_FACES_DIR.iterdir()
        if file.is_file()
        and file.suffix.lower() in image_extensions
    ]

    if not files:

        print()
        print("[FACE] No known-face images found.")
        print("[FACE] Folder:", KNOWN_FACES_DIR)
        return

    print()
    print("[FACE] Loading known faces...")

    for image_path in files:

        try:

            image = face_recognition.load_image_file(
                str(image_path)
            )

            locations = face_recognition.face_locations(
                image,
                model="hog"
            )

            encodings = face_recognition.face_encodings(
                image,
                locations
            )

            if not encodings:

                print(
                    f"[FACE] SKIP: No face found -> "
                    f"{image_path.name}"
                )

                continue

            # First detected face ko reference banate hain.
            encoding = encodings[0]

            name = image_path.stem.replace(
                "_",
                " "
            )

            known_face_encodings.append(
                encoding
            )

            known_face_names.append(
                name
            )

            print(
                f"[FACE] Loaded: {name}"
            )

        except Exception as error:

            print(
                f"[FACE] Failed: {image_path.name} "
                f"| {error}"
            )

    print(
        f"[FACE] Total known faces: "
        f"{len(known_face_names)}"
    )


# Startup par known faces load karo.
load_known_faces()


# ============================================================
# SIREN CONTROLLER
# ============================================================

siren_lock = threading.Lock()
siren_playing = False


def play_siren():

    """
    Siren ko background thread mein play karta hai.
    Isse detection loop block nahi hota.
    """

    global siren_playing

    if not SIREN_AVAILABLE:

        print("[SIREN] Siren unavailable.")
        return

    if not os.path.exists(SIREN_PATH):

        print(
            "[SIREN] siren.wav not found:",
            SIREN_PATH
        )

        return

    with siren_lock:

        if siren_playing:

            return

        siren_playing = True

    def _play():

        global siren_playing

        try:

            pygame.mixer.music.load(
                SIREN_PATH
            )

            # Siren ko repeat nahi kar rahe.
            # Ek alert par ek siren play hoga.
            pygame.mixer.music.play()

            # Music complete hone ka wait.
            while pygame.mixer.music.get_busy():

                time.sleep(0.1)

        except Exception as error:

            print(
                "[SIREN] Playback error:",
                error
            )

        finally:

            with siren_lock:

                siren_playing = False

    threading.Thread(
        target=_play,
        name="DivineSphere-Siren",
        daemon=True
    ).start()


# ============================================================
# HELPER: MODEL CLASS NAME
# ============================================================

def get_model_class_name(
    model,
    class_id
):

    try:

        names = model.names

        if isinstance(names, dict):

            return str(
                names.get(
                    int(class_id),
                    f"class_{class_id}"
                )
            )

        if isinstance(names, list):

            index = int(class_id)

            if 0 <= index < len(names):

                return str(
                    names[index]
                )

    except Exception:

        pass

    return f"class_{class_id}"


# ============================================================
# HELPER: COUNTING SIDE
# ============================================================

def get_side(
    foot_y,
    line_y,
    margin
):

    top_limit = line_y - margin
    bottom_limit = line_y + margin

    if foot_y < top_limit:

        return "TOP"

    if foot_y > bottom_limit:

        return "BOTTOM"

    return "MIDDLE"


# ============================================================
# HELPER: QUEUE
# ============================================================

def get_queue_status(
    people
):

    if people < 10:

        return "LOW"

    elif people < 25:

        return "MEDIUM"

    return "HIGH"


# ============================================================
# HELPER: WAITING TIME
# ============================================================

def calculate_waiting_time(
    current_people,
    exit_rate,
    previous_wait
):

    if exit_rate > 0.05:

        raw_wait = (
            current_people
            /
            exit_rate
        )

        raw_wait = max(
            0.0,
            min(
                raw_wait,
                180.0
            )
        )

        if previous_wait <= 0:

            wait = raw_wait

        else:

            # Smooth waiting time.
            wait = (
                0.75 * previous_wait
                +
                0.25 * raw_wait
            )

        return int(
            math.ceil(wait)
        )

    if previous_wait > 0:

        return int(
            math.ceil(
                previous_wait
            )
        )

    return 0


# ============================================================
# CAMERA 01 DATA
# ============================================================

counting_data = {

    "total_in": 0,
    "total_out": 0,
    "people": 0,

    "queue": "LOW",

    "waiting_time": 0,

    "entry_rate": 0.0,
    "exit_rate": 0.0,

    "queue_growth": 0,

    "fps": 0.0,

}


# ============================================================
# CAMERA 02 SECURITY DATA
# ============================================================

security_data = {

    "alert": False,

    "object": "",

    "confidence": 0.0,

    "known_person": "",

    "face_match": False,

    "message": "SECURITY NORMAL",

    "last_alert": 0.0,

    "fps": 0.0,

}


# ============================================================
# DATA LOCK
# ============================================================

data_lock = threading.Lock()


# ============================================================
# CAMERA 01 - IN / OUT
# ============================================================

def process_counting_camera():

    print()
    print("=" * 72)
    print("CAMERA 01 - IN / OUT COUNTING STARTED")
    print("=" * 72)

    track_states = {}

    event_history = deque(
        maxlen=1000
    )

    total_in = 0
    total_out = 0

    frame_number = 0

    last_frame = None

    fps = 0.0

    fps_counter = 0

    fps_start = time.time()

    session_start = time.time()

    wait_time = 0.0

    while True:

        try:

            frame = get_camera_frame(
                CAMERA_COUNTING
            )

        except Exception as error:

            print(
                "[CAMERA 01] Frame error:",
                error
            )

            frame = None

        # ----------------------------------------------------
        # Camera connected nahi hai to previous frame dikhao.
        # ----------------------------------------------------

        if frame is None:

            if last_frame is not None:

                update_frame(
                    last_frame,
                    CAMERA_COUNTING
                )

            time.sleep(0.03)

            continue

        frame = cv2.resize(
            frame,
            (
                FRAME_WIDTH,
                FRAME_HEIGHT
            )
        )

        frame_number += 1

        now = time.time()

        # ----------------------------------------------------
        # YOLO PERSON TRACKING
        # ----------------------------------------------------

        if (
            frame_number
            %
            INFERENCE_EVERY_N_FRAMES
            == 0
        ):

            try:

                results = people_model.track(

                    frame,

                    persist=True,

                    classes=[
                        PERSON_CLASS
                    ],

                    conf=PEOPLE_CONFIDENCE,

                    imgsz=YOLO_IMAGE_SIZE,

                    tracker="bytetrack.yaml",

                    device=DEVICE,

                    half=USE_HALF,

                    max_det=50,

                    verbose=False
                )

            except Exception as error:

                print(
                    "[CAMERA 01 YOLO ERROR]",
                    error
                )

                time.sleep(0.03)

                continue

            if (
                results
                and
                len(results) > 0
            ):

                result = results[0]

                boxes = result.boxes

                if (
                    boxes is not None
                    and
                    len(boxes) > 0
                    and
                    boxes.id is not None
                ):

                    ids = (
                        boxes.id
                        .int()
                        .cpu()
                        .tolist()
                    )

                    for box, track_id in zip(
                        boxes,
                        ids
                    ):

                        track_id = int(
                            track_id
                        )

                        x1, y1, x2, y2 = map(
                            int,
                            box.xyxy[0].tolist()
                        )

                        foot_x = int(
                            (x1 + x2) / 2
                        )

                        foot_y = int(y2)

                        foot_x = max(
                            0,
                            min(
                                FRAME_WIDTH - 1,
                                foot_x
                            )
                        )

                        foot_y = max(
                            0,
                            min(
                                FRAME_HEIGHT - 1,
                                foot_y
                            )
                        )

                        side = get_side(
                            foot_y,
                            COUNT_LINE_Y,
                            COUNT_LINE_MARGIN
                        )

                        # ------------------------------------
                        # New track
                        # ------------------------------------

                        if track_id not in track_states:

                            initial_side = (
                                side
                                if side != "MIDDLE"
                                else None
                            )

                            track_states[
                                track_id
                            ] = {

                                "side":
                                    initial_side,

                                "last_y":
                                    foot_y,

                                "last_seen":
                                    now,

                                "last_count":
                                    0.0,

                            }

                        data = track_states[
                            track_id
                        ]

                        previous_side = data[
                            "side"
                        ]

                        can_count = (
                            now
                            -
                            data["last_count"]
                            >=
                            COUNT_COOLDOWN
                        )

                        # ------------------------------------
                        # TOP -> BOTTOM = IN
                        # BOTTOM -> TOP = OUT
                        # ------------------------------------

                        if (

                            previous_side
                            ==
                            "TOP"

                            and

                            side
                            ==
                            "BOTTOM"

                            and

                            can_count

                        ):

                            total_in += 1

                            event_history.append(
                                (
                                    "IN",
                                    now
                                )
                            )

                            data[
                                "last_count"
                            ] = now

                            print(
                                f"[CAMERA 01] "
                                f"IN ID={track_id} "
                                f"TOTAL IN={total_in}"
                            )

                        elif (

                            previous_side
                            ==
                            "BOTTOM"

                            and

                            side
                            ==
                            "TOP"

                            and

                            can_count

                        ):

                            total_out += 1

                            event_history.append(
                                (
                                    "OUT",
                                    now
                                )
                            )

                            data[
                                "last_count"
                            ] = now

                            print(
                                f"[CAMERA 01] "
                                f"OUT ID={track_id} "
                                f"TOTAL OUT={total_out}"
                            )

                        # MIDDLE par side update nahi karna.
                        if side != "MIDDLE":

                            data[
                                "side"
                            ] = side

                        data[
                            "last_y"
                        ] = foot_y

                        data[
                            "last_seen"
                        ] = now

                        # ------------------------------------
                        # PERSON BOX
                        # ------------------------------------

                        cv2.rectangle(

                            frame,

                            (
                                x1,
                                y1
                            ),

                            (
                                x2,
                                y2
                            ),

                            (0, 255, 0),

                            2
                        )

                        cv2.circle(

                            frame,

                            (
                                foot_x,
                                foot_y
                            ),

                            5,

                            (255, 0, 255),

                            -1
                        )

                        cv2.putText(

                            frame,

                            f"ID {track_id}",

                            (
                                x1,
                                max(
                                    y1 - 8,
                                    18
                                )
                            ),

                            cv2.FONT_HERSHEY_SIMPLEX,

                            0.5,

                            (0, 255, 255),

                            2
                        )

        # ----------------------------------------------------
        # OLD TRACKS DELETE
        # ----------------------------------------------------

        stale = [

            tid

            for tid, data
            in track_states.items()

            if (
                now
                -
                data["last_seen"]
                >
                TRACK_TIMEOUT
            )

        ]

        for tid in stale:

            del track_states[
                tid
            ]

        # ----------------------------------------------------
        # CURRENT PEOPLE
        # ----------------------------------------------------

        current_people = sum(

            1

            for data
            in track_states.values()

            if (
                now
                -
                data["last_seen"]
                <=
                1.2
            )

        )

        # ----------------------------------------------------
        # OLD EVENTS REMOVE
        # ----------------------------------------------------

        while (

            event_history

            and

            now
            -
            event_history[0][1]
            >
            RATE_WINDOW_SECONDS

        ):

            event_history.popleft()

        # ----------------------------------------------------
        # RATE
        # ----------------------------------------------------

        in_count = sum(

            1

            for event, timestamp
            in event_history

            if event == "IN"

        )

        out_count = sum(

            1

            for event, timestamp
            in event_history

            if event == "OUT"

        )

        runtime_minutes = max(

            (
                now
                -
                session_start
            )
            /
            60.0,

            1.0 / 60.0
        )

        entry_rate = (
            in_count
            /
            runtime_minutes
        )

        exit_rate = (
            out_count
            /
            runtime_minutes
        )

        wait_time = calculate_waiting_time(

            current_people,

            exit_rate,

            wait_time

        )

        queue_status = get_queue_status(
            current_people
        )

        # ----------------------------------------------------
        # NET PEOPLE
        # ----------------------------------------------------

        queue_growth = (
            total_in
            -
            total_out
        )

        # ----------------------------------------------------
        # COUNTING LINE
        # ----------------------------------------------------

        cv2.line(

            frame,

            (
                0,
                COUNT_LINE_Y
            ),

            (
                FRAME_WIDTH,
                COUNT_LINE_Y
            ),

            (255, 0, 0),

            3
        )

        cv2.line(

            frame,

            (
                0,
                COUNT_TOP_LIMIT
            ),

            (
                FRAME_WIDTH,
                COUNT_TOP_LIMIT
            ),

            (100, 100, 100),

            1
        )

        cv2.line(

            frame,

            (
                0,
                COUNT_BOTTOM_LIMIT
            ),

            (
                FRAME_WIDTH,
                COUNT_BOTTOM_LIMIT
            ),

            (100, 100, 100),

            1
        )

        cv2.putText(

            frame,

            "IN / OUT COUNTING LINE",

            (
                15,
                COUNT_LINE_Y - 10
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.5,

            (255, 0, 0),

            2
        )

        cv2.putText(

            frame,

            "IN ↓",

            (
                FRAME_WIDTH - 60,
                COUNT_TOP_LIMIT - 5
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.5,

            (0, 255, 0),

            2
        )

        cv2.putText(

            frame,

            "OUT ↑",

            (
                FRAME_WIDTH - 75,
                COUNT_BOTTOM_LIMIT + 25
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.5,

            (0, 165, 255),

            2
        )

        # ----------------------------------------------------
        # FPS
        # ----------------------------------------------------

        fps_counter += 1

        elapsed = (
            time.time()
            -
            fps_start
        )

        if elapsed >= 1.0:

            fps = (
                fps_counter
                /
                elapsed
            )

            fps_counter = 0

            fps_start = time.time()

        # ----------------------------------------------------
        # PROFESSIONAL OVERLAY
        # ----------------------------------------------------

        overlay = frame.copy()

        cv2.rectangle(

            overlay,

            (
                8,
                8
            ),

            (
                430,
                300
            ),

            (0, 0, 0),

            -1
        )

        frame = cv2.addWeighted(

            overlay,

            0.68,

            frame,

            0.32,

            0
        )

        cv2.putText(

            frame,

            "CAMERA 01 - IN / OUT",

            (
                20,
                35
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.65,

            (255, 255, 255),

            2
        )

        cv2.putText(

            frame,

            f"PEOPLE : {current_people}",

            (
                20,
                70
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (255, 255, 255),

            2
        )

        cv2.putText(

            frame,

            f"QUEUE : {queue_status}",

            (
                20,
                100
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (255, 255, 255),

            2
        )

        cv2.putText(

            frame,

            f"IN COUNT : {in_count}",

            (
                20,
                132
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (0, 255, 0),

            2
        )

        cv2.putText(

            frame,

            f"OUT COUNT : {out_count}",

            (
                20,
                164
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (0, 165, 255),

            2
        )

        cv2.putText(

            frame,

            f"TOTAL IN : {total_in}",

            (
                20,
                196
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (0, 255, 0),

            2
        )

        cv2.putText(

            frame,

            f"TOTAL OUT : {total_out}",

            (
                20,
                228
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.58,

            (0, 165, 255),

            2
        )

        cv2.putText(

            frame,

            f"WAIT TIME : {wait_time} min",

            (
                20,
                260
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.52,

            (255, 255, 255),

            2
        )

        cv2.putText(

            frame,

            f"FPS : {fps:.1f}",

            (
                20,
                288
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.48,

            (180, 180, 180),

            1
        )

        # ----------------------------------------------------
        # SAVE DATA
        # ----------------------------------------------------

        with data_lock:

            counting_data[
                "total_in"
            ] = total_in

            counting_data[
                "total_out"
            ] = total_out

            counting_data[
                "people"
            ] = current_people

            counting_data[
                "queue"
            ] = queue_status

            counting_data[
                "waiting_time"
            ] = wait_time

            counting_data[
                "entry_rate"
            ] = round(
                entry_rate,
                2
            )

            counting_data[
                "exit_rate"
            ] = round(
                exit_rate,
                2
            )

            counting_data[
                "queue_growth"
            ] = queue_growth

            counting_data[
                "fps"
            ] = round(
                fps,
                1
            )

        last_frame = frame.copy()

        update_frame(
            frame,
            CAMERA_COUNTING
        )


# ============================================================
# SECURITY HELPERS
# ============================================================

def is_weapon_name(
    name
):

    """
    Custom security.pt ke class names automatically use honge.

    Agar model mein:
        gun
        pistol
        knife
        firearm
        weapon

    jaisa naam hai to alert trigger hoga.
    """

    name_lower = str(
        name
    ).lower().strip()

    keywords = [

        "gun",
        "pistol",
        "firearm",
        "rifle",
        "weapon",
        "knife",
        "blade",
        "sword",
        "revolver",

    ]

    return any(
        keyword in name_lower
        for keyword in keywords
    )


# ============================================================
# FACE MATCH
# ============================================================

def match_faces(
    frame
):

    """
    Camera 02 ke frame mein faces detect karke known_faces/
    ke reference embeddings ke saath compare karta hai.

    Return:
        name, location, distance
    """

    if not FACE_RECOGNITION_AVAILABLE:

        return []

    if not known_face_encodings:

        return []

    try:

        # Small frame se face recognition faster hota hai.
        small_frame = cv2.resize(
            frame,
            (
                0,
                0
            ),
            fx=0.50,
            fy=0.50
        )

        rgb_small = cv2.cvtColor(
            small_frame,
            cv2.COLOR_BGR2RGB
        )

        locations = face_recognition.face_locations(
            rgb_small,
            model="hog"
        )

        encodings = face_recognition.face_encodings(
            rgb_small,
            locations
        )

        matches = []

        for encoding, location in zip(
            encodings,
            locations
        ):

            distances = face_recognition.face_distance(
                known_face_encodings,
                encoding
            )

            if len(distances) == 0:

                continue

            best_index = int(
                distances.argmin()
            )

            best_distance = float(
                distances[best_index]
            )

            # Lower distance = better match.
            if (
                best_distance
                <=
                FACE_DISTANCE_THRESHOLD
            ):

                name = known_face_names[
                    best_index
                ]

                top, right, bottom, left = location

                # 0.5 resize kiya tha, isliye coordinates x2.
                top *= 2
                right *= 2
                bottom *= 2
                left *= 2

                matches.append(
                    (
                        name,
                        (
                            left,
                            top,
                            right,
                            bottom
                        ),
                        best_distance
                    )
                )

        return matches

    except Exception as error:

        print(
            "[FACE] Matching error:",
            error
        )

        return []


# ============================================================
# SECURITY ALERT
# ============================================================

def trigger_security_alert(
    message
):

    print()
    print("=" * 72)
    print("!!! DIVINESPHERE SECURITY ALERT !!!")
    print(message)
    print("=" * 72)

    # Siren background mein play karo.
    play_siren()


# ============================================================
# CAMERA 02 - SECURITY
# ============================================================

def process_security_camera():

    print()
    print("=" * 72)
    print("CAMERA 02 - SECURITY DETECTOR STARTED")
    print("=" * 72)

    frame_number = 0

    last_frame = None

    fps = 0.0

    fps_counter = 0

    fps_start = time.time()

    last_alert_time = 0.0

    alert_until = 0.0

    current_object = ""

    current_confidence = 0.0

    current_known_person = ""

    current_face_match = False

    # Face recognition har frame par karna unnecessary hai.
    # Isliye roughly every 10 frames.
    face_check_every = 10

    while True:

        try:

            frame = get_camera_frame(
                CAMERA_SECURITY
            )

        except Exception as error:

            print(
                "[CAMERA 02] Frame error:",
                error
            )

            frame = None

        if frame is None:

            if last_frame is not None:

                update_frame(
                    last_frame,
                    CAMERA_SECURITY
                )

            time.sleep(0.03)

            continue

        frame = cv2.resize(
            frame,
            (
                FRAME_WIDTH,
                FRAME_HEIGHT
            )
        )

        frame_number += 1

        now = time.time()

        detected_objects = []

        # ====================================================
        # WEAPON / OBJECT DETECTION
        # ====================================================

        if (

            security_model is not None

            and

            frame_number
            %
            INFERENCE_EVERY_N_FRAMES
            ==
            0

        ):

            try:

                results = security_model.predict(

                    frame,

                    conf=SECURITY_CONFIDENCE,

                    imgsz=YOLO_IMAGE_SIZE,

                    device=DEVICE,

                    half=USE_HALF,

                    verbose=False

                )

            except Exception as error:

                print(
                    "[CAMERA 02 SECURITY ERROR]",
                    error
                )

                results = []

            if (

                results

                and

                len(results) > 0

            ):

                result = results[0]

                boxes = result.boxes

                if (

                    boxes is not None

                    and

                    len(boxes) > 0

                ):

                    for box in boxes:

                        try:

                            class_id = int(
                                box.cls[0].item()
                            )

                            confidence = float(
                                box.conf[0].item()
                            )

                            name = get_model_class_name(
                                security_model,
                                class_id
                            )

                            x1, y1, x2, y2 = map(
                                int,
                                box.xyxy[0].tolist()
                            )

                            detected_objects.append(
                                (
                                    name,
                                    confidence,
                                    (
                                        x1,
                                        y1,
                                        x2,
                                        y2
                                    )
                                )
                            )

                        except Exception:

                            continue

        # ====================================================
        # FACE MATCHING
        # ====================================================

        face_matches = []

        if (

            FACE_RECOGNITION_AVAILABLE

            and

            known_face_encodings

            and

            frame_number
            %
            face_check_every
            ==
            0

        ):

            face_matches = match_faces(
                frame
            )

        # Reset current face information.
        current_known_person = ""
        current_face_match = False

        # ====================================================
        # DRAW WEAPON DETECTIONS
        # ====================================================

        weapon_detections = [

            item

            for item
            in detected_objects

            if is_weapon_name(
                item[0]
            )

        ]

        for (
            name,
            confidence,
            box
        ) in detected_objects:

            x1, y1, x2, y2 = box

            # Weapon hai to red box.
            # Other suspicious class ho to orange.
            if is_weapon_name(name):

                box_color = (
                    0,
                    0,
                    255
                )

            else:

                box_color = (
                    0,
                    165,
                    255
                )

            cv2.rectangle(

                frame,

                (
                    x1,
                    y1
                ),

                (
                    x2,
                    y2
                ),

                box_color,

                3
            )

            cv2.putText(

                frame,

                f"{name.upper()} {confidence:.0%}",

                (
                    x1,
                    max(
                        y1 - 8,
                        20
                    )
                ),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.55,

                box_color,

                2
            )

        # ====================================================
        # DRAW FACE MATCH
        # ====================================================

        for (
            name,
            location,
            distance
        ) in face_matches:

            left, top, right, bottom = location

            current_known_person = name

            current_face_match = True

            cv2.rectangle(

                frame,

                (
                    left,
                    top
                ),

                (
                    right,
                    bottom
                ),

                (
                    0,
                    0,
                    255
                ),

                3
            )

            cv2.putText(

                frame,

                f"KNOWN PERSON: {name}",

                (
                    left,
                    max(
                        top - 10,
                        20
                    )
                ),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.55,

                (
                    0,
                    0,
                    255
                ),

                2
            )

        # ====================================================
        # SECURITY ALERT DECISION
        # ====================================================

        alert_reason = ""

        # Weapon mil gaya.
        if weapon_detections:

            weapon_detections.sort(

                key=lambda item:
                item[1],

                reverse=True

            )

            best_weapon = weapon_detections[0]

            current_object = best_weapon[0]

            current_confidence = best_weapon[1]

            alert_reason = (
                f"WEAPON DETECTED: "
                f"{current_object} "
                f"({current_confidence:.0%})"
            )

        # Known face match mil gaya.
        elif current_face_match:

            current_object = "KNOWN PERSON"

            current_confidence = max(
                0.0,
                1.0 -
                face_matches[0][2]
            )

            alert_reason = (
                f"KNOWN PERSON MATCHED: "
                f"{current_known_person}"
            )

        # Suspicious model class bhi alert de sakta hai.
        elif detected_objects:

            suspicious = [

                item

                for item
                in detected_objects

                if (
                    "suspicious"
                    in item[0].lower()
                    or
                    "threat"
                    in item[0].lower()
                    or
                    "fight"
                    in item[0].lower()
                    or
                    "violence"
                    in item[0].lower()
                )

            ]

            if suspicious:

                suspicious.sort(

                    key=lambda item:
                    item[1],

                    reverse=True

                )

                best = suspicious[0]

                current_object = best[0]

                current_confidence = best[1]

                alert_reason = (
                    f"SUSPICIOUS ACTIVITY: "
                    f"{current_object} "
                    f"({current_confidence:.0%})"
                )

        # ====================================================
        # TRIGGER ALERT + SIREN
        # ====================================================

        if alert_reason:

            if (

                now
                -
                last_alert_time
                >=
                SECURITY_ALERT_COOLDOWN

            ):

                last_alert_time = now

                alert_until = (
                    now
                    +
                    SECURITY_ALERT_HOLD
                )

                trigger_security_alert(
                    alert_reason
                )

        security_alert = (
            now
            <
            alert_until
        )

        # ====================================================
        # FPS
        # ====================================================

        fps_counter += 1

        elapsed = (
            time.time()
            -
            fps_start
        )

        if elapsed >= 1.0:

            fps = (
                fps_counter
                /
                elapsed
            )

            fps_counter = 0

            fps_start = time.time()

        # ====================================================
        # SECURITY OVERLAY
        # ====================================================

        overlay = frame.copy()

        cv2.rectangle(

            overlay,

            (
                8,
                8
            ),

            (
                625,
                225
            ),

            (0, 0, 0),

            -1
        )

        frame = cv2.addWeighted(

            overlay,

            0.72,

            frame,

            0.28,

            0
        )

        cv2.putText(

            frame,

            "CAMERA 02 - SECURITY",

            (
                20,
                38
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.68,

            (255, 255, 255),

            2
        )

        # ----------------------------------------------------
        # ALERT STATUS
        # ----------------------------------------------------

        if security_alert:

            cv2.putText(

                frame,

                "!!! SECURITY ALERT !!!",

                (
                    20,
                    75
                ),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.65,

                (0, 0, 255),

                2
            )

            if current_object:

                cv2.putText(

                    frame,

                    f"OBJECT : {current_object.upper()}",

                    (
                        20,
                        108
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.55,

                    (0, 0, 255),

                    2
                )

            if current_known_person:

                cv2.putText(

                    frame,

                    f"PERSON : {current_known_person.upper()}",

                    (
                        20,
                        140
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.55,

                    (0, 0, 255),

                    2
                )

            cv2.putText(

                frame,

                f"CONFIDENCE : {current_confidence:.0%}",

                (
                    20,
                    172
                ),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.5,

                (255, 255, 255),

                2
            )

            cv2.putText(

                frame,

                "SIREN : ACTIVE",

                (
                    20,
                    202
                ),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.5,

                (0, 0, 255),

                2
            )

        else:

            if security_model is None:

                cv2.putText(

                    frame,

                    "SECURITY MODEL NOT AVAILABLE",

                    (
                        20,
                        80
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.52,

                    (0, 165, 255),

                    2
                )

            else:

                cv2.putText(

                    frame,

                    "SECURITY STATUS : NORMAL",

                    (
                        20,
                        80
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.55,

                    (0, 255, 0),

                    2
                )

            if current_known_person:

                cv2.putText(

                    frame,

                    f"KNOWN PERSON : {current_known_person}",

                    (
                        20,
                        112
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.5,

                    (0, 255, 255),

                    2
                )

            else:

                cv2.putText(

                    frame,

                    "No known-face match",

                    (
                        20,
                        112
                    ),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.48,

                    (200, 200, 200),

                    1
                )

        cv2.putText(

            frame,

            f"FPS : {fps:.1f}",

            (
                20,
                220
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.45,

            (180, 180, 180),

            1
        )

        # ====================================================
        # SAVE SECURITY DATA
        # ====================================================

        with data_lock:

            security_data[
                "alert"
            ] = security_alert

            security_data[
                "object"
            ] = current_object

            security_data[
                "confidence"
            ] = round(
                current_confidence,
                3
            )

            security_data[
                "known_person"
            ] = current_known_person

            security_data[
                "face_match"
            ] = current_face_match

            security_data[
                "message"
            ] = (

                "SECURITY ALERT"

                if security_alert

                else

                "SECURITY NORMAL"
            )

            security_data[
                "last_alert"
            ] = last_alert_time

            security_data[
                "fps"
            ] = round(
                fps,
                1
            )

        last_frame = frame.copy()

        update_frame(
            frame,
            CAMERA_SECURITY
        )


# ============================================================
# DASHBOARD DATA
# ============================================================

def get_all_camera_data():

    with data_lock:

        return {

            "camera_01": dict(
                counting_data
            ),

            "camera_02": dict(
                security_data
            ),

        }


# ============================================================
# OPTIONAL COMPATIBILITY DATA
# ============================================================

def publish_analytics():

    """
    Existing dashboard analytics ke saath compatibility.
    Agar analytics.py available nahi hai to detector phir bhi chalega.
    """

    if update_live_data is None:

        return

    with data_lock:

        people = counting_data[
            "people"
        ]

        queue_status = counting_data[
            "queue"
        ]

        entry_rate = counting_data[
            "entry_rate"
        ]

        exit_rate = counting_data[
            "exit_rate"
        ]

        total_in = counting_data[
            "total_in"
        ]

        total_out = counting_data[
            "total_out"
        ]

        waiting_time = counting_data[
            "waiting_time"
        ]

        queue_growth = counting_data[
            "queue_growth"
        ]

        fps = counting_data[
            "fps"
        ]

    try:

        update_live_data(

            people=int(
                people
            ),

            queue_status=queue_status,

            entry_rate=round(
                entry_rate,
                2
            ),

            exit_rate=round(
                exit_rate,
                2
            ),

            total_in=int(
                total_in
            ),

            total_out=int(
                total_out
            ),

            waiting_time=int(
                waiting_time
            ),

            queue_growth=int(
                queue_growth
            ),

            fps=round(
                fps,
                1
            )

        )

    except Exception as error:

        print(
            "[ANALYTICS] Update error:",
            error
        )


# ============================================================
# RUN DETECTOR
# ============================================================

def run_detector():

    print()
    print("=" * 80)
    print("DIVINESPHERE - 2 CAMERA AI SYSTEM")
    print("=" * 80)

    print()
    print("CAMERA 01 -> IN / OUT COUNTING")
    print("CAMERA 02 -> SECURITY")

    print()
    print("Camera IPs are controlled by Dashboard.")
    print("video_stream.py manages camera connections.")

    print()
    print("Known faces folder:")
    print(KNOWN_FACES_DIR)

    print()
    print("Security model:")
    print(SECURITY_MODEL_PATH)

    print()
    print("Siren:")
    print(SIREN_PATH)

    print("=" * 80)

    # --------------------------------------------------------
    # Analytics status
    # --------------------------------------------------------

    if set_camera_connecting is not None:

        try:

            set_camera_connecting()

        except Exception:

            pass

    # --------------------------------------------------------
    # Start Camera 01
    # --------------------------------------------------------

    counting_thread = threading.Thread(

        target=process_counting_camera,

        name="DivineSphere-Counting",

        daemon=True

    )

    # --------------------------------------------------------
    # Start Camera 02
    # --------------------------------------------------------

    security_thread = threading.Thread(

        target=process_security_camera,

        name="DivineSphere-Security",

        daemon=True

    )

    counting_thread.start()

    security_thread.start()

    print()
    print("[SYSTEM] Camera 01 thread started.")
    print("[SYSTEM] Camera 02 thread started.")
    print("[SYSTEM] Waiting for dashboard cameras...")
    print()

    try:

        while True:

            publish_analytics()

            time.sleep(
                0.5
            )

    except KeyboardInterrupt:

        print()
        print(
            "[SYSTEM] DivineSphere detector stopped."
        )

    finally:

        if set_camera_offline is not None:

            try:

                set_camera_offline()

            except Exception:

                pass


# ============================================================
# DIRECT RUN
# ============================================================

if __name__ == "__main__":

    run_detector()
