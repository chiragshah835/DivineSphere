import cv2
import numpy as np
import threading
import time
import requests


print("[VIDEO] Dynamic MJPEG camera system loaded.")


# ============================================================
# CAMERA CONFIG
# ============================================================

camera_configs = {
    "camera_01": {
        "ip": "",
        "port": 8080,
        "url": "",
        "status": "OFFLINE"
    },

    "camera_02": {
        "ip": "",
        "port": 8080,
        "url": "",
        "status": "OFFLINE"
    },

    "camera_03": {
        "ip": "",
        "port": 8080,
        "url": "",
        "status": "OFFLINE"
    }
}


# ============================================================
# FRAME STORAGE
# ============================================================

camera_frames = {
    "camera_01": None,
    "camera_02": None,
    "camera_03": None
}

processed_frames = {
    "camera_01": None,
    "camera_02": None,
    "camera_03": None
}


# ============================================================
# LOCKS
# ============================================================

frame_locks = {
    camera_id: threading.Lock()
    for camera_id in camera_configs
}


# ============================================================
# THREADS
# ============================================================

camera_threads = {
    camera_id: None
    for camera_id in camera_configs
}


stop_events = {
    camera_id: threading.Event()
    for camera_id in camera_configs
}


# ============================================================
# BUILD URL
# ============================================================

def build_stream_url(ip, port):

    return f"http://{ip}:{port}/video"


# ============================================================
# CONFIGURE CAMERA
# ============================================================

def set_camera_config(camera_id, ip, port):

    camera_configs[camera_id]["ip"] = ip
    camera_configs[camera_id]["port"] = port

    camera_configs[camera_id]["url"] = (
        build_stream_url(ip, port)
    )


# ============================================================
# READ MJPEG STREAM
# ============================================================

def read_mjpeg_stream(camera_id):

    url = camera_configs[camera_id]["url"]

    print("")
    print("=" * 60)
    print(f"[VIDEO] Opening {camera_id}")
    print(f"[VIDEO] URL: {url}")
    print("=" * 60)

    try:

        response = requests.get(
            url,
            stream=True,
            timeout=(5, 20),
            headers={
                "User-Agent": "DivineSphere"
            }
        )

        print(
            f"[VIDEO] HTTP STATUS: "
            f"{response.status_code}"
        )

        if response.status_code != 200:

            response.close()

            print(
                f"[VIDEO] HTTP error "
                f"{response.status_code}"
            )

            return False

        camera_configs[camera_id]["status"] = "ONLINE"

        buffer = b""

        for chunk in response.iter_content(
            chunk_size=8192
        ):

            if stop_events[camera_id].is_set():

                break

            if not chunk:

                continue

            buffer += chunk

            while True:

                # JPEG START
                start = buffer.find(
                    b"\xff\xd8"
                )

                if start == -1:

                    # Prevent unlimited buffer
                    if len(buffer) > 2_000_000:

                        buffer = buffer[-100_000:]

                    break

                # JPEG END
                end = buffer.find(
                    b"\xff\xd9",
                    start + 2
                )

                if end == -1:

                    break

                jpg_data = buffer[
                    start:end + 2
                ]

                buffer = buffer[
                    end + 2:
                ]

                # ==========================================
                # DECODE JPEG
                # ==========================================

                try:

                    jpg_array = np.frombuffer(
                        jpg_data,
                        dtype=np.uint8
                    )

                    frame = cv2.imdecode(
                        jpg_array,
                        cv2.IMREAD_COLOR
                    )

                except Exception as decode_error:

                    print(
                        "[VIDEO] Decode error:",
                        decode_error
                    )

                    continue

                if frame is None:

                    continue

                # ==========================================
                # RESIZE
                # ==========================================

                try:

                    frame = cv2.resize(
                        frame,
                        (640, 360),
                        interpolation=cv2.INTER_AREA
                    )

                except Exception as resize_error:

                    print(
                        "[VIDEO] Resize error:",
                        resize_error
                    )

                    continue

                # ==========================================
                # SAVE FRAME
                # ==========================================

                with frame_locks[camera_id]:

                    camera_frames[camera_id] = (
                        frame.copy()
                    )

        response.close()

        return True

    except requests.exceptions.Timeout:

        print(
            f"[VIDEO] Timeout: {camera_id}"
        )

        return False

    except requests.exceptions.ConnectionError as e:

        print(
            f"[VIDEO] Connection error "
            f"{camera_id}: {e}"
        )

        return False

    except Exception as e:

        print(
            f"[VIDEO] Stream error "
            f"{camera_id}: {e}"
        )

        return False


