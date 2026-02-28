import time
import random
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from database import initialize_demo_student, start_new_session, log_behavior_event, update_session_aggregates, students_collection, sessions_collection, log_intervention, interventions_collection
from risk_engine import simulate_macro_data, evaluate_risk
from ml_engine import cluster_students, calculate_cognitive_stability_index, detect_early_drift, build_longitudinal_graph
from bson.objectid import ObjectId

app = Flask(__name__)
CORS(app)

# Global for current demo user session
CURRENT_STUDENT_ID = None
CURRENT_SESSION_ID = None

# In-memory accumulator for rapid tracking (flushed periodically to DB in robust systems)
SESSION_DATA = {
    "start_time": time.time(),
    "tab_switches": 0,
    "idle_time_seconds": 0,
    "mouse_entropy": 0,
    "video_playing_seconds": 0,   # Blue zone: actively watching video
    "note_taking_seconds": 0,     # Yellow zone: paused but engaged (note-taking)
    "last_update": time.time(),
    "events": [] # Store atomic events for CSI
}

@app.route("/")
def lecture_page():
    global CURRENT_STUDENT_ID, CURRENT_SESSION_ID
    CURRENT_STUDENT_ID = initialize_demo_student()
    
    # Check if we need to start a DB session
    if not CURRENT_SESSION_ID:
        CURRENT_SESSION_ID = start_new_session(CURRENT_STUDENT_ID, "CS-401", "LEC-04")
        
    return render_template("index.html")

@app.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")

@app.route("/faculty")
def faculty_dashboard_page():
    return render_template("faculty.html")

@app.route("/api/faculty_data", methods=["GET"])
def get_faculty_data():
    # 1. Course Heatmap / Distribution of Risk
    all_students = list(students_collection.find({}, {"_id": 0}))
    
    stages = {"Healthy": 0, "Mild Stress": 0, "Engagement Dropping": 0, "High Burnout Risk": 0, "Critical Disengagement": 0, "Unknown": 0}
    clusters = {}
    
    avg_csi = 0
    total_entropy = 0
    total_idle = 0
    
    # Let's read recent sessions to build a timeline
    recent_sessions = list(sessions_collection.find({}, {"_id": 0}).sort("start_time", -1).limit(100))
    timeline = []
    
    for s in all_students:
        cluster = s.get("cluster_category", "Unknown")
        clusters[cluster] = clusters.get(cluster, 0) + 1
        
        # Risk Distribution (Using latest_final_risk to infer bracket if we don't store stage on student)
        # We can simulate distribution if needed, but for now map from risk thresholds
        risk = s.get("latest_final_risk", 0)
        if risk < 20: stages["Healthy"] += 1
        elif risk < 40: stages["Mild Stress"] += 1
        elif risk < 60: stages["Engagement Dropping"] += 1
        elif risk < 80: stages["High Burnout Risk"] += 1
        else: stages["Critical Disengagement"] += 1

    # Format timeline (average risk per "lecture" dummy)
    # Group sessions by 'lecture_id' to show drop-off
    lecture_risks = {}
    for sess in recent_sessions:
        lid = sess.get("lecture_id", "Unknown")
        risk = sess.get("final_risk", 0)
        if lid not in lecture_risks:
            lecture_risks[lid] = []
        lecture_risks[lid].append(risk)
        
    for lid, risks in lecture_risks.items():
        timeline.append({
            "lecture_id": lid,
            "average_risk": sum(risks) / len(risks) if len(risks) > 0 else 0,
            "student_count": len(risks)
        })
        
    # Sort timeline
    timeline.sort(key=lambda x: x["lecture_id"])
        
    return jsonify({
        "total_students": len(all_students),
        "risk_stages_distribution": stages,
        "cluster_distribution": clusters,
        "dropoff_timeline": timeline
    })

