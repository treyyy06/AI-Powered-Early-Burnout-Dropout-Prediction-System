// dashboard.js

let macroChartInstance = null;
let microChartInstance = null;

// History for the real-time line chart
let timeLabels = [];
let finalRiskHistory = [];
let microRiskHistory = [];
const MAX_HISTORY = 20;

function initCharts() {
    // Radar Chart for Macro Signals
    const ctxMacro = document.getElementById('macroChart').getContext('2d');
    macroChartInstance = new Chart(ctxMacro, {
        type: 'radar',
        data: {
            labels: ['LMS Drop', 'Attendance Decline', 'Delay Increase', 'Negative Sentiment'],
            datasets: [{
                label: 'Simulated Macro Risk Level',
                data: [0, 0, 0, 0],
                backgroundColor: 'rgba(31, 111, 235, 0.2)',
                borderColor: '#1f6feb',
                pointBackgroundColor: '#58a6ff',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: '#58a6ff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                    grid: { color: 'rgba(255, 255, 255, 0.1)' },
                    pointLabels: { color: '#8b949e', font: { size: 12 } },
                    ticks: { display: false, min: 0, max: 100 }
                }
            },
            plugins: {
                legend: { labels: { color: '#e6edf3' } }
            }
        }
    });

    // Line Chart for Micro/Final Risk over time
    const ctxMicro = document.getElementById('microChart').getContext('2d');
    microChartInstance = new Chart(ctxMicro, {
        type: 'line',
        data: {
            labels: timeLabels,
            datasets: [
                {
                    label: 'Final Risk Score',
                    data: finalRiskHistory,
                    borderColor: '#f85149',
                    backgroundColor: 'rgba(248, 81, 73, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: 'Micro Risk (Live)',
                    data: microRiskHistory,
                    borderColor: '#d29922',
                    backgroundColor: 'transparent',
                    borderDash: [5, 5],
                    tension: 0.4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#8b949e' }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#8b949e' },
                    min: 0,
                    max: 100
                }
            },
            plugins: {
                legend: { labels: { color: '#e6edf3' } }
            }
        }
    });

    // Longitudinal History Chart (Phase 9)
    const ctxLongitudinal = document.getElementById('longitudinalChart').getContext('2d');
    window.longitudinalChartInstance = new Chart(ctxLongitudinal, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Historical Final Risk',
                    data: [],
                    borderColor: '#f85149',
                    backgroundColor: 'rgba(248, 81, 73, 0.1)',
                    tension: 0.4,
                    fill: false
                },
                {
                    label: 'Cognitive Stability (CSI)',
                    data: [],
                    borderColor: '#a371f7',
                    backgroundColor: 'rgba(163, 113, 247, 0.1)',
                    tension: 0.4,
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#8b949e' }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#8b949e' },
                    min: 0,
                    max: 100
                }
            },
            plugins: {
                legend: { labels: { color: '#e6edf3' } }
            }
        }
    });
}

