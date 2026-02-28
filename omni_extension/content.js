// omni_extension/content.js

// Backend API Endpoint for the Omni Tracker
// We use localhost assuming the Flask server is running locally on port 5000.
const API_ENDPOINT = "http://127.0.0.1:5000/api/track/omni";

let sessionData = {
    hostname: window.location.hostname,
    tab_switches: 0,
    idle_duration: 0,
    mouse_entropy: 0,
    video_playing_duration: 0,   // Time spent actively watching video (timer = Blue)
    note_taking_duration: 0      // Time spent paused but engaged/note-taking (timer = Yellow)
};

// Tracking state
let lastMouseX = -1;
let lastMouseY = -1;
let totalDistance = 0;
let lastMoveTime = Date.now();
let isIdle = false;

const IDLE_THRESHOLD = 3000; // 3 seconds of no movement = idle
const TRACKING_INTERVAL = 3000; // Send data every 3 seconds

// 1. Track Tab Switches (Visibility and Blur)
let lastBlurTime = 0;

function handleFocusLoss() {
    // Prevent double counting if both blur and visibilitychange fire closely
    if (Date.now() - lastBlurTime < 1000) return;
    lastBlurTime = Date.now();

    sessionData.tab_switches += 1;
    // Force immediate send since background tabs delay intervals
    sendPayload();
}

document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
        handleFocusLoss();
    }
});

window.addEventListener("blur", () => {
    handleFocusLoss();
});

// 2. Track Mouse Movement for Entropy & Idle time
document.addEventListener("mousemove", (e) => {
    isIdle = false;
    let currentTime = Date.now();

    if (lastMouseX !== -1) {
        let dx = e.clientX - lastMouseX;
        let dy = e.clientY - lastMouseY;
        let distance = Math.sqrt(dx * dx + dy * dy);
        totalDistance += distance;
    }

    lastMouseX = e.clientX;
    lastMouseY = e.clientY;
    lastMoveTime = currentTime;
});

document.addEventListener("scroll", () => {
    isIdle = false;
    lastMoveTime = Date.now();
});

// Helper to determine if a video is playing (Udemy, Coursera, YouTube)
function isVideoPlaying() {
    const videos = document.querySelectorAll('video');
    for (let i = 0; i < videos.length; i++) {
        const vid = videos[i];
        if (!vid.paused && !vid.ended && vid.readyState > 2) {
            return true;
        }
    }
    return false;
}

// UI Overlay System for the Omni-Tracker
let effectiveLearningSeconds = 0;
let idleSeconds = 0;
let uiContainer = null;
let timerTextEl = null;
let idleTextEl = null;

