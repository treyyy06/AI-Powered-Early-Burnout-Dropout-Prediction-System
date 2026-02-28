// tracker.js

let sessionData = {
    tab_switches: 0,
    idle_duration: 0,
    mouse_entropy: 0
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
    updateStatusIndicator("danger", "Focus Lost!");

    // Force immediate send since background tabs delay intervals
    sendPayload();
}

document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
        handleFocusLoss();
    } else {
        updateStatusIndicator("success", "Tracking Active");
    }
});

window.addEventListener("blur", () => {
    handleFocusLoss();
});

window.addEventListener("focus", () => {
    updateStatusIndicator("success", "Tracking Active");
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

    updateStatusIndicator("success", "Tracking Active");
});

document.addEventListener("scroll", () => {
    isIdle = false;
    lastMoveTime = Date.now();
});

// Check for Idle state
setInterval(() => {
    // If video is playing, user is learning, not idle!
    if (window.isVideoPlaying) {
        isIdle = false;
        lastMoveTime = Date.now(); // reset the timer so it doesn't trigger immediately after pause
        updateStatusIndicator("success", "Learning (Video Playing)");
        return;
    }

    if (Date.now() - lastMoveTime > IDLE_THRESHOLD && !isIdle) {
        isIdle = true;
        updateStatusIndicator("warning", "User Idle");
    }

    if (isIdle) {
        sessionData.idle_duration += 1; // Add 1 second to idle duration (checked roughly every second)
    }
}, 1000);

function sendPayload() {
    let entropy = Math.min((totalDistance / 3000) * 100, 100);
    sessionData.mouse_entropy = entropy;

    fetch("/api/track", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(sessionData),
        keepalive: true // Crucial for sending data when tab enters background
    })
        .then(res => res.json())
        .then(data => {
            // Reset local accumulators after successful send
            sessionData.tab_switches = 0;
            sessionData.idle_duration = 0;
            totalDistance = 0;
        })
        .catch(err => console.error("Tracking Error:", err));
}

// Calculate entropy and send payload to server periodically
setInterval(sendPayload, TRACKING_INTERVAL);

// UI Helper
function updateStatusIndicator(state, message) {
    const dot = document.getElementById("trackerStatusDot");
    const text = document.getElementById("trackerStatusText");

    if (!dot || !text) return;

    dot.style.animation = "none";
    dot.offsetHeight; // trigger reflow

    if (state === "danger") {
        dot.style.background = "var(--danger)";
        dot.style.animation = "pulse-danger 2s infinite";
    } else if (state === "warning") {
        dot.style.background = "var(--warning)";
        dot.style.animation = "pulse 2s infinite"; // We can reuse pulse but it might be green, let's keep it simple
        dot.style.boxShadow = "0 0 10px var(--warning)";
    } else {
        dot.style.background = "var(--success)";
        dot.style.animation = "pulse 2s infinite";
    }

    text.textContent = message;
}
