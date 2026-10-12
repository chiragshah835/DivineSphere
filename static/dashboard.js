// ============================================================
// DIVINESPHERE - DASHBOARD JAVASCRIPT
// ============================================================

"use strict";


// ============================================================
// GLOBAL CONFIG
// ============================================================

const API_BASE = "";

const CAMERA_IDS = [
    "camera_01",
    "camera_02",
    "camera_03"
];

let statusTimer = null;


// ============================================================
// DOM READY
// ============================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("DivineSphere Dashboard Loaded");

    initializeDashboard();

});


// ============================================================
// INITIALIZE DASHBOARD
// ============================================================

function initializeDashboard() {

    setupCameraButtons();

    setupIPFields();

    startLiveClock();

    loadDashboardStatus();

    // Update dashboard every 2 seconds
    statusTimer = setInterval(() => {
        loadDashboardStatus();
    }, 2000);

}


// ============================================================
// CAMERA BUTTON SETUP
// ============================================================

function setupCameraButtons() {

    CAMERA_IDS.forEach(cameraId => {

        const container = getCameraContainer(cameraId);

        if (!container) {
            console.warn("Camera container not found:", cameraId);
            return;
        }


        // ----------------------------------------------------
        // TEST BUTTON
        // ----------------------------------------------------

        const testButton = container.querySelector(
            ".test-camera"
        );

        if (testButton) {

            testButton.addEventListener("click", () => {

                testCamera(cameraId);

            });

        }


        // ----------------------------------------------------
        // CONNECT BUTTON
        // ----------------------------------------------------

        const connectButton = container.querySelector(
            ".connect-camera"
        );

        if (connectButton) {

            connectButton.addEventListener("click", () => {

                connectCamera(cameraId);

            });

        }


        // ----------------------------------------------------
        // DISCONNECT BUTTON
        // ----------------------------------------------------

        const disconnectButton = container.querySelector(
            ".disconnect-camera"
        );

        if (disconnectButton) {

            disconnectButton.addEventListener("click", () => {

                disconnectCamera(cameraId);

            });

        }

    });

}


// ============================================================
// IP FIELD SETUP
// ============================================================

function setupIPFields() {

    CAMERA_IDS.forEach(cameraId => {

        const container = getCameraContainer(cameraId);

        if (!container) {
            return;
        }


        const ipInput = container.querySelector(
            ".camera-ip"
        );

        const portInput = container.querySelector(
            ".camera-port"
        );


        // Press ENTER inside IP field
        if (ipInput) {

            ipInput.addEventListener("keydown", event => {

                if (event.key === "Enter") {

                    event.preventDefault();

                    connectCamera(cameraId);

                }

            });

        }


        // Press ENTER inside port field
        if (portInput) {

            portInput.addEventListener("keydown", event => {

                if (event.key === "Enter") {

                    event.preventDefault();

                    connectCamera(cameraId);

                }

            });

        }

    });

}


// ============================================================
// GET CAMERA CONTAINER
// ============================================================

function getCameraContainer(cameraId) {

    /*
        Supports common HTML structures.

        Example:

        <div class="camera-card" data-camera="camera_01">
    */

    let element = document.querySelector(
        `[data-camera="${cameraId}"]`
    );

    if (element) {
        return element;
    }


    // Alternative ID
    element = document.getElementById(cameraId);

    return element;

}


// ============================================================
// GET CAMERA IP
// ============================================================

function getCameraIP(cameraId) {

    const container = getCameraContainer(cameraId);

    if (!container) {
        return "";
    }

    const input = container.querySelector(
        ".camera-ip"
    );

    return input ? input.value.trim() : "";

}


// ============================================================
// GET CAMERA PORT
// ============================================================

function getCameraPort(cameraId) {

    const container = getCameraContainer(cameraId);

    if (!container) {
        return "8080";
    }

    const input = container.querySelector(
        ".camera-port"
    );

    return input && input.value.trim()
        ? input.value.trim()
        : "8080";

}


// ============================================================
// VALIDATE IP
// ============================================================

function isValidIP(ip) {

    const pattern =
        /^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/;

    return pattern.test(ip);

}


// ============================================================
// TEST CAMERA
// ============================================================

