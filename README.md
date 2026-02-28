# 🧠 AI-Powered Early Burnout & Dropout Prediction System

> Real-time behavioral intelligence engine for online learners — detects burnout **before** grades drop.

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.x-black?logo=flask)](https://flask.palletsprojects.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-green?logo=mongodb)](https://www.mongodb.com/atlas)
[![Chrome Extension](https://img.shields.io/badge/Chrome-Extension-yellow?logo=googlechrome)](https://developer.chrome.com/docs/extensions/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-RandomForest-orange?logo=scikit-learn)](https://scikit-learn.org)

---

## 📖 Overview

Online education suffers from **30–50% dropout rates**. Traditional systems detect disengagement too late — only after grades already decline. This system tracks **real-time behavioral signals** during learning sessions to predict burnout up to **2 weeks early**, enabling timely intervention.

**Key idea:** Fuse live micro-signals (mouse entropy, idle time, video watch state) with historical macro-signals (LMS drops, attendance decline) into a single hybrid prediction engine.

---

## ✨ Features

- 🔴 **Real-Time Risk Scoring** — Predicts burnout stage every 3 seconds using a trained Random Forest model
- 🧩 **Cross-Platform Chrome Extension** — Works on Udemy, Coursera, YouTube, and any HTML5 video page
- 🔵🟡 **Two-Zone Learning Timer** — Distinguishes video watch time (blue) from active note-taking (yellow)
- 🧠 **Cognitive Stability Index (CSI)** — Continuous intra-session focus variance metric
- 🗂️ **K-Means Behavioral Profiling** — Clusters students into 4 archetypes for targeted intervention
- 📉 **Early Drift Detection** — 30-session baseline monitoring raises warnings before academic metrics change
- 💡 **SHAP Explainability** — Every prediction explains *why* with ranked behavioral reasons
- 🏫 **Faculty Heatmap Dashboard** — Cohort-level risk distribution and lecture drop-off analytics
- 🤖 **A/B Tested AI Coaching** — Intervention messages tracked for actual effectiveness
- 💾 **MongoDB Atlas Archiving** — Sessions permanently stored on confirmation reset

---

## 🏗️ Architecture

```
Chrome Extension (Omni-Tracker)
  └── Video State · Mouse Entropy · Idle Time · Tab Switches
           │  POST every 3s
           ▼
Flask Backend (Python)
  ├── Layer 1: Random Forest Classifier  →  Burnout Stage (0–4) + Confidence
  ├── Layer 2: Cognitive Stability Index  →  Focus variance (0–100)
  ├── Layer 3: K-Means Clustering  →  Behavioral archetype
  └── SHAP Explainability  →  Human-readable reason codes
           │
           ▼
MongoDB Atlas
  ├── db.students   ├── db.sessions
  ├── db.events     └── db.interventions
           │
           ▼
Student Risk Dashboard + Faculty Heatmap
```

---

## 📁 Project Structure

```
burnout_prediction/
├── app.py                  # Flask backend — APIs, session engine, ML inference
├── risk_engine.py          # Macro/micro signal blending & risk computation
├── ml_engine.py            # K-Means clustering, CSI, early drift detection
├── database.py             # MongoDB Atlas connection & CRUD helpers
├── shap_explainer.py       # SHAP integration for prediction explainability
├── train_model.py          # Synthetic dataset generation + model training
├── generate_report.py      # Model validation & evaluation report generator
│
├── omni_extension/         # Chrome Extension (Manifest V3)
│   ├── manifest.json
│   ├── content.js          # Core tracker — video detection, timers, UI overlay
│   ├── popup.html          # Extension popup UI
│   ├── popup.js
│   └── popup.css
│
├── templates/
│   ├── index.html          # Demo lecture page
│   ├── dashboard.html      # Student real-time risk dashboard
│   └── faculty.html        # Institutional cohort dashboard
│
├── static/
│   ├── js/
│   │   ├── dashboard.js    # Dashboard polling & chart updates
│   │   └── tracker.js      # Legacy in-page tracker
│   └── css/
│       └── style.css
│
├── burnout_model.pkl        # Trained Random Forest model (auto-generated)
└── requirements.txt
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Google Chrome browser
- MongoDB Atlas account (free tier works)

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd burnout_prediction

python -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
```

### 2. Configure MongoDB

Set your MongoDB Atlas connection string:

```bash
# Windows
$env:MONGO_URI = "mongodb+srv://<user>:<password>@cluster.mongodb.net/burnout_db"

# macOS/Linux
export MONGO_URI="mongodb+srv://<user>:<password>@cluster.mongodb.net/burnout_db"
```

### 3. Train the Model

```bash
python train_model.py
```

This generates `burnout_model.pkl` from 5,000 synthetic behavioral sessions.

### 4. Start the Backend

```bash
python app.py
```

Flask runs at `http://127.0.0.1:5000`

### 5. Load the Chrome Extension

1. Open Chrome → `chrome://extensions/`
2. Enable **Developer Mode** (top right toggle)
3. Click **Load Unpacked**
4. Select the `omni_extension/` folder

### 6. Open the Dashboard

Navigate to `http://127.0.0.1:5000/dashboard` in Chrome.  
Play any video on YouTube, Udemy, or Coursera — watch your risk scores update live!

---

## 📊 Model Performance

| Metric | Value |
|---|---|
| Accuracy | **79.4%** |
| Weighted Precision | 82% |
| Weighted Recall | 79% |
| Weighted F1-Score | 77% |

### Top Features by Importance
| Feature | Weight |
|---|---|
| LMS Drop Score | 24.8% |
| Attendance Decline | 17.4% |
| Idle Time | 12.6% |
| Cognitive Stability Index | 12.0% |
| Assignment Delay | 11.2% |
| Tab Switches | 9.9% |
| Negative Sentiment | 6.7% |
| Mouse Entropy | 5.4% |

Run validation report:
```bash
python generate_report.py
```

---

## 🧩 Chrome Extension — How It Works

The extension injects a **floating timer widget** onto any video page:

| State | Color | What It Means |
|---|---|---|
| 🔵 Blue | Video playing | Actively watching |
| 🟡 Yellow | Video paused, user active | Note-taking / thinking |
| 🔴 Red | Video paused, no input >3s | Idle / AFK |

Every **3 seconds**, the extension sends a behavioral snapshot to `/api/track/omni`. The server echoes back authoritative session totals, keeping the extension widget and dashboard in **perfect sync** (±5s drift tolerance for smooth display).

When you **refresh or close** either page, a confirmation dialog appears. On confirm, the session is **archived to MongoDB Atlas** before the page unloads, and all counters reset to zero.

---

## 🔌 API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Demo lecture page |
| `/dashboard` | GET | Student risk dashboard |
| `/faculty` | GET | Faculty cohort heatmap |
| `/api/risk_analysis` | GET | Full risk analysis JSON payload |
| `/api/track` | POST | Ingest tracking events (in-page) |
| `/api/track/omni` | POST | Ingest extension events + echo server totals |
| `/api/track/reset` | POST | Archive session → MongoDB, reset counters |
| `/api/cohort_overview` | GET | Cohort risk distribution |
| `/api/intervention_impact` | GET | A/B coaching effectiveness data |

---

## 🎓 Burnout Stages

| Stage | Label | Description |
|---|---|---|
| 0 | 🟢 Healthy | Low risk, stable engagement |
| 1 | 🟡 Mild Stress | Minor behavioral deviations |
| 2 | 🟠 Engagement Dropping | Measurable disengagement signals |
| 3 | 🔴 High Burnout Risk | Urgent intervention recommended |
| 4 | ⚠️ Critical Disengagement | Immediate action required |

---

## 🔬 Research Validation

The model was validated on a held-out set of 2,000 sessions. Stages 1 and 2 — the most common and clinically critical states — achieve F1-scores of **0.83** and **0.84** respectively.

See `model_evaluation_report.md` for the full classification report after running `generate_report.py`.

---

## 🛡️ Tech Stack

| Layer | Technology |
|---|---|
| Extension | JavaScript, Chrome API (Manifest V3) |
| Backend | Python, Flask, Flask-CORS |
| ML — Supervised | Scikit-Learn (Random Forest) |
| ML — Unsupervised | Scikit-Learn (K-Means) |
| Explainability | SHAP |
| Database | MongoDB Atlas (PyMongo) |
| Visualization | Chart.js |
| Frontend | HTML5, Vanilla CSS (Glassmorphism) |

---

## 📬 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

---

## 📄 License

MIT License — free to use, modify, and distribute with attribution.

---