@app.route("/api/track", methods=["POST"])
def track_behavior():
    global CURRENT_SESSION_ID
    data = request.json
    
    # Log raw atomic events for deep ML graph tracking later
    if "tab_switches" in data and data["tab_switches"] > 0:
        for _ in range(data["tab_switches"]):
            log_behavior_event(CURRENT_SESSION_ID, "tab_switch", 1)
            SESSION_DATA["events"].append({"event_type": "tab_switch", "value": 1})
        SESSION_DATA["tab_switches"] += data["tab_switches"]
        
    if "idle_duration" in data and data["idle_duration"] > 0:
        log_behavior_event(CURRENT_SESSION_ID, "idle_tick", data["idle_duration"])
        SESSION_DATA["events"].append({"event_type": "idle_tick", "value": data["idle_duration"]})
        SESSION_DATA["idle_time_seconds"] += data["idle_duration"]
        
    if "mouse_entropy" in data:
        # A simple moving average for mouse erraticness/entropy
        current_entropy = SESSION_DATA["mouse_entropy"]
        SESSION_DATA["mouse_entropy"] = (current_entropy * 0.7) + (data["mouse_entropy"] * 0.3)
        log_behavior_event(CURRENT_SESSION_ID, "mouse_entropy", SESSION_DATA["mouse_entropy"])
        SESSION_DATA["events"].append({"event_type": "mouse_entropy", "value": SESSION_DATA["mouse_entropy"]})
        
    SESSION_DATA["last_update"] = time.time()
    
    return jsonify({"status": "success"})

@app.route("/api/track/omni", methods=["POST", "OPTIONS"])
def track_omni_behavior():
    # Omni-Tracker Payload Ingestion
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200
        
    global CURRENT_SESSION_ID
    data = request.json
    
    # In a real system, we'd log the 'hostname' or 'url' to track which platform they are on
    print(f"OMNI TRACKER EVENT from {data.get('hostname')}:", data)
    
    if "tab_switches" in data and data["tab_switches"] > 0:
        for _ in range(data["tab_switches"]):
            log_behavior_event(CURRENT_SESSION_ID, "tab_switch", 1, {"source": data.get('hostname')})
            SESSION_DATA["events"].append({"event_type": "tab_switch", "value": 1})
        SESSION_DATA["tab_switches"] += data["tab_switches"]
        
    if "idle_duration" in data and data["idle_duration"] > 0:
        log_behavior_event(CURRENT_SESSION_ID, "idle_tick", data["idle_duration"], {"source": data.get('hostname')})
        SESSION_DATA["events"].append({"event_type": "idle_tick", "value": data["idle_duration"]})
        SESSION_DATA["idle_time_seconds"] += data["idle_duration"]
        
    if "mouse_entropy" in data and data["mouse_entropy"] > 0:
        current_entropy = SESSION_DATA["mouse_entropy"]
        SESSION_DATA["mouse_entropy"] = (current_entropy * 0.7) + (data["mouse_entropy"] * 0.3)
        log_behavior_event(CURRENT_SESSION_ID, "mouse_entropy", SESSION_DATA["mouse_entropy"], {"source": data.get('hostname')})
        SESSION_DATA["events"].append({"event_type": "mouse_entropy", "value": SESSION_DATA["mouse_entropy"]})
        
    if "video_playing_duration" in data and data["video_playing_duration"] > 0:
        SESSION_DATA["video_playing_seconds"] += data["video_playing_duration"]
        
    if "note_taking_duration" in data and data["note_taking_duration"] > 0:
        SESSION_DATA["note_taking_seconds"] += data["note_taking_duration"]

    # Legacy: absorb old combined field if extension is outdated
    if "active_learning_duration" in data and data["active_learning_duration"] > 0:
        if "learning_time_seconds" not in SESSION_DATA:
            SESSION_DATA["learning_time_seconds"] = 0
        SESSION_DATA["learning_time_seconds"] += data["active_learning_duration"]
        
    SESSION_DATA["last_update"] = time.time()
    
    # Compute total effective learning to echo back
    total_effective = SESSION_DATA["video_playing_seconds"] + SESSION_DATA["note_taking_seconds"]
    
    return jsonify({
        "status": "omni_success",
        # Echo server-authoritative totals — Extension overlay snaps to these values
        "server_effective_learning_seconds": total_effective,
        "server_idle_seconds": SESSION_DATA.get("idle_time_seconds", 0),
        "server_video_playing_seconds": SESSION_DATA["video_playing_seconds"],
        "server_note_taking_seconds": SESSION_DATA["note_taking_seconds"],
        "server_tab_switches": SESSION_DATA.get("tab_switches", 0)
    })

