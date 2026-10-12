# ============================================================
# DIVINESPHERE ANALYTICS
# ============================================================

import time
import threading


# ============================================================
# LOCK
# ============================================================

data_lock = threading.Lock()


# ============================================================
# LIVE DATA
# ============================================================

live_data = {

    "camera": {

        "id":
        "CAMERA 01",

        "source":
        "Mobile Camera",

        "status":
        "STARTING",

        "fps":
        0,

        "ip":
        "",

        "port":
        8080
    },


    "queue": {

        "people":
        0,

        "status":
        "LOW"
    },


    "analytics": {

        "entry_rate":
        0,

        "exit_rate":
        0,

        "total_in":
        0,

        "total_out":
        0,

        "waiting_time":
        0,

        "queue_growth":
        0
    },


    "system": {

        "status":
        "STARTING"
    },


    "timestamp":
    time.time()
}


# ============================================================
# UPDATE LIVE DATA
# ============================================================

def update_live_data(

    people=0,

    queue_status="LOW",

    entry_rate=0,

    exit_rate=0,

    total_in=0,

    total_out=0,

    waiting_time=0,

    queue_growth=0,

    fps=0
):

    with data_lock:

        live_data[
            "queue"
        ][
            "people"
        ] = int(
            people
        )


        live_data[
            "queue"
        ][
            "status"
        ] = str(
            queue_status
        )


        live_data[
            "analytics"
        ][
            "entry_rate"
        ] = float(
            entry_rate
        )


        live_data[
            "analytics"
        ][
            "exit_rate"
        ] = float(
            exit_rate
        )


        live_data[
            "analytics"
        ][
            "total_in"
        ] = int(
            total_in
        )


        live_data[
            "analytics"
        ][
            "total_out"
        ] = int(
            total_out
        )


        live_data[
            "analytics"
        ][
            "waiting_time"
        ] = int(
            waiting_time
        )


        live_data[
            "analytics"
        ][
            "queue_growth"
        ] = int(
            queue_growth
        )


        live_data[
            "camera"
        ][
            "fps"
        ] = float(
            fps
        )


        live_data[
            "timestamp"
        ] = time.time()


        live_data[
            "system"
        ][
            "status"
        ] = "ONLINE"


# ============================================================
# CAMERA CONNECTING
# ============================================================

def set_camera_connecting(
    ip="",
    port=8080
):

    with data_lock:

        live_data[
            "camera"
        ][
            "status"
        ] = "CONNECTING"


        live_data[
            "camera"
        ][
            "ip"
        ] = ip


        live_data[
            "camera"
        ][
            "port"
        ] = port


# ============================================================
# CAMERA ONLINE
# ============================================================

def set_camera_online(
    ip="",
    port=8080
):

    with data_lock:

        live_data[
            "camera"
        ][
            "status"
        ] = "ONLINE"


        live_data[
            "camera"
        ][
            "ip"
        ] = ip


        live_data[
            "camera"
        ][
            "port"
        ] = port


# ============================================================
# CAMERA OFFLINE
# ============================================================

def set_camera_offline():

    with data_lock:

        live_data[
            "camera"
        ][
            "status"
        ] = "OFFLINE"


# ============================================================
# SYSTEM STATUS
# ============================================================

def update_system_status(
    status
):

    with data_lock:

        live_data[
            "system"
        ][
            "status"
        ] = str(
            status
        )


# ============================================================
# RESET
# ============================================================

def reset_analytics():

    with data_lock:

        live_data[
            "queue"
        ][
            "people"
        ] = 0


        live_data[
            "queue"
        ][
            "status"
        ] = "LOW"


        live_data[
            "analytics"
        ][
            "entry_rate"
        ] = 0


        live_data[
            "analytics"
        ][
            "exit_rate"
        ] = 0


        live_data[
            "analytics"
        ][
            "total_in"
        ] = 0


        live_data[
            "analytics"
        ][
            "total_out"
        ] = 0


        live_data[
            "analytics"
        ][
            "waiting_time"
        ] = 0


        live_data[
            "analytics"
        ][
            "queue_growth"
        ] = 0


# ============================================================
# GET LIVE DATA
# ============================================================

def get_live_data():

    with data_lock:

        camera = dict(
            live_data[
                "camera"
            ]
        )


        queue = dict(
            live_data[
                "queue"
            ]
        )


        analytics = dict(
            live_data[
                "analytics"
            ]
        )


        system = dict(
            live_data[
                "system"
            ]
        )


        timestamp = (
            live_data[
                "timestamp"
            ]
        )


    # ========================================================
    # FLAT DATA
    # ========================================================

    return {

        "camera":
        camera,

        "queue":
        queue,

        "analytics":
        analytics,

        "system":
        system,

        "timestamp":
        timestamp,


        "total_in":
        analytics[
            "total_in"
        ],

        "total_out":
        analytics[
            "total_out"
        ],

        "current_people":
        queue[
            "people"
        ],

        "waiting_time":
        analytics[
            "waiting_time"
        ],

        "entry_rate":
        analytics[
            "entry_rate"
        ],

        "exit_rate":
        analytics[
            "exit_rate"
        ],

        "queue_status":
        queue[
            "status"
        ],

        "queue_growth":
        analytics[
            "queue_growth"
        ],

        "fps":
        camera[
            "fps"
        ],

        "camera_status":
        camera[
            "status"
        ]
    }