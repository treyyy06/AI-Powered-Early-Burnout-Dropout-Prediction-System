import random
import os
import pickle
import numpy as np
from ml_engine import calculate_cognitive_stability_index
from shap_explainer import explain_prediction

# Attempt to load the trained Random Forest model
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'burnout_model.pkl')
ML_MODEL = None
if os.path.exists(MODEL_PATH):
    with open(MODEL_PATH, 'rb') as f:
        ML_MODEL = pickle.load(f)
        print("Supervised ML Burnout Model loaded successfully.")
else:
    print("Warning: burnout_model.pkl not found. Falling back to rule-based engine.")

def simulate_macro_data():
    """Generates simulated historical academic signals."""
    return {
        "lms_drop_score": random.randint(10, 80),
        "attendance_decline_score": random.randint(5, 40),
        "assignment_delay_score": random.randint(0, 60),
        "negative_sentiment_score": random.randint(0, 50)
    }

def evaluate_risk(macro, session_data, current_duration):
    """
    Evaluates total burnout risk.
    If ML_MODEL is available (Phase 10), it uses Random Forest inference.
    Otherwise, falls back to the V1 static weighted rules.
    """
    # 1. Micro features parsing
    csi_score = calculate_cognitive_stability_index(session_data.get("events", []))
    tab_switches = session_data.get("tab_switches", 0)
    idle_time = session_data.get("idle_time_seconds", 0)
    mouse_entropy = session_data.get("mouse_entropy", 0)
    
    # 2. ML Inference (Phase 10)
    if ML_MODEL is not None:
        # Match the 8 features from train_model.py exactly
        features = np.array([[
            macro["lms_drop_score"],
            macro["attendance_decline_score"],
            macro["assignment_delay_score"],
            macro["negative_sentiment_score"],
            tab_switches,
            idle_time,
            mouse_entropy,
            csi_score
        ]])
        
        # Predict class (0-4) and get probability of that class
        predicted_stage = ML_MODEL.predict(features)[0]
        probabilities = ML_MODEL.predict_proba(features)[0]
        confidence = probabilities[predicted_stage] * 100
        
        # Map stage to text
        stage_map = {
            0: "Healthy",
            1: "Mild Stress",
            2: "Engagement Dropping",
            3: "High Burnout Risk",
            4: "Critical Disengagement"
        }
        
        category = stage_map.get(predicted_stage, "Unknown")
        
        # For legacy dashboard compatibility, we transform stage to a 0-100 risk
        final_risk = int((predicted_stage / 4) * 100)
        
        # Phase 11: Ask SHAP Explainer why this prediction was made
        shap_explanation = explain_prediction(features)
        
        return {
            "macro_signals": macro,
            "micro_signals": session_data,
            "csi_score": csi_score,
            "macro_risk_score": final_risk, # Legacy fields
            "micro_risk_score": final_risk,
            "final_risk_score": final_risk,
            "category": category,
            "burnout_stage": int(predicted_stage),
            "ml_confidence": round(confidence, 1),
            "shap_explanation": shap_explanation,
            "dropout_probability": final_risk,
            "recommended_intervention": f"AI Prediction: Stage {predicted_stage} Burnout Detected."
        }
        
    # 3. Fallback V1 Rule-Based Engine
    macro_risk = (
        macro["lms_drop_score"] * 0.4 +
        macro["attendance_decline_score"] * 0.3 +
        macro["assignment_delay_score"] * 0.2 +
        macro["negative_sentiment_score"] * 0.1
    )
    
    micro_risk = min(100, (
        (tab_switches * 2) + 
        (idle_time * 0.1) +
        (mouse_entropy * 0.5)
    ))
    
    final_risk = (macro_risk * 0.7) + (micro_risk * 0.3)
    
    category = "Low"
    if final_risk > 75: category = "High"
    elif final_risk > 40: category = "Medium"
    
    dropout_prob = min(99, final_risk * 1.1)

    return {
        "macro_signals": macro,
        "micro_signals": session_data,
        "csi_score": csi_score,
        "macro_risk_score": round(macro_risk, 1),
        "micro_risk_score": round(micro_risk, 1),
        "final_risk_score": round(final_risk, 1),
        "category": category,
        "burnout_stage": None,
        "dropout_probability": round(dropout_prob, 1),
        "recommended_intervention": "Standard check-in recommended." if category == "High" else "No action needed."
    }