async function testCamera(cameraId) {

    const ip = getCameraIP(cameraId);

    const port = getCameraPort(cameraId);


    if (!ip) {

        showToast(
            "Please enter camera IP address.",
            "error"
        );

        return;

    }


    if (!isValidIP(ip)) {

        showToast(
            "Invalid IP address.",
            "error"
        );

        return;

    }


    setCameraStatus(
        cameraId,
        "CONNECTING"
    );


    showToast(
        `Testing camera ${cameraId}...`,
        "info"
    );


    try {

        const response = await fetch(
            `${API_BASE}/api/camera/${cameraId}/test`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    ip: ip,
                    port: port
                })
            }
        );


        const data = await response.json();


        console.log(
            "Camera test:",
            cameraId,
            data
        );


        if (!response.ok) {

            throw new Error(
                data.detail ||
                data.message ||
                "Camera test failed"
            );

        }


        if (
            data.success === true ||
            data.connected === true ||
            data.status === "online" ||
            data.status === "ONLINE"
        ) {

            setCameraStatus(
                cameraId,
                "ONLINE"
            );


            showToast(
                `Camera ${cameraId} is reachable.`,
                "success"
            );

        }

        else {

            setCameraStatus(
                cameraId,
                "OFFLINE"
            );


            showToast(
                data.message ||
                `Camera ${cameraId} is not reachable.`,
                "error"
            );

        }

    }

    catch (error) {

        console.error(
            "Camera test error:",
            error
        );


        setCameraStatus(
            cameraId,
            "OFFLINE"
        );


        showToast(
            error.message ||
            "Unable to test camera.",
            "error"
        );

    }

}


// ============================================================
// CONNECT CAMERA
// ============================================================

async function connectCamera(cameraId) {

    const ip = getCameraIP(cameraId);

    const port = getCameraPort(cameraId);


    // --------------------------------------------------------
    // Validate IP
    // --------------------------------------------------------

    if (!ip) {

        showToast(
            "Enter camera IP first.",
            "error"
        );

        return;

    }


    if (!isValidIP(ip)) {

        showToast(
            "Please enter a valid IPv4 address.",
            "error"
        );

        return;

    }


    // --------------------------------------------------------
    // Set connecting
    // --------------------------------------------------------

    setCameraStatus(
        cameraId,
        "CONNECTING"
    );


    showToast(
        `Connecting ${cameraId}...`,
        "info"
    );


    try {

        // ----------------------------------------------------
        // Call FastAPI
        // ----------------------------------------------------

        const response = await fetch(
            `${API_BASE}/api/camera/${cameraId}/connect`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    ip: ip,
                    port: port
                })
            }
        );


        const data = await response.json();


        console.log(
            "Connect response:",
            data
        );


        if (!response.ok) {

            throw new Error(
                data.detail ||
                data.message ||
                "Unable to connect camera"
            );

        }


        // ----------------------------------------------------
        // Backend says camera connected
        // ----------------------------------------------------

        if (
            data.success === true ||
            data.connected === true ||
            data.status === "online" ||
            data.status === "ONLINE"
        ) {

            setCameraStatus(
                cameraId,
                "ONLINE"
            );


            // ------------------------------------------------
            // START LIVE VIDEO
            // ------------------------------------------------

            startCameraVideo(cameraId);


            showToast(
                `${cameraId} connected successfully.`,
                "success"
            );

        }

        else {

            setCameraStatus(
                cameraId,
                "OFFLINE"
            );


            showToast(
                data.message ||
                "Camera connection failed.",
                "error"
            );

        }

    }

    catch (error) {

        console.error(
            "Connect error:",
            error
        );


        setCameraStatus(
            cameraId,
            "OFFLINE"
        );


        showToast(
            error.message ||
            "Camera connection failed.",
            "error"
        );

    }

}


// ============================================================
// START CAMERA VIDEO
// ============================================================

function startCameraVideo(cameraId) {

    const container =
        getCameraContainer(cameraId);


    if (!container) {
        return;
    }


    /*
        IMPORTANT:

        Backend route:

        /video_feed/camera_01
        /video_feed/camera_02
        /video_feed/camera_03
    */


    const videoURL =
        `${API_BASE}/video_feed/${cameraId}`;


    // --------------------------------------------------------
    // Find image/video element
    // --------------------------------------------------------

    let videoElement =
        container.querySelector(
            ".camera-feed"
        );


    if (!videoElement) {

        videoElement =
            container.querySelector(
                "img"
            );

    }


    if (!videoElement) {

        console.error(
            "Camera feed element not found:",
            cameraId
        );

        return;

    }


    // --------------------------------------------------------
    // Clear old source
    // --------------------------------------------------------

    videoElement.src = "";


    // Small delay prevents browser caching old MJPEG stream
    setTimeout(() => {

        videoElement.src =
            `${videoURL}?t=${Date.now()}`;

    }, 100);


    videoElement.style.display = "block";


    // --------------------------------------------------------
    // Video loaded
    // --------------------------------------------------------

    videoElement.onload = () => {

        console.log(
            "Live video started:",
            cameraId
        );

        setCameraStatus(
            cameraId,
            "ONLINE"
        );

    };


    // --------------------------------------------------------
    // Video error
    // --------------------------------------------------------

    videoElement.onerror = () => {

        console.error(
            "Video stream error:",
            cameraId
        );

        setCameraStatus(
            cameraId,
            "OFFLINE"
        );

        showToast(
            `${cameraId}: video stream unavailable.`,
            "error"
        );

    };

}


