from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

import threading
import asyncio
import time

from src.analytics import get_live_data
from src.video_stream import (
    generate_frames,
    connect_camera,
    disconnect_camera,
    test_camera_connection,
    get_camera_status,
)


# ============================================================
# DIVINESPHERE FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="DivineSphere",
    description="AI Driven Pilgrimage Management System",
    version="1.0.0"
)


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory="templates"
)


# ============================================================
# STATIC FILES
# ============================================================

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


# ============================================================
# DETECTOR THREAD
# ============================================================

detector_thread = None


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
async def startup_event():

    global detector_thread

    print("")
    print("=" * 70)
    print("       DIVINESPHERE AI PILGRIMAGE MANAGEMENT SYSTEM")
    print("=" * 70)
    print("FastAPI server starting...")
    print("Dynamic mobile camera system enabled.")
    print("=" * 70)

    try:

        from src.detector import run_detector

        detector_thread = threading.Thread(
            target=run_detector,
            daemon=True,
            name="DivineSphere-Detector"
        )

        detector_thread.start()

        print("[SYSTEM] AI detector thread started.")

    except Exception as e:

        print("[SYSTEM] Detector startup error:")
        print(e)


# ============================================================
# DASHBOARD
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request
        }
    )


# ============================================================
# LIVE ANALYTICS API
# ============================================================

@app.get("/api/status")
async def api_status():

    return get_live_data()


# ============================================================
# CAMERA VIDEO STREAM
# ============================================================

@app.get("/video_feed/{camera_id}")
def video_feed(camera_id: str):

    allowed_cameras = [
        "camera_01",
        "camera_02",
        "camera_03"
    ]

    if camera_id not in allowed_cameras:

        camera_id = "camera_01"

    return StreamingResponse(
        generate_frames(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


# ============================================================
# CAMERA CONNECT
# ============================================================

@app.post("/api/camera/{camera_id}/connect")
async def api_connect_camera(
    camera_id: str,
    request: Request
):

    try:

        body = await request.json()

        ip = str(
            body.get("ip", "")
        ).strip()

        port = int(
            body.get("port", 8080)
        )

        if camera_id not in [
            "camera_01",
            "camera_02",
            "camera_03"
        ]:

            return {
                "success": False,
                "message": "Invalid camera ID"
            }

        if not ip:

            return {
                "success": False,
                "message": "Camera IP is required"
            }

        print("")
        print("=" * 60)
        print(f"[CAMERA] Connecting {camera_id}")
        print(f"[CAMERA] IP   : {ip}")
        print(f"[CAMERA] PORT : {port}")
        print("=" * 60)

        # Test camera first
        test_result = await asyncio.to_thread(
            test_camera_connection,
            camera_id,
            ip,
            port
        )

        if not test_result.get("success", False):

            print(
                f"[CAMERA] Test failed: "
                f"{test_result.get('message', 'Unknown error')}"
            )

            return {
                "success": False,
                "message": test_result.get(
                    "message",
                    "Camera connection failed"
                ),
                "camera_id": camera_id,
                "ip": ip,
                "port": port
            }

        # Start camera reader
        connect_result = connect_camera(
            camera_id,
            ip,
            port
        )

        if not connect_result.get("success", False):

            return connect_result

        print(
            f"[CAMERA] {camera_id} connected successfully."
        )

        return {
            "success": True,
            "message": f"{camera_id} connected successfully",
            "camera_id": camera_id,
            "ip": ip,
            "port": port,
            "stream_url": f"http://{ip}:{port}/video"
        }

    except Exception as e:

        print(
            f"[CAMERA] Connect error: {e}"
        )

        return {
            "success": False,
            "message": str(e)
        }


# ============================================================
# CAMERA DISCONNECT
# ============================================================

@app.post("/api/camera/{camera_id}/disconnect")
async def api_disconnect_camera(camera_id: str):

    try:

        result = disconnect_camera(
            camera_id
        )

        return result

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }


# ============================================================
# CAMERA TEST
# ============================================================

@app.post("/api/camera/{camera_id}/test")
async def api_test_camera(
    camera_id: str,
    request: Request
):

    try:

        body = await request.json()

        ip = str(
            body.get("ip", "")
        ).strip()

        port = int(
            body.get("port", 8080)
        )

        if not ip:

            return {
                "success": False,
                "message": "Enter camera IP"
            }

        result = await asyncio.to_thread(
            test_camera_connection,
            camera_id,
            ip,
            port
        )

        return result

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }


# ============================================================
# CAMERA STATUS
# ============================================================

@app.get("/api/camera/{camera_id}")
async def api_camera_status(camera_id: str):

    return get_camera_status(
        camera_id
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/health")
async def health():

    return {
        "status": "OK",
        "service": "DivineSphere",
        "message": "Backend is running"
    }


# ============================================================
# PING
# ============================================================

@app.get("/api/ping")
async def ping():

    return {
        "ping": "pong",
        "time": time.time()
    }


# ============================================================
# SHUTDOWN
# ============================================================

@app.on_event("shutdown")
async def shutdown_event():

    print("")
    print("[SYSTEM] DivineSphere shutting down...")

    try:

        from src.video_stream import stop_all_cameras

        stop_all_cameras()

    except Exception as e:

        print(
            "[SYSTEM] Camera shutdown error:",
            e
        )

    print("[SYSTEM] Shutdown complete.")