# ============================================================
# CAMERA THREAD
# ============================================================

def camera_worker(camera_id):

    print(
        f"[VIDEO] Worker started: {camera_id}"
    )

    while not stop_events[camera_id].is_set():

        url = camera_configs[camera_id]["url"]

        if not url:

            camera_configs[camera_id]["status"] = "OFFLINE"

            time.sleep(1)

            continue

        camera_configs[camera_id]["status"] = "CONNECTING"

        success = read_mjpeg_stream(
            camera_id
        )

        if stop_events[camera_id].is_set():

            break

        camera_configs[camera_id]["status"] = "OFFLINE"

        print(
            f"[VIDEO] Stream lost: {camera_id}"
        )

        print(
            f"[VIDEO] Reconnecting in 2 seconds..."
        )

        time.sleep(2)

    camera_configs[camera_id]["status"] = "OFFLINE"

    print(
        f"[VIDEO] Worker stopped: {camera_id}"
    )


# ============================================================
# TEST CAMERA
# ============================================================

def test_camera_connection(
    camera_id,
    ip=None,
    port=8080
):

    if camera_id not in camera_configs:

        return {
            "success": False,
            "message": "Invalid camera ID"
        }

    if not ip:

        return {
            "success": False,
            "message": "Camera IP is required"
        }

    url = build_stream_url(
        ip,
        port
    )

    print("")
    print(
        f"[TEST] Testing {camera_id}"
    )

    print(
        f"[TEST] URL: {url}"
    )

    try:

        response = requests.get(
            url,
            stream=True,
            timeout=(5, 10),
            headers={
                "User-Agent": "DivineSphere"
            }
        )

        status_code = response.status_code

        print(
            f"[TEST] HTTP: {status_code}"
        )

        if status_code != 200:

            response.close()

            return {
                "success": False,
                "message": (
                    f"Camera returned HTTP "
                    f"{status_code}"
                )
            }

        # Read first data chunk
        first_data = next(
            response.iter_content(
                chunk_size=8192
            ),
            None
        )

        response.close()

        if not first_data:

            return {
                "success": False,
                "message": (
                    "Camera connected but "
                    "no video data received"
                )
            }

        print(
            f"[TEST] SUCCESS: {camera_id}"
        )

        return {
            "success": True,
            "message": "Camera stream is reachable",
            "camera_id": camera_id,
            "ip": ip,
            "port": port,
            "stream_url": url
        }

    except Exception as e:

        print(
            f"[TEST] FAILED: {camera_id}"
        )

        print(e)

        return {
            "success": False,
            "message": str(e)
        }


# ============================================================
# CONNECT CAMERA
# ============================================================

def connect_camera(
    camera_id,
    ip,
    port=8080
):

    if camera_id not in camera_configs:

        return {
            "success": False,
            "message": "Invalid camera ID"
        }

    print("")
    print(
        f"[VIDEO] Connecting {camera_id}"
    )

    print(
        f"[VIDEO] IP: {ip}"
    )

    print(
        f"[VIDEO] PORT: {port}"
    )

    # Stop old thread
    stop_events[camera_id].set()

    old_thread = camera_threads[camera_id]

    if old_thread is not None:

        if old_thread.is_alive():

            old_thread.join(
                timeout=1
            )

    # Reset
    stop_events[camera_id].clear()

    with frame_locks[camera_id]:

        camera_frames[camera_id] = None

        processed_frames[camera_id] = None

    # Configure
    set_camera_config(
        camera_id,
        ip,
        port
    )

    camera_configs[camera_id]["status"] = "CONNECTING"

    # Start thread
    thread = threading.Thread(
        target=camera_worker,
        args=(camera_id,),
        daemon=True,
        name=f"DivineSphere-{camera_id}"
    )

    camera_threads[camera_id] = thread

    thread.start()

    print(
        f"[VIDEO] {camera_id} worker started"
    )

    return {
        "success": True,
        "message": (
            f"{camera_id} connection started"
        ),
        "camera_id": camera_id,
        "ip": ip,
        "port": port,
        "stream_url": (
            f"http://{ip}:{port}/video"
        )
    }