// ============================================================
// STOP CAMERA VIDEO
// ============================================================

function stopCameraVideo(cameraId) {

    const container =
        getCameraContainer(cameraId);


    if (!container) {
        return;
    }


    const videoElement =
        container.querySelector(
            ".camera-feed"
        ) ||
        container.querySelector(
            "img"
        );


    if (!videoElement) {
        return;
    }


    // Stop MJPEG stream
    videoElement.src = "";


    // Hide video
    videoElement.style.display =
        "none";


    console.log(
        "Camera video stopped:",
        cameraId
    );

}


// ============================================================
// DISCONNECT CAMERA
// ============================================================

async function disconnectCamera(cameraId) {

    try {

        const response = await fetch(
            `${API_BASE}/api/camera/${cameraId}/disconnect`,
            {
                method: "POST"
            }
        );


        const data =
            await response.json();


        console.log(
            "Disconnect response:",
            data
        );


        // Stop browser stream
        stopCameraVideo(
            cameraId
        );


        setCameraStatus(
            cameraId,
            "OFFLINE"
        );


        showToast(
            `${cameraId} disconnected.`,
            "info"
        );

    }

    catch (error) {

        console.error(
            "Disconnect error:",
            error
        );


        stopCameraVideo(
            cameraId
        );


        setCameraStatus(
            cameraId,
            "OFFLINE"
        );

    }

}


// ============================================================
// CAMERA STATUS UI
// ============================================================

function setCameraStatus(
    cameraId,
    status
) {

    const container =
        getCameraContainer(cameraId);


    if (!container) {
        return;
    }


    const statusElement =
        container.querySelector(
            ".camera-status"
        );


    if (!statusElement) {
        return;
    }


    const normalized =
        String(status).toUpperCase();


    statusElement.textContent =
        normalized;


    // Remove old classes
    statusElement.classList.remove(
        "online",
        "offline",
        "connecting",
        "warning"
    );


    if (normalized === "ONLINE") {

        statusElement.classList.add(
            "online"
        );

    }

    else if (
        normalized === "CONNECTING"
    ) {

        statusElement.classList.add(
            "connecting"
        );

    }

    else {

        statusElement.classList.add(
            "offline"
        );

    }

}


// ============================================================
// LOAD DASHBOARD STATUS
// ============================================================