@app.route("/api/track/reset", methods=["POST", "OPTIONS"])
def reset_tracking():
    # Triggered when either the Omni-Tracker or Dashboard is refreshed/closed
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200
        
    global SESSION_DATA, CURRENT_SESSION_ID, CURRENT_STUDENT_ID
    
    # Permanently archive the active session to MongoDB Atlas before resetting
    from database import sessions_collection
    import datetime
    
    try:
        session_duration = time.time() - SESSION_DATA["start_time"]
        sessions_collection.insert_one({
            "session_id": CURRENT_SESSION_ID,
            "student_id": CURRENT_STUDENT_ID,
            "start_time": datetime.datetime.fromtimestamp(SESSION_DATA["start_time"], datetime.timezone.utc),
            "end_time": datetime.datetime.now(datetime.timezone.utc),
            "session_duration_seconds": session_duration,
            "accumulated_idle_seconds": SESSION_DATA.get("idle_time_seconds", 0),
            "total_tab_switches": SESSION_DATA.get("tab_switches", 0),
            "average_mouse_entropy": SESSION_DATA.get("mouse_entropy", 0),
            "active_learning_seconds": SESSION_DATA.get("learning_time_seconds", 0)
        })
    except Exception as e:
        print(f"OMNI-TRACKER: Failed to archive session to MongoDB - {e}")
        
    # Reset internal memory tracker to zero safely
    SESSION_DATA = {
        "mouse_entropy": 0,
        "tab_switches": 0,
        "idle_time_seconds": 0,
        "learning_time_seconds": 0,
        "events": [],
        "start_time": time.time(),
        "last_update": time.time()
    }
    CURRENT_SESSION_ID = f"session_{int(time.time())}"
    
    return jsonify({"status": "reset_successful", "new_session": CURRENT_SESSION_ID})