function createTrackerUI() {
    uiContainer = document.createElement("div");
    uiContainer.id = "omnitracker-overlay";
    uiContainer.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 999999;
        background: rgba(13, 17, 23, 0.95);
        border: 1px solid rgba(88, 166, 255, 0.4);
        border-radius: 8px;
        padding: 12px 18px;
        color: #c9d1d9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        display: flex;
        flex-direction: column;
        gap: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.6);
        backdrop-filter: blur(8px);
        transition: opacity 0.3s;
    `;

    // Row 1: Effective Learning
    const row1 = document.createElement("div");
    row1.style.display = "flex";
    row1.style.alignItems = "center";
    row1.style.gap = "10px";

    const iconEl = document.createElement("div");
    iconEl.textContent = "🧠";
    iconEl.style.fontSize = "18px";

    const textWrap1 = document.createElement("div");
    textWrap1.style.display = "flex";
    textWrap1.style.flexDirection = "column";

    const labelEl = document.createElement("span");
    labelEl.textContent = "Effective Learning";
    labelEl.style.fontSize = "10px";
    labelEl.style.color = "#8b949e";
    labelEl.style.textTransform = "uppercase";
    labelEl.style.fontWeight = "600";
    labelEl.style.letterSpacing = "0.5px";

    timerTextEl = document.createElement("span");
    timerTextEl.textContent = "00:00";
    timerTextEl.style.fontWeight = "bold";
    timerTextEl.style.color = "#58a6ff";
    timerTextEl.style.fontSize = "16px";

    textWrap1.appendChild(labelEl);
    textWrap1.appendChild(timerTextEl);
    row1.appendChild(iconEl);
    row1.appendChild(textWrap1);

    // Row 2: Idle Time
    const row2 = document.createElement("div");
    row2.style.display = "flex";
    row2.style.alignItems = "center";
    row2.style.gap = "10px";
    row2.style.borderTop = "1px solid rgba(255,255,255,0.1)";
    row2.style.paddingTop = "8px";

    const iconIdle = document.createElement("div");
    iconIdle.textContent = "⏸️";
    iconIdle.style.fontSize = "16px";

    const textWrap2 = document.createElement("div");
    textWrap2.style.display = "flex";
    textWrap2.style.flexDirection = "column";

    const labelIdle = document.createElement("span");
    labelIdle.textContent = "Idle Time (AFK)";
    labelIdle.style.fontSize = "10px";
    labelIdle.style.color = "#8b949e";
    labelIdle.style.textTransform = "uppercase";
    labelIdle.style.fontWeight = "600";
    labelIdle.style.letterSpacing = "0.5px";

    idleTextEl = document.createElement("span");
    idleTextEl.textContent = "00:00";
    idleTextEl.style.fontWeight = "bold";
    idleTextEl.style.color = "#f85149";
    idleTextEl.style.fontSize = "14px";

    textWrap2.appendChild(labelIdle);
    textWrap2.appendChild(idleTextEl);
    row2.appendChild(iconIdle);
    row2.appendChild(textWrap2);

    uiContainer.appendChild(row1);
    uiContainer.appendChild(row2);

    document.body.appendChild(uiContainer);
}

function formatTime(seconds) {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
}

function sendPayload() {
    let entropy = Math.min((totalDistance / 3000) * 100, 100);
    sessionData.mouse_entropy = entropy;

    fetch(API_ENDPOINT, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(sessionData),
        keepalive: true
    })
        .then(res => res.json())
        .then(data => {
            // SOFT DRIFT CORRECTION: Only correct the local display if we're drifting too far from the server.
            // This prevents visible "time jumps" caused by network timing differences.
            // The local ticker handles smooth second-by-second display;
            // the server only corrects if drift exceeds 5 seconds.
            const DRIFT_TOLERANCE = 5;

            if (data.server_effective_learning_seconds !== undefined) {
                const serverVal = data.server_effective_learning_seconds;
                const drift = Math.abs(serverVal - effectiveLearningSeconds);
                if (drift > DRIFT_TOLERANCE) {
                    // Large drift detected - silently snap to server value
                    effectiveLearningSeconds = serverVal;
                }
                // Otherwise, let the smooth 1-second local tick continue
            }

            if (data.server_idle_seconds !== undefined) {
                const serverIdle = data.server_idle_seconds;
                const idleDrift = Math.abs(serverIdle - idleSeconds);
                if (idleDrift > DRIFT_TOLERANCE) {
                    idleSeconds = serverIdle;
                    if (idleTextEl) idleTextEl.textContent = formatTime(idleSeconds);
                }
            }

            // Reset only local accumulators after successful send (server keeps running total)
            sessionData.tab_switches = 0;
            sessionData.idle_duration = 0;
            sessionData.video_playing_duration = 0;
            sessionData.note_taking_duration = 0;
            totalDistance = 0;
        })
        .catch(err => {
            console.error("Omni-Tracker Error connecting to backend:", err);
        });
}

// Ensure the first load sends the base state and creates the UI
setTimeout(() => {
    console.log("Omni-Tracker Content Script Loaded and Watching for interactions.");
    createTrackerUI();
}, 1000);

// Calculate entropy and send payload to server periodically
setInterval(sendPayload, TRACKING_INTERVAL);

// 1-Second Tick for UI and Logic Tracking
setInterval(() => {
    let videoIsPlaying = isVideoPlaying();

    if (videoIsPlaying) {
        isIdle = false;
        lastMoveTime = Date.now(); // reset the timer entirely if video runs
    } else {
        if (Date.now() - lastMoveTime > IDLE_THRESHOLD && !isIdle) {
            isIdle = true;
        }
    }

    if (isIdle) {
        idleSeconds += 1;
        sessionData.idle_duration += 1;
        if (uiContainer) uiContainer.style.opacity = "0.7";
        if (timerTextEl) timerTextEl.style.color = "#8b949e"; // Dim during idle
        if (idleTextEl) idleTextEl.textContent = formatTime(idleSeconds);
    } else {
        if (uiContainer) uiContainer.style.opacity = "1";
    }

    // Increment the RIGHT duration channel depending on learning mode
    if (videoIsPlaying) {
        // === VIDEO PLAYING === (Timer = Blue, counting real watch time)
        effectiveLearningSeconds += 1;
        sessionData.video_playing_duration += 1;

        if (timerTextEl) {
            timerTextEl.style.color = "#58a6ff"; // Blue - actively watching
            timerTextEl.textContent = formatTime(effectiveLearningSeconds);
        }
    } else if (!isIdle) {
        // === VIDEO PAUSED, user is active === (Timer = Yellow, counting note-taking time)
        effectiveLearningSeconds += 1;
        sessionData.note_taking_duration += 1;

        if (timerTextEl) {
            timerTextEl.style.color = "#d29922"; // Yellow - note-taking / paused but engaged
            timerTextEl.textContent = formatTime(effectiveLearningSeconds);
        }
    }

}, 1000);

// Global Session Reset Protocol (Triggers on F5 / Refresh)
window.addEventListener('beforeunload', function (e) {
    // Chrome requires returnValue to be set to actively trigger the "Reload site?" dialog warning
    e.preventDefault();
    e.returnValue = 'Are you sure you want to end this learning session? Data will be reset and saved to your Analytics Dashboard.';
    return e.returnValue;
});

window.addEventListener('pagehide', function () {
    // If user confirmed the refresh/close, blindly fire the reset payload to Python before the tab dies
    navigator.sendBeacon("http://127.0.0.1:5000/api/track/reset");
});