async function loadDashboardStatus() {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/status`,
                {
                    cache: "no-store"
                }
            );


        if (!response.ok) {

            throw new Error(
                "Status API failed"
            );

        }


        const data =
            await response.json();


        console.log(
            "Dashboard status:",
            data
        );


        updateDashboard(
            data
        );

    }

    catch (error) {

        console.warn(
            "Status update failed:",
            error
        );

    }

}


// ============================================================
// UPDATE DASHBOARD
// ============================================================

function updateDashboard(data) {

    // --------------------------------------------------------
    // PEOPLE IN
    // --------------------------------------------------------

    const totalIn =
        data.total_in ??
        data.entry_count ??
        data.people_in ??
        0;


    // --------------------------------------------------------
    // PEOPLE OUT
    // --------------------------------------------------------

    const totalOut =
        data.total_out ??
        data.exit_count ??
        data.people_out ??
        0;


    // --------------------------------------------------------
    // CURRENT PEOPLE
    // --------------------------------------------------------

    const currentPeople =
        data.current_people ??
        data.people ??
        data.current_crowd ??
        Math.max(
            0,
            Number(totalIn) -
            Number(totalOut)
        );


    // --------------------------------------------------------
    // WAITING TIME
    // --------------------------------------------------------

    const waitingTime =
        data.waiting_time ??
        data.estimated_waiting_time ??
        0;


    // --------------------------------------------------------
    // RATES
    // --------------------------------------------------------

    const entryRate =
        data.entry_rate ??
        data.entries_per_minute ??
        0;


    const exitRate =
        data.exit_rate ??
        data.exits_per_minute ??
        0;


    // --------------------------------------------------------
    // QUEUE STATUS
    // --------------------------------------------------------

    const queueStatus =
        data.queue_status ??
        data.crowd_status ??
        getQueueStatus(
            currentPeople
        );


    // --------------------------------------------------------
    // UPDATE KPI
    // --------------------------------------------------------

    updateText(
        [
            "total-in",
            "people-in",
            "entry-count"
        ],
        totalIn
    );


    updateText(
        [
            "total-out",
            "people-out",
            "exit-count"
        ],
        totalOut
    );


    updateText(
        [
            "current-people",
            "current-crowd",
            "people-current"
        ],
        currentPeople
    );


    updateText(
        [
            "waiting-time",
            "estimated-waiting-time"
        ],
        `${waitingTime} min`
    );


    updateText(
        [
            "entry-rate"
        ],
        `${entryRate}/min`
    );


    updateText(
        [
            "exit-rate"
        ],
        `${exitRate}/min`
    );


    updateText(
        [
            "queue-status",
            "crowd-status"
        ],
        queueStatus
    );


    // --------------------------------------------------------
    // UPDATE QUEUE METER
    // --------------------------------------------------------

    updateCrowdMeter(
        currentPeople
    );


    // --------------------------------------------------------
    // UPDATE CAMERA STATUS
    // --------------------------------------------------------

    if (data.cameras) {

        updateCameraStatuses(
            data.cameras
        );

    }


    // --------------------------------------------------------
    // UPDATE ALERTS
    // --------------------------------------------------------

    if (data.alerts) {

        updateAlerts(
            data.alerts
        );

    }

}


// ============================================================
// UPDATE TEXT HELPER
// ============================================================

function updateText(
    ids,
    value
) {

    ids.forEach(id => {

        const element =
            document.getElementById(id);

        if (element) {

            element.textContent =
                value;

        }

    });

}


// ============================================================
// QUEUE STATUS
// ============================================================

function getQueueStatus(
    people
) {

    people =
        Number(people) || 0;


    if (people < 10) {

        return "LOW";

    }


    if (people < 25) {

        return "MODERATE";

    }


    return "HIGH";

}


// ============================================================
// CROWD METER
// ============================================================

function updateCrowdMeter(
    people
) {

    const meter =
        document.querySelector(
            ".crowd-meter-fill"
        );


    if (!meter) {
        return;
    }


    let percentage =
        Math.min(
            100,
            (Number(people) / 50) * 100
        );


    meter.style.width =
        `${percentage}%`;

}


// ============================================================
// UPDATE CAMERA STATUSES
// ============================================================

function updateCameraStatuses(
    cameras
) {

    CAMERA_IDS.forEach(cameraId => {

        const camera =
            cameras[cameraId];


        if (!camera) {
            return;
        }


        const status =
            camera.status ??
            camera.state ??
            "OFFLINE";


        setCameraStatus(
            cameraId,
            status
        );

    });

}


// ============================================================
// UPDATE ALERTS
// ============================================================

function updateAlerts(
    alerts
) {

    const alertContainer =
        document.getElementById(
            "alerts-container"
        );


    if (!alertContainer) {
        return;
    }


    if (
        !Array.isArray(alerts) ||
        alerts.length === 0
    ) {

        alertContainer.innerHTML = `
            <div class="no-alert">
                No active alerts
            </div>
        `;

        return;

    }


    alertContainer.innerHTML =
        alerts.map(alert => {

            const message =
                typeof alert === "string"
                    ? alert
                    : (
                        alert.message ??
                        alert.text ??
                        "System alert"
                    );


            return `
                <div class="alert-item">
                    <span class="alert-dot"></span>
                    <span>${escapeHTML(message)}</span>
                </div>
            `;

        }).join("");

}


// ============================================================
// CLOCK
// ============================================================

function startLiveClock() {

    const updateClock = () => {

        const clock =
            document.getElementById(
                "system-clock"
            );


        if (!clock) {
            return;
        }


        const now =
            new Date();


        clock.textContent =
            now.toLocaleTimeString(
                "en-IN",
                {
                    hour: "2-digit",
                    minute: "2-digit",
                    second: "2-digit"
                }
            );

    };


    updateClock();


    setInterval(
        updateClock,
        1000
    );

}


// ============================================================
// TOAST
// ============================================================

function showToast(
    message,
    type = "info"
) {

    let container =
        document.getElementById(
            "toast-container"
        );


    if (!container) {

        container =
            document.createElement(
                "div"
            );

        container.id =
            "toast-container";

        document.body.appendChild(
            container
        );

    }


    const toast =
        document.createElement(
            "div"
        );


    toast.className =
        `toast toast-${type}`;


    toast.textContent =
        message;


    container.appendChild(
        toast
    );


    setTimeout(() => {

        toast.classList.add(
            "toast-hide"
        );


        setTimeout(() => {

            toast.remove();

        }, 300);

    }, 3500);

}


// ============================================================
// HTML ESCAPE
// ============================================================

function escapeHTML(
    text
) {

    const div =
        document.createElement(
            "div"
        );


    div.textContent =
        text;


    return div.innerHTML;

}


// ============================================================
// GLOBAL FUNCTIONS
// ============================================================

window.testCamera =
    testCamera;

window.connectCamera =
    connectCamera;

window.disconnectCamera =
    disconnectCamera;

window.startCameraVideo =
    startCameraVideo;

window.stopCameraVideo =
    stopCameraVideo;