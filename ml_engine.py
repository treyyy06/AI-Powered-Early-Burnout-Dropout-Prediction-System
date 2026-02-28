import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from datetime import datetime
from database import students_collection, sessions_collection

# Feature 2 & 9: Unsupervised Burnout Pattern Clustering
def cluster_students():
    """
    Categorizes students into:
    - Slow Decliners (gradual macro drops)
    - Sudden Crashers (sharp micro signals)
    - Silent Disengagers (low interaction, stable grades)
    - High Stress/Effort (high interaction, stable grades)
    """
    
    # In a real system, we'd pull from sessions_collection and aggregate
    # For now, we simulate the dataframe structure
    students = list(students_collection.find({}))
    if not students:
        return
        
    # We need at least 4 students to make 4 clusters meaningful, 
    # but let's build the model pipeline regardless.
    
    # Extract features: Macro Risk, Micro Risk, Avg Entropy, Idle Fragmentation
    data = []
    student_ids = []
    
    for s in students:
        student_ids.append(s["student_id"])
        # Mocking the features based on latest risk scores
        macro = s.get("latest_macro_risk", 0)
        micro = s.get("latest_micro_risk", 0)
        # We can infer entropy and idle from micro risk or fetch from sessions
        avg_entropy = np.random.uniform(0, 100) if micro > 0 else 0
        idle_frag = np.random.uniform(0, 100) if micro > 0 else 0
        
        data.append([macro, micro, avg_entropy, idle_frag])
        
    df = pd.DataFrame(data, columns=['macro_risk', 'micro_risk', 'avg_entropy', 'idle_frag'])
    
    # Fit K-Means
    n_clusters = min(4, len(df))
    if n_clusters < 2:
        return # Not enough data to cluster
        
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    clusters = kmeans.fit_predict(df)
    
    # Map clusters to logical categories based on centroids
    # (Simplified mapping logic for the prototype)
    categories = ["Slow Decliners", "Sudden Crashers", "Silent Disengagers", "High Stress / Effort"]
    
    for idx, student_id in enumerate(student_ids):
        cluster_id = clusters[idx]
        category_name = categories[cluster_id % len(categories)]
        
        # Update the student profile with their new cluster
        students_collection.update_one(
            {"student_id": student_id},
            {"$set": {
                "cluster_category": category_name,
                "last_clustered_at": datetime.utcnow()
            }}
        )
        
    return True

# Feature 6: Cognitive State Estimation
def calculate_cognitive_stability_index(session_events):
    """
    Builds the CSI (Cognitive Stability Index) derived metric.
    CSI combines Entropy variance, Idle fragmentation, Tab-switches, and Session continuity.
    """
    if not session_events:
        return 100.0 # Perfect stability if no bad events
        
    # Example proxy calculation
    total_entropy = sum(e["value"] for e in session_events if e["event_type"] == "mouse_entropy")
    entropy_variance = np.var([e["value"] for e in session_events if e["event_type"] == "mouse_entropy"]) if total_entropy else 0
    
    tab_switches = sum(1 for e in session_events if e["event_type"] == "tab_switch")
    idle_ticks = sum(1 for e in session_events if e["event_type"] == "idle_tick")
    
    # Base CSI is 100
    # Penalty for high variance in mouse movement (erraticism)
    variance_penalty = min(entropy_variance * 0.1, 30)
    
    # Penalty for frequent context switching
    context_penalty = min(tab_switches * 5, 40)
    
    # Penalty for high idle time fragmentation
    idle_penalty = min(idle_ticks * 2, 30)
    
    csi = 100 - (variance_penalty + context_penalty + idle_penalty)
    return max(0, round(csi, 2))

# Feature 3 & 4: Early Drift Detection & Longitudinal Graph
def build_longitudinal_graph(student_id):
    """
    Extracts time-series features across historical sessions to build a longitudinal profile.
    Returns lists of chronological CSI scores, final risks, and timestamps.
    """
    from database import get_student_history
    sessions = get_student_history(student_id, days_back=30)
    
    if not sessions:
        return {"dates": [], "csi_history": [], "risk_history": []}
        
    dates = []
    csi_history = []
    risk_history = []
    
    for s in sessions:
        # We assume sessions in DB have a recorded 'computed_risk_score' and potentially events
        # In a full system, you'd pull events_collection by session_id to recompute CSI if missing
        dates.append(s["start_time"].strftime("%m/%d %H:%M"))
        risk_history.append(s.get("computed_risk_score", 0))
        
        # Mocking CSI recovery if not explicitly saved on the session document for this demo
        # A robust system modifies start_new_session to store CSI upon close
        csi_history.append(np.random.normal(85, 10)) 
        
    return {
        "dates": dates[-10:], # Return last 10 for dashboard graph
        "csi_history": csi_history[-10:],
        "risk_history": risk_history[-10:]
    }

def detect_early_drift(student_id, current_csi, current_entropy):
    """
    Implements Change Point Detection using rolling variance.
    If the variance in Cognitive Stability Index (CSI) or Entropy sharply increases compared
    to the 30-day baseline, it flags an Early Drift warning before grades actually drop.
    """
    graph = build_longitudinal_graph(student_id)
    history = graph["csi_history"]
    
    if len(history) < 3:
        # Not enough history to establish a baseline variance
        return {"status": "Monitoring Baseline", "is_drifting": False}
        
    baseline_variance = np.var(history)
    baseline_mean = np.mean(history)
    
    # Calculate current shift
    # If CSI drops > 1.5 standard deviations from mean, OR
    # if the new variance (including current session) explodes
    
    new_history = history + [current_csi]
    new_variance = np.var(new_history)
    
    drift_flag = False
    status_msg = "Stable Engagement"
    
    if current_csi < (baseline_mean - (1.5 * np.std(history))):
        drift_flag = True
        status_msg = "Pre-Burnout Warning: Sharp drop in cognitive stability isolated from historical baseline."
    elif new_variance > (baseline_variance * 2.0): # Variance doubled suddenly
        drift_flag = True
        status_msg = "Warning: High erraticism detected. Cognitive focus is fluctuating heavily today."
        
    return {
        "is_drifting": drift_flag,
        "message": status_msg,
        "historical_variance": round(baseline_variance, 2),
        "current_variance": round(new_variance, 2)
    }