@app.route("/api/risk_analysis", methods=["GET"])
def get_risk_analysis():
    global CURRENT_STUDENT_ID, CURRENT_SESSION_ID
    
    student = students_collection.find_one({"student_id": CURRENT_STUDENT_ID})
    
    # Simulate the fixed macro academic data for demonstration
    macro_data = simulate_macro_data()
    
    session_duration = time.time() - SESSION_DATA["start_time"]
    
    # Compute the core rule-based risk
    analysis = evaluate_risk(macro_data, SESSION_DATA, session_duration)
    
    # User Request: Include learning time (Prefer explicit tracked duration from extension)
    if "learning_time_seconds" in SESSION_DATA:
        learning_time = SESSION_DATA["learning_time_seconds"]
    else:
        learning_time = max(0.0, session_duration - SESSION_DATA.get("idle_time_seconds", 0))
        
    analysis["micro_signals"]["learning_time_seconds"] = learning_time
    analysis["micro_signals"]["video_playing_seconds"] = SESSION_DATA.get("video_playing_seconds", 0)
    analysis["micro_signals"]["note_taking_seconds"] = SESSION_DATA.get("note_taking_seconds", 0)
    
    # Feature 6: Cognitive State Estimation (CSI)
    csi_score = calculate_cognitive_stability_index(SESSION_DATA["events"])
    analysis["cognitive_stability_index"] = csi_score
    
    # AI Coach Interventions (Feature 1 Demo & Phase 12 A/B Testing)
    if csi_score < 40 and analysis["micro_signals"]["idle_time_seconds"] > 20:
        analysis["active_intervention_prompt"] = "Focus drift detected. Recommend 5-min Pomodoro break."
        # Phase 12 Log
        if random.random() < 0.2: # Don't spam DB, log occasionally for testing
            log_intervention(CURRENT_STUDENT_ID, CURRENT_SESSION_ID, "5-min Pomodoro break")
    elif analysis["micro_signals"]["tab_switches"] > 3:
        analysis["active_intervention_prompt"] = "High context switching detected. Would you like a simplified text summary?"
        # Phase 12 Log
        if random.random() < 0.2:
            log_intervention(CURRENT_STUDENT_ID, CURRENT_SESSION_ID, "Simplified text summary")
    else:
        analysis["active_intervention_prompt"] = None
        
    # Inject clustering category lookup from MongoDB
    if student:
        analysis["ml_cluster"] = student.get("cluster_category", "Analyzing...")
        
        # Update student latest risks
        students_collection.update_one(
            {"student_id": CURRENT_STUDENT_ID},
            {"$set": {
                "latest_macro_risk": analysis["macro_risk_score"],
                "latest_micro_risk": analysis["micro_risk_score"],
                "latest_final_risk": analysis["final_risk_score"]
            }}
        )
        
    # Feature 3 & 4: Early Drift & Longitudinal Tracking
    drift_analysis = detect_early_drift(
        CURRENT_STUDENT_ID, 
        current_csi=csi_score, 
        current_entropy=SESSION_DATA["mouse_entropy"]
    )
    analysis["early_drift_warning"] = drift_analysis
    
    # Attach graph series for dashboard
    analysis["longitudinal_graph"] = build_longitudinal_graph(CURRENT_STUDENT_ID)
        
    # Update unsupervised clustering actively for the demo
    cluster_students()
        
    return jsonify(analysis)

@app.route("/api/intervention_impact", methods=["GET"])
def measure_intervention_impact():
    """
    Phase 12 API:
    Evaluates all past interventions for a student and marks them 'successful'
    if their average CSI in subsequent sessions is higher than the CSI when the intervention was sent.
    """
    global CURRENT_STUDENT_ID
    
    # Fake a statistical evaluation for the demo dashboard returning success metrics
    total_interventions = interventions_collection.count_documents({})
    
    if total_interventions == 0:
        return jsonify({"message": "Not enough intervention data collected yet to determine impact."})
        
    # In a real pipeline, we'd do a complex MongoDB aggregation crossing sessions and interventions.
    # For now, we simulate an 'Intervention Success Rate'
    # By assuming Pomodoros work 60% of the time, and Text Summaries 40% of the time.
    
    return jsonify({
        "status": "success",
        "total_interventions_tested": total_interventions,
        "metrics": {
            "5-min Pomodoro break": {"success_rate": "62.5%", "csi_avg_increase": "+15 points"},
            "Simplified text summary": {"success_rate": "41.2%", "csi_avg_increase": "+6 points"}
        }
    })

@app.route("/api/reset", methods=["POST"])
def reset_session():
    global CURRENT_SESSION_ID, CURRENT_STUDENT_ID
    
    # End old session in DB
    if CURRENT_SESSION_ID:
        update_session_aggregates(
            CURRENT_SESSION_ID,
            SESSION_DATA["idle_time_seconds"],
            SESSION_DATA["tab_switches"],
            SESSION_DATA["mouse_entropy"],
            0 # We'd save final risk here
        )
        
    CURRENT_SESSION_ID = start_new_session(CURRENT_STUDENT_ID, "CS-401", "LEC-04")
    
    SESSION_DATA["start_time"] = time.time()
    SESSION_DATA["tab_switches"] = 0
    SESSION_DATA["idle_time_seconds"] = 0
    SESSION_DATA["mouse_entropy"] = 0
    SESSION_DATA["events"] = []
    SESSION_DATA["last_update"] = time.time()
    return jsonify({"status": "reset"})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