# ============================================================
# DISCONNECT
# ============================================================

def disconnect_camera(camera_id):

    if camera_id not in camera_configs:

        return {
            "success": False,
            "message": "Invalid camera ID"
        }

    stop_events[camera_id].set()

    camera_configs[camera_id]["status"] = "OFFLINE"

    with frame_locks[camera_id]:

        camera_frames[camera_id] = None

        processed_frames[camera_id] = None

    print(
        f"[VIDEO] {camera_id} disconnected"
    )

    return {
        "success": True,
        "message": (
            f"{camera_id} disconnected"
        )
    }


# ============================================================
# GET CAMERA FRAME
# ============================================================

def get_camera_frame(camera_id):

    if camera_id not in camera_frames:

        return None

    with frame_locks[camera_id]:

        frame = camera_frames[camera_id]

        if frame is None:

            return None

        return frame.copy()


# ============================================================
# UPDATE PROCESSED FRAME
# ============================================================

def update_frame(
    frame,
    camera_id="camera_01"
):

    if frame is None:

        return

    if camera_id not in processed_frames:

        return

    with frame_locks[camera_id]:

        processed_frames[camera_id] = (
            frame.copy()
        )


# ============================================================
# GET PROCESSED FRAME
# ============================================================

def get_processed_frame(camera_id):

    if camera_id not in processed_frames:

        return None

    with frame_locks[camera_id]:

        frame = processed_frames[camera_id]

        if frame is None:

            return None

        return frame.copy()


# ============================================================
# CAMERA STATUS
# ============================================================

def get_camera_status(camera_id):

    if camera_id not in camera_configs:

        return {
            "success": False,
            "message": "Invalid camera ID"
        }

    config = camera_configs[camera_id]

    with frame_locks[camera_id]:

        has_frame = (
            camera_frames[camera_id]
            is not None
        )

    return {
        "success": True,
        "camera_id": camera_id,
        "ip": config["ip"],
        "port": config["port"],
        "url": config["url"],
        "status": config["status"],
        "has_frame": has_frame
    }


# ============================================================
# PLACEHOLDER
# ============================================================

def create_placeholder(camera_id):

    frame = np.zeros(
        (360, 640, 3),
        dtype=np.uint8
    )

    cv2.putText(
        frame,
        "DIVINESPHERE",
        (220, 150),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (255, 255, 255),
        2,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        "WAITING FOR CAMERA...",
        (185, 205),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (150, 180, 255),
        2,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        camera_id.upper(),
        (270, 245),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (120, 120, 120),
        1,
        cv2.LINE_AA
    )

    return frame


# ============================================================
# ENCODE
# ============================================================

def encode_frame(frame):

    if frame is None:

        return None

    success, buffer = cv2.imencode(
        ".jpg",
        frame,
        [
            cv2.IMWRITE_JPEG_QUALITY,
            70
        ]
    )

    if not success:

        return None

    return buffer.tobytes()


# ============================================================
# GENERATE DASHBOARD STREAM
# ============================================================

def generate_frames(
    camera_id="camera_01"
):

    while True:

        frame = None

        # Camera 01:
        # Prefer AI processed frame
        if camera_id == "camera_01":

            frame = get_processed_frame(
                camera_id
            )

            if frame is None:

                frame = get_camera_frame(
                    camera_id
                )

        else:

            frame = get_camera_frame(
                camera_id
            )

        if frame is None:

            frame = create_placeholder(
                camera_id
            )

        jpeg = encode_frame(
            frame
        )

        if jpeg is None:

            time.sleep(0.03)

            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n"
            b"Content-Length: "
            + str(len(jpeg)).encode()
            + b"\r\n"
            b"Cache-Control: no-cache, no-store, must-revalidate\r\n"
            b"Pragma: no-cache\r\n"
            b"Expires: 0\r\n"
            b"\r\n"
            + jpeg
            + b"\r\n"
        )

        time.sleep(0.02)


# ============================================================
# STOP ALL CAMERAS
# ============================================================

def stop_all_cameras():

    for camera_id in camera_configs:

        stop_events[camera_id].set()

        camera_configs[camera_id]["status"] = "OFFLINE"

    print(
        "[VIDEO] All cameras stopped."
    )


# ============================================================
# BACKWARD COMPATIBILITY
# ============================================================

def get_frame():

    return get_camera_frame(
        "camera_01"
    )