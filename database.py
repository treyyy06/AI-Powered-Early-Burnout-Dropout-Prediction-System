from pymongo import MongoClient
import os
from datetime import datetime

# Attempt to get URI from Environment, default to MongoDB Atlas
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://burnoutadmin:Tarun03912@burnout-cluster.nlrskgb.mongodb.net/?retryWrites=true&w=majority&appName=burnout-cluster")

# Initialize client
client = MongoClient(MONGO_URI)
db = client["burnout_prediction_db"]

# Collections
students_collection = db["students"]
sessions_collection = db["sessions"]
events_collection = db["behavior_events"]
interventions_collection = db["interventions"]

def initialize_demo_student():
    """Seed the database with a test student if none exists."""
    student_id = "STU-88219"
    student = students_collection.find_one({"student_id": student_id})
    if not student:
        students_collection.insert_one({
            "student_id": student_id,
            "name": "Jane Doe",
            "enrolled_courses": ["Advanced Machine Learning", "Data Structures"],
            "cluster_category": "Unknown",  # To be updated by ML layer
            "latest_macro_risk": 0,
            "latest_micro_risk": 0,
            "latest_final_risk": 0
        })
        
    # Seed dummy students so K-Means has >= 4 data points to cluster
    if not students_collection.find_one({"student_id": "STU-10001"}):
        dummy_cohort = [
            {"student_id": "STU-10001", "name": "Alice M.", "latest_macro_risk": 15, "latest_micro_risk": 20, "latest_final_risk": 18, "cluster_category": "Unknown"},
            {"student_id": "STU-10002", "name": "Bob T.", "latest_macro_risk": 75, "latest_micro_risk": 85, "latest_final_risk": 80, "cluster_category": "Unknown"},
            {"student_id": "STU-10003", "name": "Charlie W.", "latest_macro_risk": 30, "latest_micro_risk": 90, "latest_final_risk": 55, "cluster_category": "Unknown"}
        ]
        students_collection.insert_many(dummy_cohort)
    
    # Check if we need to seed historical sessions to populate the Longitudinal Graph
    from datetime import timedelta
    import random
    import numpy as np
    
    past_sessions = list(sessions_collection.find({"student_id": student_id}))
    if len(past_sessions) < 5:
        print("Seeding dummy historical sessions for Longitudinal Graph display...")
        # Create 10 dummy sessions moving backwards from today
        for i in range(10, 0, -1):
            mock_date = datetime.utcnow() - timedelta(days=i, hours=random.randint(0, 5))
            sessions_collection.insert_one({
                "student_id": student_id,
                "course_id": "CS-401",
                "lecture_id": f"LEC-{random.randint(1, 10):02d}",
                "start_time": mock_date,
                "end_time": mock_date + timedelta(hours=1),
                "accumulated_idle_seconds": random.randint(0, 600),
                "total_tab_switches": random.randint(0, 30),
                "average_mouse_entropy": random.uniform(0, 100),
                "computed_risk_score": random.randint(10, 80)
            })
            
    return student_id

def log_behavior_event(session_id, event_type, value, metadata=None):
    """Log an atomic micro behavior event for time-series analysis."""
    document = {
        "session_id": session_id,
        "timestamp": datetime.utcnow(),
        "event_type": event_type, # e.g., 'tab_switch', 'idle_tick', 'mouse_entropy'
        "value": value
    }
    if metadata:
        document["metadata"] = metadata
    events_collection.insert_one(document)

def log_intervention(student_id, session_id, intervention_text):
    """
    Phase 12: Logs an AI intervention prompt sent to the user.
    Used for A/B testing tracking to see if this prompt actually
    improves the student's Cognitive Stability Index (CSI) post-delivery.
    """
    interventions_collection.insert_one({
        "student_id": student_id,
        "session_id": session_id,
        "intervention_delivered": intervention_text,
        "timestamp": datetime.utcnow(),
        "evaluated_for_impact": False,
        "csi_improvement": None
    })

def start_new_session(student_id, course_id, lecture_id):
    """Initializes a new tracking session."""
    session = {
        "student_id": student_id,
        "course_id": course_id,
        "lecture_id": lecture_id,
        "start_time": datetime.utcnow(),
        "end_time": None,
        "accumulated_idle_seconds": 0,
        "total_tab_switches": 0,
        "average_mouse_entropy": 0,
        "computed_risk_score": 0
    }
    result = sessions_collection.insert_one(session)
    return str(result.inserted_id)

def update_session_aggregates(session_id, idle_add, tab_switches_add, current_entropy, calculated_risk):
    """Updates the rolled-up aggregates on the session document."""
    from bson.objectid import ObjectId
    sessions_collection.update_one(
        {"_id": ObjectId(session_id)},
        {
            "$inc": {
                "accumulated_idle_seconds": idle_add,
                "total_tab_switches": tab_switches_add
            },
            "$set": {
                "average_mouse_entropy": current_entropy,  # In real ML, this would be a running average
                "computed_risk_score": calculated_risk,
                "last_updated": datetime.utcnow()
            }
        }
    )

def get_student_history(student_id, days_back=30):
    """Retrieves all sessions for a student within the time window."""
    from datetime import timedelta
    cutoff_date = datetime.utcnow() - timedelta(days=days_back)
    
    # Needs to be sorted chronologically for time-series
    cursor = sessions_collection.find({
        "student_id": student_id,
        "start_time": {"$gte": cutoff_date}
    }).sort("start_time", 1)
    
    return list(cursor)
