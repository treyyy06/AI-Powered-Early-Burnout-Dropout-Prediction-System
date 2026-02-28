// background.js

let currentSessionId = null;

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.type === "TRACK_EVENT") {
        sendDataToBackend(request.data);
    }
});

function sendDataToBackend(data) {
    // Forward the content script payload to our local Flask API
    fetch("http://127.0.0.1:5000/api/track/omni", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    })
        .then(res => res.json())
        .then(result => {
            console.log("Omni-tracker event logged:", result);
        })
        .catch(err => {
            console.error("Omni-tracker backend disconnected:", err);
        });
}
