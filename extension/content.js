let tabSwitches = 0;
let idleTimeSeconds = 0;
let lastMoveTime = Date.now();
let lastMouseMove = { x: 0, y: 0 };
let mouseEntropy = 0;

// Config
const IDLE_THRESHOLD_MS = 3000;
const TRACKING_INTERVAL_MS = 4000;

console.log("Omni-Tracker Content Script Loaded on: ", window.location.hostname);

// --- Event Listeners for Entropy and Tab Context ---

document.addEventListener('mousemove', (e) => {
    lastMoveTime = Date.now();
    const dx = e.clientX - lastMouseMove.x;
    const dy = e.clientY - lastMouseMove.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist > 5) {
        mouseEntropy += dist * 0.05;
    }
    lastMouseMove = { x: e.clientX, y: e.clientY };
});

document.addEventListener('keypress', () => {
    lastMoveTime = Date.now();
});

document.addEventListener('scroll', () => {
    lastMoveTime = Date.now();
});

// Using visibilitychange for reliable cross-domain tab switch detection
document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
        tabSwitches++;
        console.log("Omni-Tracker: Tab hidden");
    } else {
        lastMoveTime = Date.now();
    }
});

// --- Core Tracking Loop ---
setInterval(() => {
    let now = Date.now();
    let currentIdleChunk = 0;

    // We only log idle time if the user is actually on this tab
    if (!document.hidden && (now - lastMoveTime > IDLE_THRESHOLD_MS)) {
        currentIdleChunk = (TRACKING_INTERVAL_MS / 1000);
        idleTimeSeconds += currentIdleChunk;
    }

    const payload = {
        url: window.location.href,
        hostname: window.location.hostname,
        tab_switches: tabSwitches,
        idle_duration: currentIdleChunk,
        mouse_entropy: mouseEntropy,
        timestamp: new Date().toISOString()
    };

    // Send payload to Background.js to forward to Flask
    chrome.runtime.sendMessage({
        type: "TRACK_EVENT",
        data: payload
    });

    // Reset local accumulators for the next tick
    tabSwitches = 0;
    mouseEntropy = 0;

}, TRACKING_INTERVAL_MS);