function updateDashboardData() {
    fetch('/api/risk_analysis')
        .then(res => res.json())
        .then(data => {
            // Update Text Metrics
            const finalRiskEl = document.getElementById('finalRiskVal');
            finalRiskEl.textContent = data.final_risk_score;

            const riskCatEl = document.getElementById('riskCategory');
            riskCatEl.textContent = `${data.category} Risk`;

            // Apply color class based on category
            finalRiskEl.className = 'metric-value ' +
                (data.category === 'Low' ? 'risk-low' :
                    data.category === 'Medium' ? 'risk-medium' : 'risk-high');

            document.getElementById('dropoutProbVal').textContent = data.dropout_probability + '%';

            // ML & CSI Features
            document.getElementById('csiVal').textContent = data.cognitive_stability_index || '--';
            document.getElementById('clusterVal').textContent = data.ml_cluster || 'Assigning...';

            // Feature 10 / Phase 10: Model Confidence
            const mlTracker = document.getElementById('mlConfidence');
            if (mlTracker) {
                if (data.ml_confidence) {
                    mlTracker.textContent = `${data.ml_confidence}%`;
                } else {
                    mlTracker.textContent = "N/A (Rule Engine Fallback)";
                }
            }

            // Phase 11: SHAP Explainability
            const shapList = document.getElementById('shapExplanationList');
            if (shapList && data.shap_explanation) {
                if (data.shap_explanation.human_readable_reasons) {
                    shapList.innerHTML = '';
                    data.shap_explanation.human_readable_reasons.forEach(reason => {
                        const li = document.createElement('li');
                        li.textContent = `• ${reason}`;
                        shapList.appendChild(li);
                    });
                } else if (data.shap_explanation.error) {
                    shapList.innerHTML = `<li style="color: #ff7b72;">Explainability unavailable: ${data.shap_explanation.error}</li>`;
                }
            }

            // Set intervention string (AI Coach or standard)
            const interventionEl = document.getElementById('interventionRec');
            if (data.active_intervention_prompt) {
                interventionEl.textContent = data.active_intervention_prompt;
                interventionEl.style.color = "var(--warning)";
            } else {
                interventionEl.textContent = data.recommended_intervention;
                interventionEl.style.color = "var(--text-primary)";
            }

            // Update Micro Signals Text
            document.getElementById('tabSwitches').textContent = data.micro_signals.tab_switches;
            document.getElementById('idleTime').textContent = Math.round(data.micro_signals.idle_time_seconds) + 's';

            const videoSec = data.micro_signals.video_playing_seconds || 0;
            const noteSec = data.micro_signals.note_taking_seconds || 0;
            const totalEffective = videoSec + noteSec;

            document.getElementById('learningTime').textContent = Math.round(totalEffective) + 's';
            document.getElementById('videoPlayingTime').textContent = Math.round(videoSec) + 's';
            document.getElementById('noteTakingTime').textContent = Math.round(noteSec) + 's';
            document.getElementById('mouseEntropy').textContent = Math.round(data.micro_signals.mouse_entropy);

            // Update Macro Chart
            macroChartInstance.data.datasets[0].data = [
                data.macro_signals.lms_drop_score,
                data.macro_signals.attendance_decline_score,
                data.macro_signals.assignment_delay_score,
                data.macro_signals.negative_sentiment_score
            ];
            macroChartInstance.update();

            // Update Micro/Real-Time Chart
            const now = new Date();
            timeLabels.push(`${now.getHours()}:${now.getMinutes()}:${now.getSeconds()}`);
            finalRiskHistory.push(data.final_risk_score);
            microRiskHistory.push(data.micro_risk_score);

            if (timeLabels.length > MAX_HISTORY) {
                timeLabels.shift();
                finalRiskHistory.shift();
                microRiskHistory.shift();
            }

            microChartInstance.update();

            // Update Early Drift Detection (Phase 9)
            if (data.early_drift_warning) {
                const driftEl = document.getElementById('driftWarning');
                driftEl.textContent = data.early_drift_warning.message;
                if (data.early_drift_warning.is_drifting) {
                    driftEl.style.color = "#f85149"; // Red warning
                } else {
                    driftEl.style.color = "var(--text-primary)"; // Normal
                }
            }

            // Update Longitudinal Chart (Phase 9)
            if (data.longitudinal_graph && window.longitudinalChartInstance) {
                window.longitudinalChartInstance.data.labels = data.longitudinal_graph.dates;
                window.longitudinalChartInstance.data.datasets[0].data = data.longitudinal_graph.risk_history;
                window.longitudinalChartInstance.data.datasets[1].data = data.longitudinal_graph.csi_history;
                window.longitudinalChartInstance.update();
            }

        })
        .catch(err => console.error("Error fetching dashboard data:", err));
}

// Reset tracking session
document.getElementById('resetBtn').addEventListener('click', () => {
    fetch('/api/reset', { method: 'POST' })
        .then(() => {
            timeLabels.length = 0;
            finalRiskHistory.length = 0;
            microRiskHistory.length = 0;
            updateDashboardData();
        });
});

// Initialization
document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    updateDashboardData();
    setInterval(updateDashboardData, 3000);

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
});
